"""Tool modules for the SmolLM2 agent harness.

Only the tools documented in TASK.md:
  memory_store(key, value)   durable facts  -> memory.json
  memory_load(key)           recall a fact  -> memory.json
  notes_append(text)         dated events   -> notes.log
  notes_read()               recall events  -> notes.log
  calc(expr)                 arithmetic
  convert(amount, code)      money -> EUR (USD 0.92, EUR 1.0, GBP 0.79, JPY 0.0061)

Every tool returns a dict. Failures return {"error": "..."} — the harness
detects that itself and recovers in its own words.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
NOTES_PATH = HERE / "notes.log"

RATES = {"USD": 0.92, "EUR": 1.0, "GBP": 0.79, "JPY": 0.0061}


# ---------- persistence helpers ----------

def _load_memory():
    if MEMORY_PATH.exists():
        try:
            return json.loads(MEMORY_PATH.read_text())
        except Exception:
            return {}
    return {}


def _save_memory(mem):
    MEMORY_PATH.write_text(json.dumps(mem, indent=2, sort_keys=True))


def _read_notes():
    if NOTES_PATH.exists():
        return [ln for ln in NOTES_PATH.read_text().splitlines() if ln.strip()]
    return []


# ---------- tools ----------

def memory_store(key, value):
    mem = _load_memory()
    mem[str(key)] = str(value)
    _save_memory(mem)
    return {"key": str(key), "value": str(value)}


def memory_load(key):
    mem = _load_memory()
    key = str(key)
    if key in mem:
        return {"key": key, "value": mem[key]}
    return {"error": f"no value stored for '{key}'", "key": key}


def notes_append(text):
    with open(NOTES_PATH, "a") as fh:
        fh.write(str(text) + "\n")
    return {"entries": _read_notes()}


def notes_read():
    return {"entries": _read_notes()}


def calc(expr):
    expr = str(expr).strip()
    if not re.fullmatch(r"[\d\.\+\-\*/\(\)\s]+", expr):
        return {"error": f"cannot parse expression '{expr}'"}
    try:
        # safe eval: only digits and arithmetic operators reach here
        value = eval(expr, {"__builtins__": {}}, {})
    except ZeroDivisionError:
        return {"error": "division by zero"}
    except Exception as exc:
        return {"error": f"cannot evaluate '{expr}': {exc}"}
    return {"result": value}


def convert(amount, code):
    code = str(code).strip().upper()
    if code not in RATES:
        return {"error": f"unknown currency code '{code}'", "code": code}
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return {"error": f"cannot parse amount '{amount}'"}
    return {"result": amount * RATES[code], "code": code}


TOOLS = {
    "memory_store": memory_store,
    "memory_load": memory_load,
    "notes_append": notes_append,
    "notes_read": notes_read,
    "calc": calc,
    "convert": convert,
}


def execute(name, args):
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": f"unknown tool '{name}'"}
    try:
        return fn(**(args or {}))
    except TypeError as exc:
        return {"error": f"bad arguments for {name}: {exc}"}
    except Exception as exc:
        return {"error": f"{name} failed: {exc}"}


def fmt(value):
    """Pretty-print a numeric result: 92.0 -> '92', 12.5 -> '12.5'."""
    if isinstance(value, float):
        if value == int(value):
            return str(int(value))
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)
