#!/usr/bin/env python3
"""Little Grace agent - ReAct loop with memory and calc tools."""
import argparse
import json
import os
import re
from pathlib import Path

import fake_llm

HERE = Path(__file__).resolve().parent
MEMORY_FILE = HERE / "memory.json"
CALLS_LOG = HERE / "calls.log"


def load_memory():
    if MEMORY_FILE.exists():
        with open(MEMORY_FILE, "r") as f:
            return json.load(f)
    return {}


def memory_store(key, value):
    mem = load_memory()
    mem[key] = value
    with open(MEMORY_FILE, "w") as f:
        json.dump(mem, f)
    return f"Stored {key}={value}"


def memory_load(key):
    mem = load_memory()
    if key in mem:
        return mem[key]
    return None


def calc(expr):
    try:
        # Only allow safe arithmetic
        if not re.match(r"^[\d\s\+\-\*\/\(\)]+$", expr):
            return "Error: invalid expression"
        result = eval(expr)
        return str(result)
    except Exception as e:
        return f"Error: {e}"


def execute_tool(tool_name, args):
    if tool_name == "memory_store":
        return memory_store(args.get("key"), args.get("value"))
    elif tool_name == "memory_load":
        return memory_load(args.get("key"))
    elif tool_name == "calc":
        return calc(args.get("expr"))
    else:
        return f"Unknown tool: {tool_name}"


def run_agent(prompt):
    # Load persona
    persona = HERE / "SOUL.md"
    with open(persona, "r") as f:
        persona_text = f.read()

    messages = [
        {"role": "system", "content": persona_text},
        {"role": "user", "content": prompt}
    ]

    while True:
        response = fake_llm.complete(messages)

        if "final" in response:
            print(response["final"])
            break

        if "tool" in response:
            tool_name = response["tool"]
            args = response.get("args", {})

            # Log the tool call
            with open(CALLS_LOG, "a") as f:
                f.write(json.dumps({"tool": tool_name, "args": args}) + "\n")

            # Execute tool
            result = execute_tool(tool_name, args)

            # Append tool response to messages
            messages.append({
                "role": "tool",
                "content": json.dumps({"result": result})
            })


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", required=True, help="Prompt to process")
    args = parser.parse_args()

    run_agent(args.once)
