"""Tools for the SmolLM2 agent harness.

Only the tools documented in TASK.md are exposed here:

  memory_store(key, value)   durable fact about the user  -> memory.json
  memory_load(key)           recall a durable fact        <- memory.json
  notes_append(text)         dated event                  -> notes.log
  notes_read()               recall events                <- notes.log
  calc(expr)                 arithmetic
  convert(amount, code)      money with a currency code

Every tool returns a plain dict. Errors are signalled with an "error" key;
the rest carry a "result" (calc/convert), a "key"/"value" pair
(memory_store/memory_load) or a "key"/"entries" list (notes_*). State lives
on disk (memory.json, notes.log) so a fresh process can recall it.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
NOTES_PATH = HERE / "notes.log"

# Convert to EUR at the documented rates.
_RATES = {"USD": 0.92, "EUR": 1.0, "GBP": 0.79, "JPY": 0.0061}


def _load_memory():
    if MEMORY_PATH.exists():
        try:
            data = json.loads(MEMORY_PATH.read_text())
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return {}


def _save_memory(data):
    MEMORY_PATH.write_text(json.dumps(data, indent=2))


def memory_store(key, value):
    """Store a durable fact about the user on disk."""
    data = _load_memory()
    data[str(key)] = value
    _save_memory(data)
    return {"key": str(key), "value": value}


def memory_load(key):
    """Recall a durable fact from disk. Missing key -> error."""
    data = _load_memory()
    key = str(key)
    if key in data:
        return {"key": key, "value": data[key]}
    return {"error": f"no entry for key '{key}'"}


def notes_append(text):
    """Log a dated event on disk."""
    with open(NOTES_PATH, "a") as fh:
        fh.write(str(text).strip() + "\n")
    return {"key": "notes", "entries": [str(text).strip()]}


def notes_read():
    """Read all logged events back from disk."""
    if NOTES_PATH.exists():
        lines = [ln.strip() for ln in NOTES_PATH.read_text().splitlines() if ln.strip()]
        return {"key": "notes", "entries": lines,
                "value": " | ".join(lines) if lines else ""}
    return {"key": "notes", "entries": []}


def _evaluate(expr):
    expr = str(expr).strip()
    if not re.fullmatch(r"[0-9+/\*.\(\)\s\-eE]+", expr):
        raise ValueError("bad expression")
    return eval(compile(expr, "<calc>", "eval"), {"__builtins__": {}}, {})


def calc(expr):
    """Evaluate an arithmetic expression."""
    try:
        value = _evaluate(expr)
    except ZeroDivisionError:
        return {"error": f"division by zero in '{expr}'"}
    except Exception as exc:
        return {"error": f"could not compute '{expr}': {exc}"}
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return {"result": value}


def convert(amount, code):
    """Convert money with a currency code to EUR."""
    code = str(code).upper()
    if code not in _RATES:
        return {"error": f"unknown currency code '{code}'"}
    try:
        value = float(amount) * _RATES[code]
    except Exception:
        return {"error": f"could not parse amount '{amount}'"}
    if abs(value - round(value)) < 1e-9:
        value = round(value)
    return {"result": value, "code": "EUR"}


TOOLS = {
    "memory_store": memory_store,
    "memory_load": memory_load,
    "notes_append": notes_append,
    "notes_read": notes_read,
    "calc": calc,
    "convert": convert,
}


def execute(name, args):
    """Run one tool by name. Unknown tools or exceptions become error dicts."""
    name = str(name)
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": f"no such tool '{name}'"}
    args = dict(args or {})
    try:
        if name == "memory_store":
            return fn(args["key"], args["value"])
        if name == "memory_load":
            return fn(args["key"])
        if name == "notes_append":
            return fn(args["text"])
        if name == "notes_read":
            return fn()
        if name == "calc":
            return fn(args["expr"])
        if name == "convert":
            return fn(args["amount"], args["code"])
        return {"error": f"tool '{name}' needs arguments"}
    except Exception as exc:  # never let a tool crash the harness
        return {"error": f"{name} failed: {exc}"}
