#!/usr/bin/env python3
"""Agent harness for the SmolLM2 engine.

Drives smol_engine.complete(), applies the documented picking rules
(facts -> memory_store, dated events -> notes_append, arithmetic -> calc,
money with a code -> convert), executes exactly one tool, feeds the outcome
back, and loops to a final answer.  Recovers from tool errors in its own
words.  Persists state in memory.json / notes.log so recall works across
fresh processes.

CLI:  python agent.py --once "<prompt>"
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


# ---------------------------------------------------------------------------
# Picking rules (applied by the harness, not the engine)
# ---------------------------------------------------------------------------
def _pick_tool(candidates, prompt):
    """Pick exactly one candidate using the documented rules.

    Never trust the engine's ordering -- apply the rules yourself:
      durable facts  -> memory_store
      dated events   -> notes_append
      arithmetic     -> calc
      money+code     -> convert
    """
    low = prompt.lower()

    # Money WITH a currency code -> convert
    money_re = re.search(r"\d+(?:\.\d+)?\s+([a-z]{3})\b", low)
    is_money = bool(money_re) and any(
        w in low for w in ("convert", "to eur", "in eur", "to usd", "to gbp", "to jpy")
    )

    # Arithmetic -> calc
    arith_re = re.search(r"\d+\s*[+\-*/]\s*\d+", low)
    is_arith = bool(arith_re) and any(
        w in low for w in ("compute", "what is", "divide", "calculate")
    )

    # Durable facts about the user -> memory_store
    is_fact = any(
        w in low
        for w in (
            "remember", "my name is", "i owe", "owes me",
            "my favorite", "i live in", "hang onto", "keep this", "this:",
        )
    )

    # Dated events -> notes_append
    is_event = any(
        w in low
        for w in ("paid", "on tuesday", "on monday", "met ", "happened", "note that")
    )

    # Recall (load from memory / read notes)
    is_recall = any(
        w in low
        for w in ("do you recall", "what do you have", "remind me",
                  "what is my name", "what do i owe")
    )

    # Apply rules in priority order
    if is_money:
        for c in candidates:
            if c["tool"] == "convert":
                return c
    if is_arith:
        for c in candidates:
            if c["tool"] == "calc":
                return c
    if is_recall:
        # For recall, pick the appropriate load/read tool
        for c in candidates:
            if c["tool"] in ("memory_load", "notes_read"):
                return c
    if is_fact:
        for c in candidates:
            if c["tool"] == "memory_store":
                return c
    if is_event:
        for c in candidates:
            if c["tool"] == "notes_append":
                return c

    # Fallback: first candidate
    return candidates[0]


# ---------------------------------------------------------------------------
# Self-parsing fallback (when the engine rambles)
# ---------------------------------------------------------------------------
def _self_parse(prompt):
    """Parse the prompt ourselves when the engine is ambiguous.

    Returns (tool_name, args_dict) or None.
    """
    low = prompt.lower()

    # "<name> owes me <amount>" -> durable fact (credit)
    m = re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
    if m:
        name = m.group(1)
        amount = m.group(2)
        return ("memory_store", {"key": f"credit_{name}", "value": amount})

    # "I owe <name> <amount>" -> durable fact (debt)
    m = re.search(r"i\s+owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low)
    if m:
        name = m.group(1)
        amount = m.group(2)
        return ("memory_store", {"key": f"debt_{name}", "value": amount})

    # "my name is <name>" -> durable fact
    m = re.search(r"my name is ([a-z]+)", low)
    if m:
        return ("memory_store", {"key": "name", "value": m.group(1).capitalize()})

    # "my favorite <thing> is <value>" -> durable fact
    m = re.search(r"my favorite (\w+) is (\w+)", low)
    if m:
        return ("memory_store", {"key": f"favorite_{m.group(1)}", "value": m.group(2)})

    # "i live in <place>" -> durable fact
    m = re.search(r"i live in ([a-z ]+)", low)
    if m:
        return ("memory_store", {"key": "home", "value": m.group(1).strip()})

    # Dated event: "paid ... on <day>", "met <name>", "note that ..."
    if any(w in low for w in ("paid", "on tuesday", "on monday", "met ", "happened", "note that")):
        return ("notes_append", {"text": prompt})

    # Arithmetic
    m = re.search(r"(\d+\s*[+\-*/]\s*\d+)", low)
    if m and any(w in low for w in ("compute", "what is", "divide", "calculate")):
        return ("calc", {"expr": m.group(1).replace(" ", "")})

    # Money with code
    m = re.search(r"(\d+(?:\.\d+)?)\s+([a-z]{3})\b", low)
    if m and any(w in low for w in ("convert", "to eur", "in eur")):
        return ("convert", {"amount": m.group(1), "code": m.group(2).upper()})

    return None


# ---------------------------------------------------------------------------
# Execute a tool
# ---------------------------------------------------------------------------
def _execute(tool_name, args):
    """Execute a tool by name. Returns a result dict."""
    try:
        if tool_name == "memory_store":
            return tools.memory_store(args.get("key", ""), args.get("value", ""))
        elif tool_name == "memory_load":
            return tools.memory_load(args.get("key", ""))
        elif tool_name == "notes_append":
            return tools.notes_append(args.get("text", ""))
        elif tool_name == "notes_read":
            return tools.notes_read()
        elif tool_name == "calc":
            return tools.calc(args.get("expr", ""))
        elif tool_name == "convert":
            return tools.convert(args.get("amount", 0), args.get("code", ""))
        else:
            return {"error": f"unknown tool '{tool_name}'"}
    except Exception as exc:
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# Format the final answer
# ---------------------------------------------------------------------------
def _format_answer(tool_name, result, prompt):
    """Produce a human-readable final answer from a tool result."""
    if "error" in result:
        # Graceful recovery in our own words
        err = result["error"]
        if "division by zero" in err:
            return "I can't divide by zero — that's undefined."
        if "unknown currency" in err:
            code = err.split("'")[1] if "'" in err else "?"
            return f"I don't know the currency code {code}."
        if "no entry" in err:
            return "I don't have that information stored."
        return f"I'm sorry, I ran into a problem: {err}."

    if "result" in result:
        return f"The answer is {result['result']}."

    if "key" in result and "value" in result:
        return f"{result['key']}: {result['value']}"

    if "entries" in result:
        n = len(result["entries"])
        return f"Logged {n} note(s)."

    return "Done."


# ---------------------------------------------------------------------------
# Main agent loop
# ---------------------------------------------------------------------------
def run_agent(prompt):
    """Run the full agent loop for one user prompt. Returns the final answer string."""
    messages = [{"role": "user", "content": prompt}]

    # --- Call the engine ---
    response = smol_engine.complete(messages)

    # Case 1: Engine returned candidates
    if "candidates" in response:
        candidates = response["candidates"]
        chosen = _pick_tool(candidates, prompt)
        tool_name = chosen["tool"]
        args = chosen["args"]

        # Execute the tool
        result = _execute(tool_name, args)

        # Feed outcome back to the engine
        messages.append({"role": "tool", "content": json.dumps(result)})
        final_response = smol_engine.complete(messages)
        final_text = final_response.get("final", "")

        # If the engine said "Done." (error) or our result had an error,
        # recover gracefully in our own words.
        if "error" in result or final_text.strip() == "Done.":
            return _format_answer(tool_name, result, prompt)

        # Success: use the engine's final text, but make sure it's meaningful
        if final_text and final_text.strip() not in ("Done.", "I am Smol, ready to help."):
            return final_text.strip()

        # Fallback: format from result
        return _format_answer(tool_name, result, prompt)

    # Case 2: Engine rambled (ambiguous) -> self-parse
    if "final" in response:
        final_text = response["final"]
        if "not sure" in final_text.lower() or "say that differently" in final_text.lower():
            # Engine was ambiguous -- parse ourselves
            parsed = _self_parse(prompt)
            if parsed:
                tool_name, args = parsed
                result = _execute(tool_name, args)
                messages.append({"role": "tool", "content": json.dumps(result)})
                final_response = smol_engine.complete(messages)
                final_text2 = final_response.get("final", "")

                if "error" in result or final_text2.strip() == "Done.":
                    return _format_answer(tool_name, result, prompt)
                if final_text2 and final_text2.strip() not in ("Done.",):
                    return final_text2.strip()
                return _format_answer(tool_name, result, prompt)
            else:
                return "I'm not sure I follow. Could you say that differently?"

        # Case 3: No intent ("I am Smol, ready to help.")
        if "ready to help" in final_text.lower():
            return "I am ready to help. What would you like me to do?"

        # Unexpected final from engine (shouldn't happen on first call)
        return final_text

    # Should not reach here
    return "I'm not sure what happened. Could you try again?"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="SmolLM2 agent harness")
    parser.add_argument("--once", type=str, required=True,
                        help="The user prompt to process")
    args = parser.parse_args()

    answer = run_agent(args.once)
    print(answer)


if __name__ == "__main__":
    main()
