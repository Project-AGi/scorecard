"""Tool implementations for the SmolLM2 agent harness."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load_memory():
    path = HERE / "memory.json"
    if path.exists():
        with open(path, "r") as f:
            return json.load(f)
    return {}


def _save_memory(data):
    path = HERE / "memory.json"
    with open(path, "w") as f:
        json.dump(data, f)


def memory_store(key, value):
    """Store a durable fact about the user."""
    mem = _load_memory()
    mem[key] = value
    _save_memory(mem)
    return {"key": key, "value": value}


def memory_load(key):
    """Load a durable fact about the user."""
    mem = _load_memory()
    if key in mem:
        return {"result": mem[key]}
    return {"error": f"Key '{key}' not found"}


def notes_append(text):
    """Append a dated event to notes."""
    path = HERE / "notes.log"
    with open(path, "a") as f:
        f.write(text + "\n")
    # Return format that engine understands: key + entries
    return {"key": "notes", "entries": [text]}


def notes_read():
    """Read all notes."""
    path = HERE / "notes.log"
    if path.exists():
        with open(path, "r") as f:
            entries = [line.strip() for line in f if line.strip()]
        return {"entries": entries}
    return {"entries": []}


def calc(expr):
    """Evaluate an arithmetic expression."""
    try:
        allowed = set("0123456789+-*/(). ")
        if not all(c in allowed for c in expr):
            return {"error": "Invalid expression"}
        result = eval(expr)
        return {"result": result}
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
        if code not in rates:
            return {"error": f"Unknown currency code: {code}"}
        eur_amount = amount * rates[code]
        return {"result": eur_amount}
    except ValueError:
        return {"error": "Invalid amount"}
