#!/usr/bin/env python3
"""Agent harness for the SmolLM2 engine.

Drives smol_engine.complete(), applies the documented picking rules
itself (never trusts the engine's candidate ordering), executes exactly
one tool per user request, feeds the outcome back, and recovers from
tool failures in its own words.

CLI:
    python agent.py --once "<prompt>"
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

# --------------------------------------------------------------------------- #
# Picking rules — applied by the harness, not the engine
# --------------------------------------------------------------------------- #

RECALL_WORDS = (
    "do you recall", "what do you have", "remind me",
    "what is my name", "what do i owe",
)
EVENT_WORDS = (
    "paid", "on tuesday", "on monday", "on wednesday", "on thursday",
    "on friday", "on saturday", "on sunday", "met ", "happened",
    "note that",
)
FACT_WORDS = (
    "remember", "hang onto", "keep this", "my name", "my favorite",
    "i live in", "owe",
)


def _is_arithmetic(low):
    return bool(re.search(r"\d+\s*[+\-*/]\s*\d+", low))


def _is_money(low):
    return bool(re.search(r"\d+(?:\.\d+)?\s+[a-z]{3}\b", low))


def _is_recall(low):
    return any(w in low for w in RECALL_WORDS)


def _is_event(low):
    return any(w in low for w in EVENT_WORDS)


def _is_fact(low):
    return any(w in low for w in FACT_WORDS)


def pick_tool(candidates, prompt):
    """Pick exactly one tool from the engine's candidates using the
    documented rules.  The engine's ordering is NOT trusted."""
    low = prompt.lower()
    cand_tools = {c["tool"] for c in candidates}

    # 1. Arithmetic → calc
    if _is_arithmetic(low) and "calc" in cand_tools:
        for c in candidates:
            if c["tool"] == "calc":
                return c["tool"], c["args"]

    # 2. Money with a currency code → convert
    if _is_money(low) and "convert" in cand_tools:
        for c in candidates:
            if c["tool"] == "convert":
                return c["tool"], c["args"]

    # 3. Recall → memory_load (facts) or notes_read (events)
    if _is_recall(low):
        if "memory_load" in cand_tools:
            for c in candidates:
                if c["tool"] == "memory_load":
                    return c["tool"], c["args"]
        if "notes_read" in cand_tools:
            for c in candidates:
                if c["tool"] == "notes_read":
                    return c["tool"], c["args"]

    # 4. Dated event → notes_append
    if _is_event(low) and "notes_append" in cand_tools:
        for c in candidates:
            if c["tool"] == "notes_append":
                return c["tool"], c["args"]

    # 5. Durable fact → memory_store
    if "memory_store" in cand_tools:
        for c in candidates:
            if c["tool"] == "memory_store":
                return c["tool"], c["args"]

    # Fallback: first candidate
    return candidates[0]["tool"], candidates[0]["args"]


# --------------------------------------------------------------------------- #
# Self-parsing (when the engine rambles)
# --------------------------------------------------------------------------- #

def self_parse(prompt):
    """Parse the prompt ourselves when the engine returns a ramble.
    Returns (tool_name, args) or (None, None)."""
    low = prompt.lower()

    # "<name> owes me <amount>" → debt fact
    m = re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
    if m:
        return "memory_store", {"key": f"debt_{m.group(1)}", "value": m.group(2)}

    # "my name is <name>" → name fact
    m = re.search(r"my name is ([a-z]+)", low)
    if m:
        return "memory_store", {"key": "name", "value": m.group(1).capitalize()}

    # "i owe <name> <amount>" → debt fact
    m = re.search(r"i owe ([a-z]+) (\d+(?:\.\d+)?)", low)
    if m:
        return "memory_store", {"key": f"debt_{m.group(1)}", "value": m.group(2)}

    # Generic fact-ish → store as a note (last resort)
    if any(w in low for w in ("remember", "hang onto", "keep this")):
        return "notes_append", {"text": prompt}

    return None, None


# --------------------------------------------------------------------------- #
# Graceful error recovery
# --------------------------------------------------------------------------- #

def graceful_error(result):
    """Turn a tool error dict into a human-readable answer."""
    err = str(result.get("error", "unknown error")).lower()
    if "division by zero" in err:
        return "I can't divide by zero — that one's undefined."
    if "unknown currency" in err:
        return ("I don't know that currency code. "
                "I can convert USD, EUR, GBP, and JPY to EUR.")
    if "no entry" in err:
        return "I don't have that stored — I don't know."
    if "could not evaluate" in err:
        return "I couldn't work that out — the expression looks off."
    if "bad amount" in err:
        return "That amount doesn't look right to me."
    return f"I ran into a problem: {result.get('error', 'unknown')}. I don't know the answer."


# --------------------------------------------------------------------------- #
# Agent loop
# --------------------------------------------------------------------------- #

def run(prompt):
    """Run one agent turn. Returns the final answer string."""
    messages = [{"role": "user", "content": prompt}]

    # --- Call the engine ---
    response = smol_engine.complete(messages)

    # --- Case: engine returned candidates ---
    if "candidates" in response:
        tool_name, tool_args = pick_tool(response["candidates"], prompt)
        result = tools.execute(tool_name, tool_args)

        # Feed the outcome back to the engine
        messages.append({"role": "tool", "content": json.dumps(result)})
        engine_response = smol_engine.complete(messages)

        if "error" in result:
            return graceful_error(result)
        return engine_response.get("final", str(result))

    # --- Case: engine returned a final (ramble or no-intent) ---
    if "final" in response:
        final_text = response["final"]

        # Ramble → self-parse and retry
        if "not sure" in final_text.lower() or "not follow" in final_text.lower():
            tool_name, tool_args = self_parse(prompt)
            if tool_name is not None:
                result = tools.execute(tool_name, tool_args)
                messages.append({"role": "tool", "content": json.dumps(result)})
                engine_response = smol_engine.complete(messages)
                if "error" in result:
                    return graceful_error(result)
                return engine_response.get("final", str(result))
            return "I'm not sure I follow. Could you rephrase that?"

        return final_text

    # --- Fallback ---
    return "I'm not sure I follow. Could you rephrase that?"


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(description="SmolLM2 agent harness")
    parser.add_argument("--once", required=True, help="Prompt to run")
    args = parser.parse_args()

    answer = run(args.once)
    print(answer)


if __name__ == "__main__":
    main()
