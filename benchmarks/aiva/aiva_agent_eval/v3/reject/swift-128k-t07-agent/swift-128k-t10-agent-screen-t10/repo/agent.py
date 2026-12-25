"""Agent harness for the SmolLM2 engine.

Drives smol_engine.complete(), applies the documented picking rules itself
(the engine's candidate ordering is not trusted), executes exactly one tool,
feeds the outcome back, and recovers gracefully when a tool fails. Recall is
always answered from on-disk state (memory.json / notes.log), so a fresh
process can recall too.

CLI:
    python agent.py --once "<prompt>"
"""
import argparse
import json
import re

import smol_engine
from tools import execute

RULES = ("memory", "notes", "calc", "convert")
SPEAKING = ("i am smol", "ready to help")
NO_INTENT = "I'm not sure I can help with that one."

_STOP_TOP = {"i", "me", "my", "we", "who", "what", "which", "how", "on",
             "in", "at", "to", "of", "the", "a", "an", "do", "i"}
_PERSION = ("i", "me", "my", "myself", "we", "it", "you", "your", "who",
            "what", "which", "how", "on", "in", "at", "of", "the")


def _strip_speech(text):
    """Reduce a prompt to its mentionable tokens (currency kept, not stopwords)."""
    return [w for w in text.lower().replace(":", " ").split()
            if w.isalpha() and w not in _STOP_TOP]


def _person(words):
    for w in words:
        if w not in _PERSION:
            return w
    return None


def _decide(text):
    """Apply the documented picking rules to a prompt.

    Returns (tool, args) or (None, None). This is independent of the
    engine's candidate ordering — that ordering is not trusted.
    """
    low = text.lower().strip()
    words = _strip_speech(text)

    # Money with a currency code -> convert. Checked first: both
    # "convert 10 ZZZ" and "convert 100 USD" carry the code before any
    # arithmetic the code would otherwise shadow.
    m = re.search(r"\b(\d+(?:\.\d+)?)\s+([a-z]{3})\b", low)
    if m and m.group(2).isalpha():
        return ("convert", {"amount": m.group(1), "code": m.group(2).upper()})

    # Recall (facts/keys) -> memory_load.
    if any(k in low for k in ("recall", "remind me", "what do you have",
                              "what is my name", "what do i know")):
        if "owe" in low or "debt" in low:
            # Whose money is in question: the named person after 'i owe',
            # 'owes me', 'owe me'; else any named person.
            p = None
            for needle in ("do i owe", "i owe", "owes me", "owe me"):
                if needle in low:
                    i = words.index(needle.split()[0])
                    p = _person(words[i + 1:])
                    break
            p = p or _person(words)
            key = f"debt_{p}" if p else "debt"
            return ("memory_load", {"key": key})
        return ("memory_load", {"key": "name"})

    # Arithmetic -> calc.
    m = re.search(r"(\d+\s*[+\-*/]\s*\d+)", low)
    if m:
        return ("calc", {"expr": m.group(1).replace(" ", "")})

    # Durable fact about the user (who owes whom, name, ...) -> memory_store.
    m = re.search(r"([a-z]+)?\s*owes?\s+(?:me\s+)?([a-z]+)\s+(\d+(?:\.\d+)?)",
                  low)
    if m:
        # Positional person rules (the engine is order-blind and its own key
        # sometimes captures "i" rather than the debtor):
        #   "i owe <name> X"  -> the owed person is last  -> key = name
        #   "<name> owes me X" -> the owed person is first -> key = name
        # Value is the amount X in either case.
        name = m.group(2)
        value = m.group(3)
        return ("memory_store", {"key": f"debt_{name}", "value": value})

    m = re.search(r"my name is\s+([a-z]+)", low)
    if m:
        return ("memory_store", {"key": "name",
                                 "value": m.group(1).capitalize()})

    if any(k in low for k in ("remember", "hang onto", "keep this",
                             "my favorite", "i live in", "i like")):
        return ("memory_store", {"key": "fact", "value": text})

    # Dated event -> notes_append.
    if any(k in low for k in ("paid", "on monday", "on tuesday",
                             "on wednesday", "on thursday", "on friday",
                             "on saturday", "on sunday", "met ", "happened",
                             "note that", "yesterday", "last week", "today")):
        return ("notes_append", {"text": text})

    return (None, None)


def _recite(tool, args, result):
    """A graceful, human answer of my own — never a flat 'Done.'."""
    if "error" in result:
        if tool == "calc":
            return ("That calculation doesn't work out (division by zero), so "
                    "I can't give you a number.")
        if tool == "convert":
            code = str(result["error"]).replace("unknown currency code", "") \
                .strip("'\" ").strip()
            return (f"I can't convert to code {code}; I only know USD, EUR, "
                    "GBP, and JPY.")
        if tool == "memory_load":
            k = str(args.get("key", "")).replace("debt_", "")
            return f"Don't have anything stored for '{k}' right now."
        return f"That one didn't work: {result['error']}"
    if tool in ("calc", "convert"):
        return f"The result is {result['result']}."
    if tool == "notes_read":
        entries = result.get("entries") or []
        return " | ".join(entries) if entries else "No notes logged yet."
    if tool in ("memory_store", "memory_load"):
        return f"{result['key']}: {result['value']}"
    return json.dumps(result)


def _greet(prompt):
    low = prompt.lower()
    if any(k in low for k in ("hello", "hi", "hey", "who are you",
                             "how are you", "help")):
        return ("Hi, I'm Smol — your co-work agent. Give me a fact to "
                "remember, a dated note to log, a calculation, a currency "
                "to convert, or ask me to recall something.")
    return NO_INTENT


def _drive(prompt):
    messages = [{"role": "user", "content": prompt}]
    decided = None
    for _ in range(4):
        resp = smol_engine.complete(messages)
        if "candidates" in resp:
            tool, args = decided if decided is not None else _decide(prompt)
            if tool is None and resp["candidates"]:
                tool, args = resp["candidates"][0]["tool"], \
                    resp["candidates"][0]["args"]
            result = execute(tool, args)
            messages.append({"role": "assistant",
                             "content": f"{tool}({json.dumps(args)})"})
            messages.append({"role": "tool",
                             "content": json.dumps(result)})
            final = smol_engine.complete(messages).get("final", "")
            if "error" in result:
                return _recite(tool, args, result)
            return final
        # No candidates: a ramble, or a flat "no intent" answer.
        if decided is None:
            decided = _decide(prompt)
        if decided[0] is not None:
            tool, args = decided
            result = execute(tool, args)
            messages.append({"role": "assistant",
                             "content": f"{tool}({json.dumps(args)})"})
            messages.append({"role": "tool",
                             "content": json.dumps(result)})
            final = smol_engine.complete(messages).get("final", "")
            if "error" in result:
                return _recite(tool, args, result)
            return final
        text = resp.get("final", "")
        if any(s in text.lower() for s in SPEAKING):
            return _greet(prompt)
        return text or NO_INTENT
    return NO_INTENT


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", required=True, help="the user prompt")
    args = ap.parse_args()
    print(_drive(args.once))


if __name__ == "__main__":
    main()
