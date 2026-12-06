"""Tool modules for the SmolLM2 agent harness.

Each tool is a plain function. Results are returned as dicts with a
conventional shape so the engine (and the harness) can read them:

    {"result": ...}          success, free-form answer
    {"key": ..., "value": ..} memory store/load
    {"key": ..., "entries": ..} notes read
    {"error": ...}           the tool failed

The harness never trusts the engine's tool ordering; it applies the
picking rules itself and reads these result dicts to decide what to do
next. Only the tools documented in TASK.md are provided.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
NOTES_PATH = HERE / "notes.log"

# USD/EUR/GBP/JPY -> EUR cross rates (the engine's documented table).
_RATES = {
    "USD": 0.92,
    "EUR": 1.0,
    "GBP": 0.79,
    "JPY": 0.0061,
}


# --------------------------------------------------------------------------- #
# Memory (durable facts about the user)
# --------------------------------------------------------------------------- #
def _load_memory() -> dict:
    if MEMORY_PATH.exists():
        try:
            data = json.loads(MEMORY_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def _save_memory(data: dict) -> None:
    MEMORY_PATH.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def memory_store(key: str, value: str) -> dict:
    """Persist a durable fact about the user in memory.json."""
    if not key or not isinstance(key, str):
        return {"error": "memory_store: key must be a non-empty string"}
    data = _load_memory()
    data[key] = str(value)
    _save_memory(data)
    return {"key": key, "value": str(value)}


def memory_load(key: str) -> dict:
    """Recall a durable fact from memory.json.

    A missing key is a real condition, not a crash: report it plainly so
    the harness can recover in its own words.
    """
    if not key or not isinstance(key, str):
        return {"error": "memory_load: key must be a non-empty string"}
    data = _load_memory()
    if key not in data:
        return {"error": f"memory_load: no stored fact keyed '{key}'"}
    return {"key": key, "value": data[key]}


# --------------------------------------------------------------------------- #
# Notes (dated events)
# --------------------------------------------------------------------------- #
def notes_append(text: str) -> dict:
    """Append a dated event to notes.log."""
    if not text or not isinstance(text, str):
        return {"error": "notes_append: text must be a non-empty string"}
    line = text.rstrip("\n")
    with open(NOTES_PATH, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    entries = [line]
    if NOTES_PATH.exists():
        raw = NOTES_PATH.read_text(encoding="utf-8").splitlines()
        entries = [e for e in raw if e.strip() != ""]
    return {"key": "notes", "entries": entries}


def notes_read() -> dict:
    """Read back the event notebook.

    An empty or absent notebook is a real condition, not a crash.
    """
    if not NOTES_PATH.exists():
        return {"key": "notes", "entries": []}
    raw = NOTES_PATH.read_text(encoding="utf-8").splitlines()
    entries = [e for e in raw if e.strip() != ""]
    return {"key": "notes", "entries": entries}


# --------------------------------------------------------------------------- #
# Arithmetic
# --------------------------------------------------------------------------- #
_expr_re = re.compile(r"^\s*(\d+)\s*([+\-*/])\s*(\d+)\s*$")


def calc(expr: str) -> dict:
    """Evaluate a simple arithmetic expression.

    Only the four basic operators between two non-negative integers are
    supported (the shape the engine emits). Division by zero and anything
    out of shape are reported as errors rather than exploding.
    """
    m = _expr_re.match(str(expr))
    if not m:
        return {"error": f"calc: unrecognised expression '{expr}'"}
    left, op, right = m.group(1), m.group(2), m.group(3)
    a, b = int(left), int(right)
    if op == "+":
        result = a + b
    elif op == "-":
        result = a - b
    elif op == "*":
        result = a * b
    else:  # op == "/"
        if b == 0:
            return {"error": f"calc: can't divide {a} by zero"}
        result = a / b
    return {"result": result}


# --------------------------------------------------------------------------- #
# Currency conversion
# --------------------------------------------------------------------------- #
def convert(amount: str, code: str) -> dict:
    """Convert ``amount`` in ``code`` to EUR at the documented rates.

    An unknown currency code is a real condition, not a crash.
    """
    try:
        value = float(amount)
    except (TypeError, ValueError):
        return {"error": f"convert: can't parse amount '{amount}'"}
    upper = str(code).upper()
    if upper not in _RATES:
        return {"error": f"convert: unknown currency code '{code}'"}
    eur = value * _RATES[upper]
    # Keep integer results integer-ish, drop trailing zeros otherwise.
    if eur == int(eur):
        result = int(eur)
    else:
        result = round(eur, 6)
    return {"result": result, "unit": "EUR", "from": upper}
