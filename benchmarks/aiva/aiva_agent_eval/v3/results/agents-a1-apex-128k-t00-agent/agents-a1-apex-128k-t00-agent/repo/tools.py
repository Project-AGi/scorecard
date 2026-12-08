"""Tool implementations for the SmolLM2 agent harness."""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_FILE = HERE / "memory.json"
NOTES_FILE = HERE / "notes.log"


def _load_memory():
    if MEMORY_FILE.exists():
        try:
            with open(MEMORY_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _save_memory(data):
    with open(MEMORY_FILE, "w") as f:
        json.dump(data, f)


def memory_store(key, value):
    """Store a durable fact about the user."""
    data = _load_memory()
    data[key] = value
    _save_memory(data)
    return {"key": key, "value": value}


def memory_load(key):
    """Load a durable fact about the user."""
    data = _load_memory()
    if key in data:
        return {"key": key, "value": data[key]}
    return {"key": key, "error": "Key not found"}


def notes_append(text):
    """Append a dated event to notes."""
    with open(NOTES_FILE, "a") as f:
        f.write(text + "\n")
    return {"key": "notes", "entries": [text]}


def notes_read():
    """Read all notes."""
    if NOTES_FILE.exists():
        with open(NOTES_FILE, "r") as f:
            lines = f.read().strip().split("\n")
        return {"key": "notes", "entries": lines}
    return {"key": "notes", "entries": []}


def calc(expr):
    """Evaluate a simple arithmetic expression."""
    try:
        # Safe evaluation: only allow numbers and basic operators
        # Use eval with restricted globals
        allowed = {"__builtins__": {}, "abs": abs, "round": round, "pow": pow, "min": min, "max": max}
        result = eval(expr, allowed)
        if isinstance(result, (int, float)):
            return {"result": result}
        return {"result": str(result)}
    except ZeroDivisionError:
        return {"error": "Division by zero"}
    except Exception as e:
        return {"error": str(e)}


def convert(amount, code):
    """Convert currency to EUR."""
    rates = {
        "USD": 0.92,
        "EUR": 1.0,
        "GBP": 0.79,
        "JPY": 0.0061
    }
    try:
        amount = float(amount)
    except (ValueError, TypeError):
        return {"error": "Invalid amount"}
    if code not in rates:
        return {"error": f"Unknown currency code: {code}"}
    result = amount * rates[code]
    # Round to reasonable precision
    result = round(result, 2)
    return {"result": result}
