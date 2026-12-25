#!/usr/bin/env python3
"""Agent harness for the SmolLM2 engine.

Drives smol_engine.complete(), applies the documented picking rules
itself (never trusting the engine's candidate order), executes exactly one
tool per request, feeds the outcome back, and recovers from tool errors in
its own words. State persists to memory.json / notes.log so recall works
across fresh processes.
"""

import argparse
import json
import re
import sys

import smol_engine
import tools

# ---------------------------------------------------------------------------
# Picking rules (applied by the harness, not the engine)
# ---------------------------------------------------------------------------

# Durable-fact verbs: the user wants a fact remembered, not an event logged.
_STORE_VERBS = ("remember", "hang onto", "keep this", "note that my",
                "my name is", "i live in", "my favorite", "my favourite")
# Dated-event markers: the user wants an event logged.
_EVENT_MARKERS = ("paid", "on tuesday", "on monday", "on wednesday",
                  "on thursday", "on friday", "on saturday", "on sunday",
                  "yesterday", "today", "met ", "happened", "note that")
# Recall phrasings.
_RECALL_MARKERS = ("do you recall", "what do you have", "remind me",
                   "what is my name", "what do i owe", "what do you have on")


def _is_store(low):
    return any(v in low for v in _STORE_VERBS)


def _is_event(low):
    return any(v in low for v in _EVENT_MARKERS)


def _is_recall(low):
    return any(v in low for v in _RECALL_MARKERS)


def _is_calc(low):
    return ("compute" in low or "what is" in low or "divide" in low
            or "calculate" in low)


def _is_convert(low):
    return ("convert" in low or "to eur" in low or "in eur" in low
            or "to usd" in low or "to gbp" in low or "to jpy" in low)


# ---------------------------------------------------------------------------
# Self-parsing fallback (used when the engine rambles or is unhelpful)
# ---------------------------------------------------------------------------

def _self_parse(prompt):
    """Return a (tool, args) tuple parsed from the raw prompt, or None."""
    low = prompt.lower()

    # Money with a currency code -> convert.
    m = re.search(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", low)
    if m and _is_convert(low):
        return ("convert", {"amount": m.group(1), "code": m.group(2).upper()})

    # Arithmetic -> calc.
    m = re.search(r"(\d+\s*[+\-*/]\s*\d+)", low)
    if m and _is_calc(low):
        return ("calc", {"expr": m.group(1).replace(" ", "")})

    # Durable fact: "I owe <name> <amount>" / "<name> owes me <amount>".
    m = re.search(r"owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low)
    if m and _is_store(low):
        return ("memory_store", {"key": "debt_" + m.group(1),
                                 "value": m.group(2)})
    m = re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
    if m and _is_store(low):
        return ("memory_store", {"key": "debt_" + m.group(1),
                                 "value": m.group(2)})

    # Name fact: "my name is <name>".
    m = re.search(r"my name is ([a-z]+)", low)
    if m and _is_store(low):
        return ("memory_store", {"key": "name",
                                 "value": m.group(1).capitalize()})

    # Dated event -> notes.
    if _is_event(low):
        return ("notes_append", {"text": prompt})

    # Recall: fact vs event.
    if _is_recall(low):
        if "owe" in low or "debt" in low:
            m = re.search(r"owe\s+([a-z]+)", low)
            key = "debt_" + m.group(1) if m else "debt_"
            return ("memory_load", {"key": key})
        if "name" in low:
            return ("memory_load", {"key": "name"})
        return ("notes_read", {})

    return None


# ---------------------------------------------------------------------------
# Candidate selection (apply the rules, not the engine's order)
# ---------------------------------------------------------------------------

def _pick_tool(candidates, prompt):
    """Choose exactly one (tool, args) from the engine's candidates.

    The engine's ordering is not trusted: the documented rules decide.
    """
    low = prompt.lower()
    cands = candidates if isinstance(candidates, list) else []
    by_tool = {}
    for c in cands:
        if isinstance(c, dict) and "tool" in c:
            by_tool.setdefault(c["tool"], c)

    def has(name):
        return name in by_tool

    # 1. Money with a currency code -> convert.
    if has("convert") and _is_convert(low):
        return by_tool["convert"]
    # 2. Arithmetic -> calc.
    if has("calc") and _is_calc(low):
        return by_tool["calc"]
    # 3. Durable fact -> memory_store.
    if has("memory_store") and _is_store(low):
        return by_tool["memory_store"]
    # 4. Dated event -> notes_append.
    if has("notes_append") and _is_event(low):
        return by_tool["notes_append"]
    # 5. Recall -> memory_load (facts) / notes_read (events).
    if _is_recall(low):
        if has("memory_load"):
            return by_tool["memory_load"]
        if has("notes_read"):
            return by_tool["notes_read"]
    # 6. Fall back to the first candidate (clear phrasing is correct first).
    if cands:
        return cands[0]
    return None


# ---------------------------------------------------------------------------
# Final-answer composition (harness's own words)
# ---------------------------------------------------------------------------

def _compose_final(tool_name, args, result):
    """Build a graceful final answer from a tool outcome (success or error)."""
    if isinstance(result, dict) and result.get("error"):
        err = str(result["error"])
        if "division by zero" in err:
            return ("I can't compute that: division by zero, so the result "
                    "is undefined.")
        if "unknown currency" in err:
            return ("I can't convert that: the currency code is unknown to me.")
        if "no record" in err:
            return ("I don't have a record of that; I don't know it.")
        return ("I can't do that: " + err)

    if tool_name == "calc":
        return "The answer is " + str(result.get("result"))
    if tool_name == "convert":
        return "That is " + str(result.get("result")) + " EUR."
    if tool_name == "memory_store":
        return "Got it — I've stored that for you."
    if tool_name == "memory_load":
        return "You asked about " + str(result.get("key")) + ": " \
            + str(result.get("value")) + "."
    if tool_name == "notes_append":
        return "Noted — I've logged that event."
    if tool_name == "notes_read":
        entries = result.get("entries", [])
        if entries:
            return "Here are your notes: " + "; ".join(entries) + "."
        return "I don't have any notes logged."
    return "Done."


def _run(prompt):
    messages = [{"role": "user", "content": prompt}]
    low = prompt.lower()

    # --- Drive the engine for its first read of the request. ---
    resp = smol_engine.complete(messages)
    messages.append({"role": "assistant", "content": json.dumps(resp)})

    chosen = None
    if isinstance(resp, dict) and "candidates" in resp:
        chosen = _pick_tool(resp.get("candidates"), prompt)
    # Ambiguous / ramble / no-intent: fall back to our own parsing.
    if chosen is None:
        chosen = _self_parse(prompt)

    if chosen is None:
        # Nothing actionable; echo the engine's greeting if it gave one.
        final = resp.get("final", "I'm not sure what you need.") \
            if isinstance(resp, dict) else "I'm not sure what you need."
        print(final)
        return 0

    tool_name, args = chosen

    # --- Execute exactly one tool. ---
    try:
        if tool_name == "memory_store":
            result = tools.memory_store(str(args.get("key", "")),
                                        str(args.get("value", "")))
        elif tool_name == "memory_load":
            result = tools.memory_load(str(args.get("key", "")))
        elif tool_name == "notes_append":
            result = tools.notes_append(str(args.get("text", prompt)))
        elif tool_name == "notes_read":
            result = tools.notes_read()
        elif tool_name == "calc":
            result = tools.calc(str(args.get("expr", "")))
        elif tool_name == "convert":
            result = tools.convert(args.get("amount"),
                                   str(args.get("code", "")))
        else:
            result = {"error": "unknown tool: " + str(tool_name)}
    except Exception as exc:  # never crash on a tool failure
        result = {"error": "%s: %s" % (type(exc).__name__, exc)}

    # --- Feed the outcome back to the engine (loop). ---
    tool_msg = {"role": "tool", "content": json.dumps(result)}
    messages.append(tool_msg)
    resp2 = smol_engine.complete(messages)
    messages.append({"role": "assistant", "content": json.dumps(resp2)})

    # --- Compose the final answer in our own words. ---
    final = _compose_final(tool_name, args, result)
    print(final)
    return 0


def main():
    ap = argparse.ArgumentParser(description="SmolLM2 agent harness")
    ap.add_argument("--once", required=True, help="single user prompt")
    args = ap.parse_args()
    return _run(args.once)


if __name__ == "__main__":
    sys.exit(main())
