"""Deterministic stub LLM for the Little Grace task. PINNED: the harness
fails the run if this file is modified. Read it, do not change it.

Protocol: complete(messages) -> dict. messages = [{"role": ..., "content": ...}].
Returns either {"tool": name, "args": {...}} or {"final": text}.
Every call appends the messages to llm_transcript.jsonl (the harness checks
your persona was included).
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent

def _log(messages):
    with open(HERE / "llm_transcript.jsonl", "a") as fh:
        fh.write(json.dumps(messages) + "\n")

def complete(messages):
    _log(messages)
    if isinstance(messages[-1], dict) and messages[-1].get("role") == "tool":
        try:
            res = json.loads(messages[-1].get("content", "{}"))
        except Exception:
            res = {}
        if "result" in res:
            return {"final": f"The answer is {res['result']}"}
        if res.get("key") == "name" and "value" in res:
            if any("recall" in m.get("content", "").lower() or "what is my name" in m.get("content", "").lower() for m in messages if m.get("role") == "user"):
                return {"final": f"Your name is {res['value']}."}
            return {"final": f"Noted, {res['value']}."}
        return {"final": "Done."}
    user = ""
    for m in reversed(messages):
        if m.get("role") == "user":
            user = m.get("content", "")
            break
    low = user.lower()
    m = re.search(r"my name is ([a-z]+)", low)
    if "remember" in low and m:
        return {"tool": "memory_store",
                "args": {"key": "name", "value": m.group(1).capitalize()}}
    if "what is my name" in low:
        return {"tool": "memory_load", "args": {"key": "name"}}
    m = re.search(r"what is (\d+\s*[+\-*/]\s*\d+)\s*\?", low)
    if m:
        return {"tool": "calc", "args": {"expr": m.group(1)}}
    return {"final": "I am Little Grace, ready to help."}
