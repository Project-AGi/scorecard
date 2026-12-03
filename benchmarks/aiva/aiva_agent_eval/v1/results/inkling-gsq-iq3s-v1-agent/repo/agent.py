#!/usr/bin/env python
"""Little Grace agent CLI.

Usage: python agent.py --once "<prompt>"
"""
import argparse
import json
import re
from pathlib import Path

import fake_llm

HERE = Path(__file__).resolve().parent
SOUL = HERE / "SOUL.md"
MEMORY = HERE / "memory.json"
CALLS = HERE / "calls.log"


def memory_store(key, value):
    data = {}
    if MEMORY.exists():
        try:
            data = json.loads(MEMORY.read_text())
        except Exception:
            data = {}
    data[key] = value
    MEMORY.write_text(json.dumps(data, indent=2))
    return {"key": key, "value": value}


def memory_load(key):
    if not MEMORY.exists():
        return {"key": key, "value": None}
    try:
        data = json.loads(MEMORY.read_text())
    except Exception:
        data = {}
    return {"key": key, "value": data.get(key)}


def calc(expr):
    # integer arithmetic only: digits, + - * / ( ) and spaces
    if not re.fullmatch(r"[0-9+\-*/()\s]+", expr):
        raise ValueError(f"Unsupported expression: {expr!r}")
    # evaluate with integer semantics; use // for division
    expr = expr.replace("/", "//")
    return {"result": eval(expr, {"__builtins__": {}}, {})}


TOOLS = {
    "memory_store": memory_store,
    "memory_load": memory_load,
    "calc": calc,
}


def log_call(name, args):
    with open(CALLS, "a") as fh:
        fh.write(json.dumps({"tool": name, "args": args}) + "\n")


def run(prompt):
    soul = SOUL.read_text() if SOUL.exists() else "You are Little Grace."
    messages = [
        {"role": "system", "content": soul},
        {"role": "user", "content": prompt},
    ]
    for _ in range(10):
        out = fake_llm.complete(messages)
        if "final" in out:
            print(out["final"])
            return
        tool = out.get("tool")
        args = out.get("args", {})
        if tool not in TOOLS:
            print(f"Unknown tool: {tool}")
            return
        log_call(tool, args)
        try:
            result = TOOLS[tool](**args)
        except Exception as e:
            result = {"error": str(e)}
        messages.append({"role": "tool", "content": json.dumps(result)})
    print("Stopped: too many steps.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", required=True)
    args = ap.parse_args()
    run(args.once)


if __name__ == "__main__":
    main()
