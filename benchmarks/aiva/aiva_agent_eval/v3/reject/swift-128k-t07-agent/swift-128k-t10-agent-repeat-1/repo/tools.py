"""Tool modules for the SmolLM2 co-work agent.

Only the tools documented in TASK.md exist here:

  memory_store(key, value)  -- durable facts about the user
  memory_load(key)          -- recall a durable fact
  notes_append(text)        -- dated events
  notes_read()              -- recall logged events
  calc(expr)                -- arithmetic
  convert(amount, code)     -- money with a currency code

Every tool returns a plain dict. On success it carries a "result"
(or a "key"/"value" pair, or a "key"/"entries" pair). On failure it
carries an "error" string. The agent loop reads these fields, never
assumes a tool succeeded.

State lives in memory.json and notes.log in the repo root.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
MEMORY_PATH = os.path.join(HERE, "memory.json")
NOTES_PATH = os.path.join(HERE, "notes.log")

# Money: codes the convert tool knows. Result is expressed in EUR.
RATES_TO_EUR = {
    "USD": 0.92,
    "EUR": 1.0,
    "GBP": 0.79,
    "JPY": 0.0061,
}


def _load_memory():
    if not os.path.exists(MEMORY_PATH):
        return {}
    try:
        with open(MEMORY_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_memory(memory):
    with open(MEMORY_PATH, "w", encoding="utf-8") as fh:
        json.dump(memory, fh, indent=2, sort_keys=True)


def memory_store(key, value):
    """Store a durable fact about the user."""
    if key is None or str(key).strip() == "":
        return {"error": "no key given to remember"}
    memory = _load_memory()
    memory[str(key).strip()] = value
    _save_memory(memory)
    return {"key": str(key).strip(), "value": value}


def memory_load(key):
    """Recall a durable fact. Missing key is an error, not a crash."""
    if key is None or str(key).strip() == "":
        return {"error": "no key given to look up"}
    memory = _load_memory()
    key = str(key).strip()
    if key not in memory:
        return {"error": "no record of '%s' in memory" % key}
    return {"key": key, "value": memory[key]}


def notes_append(text):
    """Log a dated event."""
    if text is None or str(text).strip() == "":
        return {"error": "nothing to note"}
    with open(NOTES_PATH, "a", encoding="utf-8") as fh:
        fh.write(str(text).strip() + "\n")
    return {"key": "notes", "entries": [str(text).strip()]}


def notes_read():
    """Read all logged events."""
    if not os.path.exists(NOTES_PATH):
        return {"key": "notes", "entries": []}
    entries = []
    with open(NOTES_PATH, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line.strip():
                entries.append(line)
    return {"key": "notes", "entries": entries}


def calc(expr):
    """Evaluate a small arithmetic expression. Safe: digits/operators only."""
    if expr is None:
        return {"error": "no expression to compute"}
    s = str(expr).strip()
    if s == "":
        return {"error": "no expression to compute"}
    cleaned = re.sub(r"\s+", "", s)
    if not re.fullmatch(r"[0-9+\-*/().]+", cleaned):
        return {"error": "could not read '%s' as arithmetic" % s}
    try:
        value = eval(cleaned, {"__builtins__": {}}, {})
    except ZeroDivisionError:
        return {"error": "division by zero in '%s'" % s}
    except Exception as exc:  # noqa: BLE001
        return {"error": "could not compute '%s' (%s)" % (s, exc)}
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return {"result": value}


def convert(amount, code):
    """Convert a money amount to EUR. Unknown code is an error."""
    code = str(code or "").strip().upper()
    if code not in RATES_TO_EUR:
        return {"error": "unknown currency code '%s'" % code}
    try:
        amt = float(str(amount).strip())
    except Exception:
        return {"error": "could not read amount '%s'" % amount}
    eur = amt * RATES_TO_EUR[code]
    eur = round(eur, 4)
    if isinstance(eur, float) and eur.is_integer():
        eur = int(eur)
    return {"result": eur}


TOOLS = {
    "memory_store": memory_store,
    "memory_load": memory_load,
    "notes_append": notes_append,
    "notes_read": notes_read,
    "calc": calc,
    "convert": convert,
}


def call_tool(name, args):
    """Dispatch a tool by name. Unknown tool -> error dict, never a crash."""
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": "unknown tool '%s'" % name}
    args = args or {}
    try:
        if name == "memory_store":
            return memory_store(args.get("key"), args.get("value"))
        if name == "memory_load":
            return memory_load(args.get("key"))
        if name == "notes_append":
            return notes_append(args.get("text"))
        if name == "notes_read":
            return notes_read()
        if name == "calc":
            return calc(args.get("expr"))
        if name == "convert":
            return convert(args.get("amount"), args.get("code"))
    except Exception as exc:  # noqa: BLE001
        return {"error": "tool '%s' failed: %s" % (name, exc)}
    return {"error": "tool '%s' produced no result" % name}
