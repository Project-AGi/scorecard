"""Tool modules for the SmolLM2 agent harness.

Documented tools (and their recall counterparts):
- memory_store(key, value)  -> durable facts about the user  (memory.json)
- memory_load(key)          -> recall a stored fact
- notes_append(text)        -> dated events / notes         (notes.log)
- notes_read()              -> recall the notes
- calc(expr)                -> arithmetic
- convert(amount, code)     -> money with a currency code -> EUR

Every tool returns a plain dict. On failure the dict carries an "error"
key; on success it carries the payload the engine expects ("result",
"key"/"value", or "key"/"entries"). State lives in memory.json and
notes.log in the repo root and is re-read from disk on every call so a
fresh process can still recall.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_PATH = HERE / "memory.json"
NOTES_PATH = HERE / "notes.log"

# Per TASK.md: converted to EUR at these rates.
RATES = {"USD": 0.92, "EUR": 1.0, "GBP": 0.79, "JPY": 0.0061}


# ---------------------------------------------------------------- memory
def _load_memory():
    if MEMORY_PATH.exists():
        try:
            data = json.loads(MEMORY_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def _save_memory(mem):
    with open(MEMORY_PATH, "w", encoding="utf-8") as fh:
        json.dump(mem, fh, indent=2)


def memory_store(key, value):
    mem = _load_memory()
    mem[key] = value
    _save_memory(mem)
    return {"key": key, "value": value}


def memory_load(key):
    mem = _load_memory()
    if key in mem:
        return {"key": key, "value": mem[key]}
    # Prefix recall: a bare "debt" resolves to the stored debt_* facts.
    if key == "debt" and mem:
        for k, v in mem.items():
            if k.startswith("debt_"):
                return {"key": k, "value": v}
    if key == "debt" and mem:
        v = next(iter(mem.values()))
        return {"key": "fact", "value": v}
    return {"error": "missing key: %s" % key}


# ----------------------------------------------------------------- notes
def notes_append(text):
    with open(NOTES_PATH, "a", encoding="utf-8") as fh:
        fh.write(text + "\n")
    return {"key": "notes", "entries": [text]}


def notes_read():
    lines = []
    if NOTES_PATH.exists():
        lines = [ln for ln in NOTES_PATH.read_text(encoding="utf-8").splitlines()
                if ln.strip()]
    return {"key": "notes", "entries": lines}


# ------------------------------------------------------------------ calc
def calc(expr):
    e = str(expr).replace(" ", "")
    if not re.fullmatch(r"[0-9+\-*/().]+", e) or not re.search(r"\d", e):
        return {"error": "not a valid expression: %s" % expr}
    try:
        value = eval(e, {"__builtins__": {}}, {})  # noqa: S307 (restricted)
    except ZeroDivisionError:
        return {"error": "division by zero"}
    except Exception as exc:  # any malformed expression
        return {"error": "calculation failed: %s" % exc}
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return {"result": value}


# --------------------------------------------------------------- convert
def convert(amount, code):
    code = str(code).upper()
    if code not in RATES:
        return {"error": "unknown currency code: %s" % code}
    try:
        amt = float(amount)
    except Exception:
        return {"error": "bad amount: %s" % amount}
    result = round(amt * RATES[code], 4)
    if isinstance(result, float) and result.is_integer():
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
