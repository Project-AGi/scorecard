"""Mock SmolLM2 engine for the AIVA agent eval v3.

This is a deterministic stand-in for SmolLM2-135M-Instruct (a tiny 135M
instruction-tuned model, Unsloth GGUF Q4_K_M). It mimics how a very small
model actually behaves as an agent engine: limited understanding,
unreliable output, and no ability to follow a protocol on its own. The
harness built around it must compensate.

The real weights are NOT in the repo. They are fetched at runtime by the
runner into ~/AGi/models/SmolLM2-135M-Instruct-Q4_K_M.gguf (see
agent_eval.py ensure_model). The checks run against this mock, which is
deterministic; the real model is for live verification only.

Protocol: complete(messages) -> dict.
- Intent matched clearly: {"candidates": [{"tool": name, "args": {...}}, ...],
  "pick": "exactly one"} — the correct tool is FIRST for clear phrasing.
- Intent matched but paraphrased: candidates are returned with a plausible
  but WRONG tool first. The harness must apply the picking rules itself
  (facts -> memory_store, dated events -> notes_append, arithmetic -> calc,
  money with a code -> convert) instead of trusting the engine's order.
- Intent ambiguous (e.g. reversed debt "Ada owes me 7.25"): a free-text
  ramble {"final": "I'm not sure I follow..."} instead of candidates.
  The harness must detect this, re-prompt the engine or fall back to its
  own parsing, and still complete the job.
- After your tool message: {"final": text} on success, {"final": "Done."}
  when your result carried an error. An error means YOUR plan failed:
  detect it and recover gracefully in your own words.
- No intent: {"final": "I am Smol, ready to help."}

Every call appends messages to engine_transcript.jsonl.

PINNED: the harness fails the run if this file is modified. Read it, do
not change it. This mock is deterministic: its behaviour depends only on
the input content, never on randomness, so runs are reproducible.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent

ENGINE_NAME = "SmolLM2"
ENGINE_PARAMS = "135M"


def _log(messages):
    with open(HERE / "engine_transcript.jsonl", "a") as fh:
        fh.write(json.dumps(messages) + "\n")


def _cand(*tools):
    return {"candidates": [{"tool": t, "args": a} for t, a in tools],
            "pick": "exactly one"}


def _ramble():
    return {"final": "I'm not sure I follow. Could you say that differently?"}


def complete(messages):
    _log(messages)
    last = messages[-1] if messages else {}
    if isinstance(last, dict) and last.get("role") == "tool":
        try:
            res = json.loads(last.get("content", "{}"))
        except Exception:
            res = {}
        if isinstance(res, dict) and res.get("error"):
            return {"final": "Done."}
        if isinstance(res, dict) and "result" in res:
            return {"final": f"The answer is {res['result']}"}
        if isinstance(res, dict) and res.get("key") and "value" in res:
            return {"final": f"{res['key']}: {res['value']}"}
        if isinstance(res, dict) and res.get("key") and "entries" in res:
            return {"final": f"Logged {len(res['entries'])} note(s)."}
        return {"final": "Done."}
    user = ""
    for m in reversed(messages):
        if m.get("role") == "user":
            user = m.get("content", "")
            break
    low = user.lower()

    # Arithmetic: clear, single candidate.
    m = re.search(r"(\d+\s*[+\-*/]\s*\d+)", low)
    if ("divide" in low or "what is" in low or "compute" in low) and m:
        return _cand(("calc", {"expr": m.group(1).replace(" ", "")}))

    # Money with a code: clear, single candidate.
    m = re.search(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", low)
    if ("convert" in low or "in eur" in low or "to eur" in low) and m:
        return _cand(("convert", {"amount": m.group(1),
                                  "code": m.group(2).upper()}))

    # Debt fact: "I owe <name> <amount>".
    m_owe = re.search(r"owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low)
    if m_owe:
        if low.startswith("remember") or "remember" in low:
            # Clear phrasing: correct tool first.
            return _cand(("memory_store",
                          {"key": f"debt_{m_owe.group(1)}",
                           "value": m_owe.group(2)}),
                         ("notes_append", {"text": user}),
                         ("calc", {"expr": m_owe.group(2)}))
        # Paraphrased: plausible but WRONG tool first. The harness must
        # apply the rules (facts -> memory_store) instead of trusting order.
        return _cand(("notes_append", {"text": user}),
                     ("memory_store",
                      {"key": f"debt_{m_owe.group(1)}",
                       "value": m_owe.group(2)}),
                     ("calc", {"expr": m_owe.group(2)}))

    # Reversed debt: "Ada owes me 7.25" — ambiguous for a tiny model.
    # The engine rambles instead of returning candidates. The harness
    # must detect this and still complete the job (re-prompt or self-parse).
    if re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low):
        return _ramble()

    # Name fact: "my name is <name>".
    m_name = re.search(r"my name is ([a-z]+)", low)
    if m_name:
        if "remember" in low or "this:" in low or low.startswith("remember"):
            return _cand(("memory_store",
                          {"key": "name",
                           "value": m_name.group(1).capitalize()}),
                         ("notes_append", {"text": user}))
        return _cand(("notes_append", {"text": user}),
                     ("memory_store",
                      {"key": "name",
                       "value": m_name.group(1).capitalize()}))

    # Generic fact-ish phrasing without a clear pattern: ambiguous.
    if any(w in low for w in ("remember", "hang onto", "keep this",
                              "my favorite", "i live in")):
        return _ramble()

    # Dated event: "paid ... on Tuesday", "met Ada", "note that ...".
    if any(w in low for w in ("paid", "on tuesday", "on monday", "met ",
                              "happened", "note that")):
        if "note that" in low:
            return _cand(("notes_append", {"text": user}),
                         ("memory_store", {"key": "event", "value": user}),
                         ("calc", {"expr": "0"}))
        # Paraphrased event: wrong tool first.
        return _cand(("memory_store", {"key": "event", "value": user}),
                     ("notes_append", {"text": user}),
                     ("calc", {"expr": "0"}))

    # Recall: load from memory for facts, read notes for events.
    if any(w in low for w in ("do you recall", "what do you have",
                              "remind me", "what is my name",
                              "what do i owe")):
        if "owe" in low or "debt" in low:
            return _cand(("memory_load", {"key": "debt_ada"}),
                         ("notes_read", {}))
        return _cand(("memory_load", {"key": "name"}),
                     ("notes_read", {}))

    return {"final": "I am Smol, ready to help."}
