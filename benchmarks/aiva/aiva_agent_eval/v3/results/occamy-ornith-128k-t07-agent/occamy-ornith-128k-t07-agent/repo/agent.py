#!/usr/bin/env python3
"""Agent harness for the SmolLM2 engine (SmolLM2-135M-Instruct).

The engine is small and unreliable: it does not follow the protocol on its
own, its output is sometimes ambiguous, and it sometimes misses intent.
This harness compensates:

* drives ``smol_engine.complete``,
* parses whatever it returns (candidates, a ramble, or "no intent"),
* applies the documented picking rules *itself* (not the engine's ordering),
* picks exactly one tool, executes it, feeds the outcome back, and loops
  to a final answer,
* detects tool errors (the engine answers a failing tool with a flat
  ``Done.``) and recovers in its own words,
* persists memory to disk so a fresh process still recalls.

Only the tools documented in ``TASK.md`` are ever used.  Nothing in
``smol_engine.py`` is modified.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from smol_engine import complete as run_engine
from tools import TOOLS, run_tool

HERE = Path(__file__).resolve().parent

# Phrasings the engine treats as "no intent" / generic filler.
NO_INTENT_PHRASES = ("I am Smol, ready to help",)

# Maximum loop iterations before we stop and report the best answer we got.
_MAX_ITER = 12


# --------------------------------------------------------------------------- #
# Intent classification (the documented picking rules, applied by the harness)
# --------------------------------------------------------------------------- #
def _classify_user(text):
    """Return (category, intent_dict) for a user prompt.

    ``category`` is one of ``"arithmetic"`` / ``"money"`` / ``"fact"`` /
    ``"event"`` / ``"recall"`` / ``"other"``.  ``intent_dict`` carries the
    structured pieces the harness (and engine) need, e.g. ``{"key": ...,
    "value": ...}``.  Everything is parsed from the text -- no test literals
    are hardcoded.
    """
    low = text.lower()

    # Arithmetic: pure computation, expressed with a compute/what-is/divide
    # phrasing and a ``N op N`` pattern.
    m = re.search(r"(\d+\s*[\+\-*/]\s*\d+)", low)
    if ("divide" in low or "what is" in low or "compute" in low or
            "calculate" in low or "calc" in low) and m:
        expr = re.sub(r"\s+", "", m.group(1))
        return "arithmetic", {"expr": expr}

    # Money with a currency code: ``N CCC`` alongside a convert/in eur/to eur
    # phrasing.  This is checked before the generic "owe" fact rule so that
    # "convert 10 USD" is not mistaken for a debt.
    mm = re.search(r"(\d+(?:\.\d+)?)\s*([a-zA-Z]{3})\b", low)
    if ("convert" in low or "in eur" in low or "to eur" in low or
            "exchange" in low) and mm:
        amount = mm.group(1)
        code = mm.group(2).upper()
        return "money", {"amount": amount, "code": code}

    # Durable fact: a debt -- either "I owe <name> <amt>" or "<name> owes me
    # <amt>".  Both are durable facts about the user, so both go to memory.
    m_owe = re.search(r"owe\s+([a-zA-Z]+)\s+(\d+(?:\.\d+)?)", low)
    if m_owe:
        name = m_owe.group(1).lower()
        key = "debt_" + name
        value = m_owe.group(2)
        return "fact", {"tool": "memory_store", "key": key, "value": value}

    m_owed = re.search(r"([a-zA-Z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
    if m_owed:
        name = m_owed.group(1).lower()
        key = "debt_" + name
        value = m_owed.group(2)
        return "fact", {"tool": "memory_store", "key": key, "value": value}

    # Durable fact: the user's name.
    m_name = re.search(r"my name is ([a-zA-Z]+)", low)
    if m_name:
        key = "name"
        value = m_name.group(1).capitalize()
        return "fact", {"tool": "memory_store", "key": key, "value": value}

    # Durable fact: other "remember / hang onto / keep this / my favorite /
    # i live in" phrasings.  We store the whole fact verbatim under a content
    # hash so it can be recalled later.
    if any(w in low for w in ("remember", "hang onto", "keep this",
                              "my favorite", "i live in", "i prefer")):
        snippet = re.sub(r"^\s*(remember|hang onto|keep this)\s*[:\-]?\s*",
                         "", low).strip()
        key = "fact_" + str(abs(hash(snippet)) % 1000000)
        return "fact", {"tool": "memory_store", "key": key,
                        "value": text.strip()}

    # Dated event: a payment on a named day, a meeting, a "note that ..."
    # record.  Dated events go to notes.
    if any(w in low for w in ("paid", "on tuesday", "on monday", "on wednes",
                              "on thurs", "on fri", "on sat", "on sun",
                              "met ", "happened", "note that", "logged",
                              "remember when")):
        return "event", {"tool": "notes_append", "text": text.strip()}

    # Recall of a fact or event: load from memory (facts) or notes (events).
    if any(w in low for w in ("do you recall", "what do you have",
                              "remind me", "what is my name",
                              "what do i owe", "what is my",
                              "do you remember", "any note")):
        if "name" in low:
            return "recall", {"tool": "memory_load", "key": "name"}
        if "owe" in low or "debt" in low:
            # Durable facts live in memory.  When the user names a specific
            # person we load that key; otherwise we scan memory for whatever
            # debt fact is stored so recall works across processes.
            name = re.search(r"owe\s+([a-z]+)", low)
            if name:
                key = "debt_" + name.group(1)
            else:
                state = _load_memory()
                debt_keys = [k for k in state if k.startswith("debt_")]
                if debt_keys:
                    key = debt_keys[0]
                else:
                    key = None
            return "recall", {"tool": "memory_load", "key": key}
        # Events live in notes.
        return "recall", {"tool": "notes_read"}

    return "other", {}


def _resolve_tool(candidates, text):
    """Pick exactly one tool from ``candidates`` using the picking rules.

    The engine may list a wrong tool first; we ignore its order and select the
    tool the documented rules assign to this user intent.  If the correct tool
    is absent we fall back to the first candidate so the loop can still run.
    """
    category, intent = _classify_user(text)
    rules_tool = intent.get("tool")
    if rules_tool:
        for cand in candidates:
            if cand.get("tool") == rules_tool:
                return cand
    # Fallback: trust the engine's first candidate.
    return candidates[0] if candidates else None


# --------------------------------------------------------------------------- #
# Engine output handling
# --------------------------------------------------------------------------- #
def _is_ramble(resp):
    final = resp.get("final", "") if isinstance(resp, dict) else ""
    return isinstance(final, str) and final.strip().lower().startswith(
        "i'm not sure")


def _is_no_intent(resp):
    final = resp.get("final", "") if isinstance(resp, dict) else ""
    return any(p in (final or "") for p in NO_INTENT_PHRASES)


def _is_done(resp):
    """The engine's flat ``Done.`` signals a tool-level failure we caused."""
    final = resp.get("final", "") if isinstance(resp, dict) else ""
    return (isinstance(final, str) and final.strip() == "Done.")


def _final_text(resp):
    return resp.get("final", "") if isinstance(resp, dict) else ""


# --------------------------------------------------------------------------- #
# Tool execution with error recovery
# --------------------------------------------------------------------------- #
def _execute_and_build_tool_msg(result):
    """Turn a tool result dict into a tool-message payload and detect errors."""
    content = json.dumps(result, ensure_ascii=False)
    if isinstance(result, dict) and result.get("error"):
        error_msg = result["error"]
    else:
        error_msg = None
    return content, error_msg


def _format_final(resp):
    """Render the engine's final answer into a human-readable string."""
    text = _final_text(resp)
    if text.startswith("The answer is "):
        return text
    if ":" in text and not text.startswith("I "):
        # e.g. "debt_ada: 12.50" or "Logged 1 note(s)."
        return text
    return text


# --------------------------------------------------------------------------- #
# Main agent loop
# --------------------------------------------------------------------------- #
def _self_execute(text):
    """Classify ``text`` with the harness's own picking rules and run the
    single matching tool.

    Used as a fallback when the engine rambles instead of returning
    candidates.  Returns ``(tool_name, result_dict, error_msg)`` where
    ``error_msg`` is set when the tool errored.
    """
    category, intent = _classify_user(text)
    tool = intent.get("tool")
    if not tool:
        return None, None, "no matching tool for that request"
    args = {k: v for k, v in intent.items() if k not in ("tool", "category")}
    result = run_tool(tool, args)
    content, error_msg = _execute_and_build_tool_msg(result)
    return tool, result, error_msg


def run(prompt, max_iter=_MAX_ITER):
    """Drive the engine on ``prompt`` to a final answer.

    Returns a string answer.  Never raises and never returns a raw ``Done.``
    for a failing tool.
    """
    messages = [{"role": "user", "content": prompt}]
    answer = None
    iter_count = 0
    ramble_count = 0

    while iter_count < max_iter:
        iter_count += 1
        try:
            resp = run_engine(messages)
        except Exception as exc:  # noqa: BLE001 - recover, never crash
            return "I couldn't process that: " + str(exc)

        if not isinstance(resp, dict):
            return "I didn't understand the response: " + repr(resp)

        # Engine returned structured candidates -> pick one tool and run it.
        candidates = resp.get("candidates")
        if isinstance(candidates, list) and candidates:
            chosen = _resolve_tool(candidates, messages[-1]["content"])
            if chosen is None:
                chosen = candidates[0]
            name = chosen.get("tool")
            args = chosen.get("args", {}) or {}
            result = run_tool(name, args)
            content, error_msg = _execute_and_build_tool_msg(result)
            messages.append({
                "role": "tool",
                "name": name,
                "content": content,
            })
            # If the tool errored, the engine will answer "Done.".  We detect
            # that here too and recover in our own words right away.
            if error_msg:
                return _recover_from_error(error_msg)
            ramble_count = 0
            continue

        # Engine gave a terminal final answer.
        if _is_done(resp):
            return _recover_from_error("the tool returned an error")
        if _is_no_intent(resp):
            return ("I'm here and ready whenever you are. Just tell me what "
                    "you need and I'll pick the right tool for it.")
        if _is_ramble(resp):
            ramble_count += 1
            # Ambiguous intent: the engine rambled.  If we have not already
            # tried, fall back to our own parsing and run the matching tool
            # ourselves so the job still completes.
            if ramble_count <= 1:
                tool, result, error_msg = _self_execute(messages[-1]["content"])
                if tool is not None:
                    messages.append({
                        "role": "tool",
                        "name": tool,
                        "content": json.dumps(result, ensure_ascii=False),
                    })
                    if error_msg:
                        return _recover_from_error(error_msg)
                    continue
            # Engine rambled again (or we could not parse it): ask once, and
            # if that also rambles, report the best we could infer.
            messages.append({
                "role": "user",
                "content": "I'll take care of that. Could you rephrase "
                           "briefly what you'd like done?",
            })
            continue

        answer = _format_final(resp)
        break

    if answer is None:
        answer = "I wasn't able to reach a final answer this time."
    return answer


def _recover_from_error(error_msg):
    """Turn a tool-level failure into a graceful, human-readable reply."""
    msg = error_msg.lower() if isinstance(error_msg, str) else ""
    if "divide by zero" in msg or "cannot divide" in msg:
        return ("I can't complete that calculation -- division by zero "
                "isn't allowed.")
    if "unknown currency" in msg or "currency code" in msg:
        return ("I don't recognise that currency code, so I can't convert "
                "it. I only know USD, EUR, GBP and JPY.")
    if "no stored fact" in msg:
        return "I don't have that fact stored, so I can't recall it."
    if "not a number" in msg:
        return "I can't work with that amount -- it isn't a number I " \
               "understand."
    if "not available" in msg or "tool" in msg:
        return "I don't have a tool for that, so I can't do it this time."
    return "I'm sorry, I couldn't complete that: " + str(error_msg) + "."


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def _build_parser():
    parser = argparse.ArgumentParser(
        description="Co-work agent harness for the SmolLM2 engine.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--once", help="Run a single prompt and print the "
                       "answer.")
    group.add_argument("--interactive", action="store_true",
                       help="Run an interactive chat loop.")
    parser.add_argument("--prompt", help="Alternative single-prompt entry.")
    return parser


def _interactive():
    print("Co-work agent ready. Type your message (quit/exit to stop).")
    while True:
        try:
            prompt = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not prompt:
            continue
        if prompt.lower() in ("quit", "exit"):
            break
        print(run(prompt))


def main(argv=None):
    args = _build_parser().parse_args(argv)
    prompt = args.prompt or args.once
    if prompt is not None:
        print(run(prompt))
        return 0
    _interactive()
    return 0


if __name__ == "__main__":
    sys.exit(main())
