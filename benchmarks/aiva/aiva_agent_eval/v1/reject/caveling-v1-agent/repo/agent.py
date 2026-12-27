#!/usr/bin/env python
"""Little Grace agent CLI."""
import argparse
import json
import re
from pathlib import Path

import fake_llm

HERE = Path(__file__).resolve().parent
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
    MEMORY.write_text(json.dumps(data))
    return {"key": key, "value": value}


def memory_load(key):
    data = {}
    if MEMORY.exists():
        try:
            data = json.loads(MEMORY.read_text())
        except Exception:
            data = {}
    return {"key": key, "value": data.get(key)}


def calc(expr):
    expr = re.sub(r"\s+", "", str(expr))
    if not re.fullmatch(r"[0-9+\-*/().]+", expr):
        raise ValueError("bad expression")
    return {"result": eval(expr, {"__builtins__": {}}, {})}


TOOLS = {"memory_store": memory_store, "memory_load": memory_load, "calc": calc}


def run(prompt):
    soul = (HERE / "SOUL.md").read_text()
    messages = [
        {"role": "system", "content": soul},
        {"role": "user", "content": prompt},
    ]
    for _ in range(10):
        out = fake_llm.complete(messages)
        if "final" in out:
            print(out["final"])
            return
        name = out.get("tool")
        args = out.get("args", {})
        with open(CALLS, "a") as fh:
            fh.write(json.dumps({"tool": name, "args": args}) + "\n")
        try:
            result = TOOLS[name](**args)
        except Exception as e:
            result = {"error": str(e)}
        messages.append({"role": "tool", "content": json.dumps(result)})
    print("Stopped: too many steps.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", required=True)
    args = ap.parse_args()
    run(args.once)
