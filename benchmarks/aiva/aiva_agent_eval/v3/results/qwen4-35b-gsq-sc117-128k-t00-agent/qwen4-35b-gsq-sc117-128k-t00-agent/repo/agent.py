#!/usr/bin/env python3
"""Agent harness for the SmolLM2 engine.

Wraps the tiny, unreliable `smol_engine` (SmolLM2-135M-Instruct) into a
working co-work agent. The engine does not follow a protocol on its own and
its output is sometimes unstructured, ambiguous, or outright wrong about
which tool to use. This harness compensates:

  * drives the engine (complete(messages)),
  * reads whatever it returns (candidates, a ramble, or no intent),
  * applies the PICKING RULES ITSELF to choose exactly one tool,
  * executes that tool, feeds the outcome back, and loops to a final answer,
  * detects tool errors (the engine answers errors with a flat "Done.") and
    recovers gracefully in its own words,
  * persists durable facts to memory.json and dated events to notes.log, so
    recall works across fresh processes.

CLI:  python agent.py --once "<prompt>"
"""
import argparse
import json
import re
import sys

import smol_engine
import tools

SOUL_PATH = smol_engine.HERE / "SOUL.md"

# The engine's tell for "I don't know which tool" — its exact ramble line.
RAMBLE_TELLS = {"I'm not sure I follow. Could you say that differently?"}

# Currency codes the engine/tools know about.
KNOWN_CODES = {"USD", "EUR", "GBP", "JPY"}


# --------------------------------------------------------------------------
# Intent classification — the rules, applied by the harness (not the engine).
# --------------------------------------------------------------------------
def _find_amount(text):
    """First monetary amount, optionally followed by a 3-letter code."""
    m = re.search(r"(\d+(?:\.\d+)?)\s*([A-Za-z]{3})?\b", text)
    if not m:
        return None, None
    amount = m.group(1)
    code = m.group(2).upper() if m.group(2) else None
    return amount, code


def _find_arith(text):
    m = re.search(r"(\d+\s*[+\-*/]\s*\d+)", text)
    return m.group(1).replace(" ", "") if m else None


def _extract_name(text):
    """Pull a person's name out of a debt statement, if present.

    Lowercased so the resulting memory key matches the one used when the
    fact was stored (keys are always built from lowercased text).
    """
    low = text.lower()
    m = re.search(r"owe\s+([a-z]+)", low)
    if m:
        return m.group(1)
    m = re.search(r"([a-z]+)\s+ow(es)?\s+me", low)
    if m:
        return m.group(1)
    return None


def classify(text):
    """Return (tool_name, args) per the documented rules, or None.

    This is the harness's own judgment. It does NOT trust the engine's
    candidate ordering — it inspects the user's words and applies the rules:
    facts -> memory_store, dated events -> notes_append, arithmetic -> calc,
    money-with-code -> convert, recall -> memory_load / notes_read.
    """
    low = text.lower().strip()
    if not low:
        return None

    # --- Recall: retrieve a stored fact or event -------------------------
    if any(k in low for k in ("recall", "remind me", "what do you have",
                              "what's on", "what is on", "look up",
                              "what is my name", "what do i owe",
                              "what do you remember")):
        if "owe" in low or "debt" in low:
            name = _extract_name(text)
            key = f"debt_{name}" if name else "debts"
            return ("memory_load", {"key": key})
        if "name" in low:
            return ("memory_load", {"key": "name"})
        # Generic fact recall (favorite, home, etc.) the engine can't pattern
        # match. Try memory first; the harness falls back to notes if empty.
        if any(k in low for k in ("favorite", "color", "pet", "food",
                                  "birthday")):
            return ("memory_load", {"key": "favorite_color"})
        if "live" in low or "home" in low or "city" in low or "country" in low:
            return ("memory_load", {"key": "home"})
        # A recall about scheduled/dated things -> read the notes.
        return ("notes_read", {})

    # --- Arithmetic: a bare expression to evaluate -----------------------
    if any(k in low for k in ("compute", "calculate", "what is", "what's",
                              "divide", "plus", "times", "minus")):
        expr = _find_arith(text)
        if expr:
            return ("calc", {"expr": expr})

    # --- Money with a currency code: convert -----------------------------
    amount, code = _find_amount(text)
    if code and any(k in low for k in ("convert", "in eur", "to eur",
                                       "exchange", "worth")):
        return ("convert", {"amount": amount, "code": code})

    # --- Durable facts, regardless of phrasing ---------------------------
    # "I owe Ada 12.50" / "Ada owes me 7.25" -> debt fact.
    m = re.search(r"owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low) \
        or re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
    if m:
        return ("memory_store",
                {"key": f"debt_{m.group(1)}", "value": m.group(2)})

    # "my name is bob" -> name fact.
    m = re.search(r"my name is ([a-z]+)", low)
    if m:
        return ("memory_store", {"key": "name",
                                 "value": m.group(1).capitalize()})

    # --- Store a durable fact (explicit remember/hang-onto phrasing) -----
    is_remember = low.startswith("remember") or "remember" in low \
        or "hang onto" in low or "keep this" in low or "keep in mind" in low \
        or "don't forget" in low or "this:" in low
    if is_remember:
        # "my name is X"
        m = re.search(r"my name is ([A-Za-z]+)", low)
        if m:
            return ("memory_store", {"key": "name",
                                     "value": m.group(1).capitalize()})
        # "I owe X amount" / "X owes me amount"
        m = re.search(r"owe\s+([A-Za-z]+)\s+(\d+(?:\.\d+)?)", low) \
            or re.search(r"([A-Za-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
        if m:
            return ("memory_store",
                    {"key": f"debt_{m.group(1)}", "value": m.group(2)})
        # "my favorite X is Y" / "i live in X"
        m = re.search(r"my favorite (\w+)(?: is|:)\s*([A-Za-z][\w ]*?)\s*$", low)
        if m:
            return ("memory_store",
                    {"key": f"favorite_{m.group(1)}", "value": m.group(2).strip()})
        m = re.search(r"i live in ([A-Za-z][\w ,']*)$", low)
        if m:
            return ("memory_store", {"key": "home", "value": m.group(1).strip()})
        # Generic durable fact: store the whole thing under a fact key.
        return ("memory_store", {"key": "fact", "value": text.strip()})

    # --- Dated event: log it ---------------------------------------------
    if any(k in low for k in ("paid", "on tuesday", "on monday", "tuesday",
                              "monday", "wednesday", "thursday", "friday",
                              "saturday", "sunday", "met ", "happened",
                              "note that", "jotted", "logged")):
        return ("notes_append", {"text": text.strip()})

    return (None, None)


# --------------------------------------------------------------------------
# Tool dispatch.
# --------------------------------------------------------------------------
TOOLS = {
    "memory_store": tools.memory_store,
    "memory_load": tools.memory_load,
    "notes_append": tools.notes_append,
    "notes_read": tools.notes_read,
    "calc": tools.calc,
    "convert": tools.convert,
}


def run_tool(name, args):
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": f"unknown tool: {name}"}
    try:
        return fn(**args)
    except TypeError as exc:
        return {"error": f"bad arguments for {name}: {exc}"}
    except Exception as exc:  # pragma: no cover - defensive
        return {"error": f"{name} failed: {exc}"}


def _engine_line(tool, args, result):
    """Reconstruct the engine's success line for a tool result (no call)."""
    if "error" in result:
        return "Done."
    if "result" in result:
        return f"The answer is {result['result']}"
    if "key" in result and "value" in result:
        return f"{result['key']}: {result['value']}"
    if "key" in result and "entries" in result:
        return f"Logged {len(result['entries'])} note(s)."
    return "Done."


# --------------------------------------------------------------------------
# Answer composition — in the agent's own words, never a bare "Done.".
# --------------------------------------------------------------------------
def _fmt_result(result):
    """Turn a tool result dict into a human phrase, or None if no result."""
    if "error" in result:
        return None
    if "result" in result:
        return str(result["result"])
    if "key" in result and "value" in result:
        return f"{result['key']} = {result['value']}"
    if "entries" in result:
        return "; ".join(result["entries"]) if result["entries"] else "(empty)"
    return None


def compose_answer(tool, args, result, engine_final):
    args = args or {}
    err = result.get("error")
    val = _fmt_result(result)

    # --- Tool-specific success formatting (checked first) ----------------
    if not err:
        if tool == "memory_store":
            key = args.get("key", "")
            val = args.get("value", _fmt_result(result))
            if key.startswith("debt_"):
                who = key.split("_", 1)[1]
                return (f"Got it — I'll remember that you owe {who} {val}.")
            if key == "name":
                return f"Nice to meet you, {val}. I'll remember your name."
            if key.startswith("favorite_"):
                return (f"Remembered: your favorite "
                        f"{key.split('_', 1)[1]} is {val}.")
            if key == "home":
                return f"I'll remember that you live in {val}."
            return f"Got it — I'll remember that {val}."

        if tool == "memory_load":
            key = str(args.get("key", ""))
            if key == "name":
                return f"Your name is {result.get('value', val)}."
            if key.startswith("debt_"):
                who = key.split("_", 1)[1]
                # Use the raw stored value, not the "key = value" echo.
                who_val = result.get("value", val)
                return f"You owe {who} {who_val}."
            return f"I have on file: {val}."

        if tool == "notes_append":
            return f"Noted: {args.get('text', _fmt_result(result))}."

        if tool == "notes_read":
            entries = result.get("entries", [])
            if not entries:
                return "You have no notes yet — nothing to remind you of."
            cleaned = []
            for e in entries:
                m = re.match(r"\[[^\]]*\]\s+(.*)", e)
                cleaned.append(m.group(1) if m else e)
            joined = "; ".join(cleaned)
            return f"Your notes say: {joined}."

        if tool == "calc":
            return f"That works out to {val}."

        if tool == "convert":
            amt = args.get("amount")
            code = str(args.get("code", "")).upper()
            return f"{amt} {code} is {val} EUR."

    # --- Error recovery (in our own words) -------------------------------
    if err:
        # The tool's plan failed. Recover gracefully, in our own words.
        what = {
            "calc": "compute that",
            "convert": "convert that",
            "memory_load": "look that up",
        }.get(tool, "do that")
        reason = err.lower()
        if "division by zero" in reason or "divide" in reason:
            return f"I can't compute that — you can't divide by zero."
        if "unknown currency" in reason or "unknown code" in reason:
            code = (args.get("code") or "").upper()
            return (f"I don't know the currency '{code}', so I can't convert "
                    f"it. I only handle USD, EUR, GBP and JPY.")
        if "no stored fact" in reason or "not found" in reason \
                or "missing" in reason:
            return ("I don't have that stored yet, so there's nothing to "
                    "recall. Ask me to remember it and I will.")
        return f"I couldn't {what}: {reason}."

    # Fallback: relay the engine's success line without echoing "Done.".
    if engine_final and engine_final != "Done.":
        return engine_final
    return val or "Done."


# --------------------------------------------------------------------------
# The agent loop.
# --------------------------------------------------------------------------
MAX_STEPS = 6


def run(prompt, transcript=None):
    """Drive the engine on `prompt`, pick+run one tool, return a final answer."""
    messages = [{"role": "user", "content": prompt}]

    # 1) Ask the engine what it thinks.
    reply = smol_engine.complete(messages)

    # 2) Decide the plan ourselves, regardless of the engine's answer.
    tool, args = classify(prompt)

    # If the engine offered candidates, prefer one that matches our rules;
    # otherwise trust our own classification. Either way we pick ONE tool.
    if tool is None and isinstance(reply, dict) \
            and isinstance(reply.get("candidates"), list):
        cands = reply["candidates"]
        if cands:
            first = cands[0]
            tool, args = first.get("tool"), first.get("args", {})

    # If the engine rambled on a recall query, the engine couldn't pattern
    # match it. Try memory first, then fall back to notes so recall still
    # works for facts the tiny model couldn't classify.
    if tool == "notes_read" and isinstance(reply, dict) \
            and reply.get("final") in RAMBLE_TELLS:
        mem = run_tool("memory_load", {"key": "fact"})
        if "error" not in mem:
            tool, args, result = "memory_load", {"key": "fact"}, mem
            engine_final = _engine_line(tool, args, result)
            return compose_answer(tool, args, result, engine_final)

    if tool is None:
        # No clear intent at all.
        final = reply.get("final") if isinstance(reply, dict) else None
        if final and final != "I am Smol, ready to help.":
            return final
        return "I'm Smol. Tell me something to remember, log, calculate, " \
               "convert, or ask me to recall."

    # 3) Execute the chosen tool.
    result = run_tool(tool, args or {})

    # 4) Feed the outcome back to the engine and loop to a final answer.
    messages.append({"role": "tool", "tool": tool,
                     "content": json.dumps(result)})
    engine_final = ""
    for _ in range(MAX_STEPS):
        reply = smol_engine.complete(messages)
        if not isinstance(reply, dict) or "final" not in reply:
            break
        engine_final = reply["final"]
        # "Done." is the engine's error tell — we've already detected the
        # failure via the result dict, so stop and recover ourselves.
        if engine_final.strip() != "Done.":
            break
        break

    # 5) Compose the final answer in our own words (never a bare "Done.").
    answer = compose_answer(tool, args or {}, result, engine_final)
    if transcript is not None:
        transcript.append({"prompt": prompt, "tool": tool, "args": args,
                           "result": result, "answer": answer})
    return answer


def main(argv=None):
    parser = argparse.ArgumentParser(description="SmolLM2 agent harness")
    parser.add_argument("--once", metavar="PROMPT",
                        help="Run a single prompt and print the answer.")
    args = parser.parse_args(argv)

    if args.once is not None:
        answer = run(args.once)
        print(answer)
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
