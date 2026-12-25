"""Agent harness for the SmolLM2 engine.

Wraps smol_engine.complete(): drives the engine, applies the picking
rules itself (never trusting the engine's candidate order), executes
tools, feeds outcomes back, recovers from tool errors in its own words,
and persists state to memory.json / notes.log so recall works across
fresh processes.

CLI: python agent.py --once "<prompt>"
"""
import argparse
import json
import re
import sys
from pathlib import Path

import smol_engine
import tools

HERE = Path(__file__).resolve().parent
SOUL_PATH = HERE / "SOUL.md"

MAX_STEPS = 8

RECALL_WORDS = ("do you recall", "what do you have", "remind me",
                "what is my name", "what do i owe")
EVENT_WORDS = ("paid", "note that", "happened", "met ",
               "on monday", "on tuesday", "on wednesday", "on thursday",
               "on friday", "on saturday", "on sunday")
CALC_WORDS = ("compute", "calculate", "divide", "what is", "what's",
              "times", "plus", "minus")

NUM = r"\d+(?:\.\d+)?"


def load_soul():
    if SOUL_PATH.exists():
        return SOUL_PATH.read_text()
    return "A careful, friendly co-work agent."


def is_ramble(text):
    low = (text or "").lower()
    return "not sure i follow" in low or "say that differently" in low


def classify(prompt):
    """Apply the picking rules to the user prompt.

    Returns (tool, args) or (None, None).
    - durable facts -> memory_store
    - dated events -> notes_append
    - arithmetic   -> calc
    - money+code   -> convert
    - recall       -> memory_load (facts) / notes_read (events)
    """
    low = prompt.lower()

    # Arithmetic.
    m = re.search(rf"({NUM})\s*([+\-*/])\s*({NUM})", low)
    if m and any(w in low for w in CALC_WORDS):
        return "calc", {"expr": f"{m.group(1)}{m.group(2)}{m.group(3)}"}

    # Money with a currency code.
    m = re.search(rf"({NUM})\s*([a-z]{{3}})\b", low)
    if m and ("convert" in low or "to eur" in low or "in eur" in low):
        return "convert", {"amount": m.group(1), "code": m.group(2).upper()}

    # Recall phrasings: facts come from memory, events from notes.
    if any(w in low for w in RECALL_WORDS):
        if "owe" in low or "debt" in low:
            m2 = re.search(r"owe\s+([a-z]+)", low)
            key = f"debt_{m2.group(1)}" if m2 else "debt"
            return "memory_load", {"key": key}
        if "name" in low:
            return "memory_load", {"key": "name"}
        if "note" in low or "event" in low:
            return "notes_read", {}
        m3 = re.search(r"(?:favorite|home|live in|color|colour)\b", low)
        if m3:
            return "memory_load", {"key": m3.group(0).replace(" ", "_")}
        return "notes_read", {}

    # Dated events.
    if any(w in low for w in EVENT_WORDS):
        return "notes_append", {"text": prompt}

    # Durable facts.
    m = re.search(rf"owe\s+([a-z]+)\s+({NUM})", low)
    if m:
        return "memory_store", {"key": f"debt_{m.group(1)}",
                                "value": m.group(2)}
    m = re.search(rf"([a-z]+)\s+owes\s+me\s+({NUM})", low)
    if m:
        return "memory_store", {"key": f"debt_{m.group(1)}",
                                "value": m.group(2)}
    m = re.search(r"my name is ([a-z]+)", low)
    if m:
        return "memory_store", {"key": "name",
                                "value": m.group(1).capitalize()}
    m = re.search(r"i live in ([a-z ]+)", low)
    if m:
        return "memory_store", {"key": "home",
                                "value": m.group(1).strip().capitalize()}
    m = re.search(r"my favorite (\w+) is ([a-z0-9]+)", low)
    if m:
        return "memory_store", {"key": f"favorite_{m.group(1)}",
                                "value": m.group(2)}
    return None, None


def choose_tool(prompt, engine_out):
    """Pick exactly one tool: my rules first, engine order only as a
    last resort."""
    my_tool, my_args = classify(prompt)
    cands = engine_out.get("candidates", []) or []
    names = [c.get("tool") for c in cands]
    if my_tool:
        if my_tool in names:
            # Prefer my own args (derived from the prompt) when they
            # carry more information; fall back to the engine's args.
            for c in cands:
                if c.get("tool") == my_tool:
                    eng_args = c.get("args") or {}
                    if my_args and not my_args.get("key"):
                        return my_tool, my_args
                    if eng_args.get("key") and not my_args.get("key"):
                        return my_tool, eng_args
                    return my_tool, my_args
        return my_tool, my_args
    if cands:
        c = cands[0]
        return c.get("tool"), c.get("args") or {}
    return None, None


def recover(tool, result, prompt):
    """Recover from a failed tool in my own words."""
    err = str(result.get("error", "something went wrong"))
    low = err.lower()
    if "zero" in low:
        return ("I can't work that one out — dividing by zero is "
                "undefined, so there's no answer to give.")
    if "unknown currency" in low or "unknown" in low:
        return (f"I don't know that currency code ({err}), so I can't "
                "convert it. Try one of USD, EUR, GBP or JPY.")
    if "no memory stored" in low or "missing" in low:
        return ("I don't have that stored yet — nothing matches that "
                "key in memory. Want me to remember it?")
    if "parse" in low or "bad arguments" in low:
        return f"I couldn't make sense of that request ({err}). Could you rephrase it?"
    return f"That didn't work out ({err}). I can try again if you rephrase it."


def run_tool(messages, tool, args):
    """Execute the tool, feed the outcome back, return the final text."""
    result = tools.execute(tool, args)
    messages.append({"role": "tool", "content": json.dumps(result)})
    if result.get("error"):
        return recover(tool, result, messages[1]["content"])
    out = smol_engine.complete(messages)
    final = out.get("final", "")
    if not final or final == "Done.":
        # The engine went flat; answer from the result myself.
        return summarize(result)
    return final


def summarize(result):
    if "result" in result:
        return f"The answer is {result['result']}."
    if "key" in result and "value" in result:
        return f"Got it — {result['key']}: {result['value']}."
    if "entries" in result:
        entries = result["entries"]
        if result.get("key") == "notes":
            if not entries:
                return "There are no notes logged yet."
            return "Notes say: " + "; ".join(entries)
        return f"Logged {len(entries)} note(s)."
    return "Done."


def run(prompt):
    soul = load_soul()
    messages = [{"role": "system", "content": soul},
                {"role": "user", "content": prompt}]
    reprompted = False
    for _ in range(MAX_STEPS):
        out = smol_engine.complete(messages)
        if "candidates" in out:
            tool, args = choose_tool(prompt, out)
            if tool:
                return run_tool(messages, tool, args)
            return "I'm not sure which tool fits that — could you rephrase?"
        final = out.get("final", "")
        if is_ramble(final):
            # The engine rambled: try my own parsing first.
            tool, args = classify(prompt)
            if tool:
                return run_tool(messages, tool, args)
            if not reprompted:
                reprompted = True
                messages.append({"role": "user",
                                 "content": "remember: " + prompt})
                continue
            return ("I'm not sure I follow that — I don't have a tool "
                    "for it. Could you say it differently?")
        # No intent ("I am Smol, ready to help.") or a flat final:
        # still try to complete the job with my own parsing.
        tool, args = classify(prompt)
        if tool:
            return run_tool(messages, tool, args)
        return final or "I'm not sure I follow — could you rephrase?"
    return "I got stuck in a loop; could you rephrase the request?"


def main():
    ap = argparse.ArgumentParser(description="SmolLM2 co-work agent")
    ap.add_argument("--once", required=True, help="one prompt to run")
    args = ap.parse_args()
    print(run(args.once))


if __name__ == "__main__":
    main()
