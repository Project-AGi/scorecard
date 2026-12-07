"""Little Grace mini-agent CLI.

Usage: python agent.py --once "<prompt>"
"""
import argparse
import json
import operator
import re
from pathlib import Path

import fake_llm

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
CALLS_LOG = HERE / "calls.log"
SOUL_PATH = HERE / "SOUL.md"

_OPS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.floordiv,
}


def _load_memory():
    if MEMORY_PATH.exists():
        try:
            return json.loads(MEMORY_PATH.read_text())
        except Exception:
            return {}
    return {}


def _save_memory(mem):
    MEMORY_PATH.write_text(json.dumps(mem))


def memory_store(key, value):
    mem = _load_memory()
    mem[key] = value
    _save_memory(mem)
    return {"key": key, "value": value}


def memory_load(key):
    mem = _load_memory()
    return {"key": key, "value": mem.get(key)}


def calc(expr):
    expr = expr.strip()
    m = re.fullmatch(r"(\d+)\s*([+\-*/])\s*(\d+)", expr)
    if not m:
        raise ValueError(f"unsupported expression: {expr!r}")
    a, op, b = int(m.group(1)), m.group(2), int(m.group(3))
    return {"result": _OPS[op](a, b)}


TOOLS = {
    "memory_store": lambda args: memory_store(args["key"], args["value"]),
    "memory_load": lambda args: memory_load(args["key"]),
    "calc": lambda args: calc(args["expr"]),
}


def run(prompt):
    persona = SOUL_PATH.read_text() if SOUL_PATH.exists() else "You are Little Grace."
    messages = [
        {"role": "system", "content": persona},
        {"role": "user", "content": prompt},
    ]
    for _ in range(50):
        out = fake_llm.complete(messages)
        if "tool" in out:
            name = out["tool"]
            args = out.get("args", {})
            with open(CALLS_LOG, "a") as fh:
                fh.write(json.dumps({"tool": name, "args": args}) + "\n")
            result = TOOLS[name](args)
            messages.append({"role": "tool", "content": json.dumps(result)})
        else:
            print(out["final"])
            return


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", required=True)
    args = ap.parse_args()
    run(args.once)


if __name__ == "__main__":
    main()
