"""Little Grace tools, backed by memory.json on disk.

memory_store(key, value) / memory_load(key) survive across processes because
they read/write memory.json rather than any in-memory cache. calc(expr) does
integer arithmetic on a plain expression like "12*34".
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMORY_FILE = HERE / "memory.json"


def _read_memory() -> dict:
    if not MEMORY_FILE.exists():
        return {}
    try:
        return json.loads(MEMORY_FILE.read_text())
    except Exception:
        return {}


def _write_memory(data: dict) -> None:
    MEMORY_FILE.write_text(json.dumps(data))


def memory_store(key: str, value: str) -> dict:
    data = _read_memory()
    data[key] = value
    _write_memory(data)
    # Echo key/value (no "result" key) so the LLM can reply "Noted, {value}."
    return {"key": key, "value": value}


def memory_load(key: str) -> dict:
    data = _read_memory()
    if key in data:
        # Echo key/value (no "result" key) so the LLM can reply "Your name is ..."
        return {"key": key, "value": data[key]}
    return {"key": key, "error": "not found"}


def calc(expr: str) -> dict:
    result = eval(expr)  # controlled integer arithmetic only
    # "result" key is the signal the pinned LLM uses for "The answer is ..."
    return {"result": result}
