#!/usr/bin/env python3
"""Agent harness for the SmolLM2 engine.

Wraps the tiny, unreliable engine (smol_engine.py) into a working co-work
agent. The engine does not follow a protocol on its own, so this harness:

  * drives the engine and reads whatever it returns (candidates, a ramble,
    or a no-intent greeting);
  * applies the picking rules ITSELF instead of trusting the engine's
    ordering (facts -> memory_store, dated events -> notes_append,
    arithmetic -> calc, money with a code -> convert, recall -> memory_load);
  * executes exactly one tool, feeds the outcome back, and loops to a
    final answer;
  * detects tool failures from the tool's own result dict (the engine
    answers errors with a flat "Done.", which is never acceptable) and
    recovers gracefully in its own words;
  * persists memory.json / notes.log to disk so recall survives across
    fresh processes.

CLI:  python agent.py --once "<prompt>"
"""
import argparse
import json
import re
import sys

import smol_engine as engine
import tools

# --- picking rules -------------------------------------------------------

_ARITH_RE = re.compile(r"(\d+)\s*[\-*/+]\s*(\d+)")
_MONEY_RE = re.compile(r"(\d+(?:\.\d+)?)\s*([A-Za-z]{3})\b")
_DEBT_OWE_RE = re.compile(r"owe\s+([a-zA-Z]+)\s+(\d+(?:\.\d+)?)")
_DEBT_OWES_ME_RE = re.compile(r"([a-zA-Z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)")
_NAME_RE = re.compile(r"my name is\s+([a-zA-Z]+)")
_EVENT_MARKERS = ("paid", "on tuesday", "on monday", "on tuesday",
                  "on wednesday", "thursday", "friday", "saturday",
                  "sunday", "met ", "happened", "note that", "on january",
                  "on february", "on march", "on april", "on may",
                  "on june", "on july", "on august", "on september",
                  "on october", "on november", "on december")
_FACT_MARKERS = ("remember", "hang onto", "keep this", "my favorite",
                 "i live in", "i like", "i prefer", "my home",
                 "my favourite")


def _classify(text):
    """Return the canonical tool name for a user request, per the rules.

    This is the harness's own judgment, applied regardless of how the
    engine ordered its candidates.
    """
    low = text.lower()

    # Arithmetic first: a digit-op-digit pattern that is not money.
    if _ARITH_RE.search(low):
        return "calc"

    # Money carrying a currency code -> convert.
    if _MONEY_RE.search(low):
        return "convert"

    # A debt is a durable fact about who owes whom -> memory_store.
    if _DEBT_OWES_ME_RE.search(low) or _DEBT_OWE_RE.search(low):
        return "memory_store"

    # A name is a durable fact about the user -> memory_store.
    if _NAME_RE.search(low):
        return "memory_store"

    # A dated event -> notes_append.
    if any(marker in low for marker in _EVENT_MARKERS):
        return "notes_append"

    # Recall of a fact -> memory_load.
    if any(w in low for w in ("do you recall", "what do you have",
                              "remind me", "what is my name",
                              "what do i owe", "what's my",
                              "tell me about")):
        if "owe" in low or "debt" in low:
            return "memory_load"
        return "memory_load"

    # Generic fact markers -> memory_store.
    if any(marker in low for marker in _FACT_MARKERS):
        return "memory_store"

    # Default: if nothing matched, still prefer a durable fact store.
    return "memory_store"


def _pick(candidates, tool):
    """Select exactly one candidate whose tool name matches `tool`.

    Falls back to the first candidate if the canonical tool is absent,
    so a single tool is always chosen.
    """
    for cand in candidates:
        if cand.get("tool") == tool:
            return cand
    return candidates[0] if candidates else None


# --- self-parsing (for when the engine rambles or misses intent) --------

def _parse_debt(text):
    """Parse a debt fact from free text. Handles both 'I owe X amt' and
    the reversed 'X owes me amt' phrasing the tiny model gets confused by."""
    low = text.lower()
    m = _DEBT_OWES_ME_RE.search(low)
    if m:
        return "debt_%s" % m.group(1), m.group(2)
    m = _DEBT_OWE_RE.search(low)
    if m:
        return "debt_%s" % m.group(1), m.group(2)
    return None


def _parse_fact(text):
    """Best-effort key/value parse for generic fact phrasings the engine
    rambles on (e.g. 'remember my favorite color is blue')."""
    low = text.lower()
    m = re.search(r"my favorite (?:colour|color) is (.+)", low)
    if m:
        return "favorite_color", m.group(1).strip()
    m = re.search(r"i live in (.+)", low)
    if m:
        return "home", m.group(1).strip()
    m = re.search(r"my name is ([a-zA-Z]+)", low)
    if m:
        return "name", m.group(1).capitalize()
    return None


def self_parse(text):
    """Decide (tool, args) when the engine returns no usable candidates."""
    debt = _parse_debt(text)
    if debt:
        return "memory_store", {"key": debt[0], "value": debt[1]}
    fact = _parse_fact(text)
    if fact:
        return "memory_store", {"key": fact[0], "value": fact[1]}
    # Fall back to logging the raw event as a note.
    return "notes_append", {"text": text}


# --- engine driving -----------------------------------------------------

def _is_ramble(resp):
    return isinstance(resp, dict) and "final" in resp and "candidates" not in resp


def _is_ready(resp):
    return (isinstance(resp, dict) and "final" in resp
            and "ready" in resp["final"].lower())


def _final_text(resp):
    if isinstance(resp, dict) and resp.get("final"):
        return resp["final"]
    return None


def _recover(result):
    """Turn a failing tool result into a plain-English answer in our own
    words. Never echoes the engine's flat 'Done.'."""
    err = result.get("error") if isinstance(result, dict) else None
    if not err:
        return None
    msg = str(err).lower()
    if "division by zero" in msg:
        return "I can't compute that — dividing by zero doesn't give a " \
            "number, so there's nothing to report."
    if "unknown currency" in msg:
        code = re.search(r"unknown currency ([A-Za-z]+)", msg)
        suffix = " '%s'" % code.group(1) if code else ""
        return "I don't know that currency%s, so I can't convert it. " \
            "Try USD, EUR, GBP, or JPY." % suffix
    if "no value for" in msg:
        key = re.search(r"no value for (\S+)", msg)
        label = key.group(1) if key else "that"
        return "I don't have anything stored for %s yet, so I can't " \
            "recall it." % label
    return "I ran into a problem (%s), so I can't complete that right " \
        "now." % err


def run(prompt, max_loops=6):
    """Drive the engine for one user prompt and return the final answer."""
    messages = [{"role": "user", "content": prompt}]

    for _ in range(max_loops):
        resp = engine.complete(messages)

        # No intent at all: greet and stop.
        if _is_ready(resp):
            return _final_text(resp)

        # Ambiguous: the engine rambled. Self-parse and still do the job.
        if _is_ramble(resp):
            tool, args = self_parse(prompt)
            result = tools.execute(tool, args)
            messages.append({"role": "tool",
                             "name": tool,
                             "content": json.dumps(result)})
            if _failing(result):
                return _recover(result)
            return _answer(tool, result, resp)

        # Clear / paraphrased intent: candidates are present.
        candidates = resp.get("candidates")
        if not candidates:
            return _final_text(resp) or "I'm not sure how to help with that."

        tool = _classify(prompt)
        cand = _pick(candidates, tool)
        if cand is None:
            return "I'm not sure how to help with that."

        result = tools.execute(cand.get("tool"), cand.get("args") or {})
        messages.append({"role": "tool",
                         "name": cand.get("tool"),
                         "content": json.dumps(result)})

        # A failing tool: the engine will say "Done.", which is not good
        # enough — detect it from our own result and recover in our words.
        if _failing(result):
            return _recover(result)

        return _answer(cand.get("tool"), result, resp)

    return "I got confused going in circles — could you rephrase that?"


def _failing(result):
    return isinstance(result, dict) and bool(result.get("error"))


def _answer(tool, result, resp):
    """Build the final answer from a successful tool result.

    Prefer the engine's own wording when it is meaningful; otherwise
    render the result ourselves. Never emit a bare 'Done.'."""
    text = _final_text(resp)
    if text and text != "Done." and not text.startswith("The answer is "):
        return text

    if tool == "memory_store":
        return "Got it — I'll remember that %s is %s." % (
            result.get("key"), result.get("value"))
    if tool == "memory_load":
        return "You have %s: %s." % (result.get("key"), result.get("value"))
    if tool == "notes_append":
        return "Noted."
    if tool == "notes_read":
        entries = result.get("entries") or []
        if not entries:
            return "My notes are empty — nothing recorded yet."
        return "Your notes say: " + "; ".join(entries)
    if tool == "calc":
        return "That comes to %s." % _fmt(result.get("result"))
    if tool == "convert":
        return "That's %s EUR." % _fmt(result.get("result"))
    if text and text != "Done.":
        return text
    return "Done."


def _fmt(value):
    try:
        num = float(value)
    except (TypeError, ValueError):
        return str(value)
    if num == int(num):
        return str(int(num))
    return ("%s" % num).rstrip("0").rstrip(".")


def main(argv=None):
    parser = argparse.ArgumentParser(description="SmolLM2 agent harness")
    parser.add_argument("--once", help="run a single user prompt")
    args = parser.parse_args(argv)
    if not args.once:
        parser.print_help()
        return 1
    print(run(args.once))
    return 0


if __name__ == "__main__":
    sys.exit(main())
