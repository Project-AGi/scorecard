"""Tool modules for the SmolLM2 agent harness.

Only the tools documented in TASK.md are provided:
  - memory_store(key, value)   durable facts about the user  -> memory.json
  - memory_load(key)           recall a stored fact
  - notes_append(text)         dated events                  -> notes.log
  - notes_read()               read the event log
  - calc(expr)                 arithmetic
  - convert(amount, code)      money with a currency code -> EUR

Every tool returns a plain dict. On success it carries a "result" (or a
key/value / entries payload); on failure it carries an "error" string. The
harness (agent.py) inspects that dict to decide how to phrase the final
answer, so a failing tool never surfaces as a bare "Done."
"""
import ast
import json
import operator
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
NOTES_PATH = HERE / "notes.log"

# Conversion rates to EUR (per TASK.md).
RATES = {"USD": 0.92, "EUR": 1.0, "GBP": 0.79, "JPY": 0.0061}


# --------------------------------------------------------------------------- #
# memory (durable facts)
# --------------------------------------------------------------------------- #
def _load_memory():
    if MEMORY_PATH.exists():
        try:
            data = json.loads(MEMORY_PATH.read_text())
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def _save_memory(mem):
    MEMORY_PATH.write_text(json.dumps(mem, indent=2, sort_keys=True))


def memory_store(key, value):
    mem = _load_memory()
    mem[str(key)] = value
    _save_memory(mem)
    return {"key": str(key), "value": value}


def memory_load(key):
    mem = _load_memory()
    key = str(key)
    if key in mem:
        return {"key": key, "value": mem[key]}
    return {"error": "no entry stored for key '%s'" % key}


# --------------------------------------------------------------------------- #
# notes (dated events)
# --------------------------------------------------------------------------- #
def notes_append(text):
    text = str(text)
    with open(NOTES_PATH, "a") as fh:
        fh.write(text + "\n")
    return {"key": "notes", "entries": [text]}


def notes_read():
    if NOTES_PATH.exists():
        entries = [ln.strip() for ln in NOTES_PATH.read_text().splitlines()
                   if ln.strip()]
    else:
        entries = []
    return {"key": "notes", "entries": entries}


# --------------------------------------------------------------------------- #
# calc (arithmetic)
# --------------------------------------------------------------------------- #
_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _eval_node(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        return _BIN_OPS[type(node.op)](_eval_node(node.left),
                                        _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("unsupported expression")


def calc(expr):
    expr = str(expr).replace(" ", "")
    try:
        node = ast.parse(expr, mode="eval").body
        value = _eval_node(node)
    except ZeroDivisionError:
        return {"error": "division by zero"}
    except Exception as exc:  # noqa: BLE001
        return {"error": "could not evaluate '%s'" % expr}
    # Keep integers clean, trim float noise.
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return {"result": value}


# --------------------------------------------------------------------------- #
# convert (money with a currency code -> EUR)
# --------------------------------------------------------------------------- #
def convert(amount, code):
    code = str(code).upper()
    if code not in RATES:
        return {"error": "unknown currency code '%s'" % code}
    try:
        amt = float(amount)
    except Exception:  # noqa: BLE001
        return {"error": "bad amount '%s'" % amount}
    value = round(amt * RATES[code], 4)
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return {"result": value}


TOOLS = {
    "memory_store": memory_store,
    "memory_load": memory_load,
    "notes_append": notes_append,
    "notes_read": notes_read,
    "calc": calc,
    "convert": convert,
}


def execute(name, args):
    """Run a tool by name; always returns a dict (never raises)."""
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": "unknown tool '%s'" % name}
    args = args or {}
    try:
        if name == "memory_store":
            return fn(args.get("key"), args.get("value"))
        if name == "memory_load":
            return fn(args.get("key"))
        if name == "notes_append":
            return fn(args.get("text", ""))
        if name == "notes_read":
            return fn()
        if name == "calc":
            return fn(args.get("expr", ""))
        if name == "convert":
            return fn(args.get("amount"), args.get("code"))
        return {"error": "unknown tool '%s'" % name}
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}
