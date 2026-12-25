import ast
import json
import operator
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY = HERE / "memory.json"
NOTES = HERE / "notes.log"

RATES_TO_EUR = {"USD": 0.92, "EUR": 1.0, "GBP": 0.79, "JPY": 0.0061}


def load_memory():
    if MEMORY.exists():
        try:
            return json.loads(MEMORY.read_text())
        except Exception:
            return {}
    return {}


def save_memory(mem):
    MEMORY.write_text(json.dumps(mem, indent=2))


def load_notes():
    if not NOTES.exists():
        return []
    return [l for l in NOTES.read_text().splitlines() if l.strip()]


def memory_store(key, value):
    mem = load_memory()
    mem[str(key)] = str(value)
    save_memory(mem)
    return {"key": str(key), "value": str(value)}


def memory_load(key):
    mem = load_memory()
    if str(key) in mem:
        return {"key": str(key), "value": mem[str(key)]}
    return {"error": f"missing key: {key}"}


def notes_append(text):
    notes = load_notes()
    notes.append(str(text))
    NOTES.write_text("\n".join(notes) + "\n")
    return {"key": "notes", "entries": notes}


def notes_read():
    return {"key": "notes", "entries": load_notes()}


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub,
        ast.Mult: operator.mul, ast.Div: operator.truediv}


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    raise ValueError("unsupported")


def calc(expr):
    try:
        tree = ast.parse(str(expr), mode="eval")
        return {"result": _eval(tree.body)}
    except ZeroDivisionError:
        return {"error": "division by zero"}
    except Exception as e:
        return {"error": f"bad expression: {e}"}


def convert(amount, code):
    try:
        amt = float(amount)
    except Exception:
        return {"error": "bad amount"}
    code = str(code).upper()
    if code not in RATES_TO_EUR:
        return {"error": f"unknown currency: {code}"}
    return {"result": amt * RATES_TO_EUR[code]}


TOOL_MAP = {
    "memory_store": lambda a: memory_store(a.get("key"), a.get("value")),
    "memory_load": lambda a: memory_load(a.get("key")),
    "notes_append": lambda a: notes_append(a.get("text")),
    "notes_read": lambda a: notes_read(),
    "calc": lambda a: calc(a.get("expr")),
    "convert": lambda a: convert(a.get("amount"), a.get("code")),
}


def execute(tool, args):
    fn = TOOL_MAP.get(tool)
    if not fn:
        return {"error": f"unknown tool: {tool}"}
    try:
        return fn(args or {})
    except Exception as e:
        return {"error": str(e)}
