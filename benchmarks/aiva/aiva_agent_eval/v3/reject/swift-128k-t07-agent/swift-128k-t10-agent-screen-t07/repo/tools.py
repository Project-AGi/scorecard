"""Tool modules for the SmolLM2 agent harness.

Only the tools documented in TASK.md are provided:
  memory_store(key, value)   -> memory.json
  memory_load(key)           -> memory.json
  notes_append(text)         -> notes.log
  notes_read()               -> notes.log
  calc(expr)                 -> arithmetic
  convert(amount, code)      -> money with a currency code (result in EUR)

Every tool returns a dict. On success it carries "result" (or "key"/
"entries"); on failure it carries "error". The agent detects the error
and recovers in its own words.
"""
import json
import operator
import re
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
NOTES_PATH = HERE / "notes.log"

# Rates: everything is converted to EUR.
RATES = {"USD": 0.92, "EUR": 1.0, "GBP": 0.79, "JPY": 0.0061}


# ---------------------------------------------------------------------------
# persistence helpers
# ---------------------------------------------------------------------------
def _load_memory():
    if MEMORY_PATH.exists():
        try:
            data = json.loads(MEMORY_PATH.read_text())
            if isinstance(data, dict):
                return data
        except Exception:
            return {}
    return {}


def _save_memory(mem):
    MEMORY_PATH.write_text(json.dumps(mem, indent=2))


def _read_notes():
    if NOTES_PATH.exists():
        return [ln.strip() for ln in NOTES_PATH.read_text().splitlines() if ln.strip()]
    return []


# ---------------------------------------------------------------------------
# memory
# ---------------------------------------------------------------------------
def memory_store(key, value):
    mem = _load_memory()
    mem[str(key)] = value
    _save_memory(mem)
    return {"key": str(key), "value": value}


def memory_load(key):
    mem = _load_memory()
    if key in mem:
        return {"key": str(key), "value": mem[key]}
    return {"error": f"no stored fact for key '{key}'"}


# ---------------------------------------------------------------------------
# notes
# ---------------------------------------------------------------------------
def notes_append(text):
    stamp = datetime.now().strftime("%Y-%m-%d")
    line = f"[{stamp}] {text}"
    with open(NOTES_PATH, "a") as fh:
        fh.write(line + "\n")
    return {"key": "notes", "entries": _read_notes()}


def notes_read():
    entries = _read_notes()
    if not entries:
        return {"error": "no notes logged yet"}
    return {"key": "notes", "entries": entries}


# ---------------------------------------------------------------------------
# calc
# ---------------------------------------------------------------------------
def _calc_value(expr):
    tokens = re.findall(r"\d+\.?\d*|\.\d+|[+\-*/]", expr)
    if not tokens:
        raise ValueError("empty expression")
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def take():
        nonlocal pos
        t = tokens[pos]
        pos += 1
        return t

    def parse_number():
        val = float(take())
        if peek() == "-":
            pos += 1
            val = -val
        return val

    def parse_factor():
        val = parse_number()
        while peek() in ("*", "/"):
            op = take()
            rhs = parse_number()
            val = (operator.mul if op == "*" else operator.truediv)(val, rhs)
        return val

    val = parse_factor()
    while peek() in ("+", "-"):
        op = take()
        rhs = parse_factor()
        val = (operator.add if op == "+" else operator.sub)(val, rhs)
    if pos != len(tokens):
        raise ValueError("unparsed tokens: " + "".join(tokens[pos:]))
    return val


def calc(expr):
    try:
        value = _calc_value(str(expr))
    except ZeroDivisionError:
        return {"error": "division by zero"}
    except Exception as exc:
        return {"error": f"could not compute '{expr}': {exc}"}
    if value == int(value):
        value = int(value)
    return {"result": value}


# ---------------------------------------------------------------------------
# convert
# ---------------------------------------------------------------------------
def convert(amount, code):
    code = str(code).upper()
    if code not in RATES:
        return {"error": f"unknown currency code '{code}'"}
    try:
        value = float(amount) * RATES[code]
    except Exception:
        return {"error": f"could not read amount '{amount}'"}
    if value == int(value):
        value = int(value)
    return {"result": f"{value} EUR"}


TOOLS = {
    "memory_store": memory_store,
    "memory_load": memory_load,
    "notes_append": notes_append,
    "notes_read": notes_read,
    "calc": calc,
    "convert": convert,
}
