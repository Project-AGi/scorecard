"""Tool modules for the SmolLM2 agent harness.

State lives on disk so recall survives across fresh processes:
  - memory.json : durable FACTS about the user (name, home, favorites,
    who owes whom).
  - notes.log   : DATED EVENTS (payments, meetings, happenings).

Only the tools documented in TASK.md are implemented. Every tool returns
a plain dict. On success it carries a "result"/"key"+"value"/"key"+"entries"
payload the engine understands; on failure it carries an "error" string so
the harness can detect the failure and recover in its own words.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
NOTES_PATH = HERE / "notes.log"

# Currency codes -> EUR rate (per the spec).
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
    """Store a durable FACT about the user."""
    mem = _load_memory()
    mem[key] = value
    _save_memory(mem)
    return {"key": key, "value": value}


def memory_load(key):
    """Recall a durable FACT. Missing key -> error (not a crash)."""
    mem = _load_memory()
    if key in mem:
        return {"key": key, "value": mem[key]}
    return {"error": "no value for %s" % key}


def notes_append(text):
    """Append a DATED EVENT to the notes log."""
    line = text.rstrip("\n") + "\n"
    with open(NOTES_PATH, "a") as fh:
        fh.write(line)
    with open(NOTES_PATH) as fh:
        entries = [ln.rstrip("\n") for ln in fh if ln.strip()]
    return {"key": "notes", "entries": entries}


def notes_read():
    """Read the notes log (for recalling events)."""
    try:
        with open(NOTES_PATH) as fh:
            entries = [ln.rstrip("\n") for ln in fh if ln.strip()]
    except FileNotFoundError:
        entries = []
    return {"key": "notes", "entries": entries}


def calc(expr):
    """Evaluate a pure arithmetic expression. Guard against bad input and
    division by zero; both are errors the harness must recover from."""
    if not re.fullmatch(r"[0-9\s+\-*/().]+", str(expr)):
        return {"error": "cannot evaluate %r" % (expr,)}
    try:
        value = eval(expr, {"__builtins__": {}}, {})  # noqa: S307
    except ZeroDivisionError:
        return {"error": "division by zero"}
    except Exception as exc:  # noqa: BLE001
        return {"error": "cannot evaluate %r: %s" % (expr, exc)}
    if not isinstance(value, (int, float)):
        return {"error": "cannot evaluate %r" % (expr,)}
    return {"result": value}


def convert(amount, code):
    """Convert money to EUR. Unknown currency code -> error."""
    code = str(code).upper()
    if code not in RATES:
        return {"error": "unknown currency %s" % code}
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return {"error": "cannot parse amount %r" % (amount,)}
    return {"result": round(amount * RATES[code], 6)}


TOOLS = {
    "memory_store": {"params": ["key", "value"], "fn": memory_store},
    "memory_load": {"params": ["key"], "fn": memory_load},
    "notes_append": {"params": ["text"], "fn": notes_append},
    "notes_read": {"params": [], "fn": notes_read},
    "calc": {"params": ["expr"], "fn": calc},
    "convert": {"params": ["amount", "code"], "fn": convert},
}


def execute(name, args):
    """Execute a tool by name with a dict of args, tolerating missing/extra
    arguments. Returns the tool's result dict (with an 'error' key on failure)."""
    if name not in TOOLS:
        return {"error": "unknown tool %s" % name}
    sig = TOOLS[name]["params"]
    fn = TOOLS[name]["fn"]
    args = args or {}
    kwargs = {}
    for i, param in enumerate(sig):
        if param in args:
            kwargs[param] = args[param]
        elif i < len(args):
            kwargs[param] = list(args.values())[i]
        elif param == "key" and "name" in args:
            kwargs[param] = args["name"]
    try:
        return fn(**kwargs)
    except Exception as exc:  # noqa: BLE001 - never crash on a tool
        return {"error": "%s failed: %s" % (name, exc)}
