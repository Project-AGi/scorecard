"""Tool modules for the SmolLM2 agent harness."""
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
NOTES_PATH = HERE / "notes.log"


def _load_memory():
    """Load memory from disk."""
    if MEMORY_PATH.exists():
        with open(MEMORY_PATH, "r") as f:
            return json.load(f)
    return {}


def _save_memory(data):
    """Save memory to disk."""
    with open(MEMORY_PATH, "w") as f:
        json.dump(data, f)


def _read_notes():
    """Read notes from log file."""
    if NOTES_PATH.exists():
        with open(NOTES_PATH, "r") as f:
            return f.read()
    return ""


def _append_notes(text):
    """Append text to notes log."""
    with open(NOTES_PATH, "a") as f:
        f.write(text + "\n")


def memory_store(key, value):
    """Store a fact in memory."""
    data = _load_memory()
    data[key] = value
    _save_memory(data)
    return {"result": f"Stored {key}: {value}"}


def memory_load(key):
    """Load a fact from memory."""
    data = _load_memory()
    if key in data:
        return {"result": data[key]}
    return {"error": f"Unknown key '{key}'"}


def notes_append(text):
    """Append a dated event to notes."""
    _append_notes(text)
    return {"result": "Note logged", "entries": [text]}


def notes_read():
    """Read all notes."""
    content = _read_notes()
    return {"result": content}


def calc(expr):
    """Evaluate arithmetic expression."""
    try:
        # Only allow safe arithmetic
        if not re.match(r'^-?\d+\s*[\+\-\*\/]\s*-?\d+$', expr):
            return {"error": f"Invalid expression: {expr}"}
        result = eval(expr)
        return {"result": str(result)}
    except ZeroDivisionError:
        return {"error": "Division by zero"}
    except Exception as e:
        return {"error": str(e)}


def convert(amount, code):
    """Convert currency to EUR."""
    try:
        amount = float(amount)
    except (ValueError, TypeError):
        return {"error": f"Invalid amount: {amount}"}
    
    rates = {
        "USD": 0.92,
        "EUR": 1.0,
        "GBP": 0.79,
        "JPY": 0.0061
    }
    
    if code not in rates:
        return {"error": f"Unknown currency code: {code}"}
    
    result = amount * rates[code]
    return {"result": str(result)}
