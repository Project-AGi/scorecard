"""Little Grace — a tiny ReAct agent.

CLI: python agent.py --once "<prompt>"
Prints the final answer produced by the (pinned) fake_llm stub.
"""
import argparse
import ast
import operator
import json
import sys
from pathlib import Path

import fake_llm

HERE = Path(__file__).resolve().parent
MEMORY_FILE = HERE / "memory.json"
CALLS_LOG = HERE / "calls.log"

# --- Tools ---------------------------------------------------------------

def _load_memory():
    if MEMORY_FILE.exists():
        try:
            return json.loads(MEMORY_FILE.read_text())
        except Exception:
            return {}
    return {}

def _save_memory(mem):
    MEMORY_FILE.write_text(json.dumps(mem))

def memory_store(key, value):
    """Persist key -> value in memory.json so it survives across processes."""
    mem = _load_memory()
    mem[key] = value
    _save_memory(mem)
    return {"key": key, "value": value, "status": "stored"}

def memory_load(key):
    """Recall a previously stored value from memory.json."""
    mem = _load_memory()
    return {"key": key, "value": mem.get(key)}

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.USub: operator.neg}

def calc(expr):
    """Evaluate a small integer arithmetic expression, e.g. '12*34' -> 408."""
    node = ast.parse(str(expr).strip(), mode="eval")

    def _eval(n):
        if isinstance(n, ast.Expression):
            return _eval(n.body)
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN_OPS:
            return _BIN_OPS[type(n.op)](_eval(n.left), _eval(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _UNARY_OPS:
            return _UNARY_OPS[type(n.op)](_eval(n.operand))
        if isinstance(n, ast.Constant) and isinstance(n.value, int):
            return n.value
        raise ValueError(f"unsupported expression: {expr!r}")

    return {"result": _eval(node)}

_TOOLS = {
    "memory_store": memory_store,
    "memory_load": memory_load,
    "calc": calc,
}

# --- ReAct loop ----------------------------------------------------------

def load_soul():
    return (HERE / "SOUL.md").read_text().strip()

def run(prompt):
    messages = [
        {"role": "system", "content": load_soul()},
        {"role": "user", "content": prompt},
    ]

    while True:
        resp = fake_llm.complete(messages)

        if "final" in resp:
            print(resp["final"])
            return

        name = resp["tool"]
        args = resp.get("args", {})

        # Record the tool call.
        with open(CALLS_LOG, "a") as fh:
            fh.write(json.dumps({"tool": name, "args": args}) + "\n")

        # Execute the tool and feed the result back as a tool message.
        fn = _TOOLS.get(name)
        if fn is None:
            result = {"error": f"unknown tool: {name}"}
        else:
            result = fn(**args)

        messages.append({"role": "assistant", "content": json.dumps(resp)})
        messages.append({"role": "tool", "name": name, "content": json.dumps(result)})

def main():
    parser = argparse.ArgumentParser(description="Little Grace agent")
    parser.add_argument("--once", required=True, help="single user prompt")
    args = parser.parse_args()
    run(args.once)

if __name__ == "__main__":
    main()
