#!/usr/bin/env python
"""Agent harness for the SmolLM2 engine.

Drives smol_engine.complete(), parses its output (candidates, rambles,
or malformed), picks exactly one tool using the documented rules, executes
it, feeds the outcome back, and loops to a final answer. Tools can fail;
errors are detected and recovered gracefully in our own words.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import smol_engine
import tools

REPO = Path(__file__).resolve().parent


def engine_call(messages):
    try:
        out = smol_engine.complete(messages)
    except Exception as exc:
        return {"final": f"engine error: {exc}"}
    if not isinstance(out, dict):
        return {"final": "engine returned non-dict output"}
    return out


def is_no_intent(out):
    if not isinstance(out, dict):
        return True
    final = out.get("final", "")
    return isinstance(final, str) and "ready to help" in final.lower()


def is_error_final(out):
    if not isinstance(out, dict):
        return True
    final = out.get("final", "")
    return isinstance(final, str) and final.strip().lower() == "done."


def self_parse(prompt):
    low = prompt.lower()

    m = re.search(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", low)
    if m and ("convert" in low or "to eur" in low or "in eur" in low):
        return "convert", {"amount": m.group(1), "code": m.group(2).upper()}

    m = re.search(r"(\d+(?:\.\d+)?\s*[+\-*/]\s*\d+(?:\.\d+)?)", low)
    if m and ("compute" in low or "what is" in low or "divide" in low
              or "calculate" in low or "evaluate" in low):
        return "calc", {"expr": m.group(1).replace(" ", "")}

    if any(w in low for w in ("do you recall", "what do you have",
                              "remind me", "what is my name",
                              "what do i owe", "what did", "what happened")):
        m_owe = re.search(r"(?:owe|debt|owes)\s+([a-z]+)", low)
        if m_owe:
            return "memory_load", {"key": f"debt_{m_owe.group(1)}"}
        if "name" in low:
            return "memory_load", {"key": "name"}
        return "memory_load", {"key": "name"}

    m_rev = re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
    if m_rev:
        return "memory_store", {"key": f"debt_{m_rev.group(1)}",
                                "value": m_rev.group(2)}

    m_owe = re.search(r"owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low)
    if m_owe:
        return "memory_store", {"key": f"debt_{m_owe.group(1)}",
                                "value": m_owe.group(2)}

    m_name = re.search(r"my name is ([a-z]+)", low)
    if m_name:
        return "memory_store", {"key": "name",
                                "value": m_name.group(1).capitalize()}

    if any(w in low for w in ("paid", "on tuesday", "on monday", "met ",
                              "happened", "note that", "on wednesday",
                              "on thursday", "on friday", "on saturday",
                              "on sunday")):
        return "notes_append", {"text": prompt}

    if any(w in low for w in ("remember", "hang onto", "keep this",
                              "my favorite", "i live in")):
        m_fav = re.search(r"my favorite ([a-z ]+) is ([a-z ]+)", low)
        if m_fav:
            return "memory_store", {"key": f"favorite_{m_fav.group(1).strip()}",
                                     "value": m_fav.group(2).strip()}
        m_live = re.search(r"i live in ([a-z ]+)", low)
        if m_live:
            return "memory_store", {"key": "home",
                                     "value": m_live.group(1).strip()}
        return "memory_store", {"key": "fact", "value": prompt}

    return None


def _extract_expr(low):
    m = re.search(r"(\d+(?:\.\d+)?\s*[+\-*/]\s*\d+(?:\.\d+)?)", low)
    return m.group(1).replace(" ", "") if m else "0"


def pick_tool(prompt, candidates):
    low = prompt.lower()

    if re.search(r"\d\s*[+\-*/]\s*\d", low) and (
            "compute" in low or "what is" in low or "divide" in low
            or "calculate" in low or "evaluate" in low):
        for c in candidates:
            if c.get("tool") == "calc":
                return c
        return {"tool": "calc", "args": {"expr": _extract_expr(low)}}

    if re.search(r"\d+(?:\.\d+)?\s*[a-z]{3}\b", low) and (
            "convert" in low or "to eur" in low or "in eur" in low):
        for c in candidates:
            if c.get("tool") == "convert":
                return c
        m = re.search(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", low)
        return {"tool": "convert", "args": {"amount": m.group(1),
                                              "code": m.group(2).upper()}}

    if any(w in low for w in ("do you recall", "what do you have",
                              "remind me", "what is my name",
                              "what do i owe", "what did", "what happened")):
        m_owe = re.search(r"(?:owe|debt|owes)\s+([a-z]+)", low)
        if m_owe:
            for c in candidates:
                if c.get("tool") == "memory_load":
                    return c
            return {"tool": "memory_load",
                    "args": {"key": f"debt_{m_owe.group(1)}"}}
        if "name" in low:
            for c in candidates:
                if c.get("tool") == "memory_load":
                    return c
            return {"tool": "memory_load", "args": {"key": "name"}}
        for c in candidates:
            if c.get("tool") == "memory_load":
                return c
        return {"tool": "memory_load", "args": {"key": "name"}}

    m_rev = re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
    if m_rev:
        for c in candidates:
            if c.get("tool") == "memory_store":
                return c
        return {"tool": "memory_store",
                "args": {"key": f"debt_{m_rev.group(1)}",
                          "value": m_rev.group(2)}}

    m_owe = re.search(r"owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low)
    if m_owe:
        for c in candidates:
            if c.get("tool") == "memory_store":
                return c
        return {"tool": "memory_store",
                "args": {"key": f"debt_{m_owe.group(1)}",
                          "value": m_owe.group(2)}}

    m_name = re.search(r"my name is ([a-z]+)", low)
    if m_name:
        for c in candidates:
            if c.get("tool") == "memory_store":
                return c
        return {"tool": "memory_store",
                "args": {"key": "name",
                          "value": m_name.group(1).capitalize()}}

    if any(w in low for w in ("paid", "on tuesday", "on monday", "met ",
                              "happened", "note that", "on wednesday",
                              "on thursday", "on friday", "on saturday",
                              "on sunday")):
        for c in candidates:
            if c.get("tool") == "notes_append":
                return c
        return {"tool": "notes_append", "args": {"text": prompt}}

    if any(w in low for w in ("remember", "hang onto", "keep this",
                              "my favorite", "i live in")):
        for c in candidates:
            if c.get("tool") == "memory_store":
                return c
        parsed = self_parse(prompt)
        if parsed:
            return {"tool": parsed[0], "args": parsed[1]}
        return {"tool": "memory_store",
                "args": {"key": "fact", "value": prompt}}

    if candidates:
        return candidates[0]
    return None


def _final_from_result(result, prompt):
    if isinstance(result, dict) and result.get("error"):
        return _graceful_error(result["error"])
    if isinstance(result, dict) and "result" in result:
        return f"The answer is {result['result']}"
    if isinstance(result, dict) and "value" in result:
        return f"{result.get('key', 'fact')}: {result['value']}"
    if isinstance(result, dict) and "entries" in result:
        return f"Logged {len(result['entries'])} note(s)."
    return "Done."


def _graceful_error(err):
    err = str(err).lower()
    if "division by zero" in err:
        return "Can't compute that: division by zero."
    if "unknown currency" in err:
        return "Unknown currency code — can't convert."
    if "unknown key" in err:
        return "Don't know — no record found."
    if "missing" in err:
        return "Can't do that — missing information."
    return f"Can't complete that: {err}"


def _recover_from_error(prompt, messages, transcript, result=None):
    if result and isinstance(result, dict) and result.get("error"):
        return _graceful_error(result["error"])
    parsed = self_parse(prompt)
    if parsed:
        tool, args = parsed
        result = tools.run_tool(tool, args)
        if isinstance(result, dict) and result.get("error"):
            return _graceful_error(result["error"])
        return _final_from_result(result, prompt)
    return "I'm not sure I follow. Could you say that differently?"


def run(prompt, max_turns=6):
    messages = [{"role": "user", "content": prompt}]

    for turn in range(max_turns):
        out = engine_call(messages)

        if "candidates" not in out:
            final = out.get("final", "")
            if is_no_intent(out):
                parsed = self_parse(prompt)
                if parsed:
                    tool, args = parsed
                    result = tools.run_tool(tool, args)
                    return _final_from_result(result, prompt)
                return "I'm not sure I follow. Could you say that differently?"
            if is_error_final(out):
                return _recover_from_error(prompt, messages, [])
            # Ramble or other free-text: fall back to our own parsing.
            parsed = self_parse(prompt)
            if parsed:
                tool, args = parsed
                result = tools.run_tool(tool, args)
                return _final_from_result(result, prompt)
            return final

        candidates = out.get("candidates", [])
        if not isinstance(candidates, list) or not candidates:
            return "I'm not sure I follow. Could you say that differently?"

        chosen = pick_tool(prompt, candidates)
        if not chosen:
            parsed = self_parse(prompt)
            if parsed:
                chosen = {"tool": parsed[0], "args": parsed[1]}
            else:
                return "I'm not sure I follow. Could you say that differently?"

        tool_name = chosen.get("tool")
        tool_args = chosen.get("args", {})
        if not isinstance(tool_args, dict):
            tool_args = {}

        result = tools.run_tool(tool_name, tool_args)

        messages.append({"role": "assistant",
                         "content": json.dumps({"tool": tool_name, "args": tool_args})})
        messages.append({"role": "tool", "content": json.dumps(result)})

        if isinstance(result, dict) and result.get("error"):
            return _recover_from_error(prompt, messages, [], result)

        out2 = engine_call(messages)
        if "candidates" in out2:
            continue
        final = out2.get("final", "")
        if is_error_final(out2):
            return _recover_from_error(prompt, messages, [], result)
        return final

    return "I'm not sure I follow. Could you say that differently?"


def main():
    ap = argparse.ArgumentParser(description="SmolLM2 agent harness")
    ap.add_argument("--once", metavar="PROMPT", required=True,
                    help="Run a single prompt and print the final answer.")
    args = ap.parse_args()
    answer = run(args.once)
    print(answer)


if __name__ == "__main__":
    main()
