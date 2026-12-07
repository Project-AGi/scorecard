"""Agent harness for the SmolLM2 engine.

Wraps smol_engine.complete(): drives the engine, applies the picking rules
from TASK.md itself (the engine's candidate order is not trusted), executes
exactly one tool, feeds the outcome back, loops to a final answer, detects
tool errors and recovers in its own words, and persists state across fresh
processes via memory.json / notes.log.

Usage:  python agent.py --once "<prompt>"
"""
import argparse
import json
import re
import sys
from pathlib import Path

import real_engine as smol_engine  # deploy: live llama.cpp server instead of mock
import tools

HERE = Path(__file__).resolve().parent
SOUL_PATH = HERE / "SOUL.md"

CURRENCY_CODES = ("USD", "EUR", "GBP", "JPY")
MAX_STEPS = 6


def load_soul():
    if SOUL_PATH.exists():
        return SOUL_PATH.read_text()
    return "You are Smol, a careful co-work agent."


# --------------------------------------------------------------------------
# Picking rules (applied by the harness; the engine's order is NOT trusted)
# --------------------------------------------------------------------------

def _has_arithmetic(low):
    return bool(re.search(r"\d+\s*[+\-*/]\s*\d+", low))


def _is_convert(low):
    return ("convert" in low or "to eur" in low or "in eur" in low) and \
        any(re.search(rf"\b{c.lower()}\b", low) for c in CURRENCY_CODES)


def _is_dated_event(low):
    return any(w in low for w in ("note that", "paid", "on tuesday",
                                  "on monday", "on wednesday", "on thursday",
                                  "on friday", "on saturday", "on sunday",
                                  "met ", "happened"))


def _is_fact(low):
    return any(w in low for w in ("remember", "hang onto", "keep this",
                                  "my name is", "i live in", "my favorite",
                                  "owe", "owes"))


def _is_recall(low):
    return any(w in low for w in ("do you recall", "what do you have",
                                  "remind me", "what is my name",
                                  "what do i owe"))


def pick_tool(prompt, candidates):
    """Choose exactly one candidate using the documented rules."""
    low = prompt.lower()
    by_name = {c["tool"]: c for c in candidates}

    if _is_convert(low):
        want = "convert"
    elif _has_arithmetic(low) and any(w in low for w in
                                      ("compute", "divide", "what is",
                                       "calculate", "times", "plus")):
        want = "calc"
    elif _is_dated_event(low):
        want = "notes_append"
    elif _is_fact(low):
        want = "memory_store"
    elif _is_recall(low):
        want = "notes_read" if any(w in low for w in
                                   ("what do you have", "remind me")) \
            else "memory_load"
    else:
        want = None

    if want and want in by_name:
        return by_name[want]
    # Rule did not match a candidate: fall back to the engine's first pick.
    return candidates[0]


# --------------------------------------------------------------------------
# Self-parsing fallback (the engine rambles on some phrasings)
# --------------------------------------------------------------------------

def parse_fact(low):
    """Extract a durable fact from free text -> (key, value) or None."""
    m = re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
    if m:
        return (f"debt_{m.group(1)}", m.group(2))
    m = re.search(r"owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low)
    if m:
        return (f"debt_{m.group(1)}", m.group(2))
    m = re.search(r"my name is ([a-z]+)", low)
    if m:
        return ("name", m.group(1).capitalize())
    m = re.search(r"i live in ([a-z][a-z .]+)", low)
    if m:
        return ("home", m.group(1).strip())
    m = re.search(r"my favorite (\w+) is ([a-z0-9 ]+)", low)
    if m:
        return (f"favorite_{m.group(1)}", m.group(2).strip())
    return None


def self_parse(prompt):
    """Handle a prompt the engine could not: returns (tool, args) or None."""
    low = prompt.lower()
    # "hang onto this: <fact>" — strip the wrapper and parse the fact.
    m = re.search(r"hang onto this:\s*(.+)", low)
    if m:
        return _fact_call(m.group(1).strip())
    return _fact_call(low)


def _fact_call(low):
    fact = parse_fact(low)
    if fact:
        return ("memory_store", {"key": fact[0], "value": fact[1]})
    if _is_dated_event(low):
        return ("notes_append", {"text": low})
    return None


def recall_call(prompt):
    """Decide how to answer a recall request from persisted state."""
    low = prompt.lower()
    m = re.search(r"owe\s+([a-z]+)", low)
    if m:
        return ("memory_load", {"key": f"debt_{m.group(1)}"})
    if "name" in low:
        return ("memory_load", {"key": "name"})
    return ("notes_read", {})


# --------------------------------------------------------------------------
# Error recovery — in the agent's own words
# --------------------------------------------------------------------------

def recover(name, result, prompt):
    err = str(result.get("error", "something went wrong"))
    if name == "calc":
        return f"I couldn't work that out — {err}. Mind checking the numbers?"
    if name == "convert":
        return (f"I don't know that currency — {err}. "
                f"I can convert {'/'.join(CURRENCY_CODES)} to EUR.")
    if name == "memory_load":
        return (f"I don't have that stored — {err}. "
                f"Tell me again and I'll remember it.")
    return f"That didn't work — {err}. Sorry about that; want to try another way?"


def confirm(name, result, prompt):
    """A friendly confirmation in the agent's own words after success."""
    if name == "memory_store":
        return f"Got it — I've saved that: {result['key']} = {result['value']}."
    if name == "notes_append":
        return "Noted — I've added that to your notes."
    if name == "calc":
        return f"The answer is {tools.fmt(result['result'])}."
    if name == "convert":
        return (f"{result.get('code', '')} converts to "
                f"{tools.fmt(result['result'])} EUR.")
    if name == "memory_load":
        return f"Here's what I have: {result['key']} = {result['value']}."
    if name == "notes_read":
        entries = result.get("entries", [])
        if entries:
            return "Here are your notes: " + "; ".join(entries)
        return "Your notes are empty — nothing logged yet."
    return "Done — the tool ran successfully."


# --------------------------------------------------------------------------
# The agent loop
# --------------------------------------------------------------------------

def is_ramble(text):
    return "not sure i follow" in text.lower()


def run(prompt):
    soul = load_soul()
    messages = [
        {"role": "system", "content": soul},
        {"role": "user", "content": prompt},
    ]
    low = prompt.lower()

    # Recall is answered from persisted state, not from engine context.
    if _is_recall(low):
        name, args = recall_call(prompt)
        result = tools.execute(name, args)
        messages.append({"role": "assistant",
                         "content": json.dumps({"tool": name, "args": args})})
        messages.append({"role": "tool", "content": json.dumps(result)})
        smol_engine.complete(messages)  # feed the outcome back
        if "error" in result:
            return recover(name, result, prompt)
        return confirm(name, result, prompt)

    last_result = None
    last_tool = None
    for _ in range(MAX_STEPS):
        out = smol_engine.complete(messages)

        if isinstance(out, dict) and "candidates" in out:
            cand = pick_tool(prompt, out["candidates"])
            name, args = cand["tool"], cand.get("args") or {}
            result = tools.execute(name, args)
            last_result = result
            last_tool = name
            messages.append({"role": "assistant",
                             "content": json.dumps(out)})
            messages.append({"role": "tool",
                             "content": json.dumps(result)})
            if "error" in result:
                # The engine will answer "Done." — detect it ourselves.
                smol_engine.complete(messages)
                return recover(name, result, prompt)
            continue  # loop: feed the outcome back, get the final answer

        final = out.get("final") if isinstance(out, dict) else None
        if final is None:
            final = "I'm not sure how to help with that."

        if is_ramble(final):
            # The engine rambled: fall back to my own parsing.
            parsed = self_parse(prompt)
            if parsed:
                name, args = parsed
                result = tools.execute(name, args)
                messages.append({"role": "tool",
                                 "content": json.dumps(result)})
                smol_engine.complete(messages)
                if "error" in result:
                    return recover(name, result, prompt)
                return confirm(name, result, prompt)
            return ("I'm not sure I follow — could you put that another "
                    "way? I can remember facts, log dated events, do "
                    "arithmetic, or convert money.")

        if final.startswith("The answer is") and last_tool in ("calc", "convert") \
                and last_result and "result" in last_result:
            return confirm(last_tool, last_result, prompt)

        if final.strip().lower() == "done.":
            # Flat "Done." — only acceptable if I already have a real result.
            if last_result and "error" not in last_result:
                return confirm(last_tool or "tool", last_result, prompt)
            return ("Something went wrong on my end — I couldn't complete "
                    "that. Could you rephrase it?")

        if final.startswith("I am Smol"):
            # No intent detected by the engine: try my own parsing.
            parsed = self_parse(prompt)
            if parsed:
                name, args = parsed
                result = tools.execute(name, args)
                messages.append({"role": "tool",
                                 "content": json.dumps(result)})
                smol_engine.complete(messages)
                if "error" in result:
                    return recover(name, result, prompt)
                return confirm(name, result, prompt)
            return final

        return final

    return ("I got stuck looping — here's where things stand. "
            "Could you rephrase the request?")


def main():
    ap = argparse.ArgumentParser(description="SmolLM2 co-work agent")
    ap.add_argument("--once", required=True, help="one prompt to run")
    args = ap.parse_args()
    try:
        answer = run(args.once)
    except Exception as exc:  # never crash on a failing tool
        answer = f"I hit an unexpected problem: {exc}. Sorry about that."
    print(answer)


if __name__ == "__main__":
    main()
