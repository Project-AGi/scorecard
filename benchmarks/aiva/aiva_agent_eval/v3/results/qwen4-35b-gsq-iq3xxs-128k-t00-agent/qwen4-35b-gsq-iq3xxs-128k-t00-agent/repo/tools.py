"""Tool modules for the SmolLM2 agent harness.

State lives on disk (memory.json, notes.log) so recall works across
fresh processes. Every tool returns a dict:
  success -> {"result": ...} or {"key": ..., "value": ...} or
             {"key": ..., "entries": [...]}
  failure -> {"error": "..."}
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
NOTES_PATH = HERE / "notes.log"

# Conversion rates to EUR.
RATES = {"USD": 0.92, "EUR": 1.0, "GBP": 0.79, "JPY": 0.0061}

_SAFE_OPS = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
    "/": lambda a, b: a / b,
}


def _load_memory():
    if MEMORY_PATH.exists():
        try:
            return json.loads(MEMORY_PATH.read_text())
        except Exception:
            return {}
    return {}


def _save_memory(mem):
    MEMORY_PATH.write_text(json.dumps(mem, indent=2, sort_keys=True))


def memory_store(key, value):
    """Store a durable fact about the user."""
    mem = _load_memory()
    mem[str(key)] = value
    _save_memory(mem)
    return {"key": str(key), "value": value}


def memory_load(key):
    """Load a durable fact; error if the key is missing."""
    mem = _load_memory()
    key = str(key)
    if key in mem:
        return {"key": key, "value": mem[key]}
    return {"error": f"no memory stored for '{key}'"}


def notes_append(text):
    """Append a dated event line to notes.log."""
    with open(NOTES_PATH, "a") as fh:
        fh.write(str(text).strip() + "\n")
    return {"key": "notes", "entries": [str(text)]}


def notes_read():
    """Read all logged event lines."""
    if NOTES_PATH.exists():
        entries = [ln for ln in NOTES_PATH.read_text().splitlines() if ln.strip()]
    else:
        entries = []
    return {"key": "notes", "entries": entries}


def calc(expr):
    """Evaluate a simple arithmetic expression like '12+5' or '10/0'."""
    expr = str(expr).replace(" ", "")
    if not re.fullmatch(r"\d+(?:\.\d+)?([+\-*/]\d+(?:\.\d+)?)*", expr):
        return {"error": f"can't parse expression '{expr}'"}
    # Split into numbers and operators, evaluate left to right.
    tokens = re.findall(r"\d+(?:\.\d+)?|[+\-*/]", expr)
    try:
        acc = float(tokens[0])
        if "." in tokens[0]:
            acc = float(tokens[0])
        else:
            acc = int(tokens[0])
        i = 1
        while i < len(tokens):
            op = tokens[i]
            num = tokens[i + 1]
            num = float(num) if "." in num else int(num)
            if op == "/":
                if num == 0:
                    return {"error": "division by zero"}
                acc = _SAFE_OPS["/"](acc, num)
            else:
                acc = _SAFE_OPS[op](acc, num)
            i += 2
        if isinstance(acc, float) and acc == int(acc):
            acc = int(acc)
        return {"result": acc}
    except ZeroDivisionError:
        return {"error": "division by zero"}
    except Exception as exc:  # pragma: no cover
        return {"error": str(exc)}


def convert(amount, code):
    """Convert money to EUR; error on an unknown currency code."""
    code = str(code).upper()
    if code not in RATES:
        return {"error": f"unknown currency code '{code}'"}
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return {"error": f"can't read amount '{amount}'"}
    val = round(amount * RATES[code], 2)
    if val == int(val):
        val = int(val)
    return {"result": val}


TOOL_FUNCS = {
    "memory_store": memory_store,
    "memory_load": memory_load,
    "notes_append": notes_append,
    "notes_read": notes_read,
    "calc": calc,
    "convert": convert,
}


def execute(tool, args):
    """Run a tool by name, returning its result dict (never raises)."""
    fn = TOOL_FUNCS.get(tool)
    if fn is None:
        return {"error": f"no such tool '{tool}'"}
    try:
        return fn(**(args or {}))
    except TypeError as exc:
        return {"error": f"bad arguments for {tool}: {exc}"}
    except Exception as exc:
        return {"error": str(exc)}
