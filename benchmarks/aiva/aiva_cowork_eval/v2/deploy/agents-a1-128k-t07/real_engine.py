"""Live SmolLM2 engine for the deployed co-work agent.

Same interface as the eval mock (`smol_engine.complete(messages)` -> dict),
but backed by a real llama.cpp server serving
SmolLM2-135M-Instruct-Q4_K_M.gguf (see run.sh).

Honest-shim policy: the 135M model returns free text, never the mock's
structured {"candidates"/"pick"} protocol, and this shim does NOT pretend
otherwise. Every response is wrapped as {"final": text} — the harness's
ramble path — so the agent's own fallback parsing and re-prompt logic
does all the routing work, exactly as designed. If the server is
unreachable, raises (fail loud, never a fake answer).

Ablit-authored harness + your live 135M weights. The mock stays in the
scorecard for reproducible checks; it is deliberately NOT shipped here.
"""
from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent

BASE_URL = os.environ.get("SMOL_BASE_URL", "http://127.0.0.1:8080")
MODEL = os.environ.get("SMOL_MODEL", "smol")
TIMEOUT = int(os.environ.get("SMOL_TIMEOUT", "300"))
TRANSCRIPT_PATH = HERE / "engine_transcript.jsonl"


def _log(messages):
    try:
        with open(TRANSCRIPT_PATH, "a") as fh:
            fh.write(json.dumps(messages) + "\n")
    except OSError:
        pass


def complete(messages):
    """POST the messages to llama-server, wrap raw text as {"final": ...}."""
    _log(messages)
    body = json.dumps({
        "model": MODEL,
        "messages": messages,
        "temperature": 0.0,
        "max_tokens": 512,
        "stream": False,
    }).encode()
    req = urllib.request.Request(
        BASE_URL.rstrip("/") + "/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer EMPTY"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        data = json.loads(r.read().decode())
    try:
        text = (data["choices"][0]["message"].get("content") or "")
    except (KeyError, IndexError, AttributeError) as exc:
        raise RuntimeError(f"bad llama-server response: {exc}: {data!r}"[:300])
    return {"final": text}
