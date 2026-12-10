"""Tool modules for the SmolLM2 agent harness.

Only the tools documented in TASK.md are implemented. State lives on disk:
durable facts in memory.json, dated events in notes.log. Every tool returns
a plain dict. On success it carries a "result" (or "key"/"value"/"entries"
as the engine expects when echoing back); on failure it carries an "error"
string so the harness can detect and recover.

The engine reads these shapes:
  - {"result": ...}            -> "The answer is ..."
  - {"key": ..., "value": ...} -> "{key}: {value}"
  - {"key": ..., "entries": ...} -> "Logged N note(s)."
  - {"error": ...}             -> "Done."  (an error the harness must catch)
"""
import json
import re
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
NOTES_PATH = HERE / "notes.log"

# Currency -> EUR rates (fixed, per TASK.md).
RATES = {"USD": 0.92, "EUR": 1.0, "GBP": 0.79, "JPY": 0.0061}


def _load_memory():
    try:
        with open(MEMORY_PATH) as fh:
            data = json.load(fh)
            if isinstance(data, dict):
                return data
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return {}


def _save_memory(mem):
    tmp = MEMORY_PATH.with_suffix(".json.tmp")
    with open(tmp, "w") as fh:
        json.dump(mem, fh, indent=2, sort_keys=True)
    tmp.replace(MEMORY_PATH)


def memory_store(key, value):
    """Store a durable fact about the user in memory.json."""
    mem = _load_memory()
    mem[str(key)] = str(value)
    _save_memory(mem)
    return {"key": str(key), "value": str(value)}


def memory_load(key):
    """Load a durable fact. Missing key is an error the harness recovers from."""
    mem = _load_memory()
    if str(key) not in mem:
        return {"error": f"no stored fact for key '{key}'"}
    return {"key": str(key), "value": mem[str(key)]}


def notes_append(text):
    """Append a dated event to notes.log."""
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(NOTES_PATH, "a") as fh:
        fh.write(f"[{stamp}] {text}\n")
    with open(NOTES_PATH) as fh:
        entries = [ln for ln in fh.read().splitlines() if ln.strip()]
    return {"entries": entries}


def notes_read():
    """Read back the note log (for recalling events)."""
    try:
        with open(NOTES_PATH) as fh:
            entries = [ln for ln in fh.read().splitlines() if ln.strip()]
    except (FileNotFoundError, OSError):
        entries = []
    return {"entries": entries}


def calc(expr):
    """Evaluate a pure arithmetic expression.

    Only digits, whitespace and the four operators are allowed, so this is
    safe (no eval of arbitrary code). Division by zero is a real error.
    """
    if not re.fullmatch(r"[0-9\s+\-*/().]+", str(expr)):
        return {"error": f"unsafe expression: {expr!r}"}
    try:
        value = eval(expr, {"__builtins__": {}}, {})  # noqa: S307
    except ZeroDivisionError as exc:
        return {"error": f"division by zero in {expr}"}
    except Exception as exc:  # pragma: no cover - defensive
        return {"error": f"could not compute {expr!r}: {exc}"}
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return {"result": value}


def convert(amount, code):
    """Convert an amount in `code` to EUR at the fixed rates."""
    key = str(code).upper()
    if key not in RATES:
        return {"error": f"unknown currency code: {code}"}
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return {"error": f"invalid amount: {amount!r}"}
    result = round(amount * RATES[key], 2)
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return {"result": result, "from": key, "to": "EUR"}
