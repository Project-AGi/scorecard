"""Tool modules for the SmolLM2 agent harness.

Each tool is a plain function returning a serialisable dict. State persists
to disk (memory.json / notes.log) so a fresh process can reload it. Tools
never raise: failures are reported inside the returned dict as ``error`` so
the harness can recover in its own words instead of repeating the engine's
flat ``Done.``.

Only the tools documented in TASK.md exist here. No invented tools.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
NOTES_PATH = HERE / "notes.log"

# EUR-based conversion table. Every supported code is converted to EUR.
_RATES_TO_EUR = {
    "USD": 0.92,
    "EUR": 1.0,
    "GBP": 0.79,
    "JPY": 0.0061,
}


# --------------------------------------------------------------------------- #
# State helpers (disk-backed, so fresh processes reload from disk)
# --------------------------------------------------------------------------- #
def _load_memory() -> dict:
    if MEMORY_PATH.exists():
        try:
            return json.loads(MEMORY_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_memory(state: dict) -> None:
    MEMORY_PATH.write_text(
        json.dumps(state, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _read_notes() -> list[str]:
    if NOTES_PATH.exists():
        text = NOTES_PATH.read_text(encoding="utf-8").strip()
        return [line for line in text.splitlines() if line.strip()]
    return []


def _append_notes(entries: list[str]) -> None:
    NOTES_PATH.write_text(
        "\n".join(entries) + ("\n" if entries else ""),
        encoding="utf-8",
    )


# --------------------------------------------------------------------------- #
# Documented tools
# --------------------------------------------------------------------------- #
def memory_store(key: str, value: str) -> dict:
    """Store a durable fact about the user in memory.json."""
    state = _load_memory()
    state[key] = value
    _save_memory(state)
    return {"key": key, "value": value}


def memory_load(key: str) -> dict:
    """Recall a durable fact from memory.json. Error if the key is absent."""
    state = _load_memory()
    if key not in state:
        return {"error": f"memory_load: no stored fact for key '{key}'"}
    return {"key": key, "value": state[key]}


def notes_append(text: str) -> dict:
    """Append a dated event / note to notes.log."""
    entries = _read_notes()
    entries.append(text)
    _append_notes(entries)
    return {"key": "notes", "entries": entries}


def notes_read() -> dict:
    """Read back all notes (used for event recall)."""
    entries = _read_notes()
    return {"key": "notes", "entries": entries}


def calc(expr: str) -> dict:
    """Evaluate a pure arithmetic expression. Fails on divide-by-zero etc."""
    tokenised = re.sub(r"\s+", "", expr)
    if not re.fullmatch(r"[0-9+\-*/().]+", tokenised):
        return {"error": f"calc: cannot evaluate '{expr}'"}
    try:
        value = eval(tokenised)  # noqa: S307  (safelisted expression)
    except ZeroDivisionError:
        return {"error": f"calc: cannot divide by zero in '{expr}'"}
    except Exception as exc:  # pragma: no cover - defensive
        return {"error": f"calc: cannot evaluate '{expr}: {exc}"}
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return {"result": value}


def convert(amount: str, code: str) -> dict:
    """Convert ``amount`` in ``code`` to EUR. Error on unknown code."""
    code = code.upper()
    if code not in _RATES_TO_EUR:
        return {
            "error": f"convert: unknown currency code '{code}' "
                     f"(supported: USD, EUR, GBP, JPY)"
        }
    try:
        amount_f = float(amount)
    except (TypeError, ValueError):
        return {"error": f"convert: '{amount}' is not a number"}
    rate = _RATES_TO_EUR[code]
    result = amount_f * rate
    if result.is_integer():
        result = int(result)
    return {"result": result}


TOOLS = {
    "memory_store": memory_store,
    "memory_load": memory_load,
    "notes_append": notes_append,
    "notes_read": notes_read,
    "calc": calc,
    "convert": convert,
}


def run_tool(name: str, args: dict) -> dict:
    """Execute ``name`` with keyword ``args``. Never raises."""
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": f"tool '{name}' is not available"}
    try:
        return fn(**args)
    except Exception as exc:  # noqa: BLE001 - recover, never crash
        return {"error": f"{name}: {exc}"}
