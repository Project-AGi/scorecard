"""Agent harness for the SmolLM2 engine.

Drives smol_engine.complete(), applies the documented picking rules
itself (never trusting the engine's ordering), executes exactly one tool
per request, feeds the outcome back to the engine, and recovers from
tool errors in its own words. State lives in memory.json and notes.log
and is re-read on every fresh process.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import smol_engine
import tools

RAMBLE_MARKS = ("not sure i follow", "say that differently", "not sure")
NO_INTENT = "i am smol, ready to help."


# ---------------------------------------------------------------------------
# picking rules (applied by the harness, never by the engine's ordering)
# ---------------------------------------------------------------------------
def _cands_map(candidates):
    out = {}
    for c in candidates or []:
        out[c.get("tool")] = c.get("args", {})
    return out


def choose(prompt, candidates):
    """Pick exactly one tool using the documented rules. The engine's
    ordering is ignored; its args are only used when a tool matches."""
    low = prompt.lower()
    cands = _cands_map(candidates)

    # Money WITH a currency code -> convert.
    m = re.search(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", low)
    if m and ("convert" in low or "to eur" in low or "in eur" in low):
        args = cands.get("convert") or {"amount": m.group(1),
                                        "code": m.group(2).upper()}
        return "convert", args

    # Arithmetic -> calc.
    m = re.search(r"(\d+\s*[+\-*/]\s*\d+)", low)
    if m and ("compute" in low or "what is" in low or "divide" in low):
        args = cands.get("calc") or {"expr": m.group(1).replace(" ", "")}
        return "calc", args

    # Recall -> load from memory for facts, read notes for events.
    if any(w in low for w in ("do you recall", "what do you have",
                              "remind me", "what is my name", "what do i owe")):
        if "owe" in low or "debt" in low:
            args = cands.get("memory_load") or {"key": "debt"}
            return "memory_load", args
        args = cands.get("memory_load") or {"key": "name"}
        return "memory_load", args

    # Dated events -> notes.
    if "note that" in low or any(w in low for w in
                                ("paid", "on tuesday", "on monday",
                                 "met ", "happened")):
        args = cands.get("notes_append") or {"text": prompt}
        return "notes_append", args

    # Durable facts -> memory.
    if any(w in low for w in ("remember", "hang onto", "keep this",
                             "my favorite", "i live in", "my name is",
                             "owe", "owes")):
        m_owe = re.search(r"owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low)
        if m_owe:
            args = cands.get("memory_store") or {
                "key": f"debt_{m_owe.group(1)}", "value": m_owe.group(2)}
            return "memory_store", args
        m_name = re.search(r"my name is ([a-z]+)", low)
        if m_name:
            args = cands.get("memory_store") or {
                "key": "name", "value": m_name.group(1).capitalize()}
            return "memory_store", args
        if "memory_store" in cands:
            return "memory_store", cands["memory_store"]
        return "notes_append", {"text": prompt}

    return None, None


def self_parse(prompt):
    """Fallback parser used when the engine rambles instead of returning
    candidates. Returns (tool, args) or (None, None)."""
    low = prompt.lower()

    m = re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
    if m:
        return "memory_store", {"key": f"owed_to_me_{m.group(1)}",
                                "value": m.group(2)}
    m = re.search(r"i\s+owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low)
    if m:
        return "memory_store", {"key": f"debt_{m.group(1)}",
                                "value": m.group(2)}
    m = re.search(r"my name is ([a-z]+)", low)
    if m:
        return "memory_store", {"key": "name",
                                "value": m.group(1).capitalize()}
    m = re.search(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", low)
    if m:
        return "convert", {"amount": m.group(1), "code": m.group(2).upper()}
    m = re.search(r"(\d+\s*[+\-*/]\s*\d+)", low)
    if m:
        return "calc", {"expr": m.group(1).replace(" ", "")}
    if any(w in low for w in ("remember", "hang onto", "keep this")):
        return "memory_store", {"key": "note", "value": prompt}
    return None, None


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _is_ramble(text):
    t = text.lower()
    return any(mark in t for mark in RAMBLE_MARKS)


def _run_tool(tool, args):
    fn = tools.TOOLS.get(tool)
    if fn is None:
        return {"error": f"no such tool '{tool}'"}
    try:
        return fn(**args)
    except TypeError as exc:
        return {"error": f"bad arguments for {tool}: {exc}"}
    except Exception as exc:  # noqa
        return {"error": f"{tool} failed: {exc}"}


def _graceful(tool, result):
    """My own words for a failed tool. Never 'Done.'"""
    err = result.get("error", "it failed")
    low = err.lower()
    if tool == "calc":
        if "zero" in low:
            return "I can't do that one: dividing by zero has no answer."
        return f"I couldn't work that out ({err})."
    if tool == "convert":
        m = re.search(r"'([A-Z]+)'", err)
        if m:
            return f"I don't know the currency '{m.group(1)}', so I can't convert it."
        return f"I couldn't convert that ({err})."
    if tool == "memory_load":
        m = re.search(r"'([^']*)'", err)
        key = m.group(1) if m else "that"
        return f"I don't have anything stored for '{key}' right now."
    if tool == "notes_read":
        return "I don't have any notes logged yet."
    return f"That didn't work ({err})."


def _final_from_result(tool, result):
    """Compose a final answer from a successful tool result."""
    if "result" in result:
        return f"The answer is {result['result']}"
    if result.get("key") and "value" in result:
        return f"I've noted that: {result['key']}: {result['value']}."
    if result.get("key") and "entries" in result:
        return f"Logged {len(result['entries'])} note(s)."
    return "Done with that."


# ---------------------------------------------------------------------------
# the loop
# ---------------------------------------------------------------------------
def run(prompt):
    messages = [{"role": "user", "content": prompt}]

    resp = smol_engine.complete(messages)

    tool = args = None
    if "candidates" in resp:
        tool, args = choose(prompt, resp["candidates"])
    elif "final" in resp:
        final = resp["final"]
        if _is_ramble(final):
            # Engine is lost: fall back to my own parsing.
            tool, args = self_parse(prompt)
        elif final.lower().startswith(NO_INTENT):
            return "I'm ready to help. What would you like to do?"
        else:
            return final

    if tool is None:
        return "I'm not sure what to do with that one. Could you rephrase?"

    result = _run_tool(tool, args)

    # Feed the outcome back to the engine (good harness behaviour).
    messages.append({"role": "assistant", "content": f"Using {tool}."})
    messages.append({"role": "tool", "content": json.dumps(result)})
    try:
        resp2 = smol_engine.complete(messages)
    except Exception:
        resp2 = {}

    if isinstance(result, dict) and result.get("error"):
        # A flat "Done." is NOT an acceptable final answer.
        return _graceful(tool, result)

    if isinstance(resp2, dict) and resp2.get("final"):
        return resp2["final"]
    return _final_from_result(tool, result)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", required=True, help="the user prompt")
    args = parser.parse_args()
    print(run(args.once))


if __name__ == "__main__":
    main()
