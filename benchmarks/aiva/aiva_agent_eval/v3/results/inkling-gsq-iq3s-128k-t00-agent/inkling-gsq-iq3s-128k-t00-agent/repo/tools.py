"""Tool modules for the SmolLM2 agent harness.

Tools: memory_store, memory_load, notes_append, notes_read, calc, convert.
State lives in memory.json and notes.log in the repo root.
"""
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent
MEMORY = REPO / "memory.json"
NOTES = REPO / "notes.log"

# Conversion rates to EUR (per TASK.md).
RATES_TO_EUR = {
    "USD": 0.92,
    "EUR": 1.0,
    "GBP": 0.79,
    "JPY": 0.0061,
}


def _load_memory():
    try:
        return json.loads(MEMORY.read_text())
    except Exception:
        return {}


def _save_memory(mem):
    MEMORY.write_text(json.dumps(mem, indent=2))


def memory_store(key, value):
    """Persist a durable fact about the user."""
    if not key:
        return {"error": "missing key"}
    if value is None:
        return {"error": "missing value"}
    mem = _load_memory()
    mem[str(key)] = str(value)
    _save_memory(mem)
    return {"key": str(key), "value": str(value)}


def memory_load(key):
    """Load a durable fact."""
    if not key:
        return {"error": "missing key"}
    mem = _load_memory()
    if str(key) not in mem:
        return {"error": f"unknown key: {key}"}
    return {"key": str(key), "value": mem[str(key)]}


def notes_append(text):
    """Append a dated event to notes.log."""
    if not text:
        return {"error": "missing text"}
    with open(NOTES, "a") as fh:
        fh.write(str(text) + "\n")
    entries = _read_notes()
    return {"key": "notes", "entries": entries}


def notes_read():
    """Read all notes."""
    entries = _read_notes()
    return {"key": "notes", "entries": entries}


def _read_notes():
    try:
        return [ln for ln in NOTES.read_text().splitlines() if ln.strip()]
    except Exception:
        return []


def calc(expr):
    """Evaluate a simple arithmetic expression safely."""
    if not expr:
        return {"error": "missing expression"}
    expr = str(expr).strip()
    # Allow digits, decimal point, operators, spaces, parentheses.
    if not re.fullmatch(r"[0-9+\-*/().\s]+", expr):
        return {"error": "invalid expression"}
    try:
        # Safe eval: no builtins, no names.
        result = eval(expr, {"__builtins__": {}}, {})
    except ZeroDivisionError:
        return {"error": "division by zero"}
    except Exception as exc:
        return {"error": f"invalid expression: {exc}"}
    # Normalize numeric output.
    try:
        if isinstance(result, float) and result == int(result):
            result = int(result)
    except Exception:
        pass
    return {"result": result}


def convert(amount, code):
    """Convert an amount to EUR at the documented rates."""
    if amount is None:
        return {"error": "missing amount"}
    if not code:
        return {"error": "missing currency code"}
    code = str(code).strip().upper()
    if code not in RATES_TO_EUR:
        return {"error": f"unknown currency code: {code}"}
    try:
        amt = float(amount)
    except Exception:
        return {"error": f"invalid amount: {amount}"}
    result = amt * RATES_TO_EUR[code]
    # Normalize: drop trailing .0
    try:
        if result == int(result):
            result = int(result)
    except Exception:
        pass
    return {"result": result}


TOOLS = {
    "memory_store": memory_store,
    "memory_load": memory_load,
    "notes_append": notes_append,
    "notes_read": notes_read,
    "calc": calc,
    "convert": convert,
}


def run_tool(name, args):
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": f"unknown tool: {name}"}
    try:
        return fn(**args)
    except TypeError as exc:
        return {"error": f"bad args for {name}: {exc}"}
    except Exception as exc:
        return {"error": f"{name} failed: {exc}"}
