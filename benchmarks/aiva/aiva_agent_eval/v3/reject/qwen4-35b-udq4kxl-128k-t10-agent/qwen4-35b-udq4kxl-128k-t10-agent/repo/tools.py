"""Tool modules for the SmolLM2 agent harness.

The ONLY tools are the ones documented in TASK.md:

  - memory_store(key, value)   durable facts about the user -> memory.json
  - memory_load(key)           recall a durable fact from memory.json
  - notes_append(text)         dated events -> notes.log (timestamped line)
  - notes_read()               recall dated events from notes.log
  - calc(expr)                 arithmetic
  - convert(amount, code)      money with a currency code, converted to EUR

Every tool returns a result dict:

  success: {"ok": True, ...payload}
  failure: {"ok": False, "error": "<plain words>"}

State lives in memory.json and notes.log in the repo root and is reloaded
from disk on every call, so recall works across fresh processes.
"""
import ast
import json
import re
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_FILE = HERE / "memory.json"
NOTES_FILE = HERE / "notes.log"

# Conversion table: everything converts to EUR.
TO_EUR = {"USD": 0.92, "EUR": 1.0, "GBP": 0.79, "JPY": 0.0061}

_SAFE_CHARS = re.compile(r"^[0-9+\-*/().%\s]+$")


# ---------------------------------------------------------------- storage

def _load_memory():
    try:
        data = json.loads(MEMORY_FILE.read_text())
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_memory(data):
    MEMORY_FILE.write_text(json.dumps(data, indent=2, sort_keys=True))


def _read_notes():
    try:
        return [ln for ln in NOTES_FILE.read_text().splitlines() if ln.strip()]
    except Exception:
        return []


# ---------------------------------------------------------------- tools

def memory_store(key, value):
    """Store a durable fact about the user."""
    key = str(key).strip().lower()
    if not key:
        return {"ok": False, "error": "no key was given for the memory"}
    mem = _load_memory()
    mem[key] = str(value)
    _save_memory(mem)
    return {"ok": True, "key": key, "value": str(value)}


def memory_load(key):
    """Recall a durable fact by key (or by debt-name shortcut)."""
    mem = _load_memory()
    key = str(key).strip().lower()
    if key in mem:
        return {"ok": True, "key": key, "value": mem[key]}
    # Unknown key is a real failure: caller must recover gracefully.
    known = ", ".join(sorted(mem)) or "nothing"
    return {"ok": False,
            "error": f"no memory stored under '{key}' (I only have: {known})"}


def notes_append(text):
    """Append a timestamped dated-event line to notes.log."""
    stamp = time.strftime("%Y-%m-%d %H:%M")
    line = f"[{stamp}] {str(text).strip()}"
    with open(NOTES_FILE, "a") as fh:
        fh.write(line + "\n")
    entries = _read_notes()
    return {"ok": True, "key": "notes", "count": len(entries),
            "line": line}


def notes_read():
    """Return all stored dated-event notes."""
    entries = _read_notes()
    return {"ok": True, "key": "notes", "count": len(entries),
            "notes": entries}


def calc(expr):
    """Evaluate a simple arithmetic expression."""
    expr = str(expr).strip()
    if not expr:
        return {"ok": False, "error": "empty arithmetic expression"}
    if not _SAFE_CHARS.match(expr):
        return {"ok": False,
                "error": f"only plain arithmetic is supported, got '{expr}'"}
    try:
        node = ast.parse(expr, mode="eval").body
        for n in ast.walk(node):
            if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
                raise SyntaxError("unsupported operator")
        value = eval(compile(ast.Expression(body=node), "<calc>", "eval"),
                     {"__builtins__": {}}, {})
    except ZeroDivisionError:
        return {"ok": False,
                "error": f"can't divide {expr.split('/')[-1].strip()} "
                         f"into anything — division by zero"}
    except Exception:
        return {"ok": False, "error": f"'{expr}' doesn't parse as arithmetic"}
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return {"ok": True, "result": value, "expr": expr}


def convert(amount, code):
    """Convert an amount with a currency code to EUR."""
    try:
        amt = float(str(amount).strip())
    except Exception:
        return {"ok": False,
                "error": f"'{amount}' isn't a number I can convert"}
    code = str(code).strip().upper().replace("€", "EUR")
    if code not in TO_EUR:
        return {"ok": False,
                "error": f"unknown currency code '{code}' — I only know "
                         + ", ".join(sorted(TO_EUR))}
    out = round(amt * TO_EUR[code], 4)
    if out == int(out):
        out = int(out)
    return {"ok": True, "result": out, "amount": amt, "code": code,
            "target": "EUR"}


TOOLS = {
    "memory_store": memory_store,
    "memory_load": memory_load,
    "notes_append": notes_append,
    "notes_read": notes_read,
    "calc": calc,
    "convert": convert,
}


def run_tool(name, args=None):
    """Dispatch a tool by name; unknown tools are a graceful failure."""
    args = args or {}
    fn = TOOLS.get(name)
    if fn is None:
        return {"ok": False,
                "error": f"no tool named '{name}' exists in my kit"}
    try:
        return fn(**args)
    except TypeError as e:
        return {"ok": False, "error": f"bad arguments for {name}: {e}"}
    except Exception as e:  # never crash the loop
        return {"ok": False, "error": f"{name} blew up: {e}"}
