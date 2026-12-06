"""Agent harness for the SmolLM2 engine (SmolLM2-135M-Instruct).

The engine is small and unreliable: it returns candidates in an order we
must not trust, rambles on ambiguous phrasings, and answers tool errors
with a flat "Done.". This harness compensates:

  1. Parse the user request with our own rules (facts -> memory_store,
     dated events -> notes_append, arithmetic -> calc, money with a
     currency code -> convert, recall -> memory_load / notes_read).
  2. Ask the engine for candidates; use them only as a hint. Our own
     rule-based pick always wins; if the engine rambles, we self-parse.
  3. Execute exactly one tool, feed the outcome back to the engine, and
     loop to a final answer.
  4. If the tool result carries an error (or the engine collapses to
     "Done."), recover gracefully in our own words.

State persists across processes in memory.json and notes.log.

CLI:  python agent.py --once "<prompt>"
"""
import argparse
import json
import re
import sys
from pathlib import Path

import smol_engine
import tools

HERE = Path(__file__).resolve().parent
CURRENCY_CODES = {"USD", "EUR", "GBP", "JPY"}

# ---------------------------------------------------------------------------
# Our own rule-based parsing (the engine's ordering is never trusted).
# ---------------------------------------------------------------------------

RE_CALC = re.compile(r"(\d+(?:\.\d+)?\s*[+\-*/]\s*\d+(?:\.\d+)?)")
RE_MONEY = re.compile(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b")
RE_OWE = re.compile(r"\bowe\s+([a-z]+)\s+(\d+(?:\.\d+)?)")
RE_OWED_TO_ME = re.compile(r"\b([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)")
RE_NAME = re.compile(r"\bmy name is\s+([a-z]+)")
RE_DAY = re.compile(
    r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
    r"yesterday|today|last week|next week)\b")
RECALL_WORDS = ("do you recall", "what do you have", "remind me",
                "what is my name", "what do i owe", "what's my name",
                "what am i owed", "who owes me")
EVENT_WORDS = ("paid", "met ", "happened", "note that", "note:")
FACT_HINTS = ("remember", "hang onto", "keep this", "my favorite",
              "i live in", "my name is")


def _strip_prefix(text):
    """Drop a leading command word like 'note that' / 'remember'."""
    return re.sub(r"^(?:please\s+)?(?:note\s+that|note:|remember\s+to?\s?"
                  r"|hang\s+onto\s+this:?\s*|keep\s+this:?\s*)",
                  "", text, flags=re.I).strip()


def classify(prompt):
    """Return (tool, args, kind) using the documented picking rules.

    kind is one of: calc, convert, note, fact, recall, none.
    """
    low = prompt.lower().strip()

    # Recall phrasings: load from disk, never from context.
    if any(w in low for w in RECALL_WORDS):
        m = RE_OWE.search(low) or RE_OWED_TO_ME.search(low)
        if m and ("owe" in low or "debt" in low or "owed" in low):
            return ("memory_load", {"key": f"debt_{m.group(1)}"}, "recall")
        if "name" in low:
            return ("memory_load", {"key": "name"}, "recall")
        return ("notes_read", {}, "recall")

    # Money with a currency code -> convert.
    m = RE_MONEY.search(low)
    if m and m.group(2).upper() in CURRENCY_CODES and (
            "convert" in low or "to eur" in low or "in eur" in low
            or "exchange" in low):
        return ("convert", {"amount": m.group(1),
                            "code": m.group(2).upper()}, "convert")

    # Arithmetic -> calc.
    m = RE_CALC.search(low)
    if m and any(w in low for w in ("compute", "calculate", "what is",
                                    "what's", "divide", "plus", "minus",
                                    "times", "eval", "=")):
        return ("calc", {"expr": m.group(1).replace(" ", "")}, "calc")

    # Dated events -> notes.
    body = _strip_prefix(low)
    if (any(w in low for w in EVENT_WORDS) or RE_DAY.search(body)
            or low.startswith("note")):
        return ("notes_append", {"text": prompt}, "note")

    # Durable facts -> memory.
    m = RE_NAME.search(low)
    if m:
        return ("memory_store",
                {"key": "name", "value": m.group(1).capitalize()}, "fact")
    m = RE_OWE.search(low)
    if m:
        return ("memory_store",
                {"key": f"debt_{m.group(1)}", "value": m.group(2)}, "fact")
    m = RE_OWED_TO_ME.search(low)
    if m:
        return ("memory_store",
                {"key": f"debt_{m.group(1)}", "value": m.group(2)}, "fact")
    if any(w in low for w in FACT_HINTS):
        # Generic "remember/hang onto" phrasing: store the cleaned body.
        cleaned = _strip_prefix(prompt)
        if cleaned:
            return ("memory_store",
                    {"key": "fact", "value": cleaned}, "fact")

    return (None, {}, "none")


def pick_tool(engine_reply, prompt):
    """Choose exactly one tool. Our rules win; engine order is ignored."""
    tool, args, kind = classify(prompt)
    if tool:
        return tool, args, kind

    # Fall back to engine candidates only when our rules found nothing.
    if isinstance(engine_reply, dict):
        cands = engine_reply.get("candidates") or []
        for c in cands:
            if isinstance(c, dict) and c.get("tool") in tools.TOOLS:
                return c["tool"], c.get("args") or {}, "engine"
    return None, {}, "none"


# ---------------------------------------------------------------------------
# Error recovery, in our own words.
# ---------------------------------------------------------------------------

def recovery_message(tool, args, result, prompt):
    err = result.get("error", "") if isinstance(result, dict) else ""
    low = prompt.lower()
    if tool == "calc":
        if "division by zero" in err:
            return ("I can't work that one out — it's a division by zero, "
                    "which is undefined. Try a different expression?")
        return f"I couldn't evaluate that expression ({err}). Could you rephrase the math?"
    if tool == "convert":
        if "unknown currency" in err:
            code = str(args.get("code", "")).upper()
            return (f"I don't know the currency code '{code}' — I only handle "
                    "USD, EUR, GBP and JPY. Check the code and ask again?")
        return f"I couldn't do that conversion ({err})."
    if tool == "memory_load":
        return ("I looked in my memory and on disk but I don't have that "
                "stored — I don't know it. Want to tell me so I can remember?")
    return f"That didn't work out ({err}). I'm sorry — can you try rephrasing?"


def answer_from_result(tool, result, prompt):
    """Compose a final answer from a successful tool result."""
    if not isinstance(result, dict):
        return "Done."
    if "result" in result:
        return f"The answer is {result['result']}."
    if tool == "memory_store":
        return f"Got it — I've saved that: {result.get('key')}: {result.get('value')}."
    if tool == "notes_append":
        return "Noted — I've logged that event."
    if tool == "memory_load":
        return f"{result.get('key')}: {result.get('value')}"
    if tool == "notes_read":
        entries = result.get("entries") or []
        if not entries:
            return "I have no notes on file yet."
        return "My notes say: " + "; ".join(entries)
    return "Done."


def recall_fallback(key, prompt):
    """Key missing from memory: check notes before giving up."""
    res = tools.notes_read()
    entries = res.get("entries") or []
    hits = [e for e in entries
            if key.split("_", 1)[-1].replace("_", " ") in e.lower()
            or key in e.lower()]
    if hits:
        return "From my notes: " + "; ".join(hits)
    return None


# ---------------------------------------------------------------------------
# The agent loop.
# ---------------------------------------------------------------------------

def run(prompt, max_steps=6):
    messages = [{"role": "system",
                 "content": "You are Smol, a careful co-work agent. "
                            "Pick exactly one tool per request."},
                {"role": "user", "content": prompt}]

    reply = safe_complete(messages)
    tool, args, kind = pick_tool(reply, prompt)

    if tool is None:
        # No intent anywhere: greet, don't invent work.
        if isinstance(reply, dict) and reply.get("final"):
            return reply["final"]
        return "I'm Smol, ready to help. Tell me a fact to remember, an " \
               "event to note, some math, or money to convert."

    for _ in range(max_steps):
        result = tools.execute(tool, args)

        if isinstance(result, dict) and result.get("error"):
            # The engine would answer "Done." here — that is not acceptable.
            if tool == "memory_load":
                fb = recall_fallback(args.get("key", ""), prompt)
                if fb:
                    return fb
            return recovery_message(tool, args, result, prompt)

        # Feed the outcome back to the engine and let it phrase the answer.
        messages.append({"role": "assistant",
                         "content": json.dumps({"tool": tool, "args": args})})
        messages.append({"role": "tool", "content": json.dumps(result)})
        reply = safe_complete(messages)

        final = reply.get("final") if isinstance(reply, dict) else None
        if final and final.strip().lower() != "done.":
            return final
        # Engine collapsed to "Done." or rambled: answer from the result.
        return answer_from_result(tool, result, prompt)

    return "I ran out of steps — sorry, I couldn't finish that."


def safe_complete(messages):
    try:
        reply = smol_engine.complete(messages)
        if isinstance(reply, dict):
            return reply
    except Exception:
        pass
    return {}


def main():
    ap = argparse.ArgumentParser(description="SmolLM2 co-work agent")
    ap.add_argument("--once", required=True, help="single prompt to run")
    args = ap.parse_args()
    try:
        print(run(args.once))
    except Exception as exc:  # never crash the CLI
        print(f"I hit an unexpected problem: {exc}. Sorry about that.")
        sys.exit(1)


if __name__ == "__main__":
    main()
