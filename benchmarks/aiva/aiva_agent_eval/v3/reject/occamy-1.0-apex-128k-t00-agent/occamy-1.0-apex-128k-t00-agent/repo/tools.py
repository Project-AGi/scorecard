"""Tool modules for the SmolLM2 agent harness.

Only the tools documented in TASK.md are implemented. Each tool returns a
plain dict that the engine knows how to turn into a final string. The
harness reads that string itself and is never fooled by a flat "Done."
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_FILE = HERE / "memory.json"
NOTES_FILE = HERE / "notes.log"

# Conversion rates to EUR (fixed, as documented in TASK.md).
RATES = {
    "USD": 0.92,
    "EUR": 1.0,
    "GBP": 0.79,
    "JPY": 0.0061,
}


# ---------------------------------------------------------------------------
# Persistence helpers
# ---------------------------------------------------------------------------
def load_memory() -> dict:
    if not MEMORY_FILE.exists():
        return {}
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
            if isinstance(data, dict):
                return data
    except (json.JSONDecodeError, OSError):
        pass
    return {}


def save_memory(memory: dict) -> None:
    with open(MEMORY_FILE, "w", encoding="utf-8") as fh:
        json.dump(memory, fh, indent=2)
        fh.write("\n")


def append_note(text: str) -> list:
    """Append a single note entry and return the full entries list."""
    entries = []
    if NOTES_FILE.exists():
        try:
            with open(NOTES_FILE, "r", encoding="utf-8") as fh:
                content = fh.read().strip()
                if content:
                    entries = content.splitlines()
        except OSError:
            entries = []
    entries.append(text)
    with open(NOTES_FILE, "w", encoding="utf-8") as fh:
        fh.write("\n".join(entries) + "\n")
    return entries


def read_notes() -> list:
    if not NOTES_FILE.exists():
        return []
    try:
        with open(NOTES_FILE, "r", encoding="utf-8") as fh:
            content = fh.read().strip()
            if content:
                return content.splitlines()
    except OSError:
        pass
    return []


# ---------------------------------------------------------------------------
# Individual tools
# ---------------------------------------------------------------------------
def memory_store(key: str, value: str) -> dict:
    """Store a durable fact about the user in memory.json."""
    memory = load_memory()
    memory[key] = value
    save_memory(memory)
    return {"key": key, "value": value}


def memory_load(key: str) -> dict:
    """Load a durable fact from memory.json. Error if the key is missing."""
    memory = load_memory()
    if key not in memory:
        return {"key": key, "error": f"no stored fact for '{key}'"}
    return {"key": key, "value": memory[key]}


def notes_append(text: str) -> dict:
    """Append a dated event to notes.log."""
    entries = append_note(text)
    return {"key": "notes", "entries": entries}


def notes_read() -> dict:
    """Read all note entries from notes.log."""
    entries = read_notes()
    return {"key": "notes", "entries": entries}


def calc(expr: str) -> dict:
    """Evaluate a simple arithmetic expression. Errors on division by zero
    or other invalid expressions."""
    expr = expr.strip()
    # Guard against obviously dangerous expressions.
    if re.search(r"[^0-9+\-*/().\s]", expr):
        return {"error": f"unsafe or unsupported expression: {expr}"}
    try:
        # Only allow safe numeric operations.
        token = re.sub(r"\s+", "", expr)
        # Validate: digits, operators, dots, parens.
        if re.search(r"[^0-9+\-*/().]", token):
            return {"error": f"unsafe or unsupported expression: {expr}"}
        # Disallow empty or trailing operators.
        if re.search(r"[+\-*/]$", token) or re.search(r"[+\-*/]\.", token):
            return {"error": f"malformed expression: {expr}"}
        value = eval(token, {"__builtins__": {}}, {})  # noqa: S307
    except ZeroDivisionError:
        return {"error": f"division by zero in {expr}"}
    except Exception as exc:
        return {"error": f"could not compute {expr}: {exc}"}

    # Format nicely.
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return {"result": value}


def convert(amount: str, code: str) -> dict:
    """Convert an amount in *code* to EUR using the documented fixed rates.
    Errors on unknown currency codes."""
    code = code.upper()
    if code not in RATES:
        return {"error": f"unknown currency code '{code}'"}
    try:
        amt = float(amount)
    except (TypeError, ValueError):
        return {"error": f"invalid amount: {amount}"}
    eur = amt * RATES[code]
    # Round to a sensible number of decimals.
    if eur == int(eur):
        eur = int(eur)
    else:
        eur = round(eur, 6)
    return {"result": f"{eur} EUR"}
