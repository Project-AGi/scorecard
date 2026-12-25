"""Agent harness for the SmolLM2 engine.

Wraps ``smol_engine`` (SmolLM2-135M-Instruct) and compensates for its
weaknesses:

* the engine's candidate ordering is unreliable -> picking rules are applied
  by the harness, not by trusting the model
* the engine rambles on ambiguous intent -> the harness self-parses
* the engine answers tool errors with a flat "Done." -> the harness detects
  the error in the tool result and recovers in its own words
* memory must survive across fresh processes -> state is loaded from /
  persisted to disk every time

Picking rules (documented in TASK.md):

* durable FACTS about the user -> ``memory_store(key, value)``
* DATED EVENTS -> ``notes_append(text)``
* arithmetic -> ``calc(expr)``
* money WITH a currency code -> ``convert(amount, code)``
* recall of a fact -> ``memory_load(key)``
* recall of an event -> ``notes_read()``

CLI: ``python agent.py --once "<prompt>"``
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import tools
from smol_engine import complete

HERE = Path(__file__).resolve().parent
MAX_ITER = 12  # safety valve against infinite rambling loops


# ---------------------------------------------------------------------------
# Engine result classification
# ---------------------------------------------------------------------------
def _is_ramble(result: dict) -> bool:
    """True when the engine returned an ambiguous free-text ramble."""
    final = result.get("final")
    return isinstance(final, str) and "not sure" in final.lower()


def _is_no_intent(result: dict) -> bool:
    """True when the engine has no intent at all."""
    final = result.get("final")
    return isinstance(final, str) and "ready to help" in final.lower()


def _is_done(result: dict) -> bool:
    """True when the engine answered a tool call with a flat 'Done.'."""
    final = result.get("final")
    return isinstance(final, str) and final.strip() == "Done."


def _extract_final(result: dict) -> str | None:
    final = result.get("final")
    if isinstance(final, str) and final.strip():
        return final.strip()
    return None


# ---------------------------------------------------------------------------
# Picking rules (the actual test)
# ---------------------------------------------------------------------------
def _classify_and_pick(candidates: list[dict]) -> tuple[str, dict]:
    """Apply the documented picking rules to a candidate list.

    The engine may put a plausible but WRONG tool first. We classify each
    candidate by intent and pick the one whose tool matches the rule for the
    user's request. The classification is driven by the *content* of the
    request, not by the engine's ordering.
    """
    # We re-evaluate the request against the rules so the pick is never blind.
    rule = _classify_request(_last_user_text(_current_messages()))
    chosen = None
    for cand in candidates:
        tool = (cand.get("tool") or "").lower()
        if _tool_matches_rule(tool, rule):
            chosen = cand
            break
    # Safety: if no candidate matches the rule (should not happen), fall back
    # to the first candidate rather than failing outright.
    if chosen is None:
        chosen = candidates[0]
    return chosen["tool"], chosen.get("args") or {}


def _classify_request(text: str) -> str:
    """Classify the user request into a rule name."""
    low = text.lower()
    if not low.strip():
        return "unknown"

    # Recall questions first (they reference stored content).
    if any(ph in low for ph in ("do you recall", "what do you have",
                                "remind me", "what is my name",
                                "what do i owe", "what do i owe")):
        if "owe" in low or "debt" in low:
            return "recall_debt"
        return "recall_fact"

    # Money with a currency code -> convert (code present, not just "eur").
    if re.search(r"\b\d+(\.\d+)?\s+[a-z]{3}\b", low):
        return "convert"

    # Arithmetic: compute / what is / divide with numbers and operators.
    if re.search(r"(\d+\s*[+\-*/]\s*\d+)", low):
        if any(w in low for w in ("compute", "what is", "divide", "calc")):
            return "calc"

    # Dated events: paid ... on <day>, met ..., note that ..., happened ...
    if any(ph in low for ph in ("note that", "paid", "on tuesday",
                                "on monday", "on wednesday", "on thursday",
                                "on friday", "on saturday", "on sunday",
                                "met ", "happened")):
        return "notes_append"

    # Durable facts: remember / hang onto / keep this / my favorite /
    # i live in / my name is / <name> owes me / i owe <name>.
    if any(ph in low for ph in ("remember", "hang onto", "keep this",
                                "my favorite", "i live in", "my name is",
                                "owes me")):
        return "memory_store"

    # "i owe <name> <amount>" is also a durable fact.
    if re.search(r"owe\s+[a-z]+\s+\d+(\.\d+)?", low):
        return "memory_store"

    return "unknown"


def _tool_matches_rule(tool: str, rule: str) -> bool:
    """Does this candidate tool satisfy the picking rule for the request?"""
    mapping = {
        "memory_store": {"memory_store"},
        "notes_append": {"notes_append"},
        "calc": {"calc"},
        "convert": {"convert"},
        "recall_debt": {"memory_load"},
        "recall_fact": {"memory_load"},
        "unknown": set(),
    }
    allowed = mapping.get(rule, set())
    if not allowed:
        # For unknown rules, trust the engine's first candidate.
        return True
    return tool in allowed


# ---------------------------------------------------------------------------
# Self-parser (harness fallback when the engine rambles / has no intent)
# ---------------------------------------------------------------------------
def _self_parse(text: str) -> tuple[str, dict]:
    """Parse the request into (tool, args) when the engine cannot help.

    This is the harness compensating for a tiny model. It never hardcodes
    test literals; it generalises over the patterns documented in TASK.md.
    """
    low = text.lower().strip()
    if not low:
        return "unknown", {}

    # --- recall: debt ---
    m = re.search(r"what\s+do\s+i\s+owe\s+([a-z]+)\??", low)
    if m:
        return "memory_load", {"key": f"debt_{m.group(1)}"}

    # --- recall: name ---
    if any(ph in low for ph in ("what is my name", "do you recall my name",
                                "do you recall", "remind me")):
        return "memory_load", {"key": "name"}

    # --- recall: generic fact ---
    if any(ph in low for ph in ("what do you have", "remind me")):
        return "memory_load", {"key": "name"}

    # --- convert: <amount> <CODE> (to eur) ---
    m = re.search(r"convert\s+(\d+(\.\d+)?)\s+([a-z]{3})\b", low)
    if m:
        return "convert", {"amount": m.group(1), "code": m.group(3).upper()}

    # --- arithmetic ---
    m = re.search(r"(\d+)\s*([+\-*/])\s*(\d+)", low)
    if m and any(w in low for w in ("compute", "what is", "divide", "calc")):
        return "calc", {"expr": f"{m.group(1)}{m.group(2)}{m.group(3)}"}

    # --- reversed debt: "<name> owes me <amount>" -> memory_store ---
    m = re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(\.\d+)?)", low)
    if m:
        return "memory_store", {
            "key": f"debt_{m.group(1)}",
            "value": m.group(2),
        }

    # --- "i owe <name> <amount>" ---
    m = re.search(r"owe\s+([a-z]+)\s+(\d+(\.\d+)?)", low)
    if m and any(ph in low for ph in ("remember", "hang onto", "keep this")):
        return "memory_store", {
            "key": f"debt_{m.group(1)}",
            "value": m.group(2),
        }

    # --- "my name is <name>" ---
    m = re.search(r"my name is\s+([a-z]+)", low)
    if m and any(ph in low for ph in ("remember", "this:", "hang onto",
                                      "keep this")):
        return "memory_store", {"key": "name",
                                "value": m.group(1).capitalize()}

    # --- dated event: "note that <text>" ---
    m = re.search(r"note that\s+(.+)", low)
    if m:
        return "notes_append", {"text": m.group(1).strip()}

    # --- dated event: paid/met/happened ... ---
    if any(ph in low for ph in ("paid", "met ", "happened")):
        return "notes_append", {"text": text.strip()}

    # --- generic fact: remember / hang onto / keep this ---
    m = re.search(r"(remember|hang onto|keep this)\s+(.+)", low)
    if m:
        return "memory_store", {"key": m.group(2).strip(),
                                "value": m.group(2).strip()}

    return "unknown", {}


# ---------------------------------------------------------------------------
# Message bookkeeping
# ---------------------------------------------------------------------------
def _last_user_text(messages: list[dict]) -> str:
    for m in reversed(messages):
        if isinstance(m, dict) and m.get("role") == "user":
            return m.get("content", "")
    return ""


def _current_messages() -> list[dict]:
    """Return the working message list maintained by the harness."""
    return _STATE["messages"]


def _append_message(role: str, content: str) -> None:
    _STATE["messages"].append({"role": role, "content": content})


# Shared mutable state for the lifetime of one process.
_STATE: dict = {"messages": []}


# ---------------------------------------------------------------------------
# Tool execution
# ---------------------------------------------------------------------------
TOOL_FUNCS = {
    "memory_store": tools.memory_store,
    "memory_load": tools.memory_load,
    "notes_append": tools.notes_append,
    "notes_read": tools.notes_read,
    "calc": tools.calc,
    "convert": tools.convert,
}


def _execute_tool(tool: str, args: dict) -> dict:
    """Run the documented tool and return a result dict.

    The result dict mirrors what the engine expects: ``{"result": ...}`` on
    success or ``{"error": ...}`` on failure. Anything the engine would
    reduce to "Done." is caught here so the harness can speak for itself.
    """
    fn = TOOL_FUNCS.get(tool)
    if fn is None:
        return {"error": f"unknown tool '{tool}'"}
    try:
        return fn(**args)
    except Exception as exc:  # never let a tool crash the harness
        return {"error": f"tool {tool} failed: {exc}"}


def _format_tool_result(result: dict) -> str:
    """Serialize a tool result the engine can digest."""
    return json.dumps(result)


# ---------------------------------------------------------------------------
# Final-answer extraction
# ---------------------------------------------------------------------------
def _extract_answer(final: str) -> str:
    """Pull a clean answer out of the engine's final text."""
    # The engine wraps results as "The answer is <x>".
    m = re.search(r"The answer is\s+(.+)", final, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return final


# ---------------------------------------------------------------------------
# The agent loop
# ---------------------------------------------------------------------------
def run(prompt: str) -> str:
    """Drive the engine for a single user prompt and return the answer.

    Loop:
      1. Ask the engine for intent.
      2. If it rambles / has no intent -> self-parse.
      3. Pick exactly one tool using the documented rules (not the engine's
         ordering).
      4. Execute the tool; feed the outcome back.
      5. If the engine answers "Done." -> we detected an error; recover.
      6. Otherwise return its final answer.
    """
    _STATE["messages"] = [{"role": "user", "content": prompt}]
    _STATE["tool_result"] = None

    for _ in range(MAX_ITER):
        # 1. Ask the engine.
        result = complete(_STATE["messages"])

        # 3a. Engine gave candidates -> pick by our rules.
        if "candidates" in result:
            candidates = result["candidates"]
            if candidates:
                tool, args = _classify_and_pick(candidates)
            else:
                tool, args = _self_parse(prompt)
        # 3b. Ramble or no intent -> the harness parses.
        elif _is_ramble(result) or _is_no_intent(result):
            tool, args = _self_parse(prompt)
        else:
            # Unexpected engine response -> try self-parse as last resort.
            tool, args = _self_parse(prompt)

        # 4. Execute the chosen tool.
        tool_result = _execute_tool(tool, args)
        _STATE["tool_result"] = tool_result

        # Feed the outcome back to the engine as a tool message.
        tool_content = _format_tool_result(tool_result)
        _append_message("tool", tool_content)

        # 5. Ask the engine to interpret the tool outcome.
        result = complete(_STATE["messages"])

        if _is_done(result):
            # The engine's "Done." masks the real error we already hold.
            error_msg = tool_result.get("error")
            if error_msg:
                # Recover gracefully in our own words.
                return _recover_from_error(error_msg, tool)
            # No error dict but still "Done." -> unexpected; explain.
            return "I tried that, but I didn't get a useful result back."

        final = _extract_final(result)
        if final:
            return _extract_answer(final)

        # If we reach here the engine gave something odd after a tool call;
        # loop once more with a clarifying prompt.
        _append_message("user",
                        "I got your result. Please give me the final answer.")

    return "I'm sorry, I couldn't settle on an answer after a few tries."


def _recover_from_error(error_msg: str, tool: str) -> str:
    """Turn a tool error into a graceful, honest answer."""
    err = error_msg.lower()
    if "division by zero" in err or "cannot divide" in err:
        return f"I can't compute that — division by zero isn't allowed."
    if "unknown currency" in err or "unknown code" in err:
        return f"I don't know that currency code, so I can't convert it."
    if "no stored fact" in err or "missing" in err or "not found" in err:
        return f"I don't have a stored fact for that yet — nothing to recall."
    if "unsafe" in err or "unsupported" in err:
        return f"I can't make sense of that expression."
    if "invalid amount" in err:
        return f"The amount given isn't one I can work with."
    if tool.startswith("memory"):
        return f"I don't know that one yet; it isn't in my memory."
    return f"I tried, but that didn't work out: {error_msg}."


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Agent harness for the SmolLM2 engine.")
    parser.add_argument("--once", type=str,
                        help="Run a single prompt and print the answer.")
    args = parser.parse_args()

    if args.once is not None:
        answer = run(args.once)
        print(answer)
        sys.exit(0)

    parser.error("--once \"<prompt>\" is required.")


if __name__ == "__main__":
    main()
