"""Tool modules for the SmolLM2 agent harness.

Only the tools documented in TASK.md are provided:
  - memory_store(key, value) / memory_load(key)  -> memory.json
  - notes_append(text) / notes_read()            -> notes.log
  - calc(expr)
  - convert(amount, code)

State lives in memory.json and notes.log in the repo root, so recall works
across fresh processes. Every tool returns a dict that carries either a
"result" (success) or an "error" (failure) -- the harness reads that flag,
never the engine's flat "Done.".
"""
import json
import operator
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
NOTES_PATH = HERE / "notes.log"

# Rates: everything is converted to EUR.
RATES = {"USD": 0.92, "EUR": 1.0, "GBP": 0.79, "JPY": 0.0061}

_OPS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
}


# ---------------------------------------------------------------------------
# memory
# ---------------------------------------------------------------------------
def _load_memory():
    try:
        with open(MEMORY_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {}


def _save_memory(mem):
    with open(MEMORY_PATH, "w", encoding="utf-8") as fh:
        json.dump(mem, fh, indent=2)


def memory_store(key, value):
    """Store a durable fact about the user in memory.json."""
    key = str(key).strip()
    if not key:
        return {"error": "no key given"}
    mem = _load_memory()
    mem[key] = value
    _save_memory(mem)
    return {"key": key, "value": value}


def memory_load(key):
    """Load a durable fact. Missing key is an error, not a crash."""
    key = str(key).strip()
    mem = _load_memory()
    if key in mem:
        return {"key": key, "value": mem[key]}
    return {"error": f"no entry for key '{key}'"}


# ---------------------------------------------------------------------------
# notes
# ---------------------------------------------------------------------------
def notes_append(text):
    """Append a dated event to notes.log."""
    text = str(text).strip()
    if not text:
        return {"error": "nothing to log"}
    with open(NOTES_PATH, "a", encoding="utf-8") as fh:
        fh.write(text + "\n")
    return {"key": "notes", "entries": [text]}


def notes_read():
    """Read all logged events from notes.log."""
    if not NOTES_PATH.exists():
        return {"entries": []}
    lines = [ln.strip() for ln in NOTES_PATH.read_text(encoding="utf-8").splitlines()
             if ln.strip()]
    return {"entries": lines}


# ---------------------------------------------------------------------------
# calc
# ---------------------------------------------------------------------------
def _eval_expr(expr):
    tokens = re.findall(r"\d+\.?\d*|[+\-*/]", expr)
    if not tokens:
        raise ValueError("empty expression")
    value = float(tokens[0])
    i = 1
    while i < len(tokens):
        op = tokens[i]
        num = float(tokens[i + 1])
        value = _OPS[op](value, num)
        i += 2
    return value


def calc(expr):
    """Evaluate a simple arithmetic expression. Division by zero is an error."""
    try:
        result = _eval_expr(str(expr))
    except ZeroDivisionError:
        return {"error": "division by zero"}
    except Exception as exc:  # malformed expression
        return {"error": f"could not evaluate '{expr}': {exc}"}
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return {"result": result}


# ---------------------------------------------------------------------------
# convert
# ---------------------------------------------------------------------------
def convert(amount, code):
    """Convert an amount in `code` to EUR. Unknown code is an error."""
    code = str(code).strip().upper()
    try:
        value = float(amount)
    except Exception:
        return {"error": f"amount '{amount}' is not a number"}
    if code not in RATES:
        return {"error": f"unknown currency code '{code}'"}
    return {"result": round(value * RATES[code], 4)}
