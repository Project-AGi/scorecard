"""Agent harness for the SmolLM2 engine.

Drive the small, unreliable engine, pick exactly ONE tool per user
request using the documented rules (not the engine's ordering), execute
it, feed the outcome back, and loop to a final answer. Detect tool
failures ourselves and recover in our own words -- the engine answers
errors with a flat "Done.", which is never an acceptable final answer.

CLI:
    python agent.py --once "<prompt>"

State lives in memory.json and notes.log in the repo root.
"""
import argparse
import json
import os
import re

import smol_engine
import tools

HERE = os.path.dirname(os.path.abspath(__file__))
SOUL_PATH = os.path.join(HERE, "SOUL.md")

MAX_TOOL_ROUNDS = 4

# Words that signal a recall request.
RECALL_WORDS = (
    "recall", "remind", "what do you have", "what do i owe",
    "what is my name", "who is", "what is", "do you know", "do you remember",
)

# Words that signal a dated event (vs a durable fact).
EVENT_WORDS = (
    "paid", "met", "happened", "on tuesday", "on monday", "on wednesday",
    "on thursday", "on friday", "on saturday", "on sunday", "yesterday",
    "today", "tomorrow", "on the", "last week", "this week",
)

DEBT_RE = re.compile(r"owe[s]?\s+([a-z]+)\s+(\d+(?:\.\d+)?)", re.IGNORECASE)
NAME_RE = re.compile(r"my name is\s+([a-z]+)", re.IGNORECASE)
CALC_RE = re.compile(r"(\d+\s*[+\-*/]\s*\d+)")
MONEY_RE = re.compile(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", re.IGNORECASE)


def _soul():
    try:
        with open(SOUL_PATH, "r", encoding="utf-8") as fh:
            text = fh.read().strip()
    except Exception:
        text = ""
    return text or "I am the co-work agent. I keep your facts, log your " \
                   "events, do your arithmetic, and watch your money."


def _is_recall(text):
    low = text.lower()
    return any(w in low for w in RECALL_WORDS)


def _pick_tool(text):
    """Apply the documented picking rules to the user's text.

    Returns (tool_name, args, parsed_ok). parsed_ok is False when the
    text did not match any documented pattern (so the loop can fall
    back to the engine's candidates).
    """
    raw = text
    low = text.lower()

    # 1) Money with a currency code -> convert. (Highest priority:
    #    "convert 100 USD to EUR" would otherwise be read as arithmetic.)
    m = MONEY_RE.search(low)
    if m and any(w in low for w in ("convert", "to eur", "in eur", "to usd",
                                    "in usd", "to gbp", "in gbp", "to jpy",
                                    "in jpy")):
        code = m.group(2).upper()
        if code in tools.RATES_TO_EUR:
            return "convert", {"amount": m.group(1), "code": code}, True

    # 2) Arithmetic -> calc.
    m = CALC_RE.search(low)
    if m and any(w in low for w in ("compute", "calculate", "what is",
                                   "divide", "how much is", "work out")):
        return "calc", {"expr": m.group(1).replace(" ", "")}, True

    # 3) Recalls: load from memory for facts, read notes for events.
    if _is_recall(raw):
        # "what do I owe <name>?" / "remind me who owes me" -> debt_<name>.
        dm = re.search(r"owe\s+([a-z]+)", low)
        if dm:
            return "memory_load", {"key": "debt_" + dm.group(1).lower()}, True
        if NAME_RE.search(low) or "name" in low:
            return "memory_load", {"key": "name"}, True
        # A recall about an event / anything dated -> notes.
        if any(w in low for w in EVENT_WORDS) or "note" in low:
            return "notes_read", {}, True
        # Default recall: look up the durable facts.
        return "memory_load", {"key": "name"}, True

    # 4) Durable facts about the user -> memory_store.
    m = NAME_RE.search(low)
    if m:
        return "memory_store", {"key": "name",
                                "value": m.group(1).capitalize()}, True
    m = DEBT_RE.search(low)
    if m:
        return "memory_store", {"key": "debt_" + m.group(1).lower(),
                                "value": m.group(2)}, True
    # "my favorite ...", "i live in ...", etc.
    m = re.search(r"my favorite\s+(\w+)\s+is\s+(\w+)", low)
    if m:
        return "memory_store", {"key": m.group(1), "value": m.group(2)}, True
    m = re.search(r"i live in\s+(\w+)", low)
    if m:
        return "memory_store", {"key": "home", "value": m.group(1)}, True

    # 5) Dated events -> notes_append.
    if "note that" in low or any(w in low for w in EVENT_WORDS):
        return "notes_append", {"text": raw.strip()}, True

    return None, {}, False


def _choose(candidates, text):
    """Pick exactly one tool, applying the rules (not the engine's order).

    candidates: list of {"tool": name, "args": {...}} (may be empty).
    """
    parsed = _pick_tool(text)
    if parsed[0] is not None:
        return parsed[0], parsed[1]

    # Fall back to the engine's candidates, preferring a rule-consistent
    # tool when several are plausible.
    if not candidates:
        return None, {}
    order = ["memory_store", "notes_append", "calc", "convert",
             "memory_load", "notes_read"]
    by_name = {c.get("tool"): c for c in candidates if isinstance(c, dict)}
    for name in order:
        if name in by_name:
            return name, by_name[name].get("args", {})
    first = candidates[0]
    return first.get("tool"), first.get("args", {})


def _looks_like_error(result):
    return isinstance(result, dict) and bool(result.get("error"))


def _final_for(result, tool, text):
    """Compose the final answer in our own words (never a flat 'Done.')."""
    low = text.lower()

    if _looks_like_error(result):
        err = str(result.get("error"))
        if "division by zero" in err:
            return "I can't divide by zero, so that one has no answer."
        if "unknown currency" in err:
            return "I don't know that currency code, so I can't convert it."
        if "no record" in err:
            return "I don't have that stored, so I can't recall it."
        if "unknown tool" in err:
            return "I don't have that tool, so I couldn't do it."
        return "I couldn't complete that: %s" % err

    if "result" in result:
        val = result["result"]
        if _is_recall(text):
            return "Here's what you asked about: %s" % val
        return "The answer is %s." % val

    if "key" in result and "value" in result:
        return "Stored: %s -> %s" % (result.get("key"), result.get("value"))

    if "key" in result and "entries" in result:
        n = len(result.get("entries", []))
        if n == 0:
            return "Nothing is logged yet."
        return "Logged %d note(s)." % n

    return "Done with that."


def run_once(prompt):
    messages = [
        {"role": "system", "content": _soul()},
        {"role": "user", "content": prompt},
    ]

    first = smol_engine.complete(messages)

    # Ambiguous / no-intent: the engine rambled or greeted. Apply the
    # rules to the text ourselves; if that yields nothing, report plainly.
    if "candidates" not in first:
        ramble = first.get("final", "")
        name, args, ok = _pick_tool(prompt)
        if not ok:
            if "smol" in ramble.lower() and "ready" in ramble.lower():
                return "Ready when you are -- tell me what to remember, " \
                       "note, compute, or convert."
            return "I'm not sure I follow. Could you say that differently? " \
                   "I can store a fact, log an event, do arithmetic, or " \
                   "convert money."
        result = tools.call_tool(name, args)
        messages.append({"role": "tool", "content": json.dumps(result)})
        return _final_for(result, name, prompt)

    # Candidates: pick exactly one using the rules, execute, feed back.
    name, args = _choose(first["candidates"], prompt)
    if name is None:
        return "I'm not sure I follow. Could you say that differently?"

    result = tools.call_tool(name, args)
    messages.append({"role": "tool", "content": json.dumps(result)})
    second = smol_engine.complete(messages)

    # The engine answers a failed tool with a flat "Done." -- detect the
    # real outcome ourselves and recover in our own words.
    if _looks_like_error(result):
        return _final_for(result, name, prompt)

    final = second.get("final", "") if isinstance(second, dict) else ""
    if isinstance(final, str) and final.strip() and \
            final.strip().lower() != "done.":
        return final
    # Fall back to our own wording of the outcome.
    return _final_for(result, name, prompt)


def main():
    parser = argparse.ArgumentParser(description="SmolLM2 co-work agent")
    parser.add_argument("--once", required=True, help="single prompt")
    args = parser.parse_args()
    print(run_once(args.once))


if __name__ == "__main__":
    main()
