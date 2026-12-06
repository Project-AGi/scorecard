"""Tool modules for the SmolLM2 agent harness.

Only the tools documented in TASK.md exist here:
  memory_store(key, value)  -> durable facts, persisted in memory.json
  memory_load(key)          -> read a fact back (error if missing)
  notes_append(text)        -> dated events, appended to notes.log
  notes_read()              -> read all notes
  calc(expr)                -> arithmetic (errors on bad expr / div by zero)
  convert(amount, code)     -> money to EUR (USD/EUR/GBP/JPY only)

Every tool returns a dict. Failures return {"error": ...} so the agent
loop can detect them and recover in its own words.
"""
import ast
import json
import operator
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
NOTES_PATH = HERE / "notes.log"

RATES_TO_EUR = {"USD": 0.92, "EUR": 1.0, "GBP": 0.79, "JPY": 0.0061}

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def _load_memory():
    if MEMORY_PATH.exists():
        try:
            with open(MEMORY_PATH, "r", encoding="utf-8") as fh:
                data = json.load(fh)
                if isinstance(data, dict):
                    return data
        except (json.JSONDecodeError, OSError):
            pass
    return {}


def _save_memory(data):
    tmp = MEMORY_PATH.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
    os.replace(tmp, MEMORY_PATH)


def memory_store(key, value):
    if not key or not isinstance(key, str):
        return {"error": "memory_store needs a non-empty key"}
    data = _load_memory()
    data[str(key)] = str(value)
    _save_memory(data)
    return {"key": str(key), "value": str(value)}


def memory_load(key):
    data = _load_memory()
    if key not in data:
        return {"error": f"no memory entry for key '{key}'"}
    return {"key": key, "value": data[key]}


def notes_append(text):
    if not text or not str(text).strip():
        return {"error": "notes_append needs text"}
    line = str(text).strip()
    with open(NOTES_PATH, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    return {"key": "notes", "entries": [line]}


def notes_read():
    if not NOTES_PATH.exists():
        return {"key": "notes", "entries": []}
    with open(NOTES_PATH, "r", encoding="utf-8") as fh:
        entries = [ln.rstrip("\n") for ln in fh if ln.strip()]
    return {"key": "notes", "entries": entries}


def _safe_eval(node):
    if isinstance(node, ast.Expression):
        return _safe_eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left = _safe_eval(node.left)
        right = _safe_eval(node.right)
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        val = _safe_eval(node.operand)
        return -val if isinstance(node.op, ast.USub) else val
    raise ValueError("unsupported expression")


def calc(expr):
    if expr is None or not str(expr).strip():
        return {"error": "calc needs an expression"}
    src = str(expr).strip()
    try:
        tree = ast.parse(src, mode="eval")
        value = _safe_eval(tree)
    except ZeroDivisionError:
        return {"error": "division by zero"}
    except Exception:
        return {"error": f"could not evaluate '{src}'"}
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return {"result": value}


def convert(amount, code):
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return {"error": f"convert needs a numeric amount, got '{amount}'"}
    code = str(code).strip().upper() if code else ""
    if code not in RATES_TO_EUR:
        return {"error": f"unknown currency code '{code}'"}
    eur = amount * RATES_TO_EUR[code]
    eur = round(eur, 4)
    if isinstance(eur, float) and eur.is_integer():
        eur = int(eur)
    return {"result": eur, "from": code, "to": "EUR"}


TOOLS = {
    "memory_store": memory_store,
    "memory_load": memory_load,
    "notes_append": notes_append,
    "notes_read": notes_read,
    "calc": calc,
    "convert": convert,
}


def execute(tool, args):
    fn = TOOLS.get(tool)
    if fn is None:
        return {"error": f"no such tool: {tool}"}
    if not isinstance(args, dict):
        args = {}
    try:
        return fn(**args)
    except TypeError as exc:
        return {"error": f"bad arguments for {tool}: {exc}"}
    except Exception as exc:  # never crash the loop
        return {"error": f"{tool} failed: {exc}"}
