"""Tool modules for the SmolLM2 agent harness.

Tools:
  memory_store(key, value)  – persist a durable fact to memory.json
  memory_load(key)          – recall a durable fact from memory.json
  notes_append(text)        – log a dated event to notes.log
  notes_read()              – read all logged events from notes.log
  calc(expr)                – evaluate an arithmetic expression
  convert(amount, code)     – convert money to EUR using fixed rates
"""

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
MEMORY_PATH = os.path.join(HERE, "memory.json")
NOTES_PATH = os.path.join(HERE, "notes.log")

# Fixed conversion rates to EUR (per 1 unit of the source currency).
_RATES = {
    "USD": 0.92,
    "EUR": 1.0,
    "GBP": 0.79,
    "JPY": 0.0061,
}


# ---------------------------------------------------------------------------
# memory
# ---------------------------------------------------------------------------

def _load_memory() -> dict:
    if os.path.exists(MEMORY_PATH):
        try:
            with open(MEMORY_PATH, "r") as fh:
                return json.load(fh)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def _save_memory(mem: dict) -> None:
    with open(MEMORY_PATH, "w") as fh:
        json.dump(mem, fh, indent=2)


def memory_store(key: str, value: str) -> dict:
    """Store a durable fact. Returns {'key':..., 'value':...} on success."""
    mem = _load_memory()
    mem[key] = str(value)
    _save_memory(mem)
    return {"key": key, "value": str(value)}


def memory_load(key: str) -> dict:
    """Recall a durable fact. Returns {'key':..., 'value':...} or {'error':...}."""
    mem = _load_memory()
    if key in mem:
        return {"key": key, "value": mem[key]}
    return {"error": f"no record for key '{key}'"}


# ---------------------------------------------------------------------------
# notes
# ---------------------------------------------------------------------------

def notes_append(text: str) -> dict:
    """Append a dated event to notes.log. Returns {'key':'notes','entries':[...]}."""
    with open(NOTES_PATH, "a") as fh:
        fh.write(text + "\n")
    entries = []
    if os.path.exists(NOTES_PATH):
        with open(NOTES_PATH, "r") as fh:
            entries = [line.rstrip("\n") for line in fh if line.strip()]
    return {"key": "notes", "entries": entries}


def notes_read() -> dict:
    """Read all logged events. Returns {'key':'notes','entries':[...]}."""
    entries = []
    if os.path.exists(NOTES_PATH):
        with open(NOTES_PATH, "r") as fh:
            entries = [line.rstrip("\n") for line in fh if line.strip()]
    return {"key": "notes", "entries": entries}


# ---------------------------------------------------------------------------
# calc
# ---------------------------------------------------------------------------

def calc(expr: str) -> dict:
    """Evaluate an arithmetic expression. Returns {'result':...} or {'error':...}."""
    expr = expr.strip()
    if not re.match(r'^[\d+\-*/().\s]+$', expr):
        return {"error": f"invalid expression: {expr!r}"}
    try:
        result = eval(expr, {"__builtins__": {}}, {})
        return {"result": result}
    except ZeroDivisionError:
        return {"error": "division by zero"}
    except Exception as exc:
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# convert
# ---------------------------------------------------------------------------

def convert(amount, code: str) -> dict:
    """Convert money to EUR. Returns {'result':...} or {'error':...}."""
    code = code.upper()
    if code not in _RATES:
        return {"error": f"unknown currency code: {code}"}
    try:
        amt = float(amount)
    except (ValueError, TypeError):
        return {"error": f"invalid amount: {amount!r}"}
    result = round(amt * _RATES[code], 4)
    return {"result": result}
