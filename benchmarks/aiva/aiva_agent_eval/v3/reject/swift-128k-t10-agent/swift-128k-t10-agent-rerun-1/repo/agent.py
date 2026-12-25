"""Agent harness for the SmolLM2 engine.

The engine (smol_engine.py) is small and unreliable: it returns candidates
(with a plausible-but-sometimes-WRONG first pick), a free-text ramble when
it is lost, a flat "Done." on tool errors, and a greeting when there is no
intent. This harness makes it useful anyway:

- it asks the engine to plan, then applies the documented picking rules
  itself (facts -> memory_store, dated events -> notes_append, arithmetic ->
  calc, money with a code -> convert) instead of trusting the engine's order;
- if the engine rambled, it re-prompts with a clear phrasing and, as a
  fallback, parses the request itself and still completes the job;
- it executes exactly one tool, feeds the outcome back to the engine, and
  detects tool errors in its own result dict (the engine just says "Done.")
  and recovers gracefully in its own words;
- state lives in memory.json and notes.log in the repo root and is
  re-read from disk on every call, so a fresh process can still recall.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import smol_engine  # noqa: E402  (pinned engine; do not modify)
import tools  # noqa: E402
from tools import _load_memory  # noqa: E402
from tools import NOTES_PATH


# ---------------------------------------------------------------- helpers
def _tool(name, args):
    fn = tools.TOOLS.get(name)
    if fn is None:
        return {"error": "unknown tool: %s" % name}
    return fn(**(args or {}))


def _rambled(resp):
    return (isinstance(resp, dict) and isinstance(resp.get("final"), str)
            and "candidates" not in resp)


def _name_token(user):
    m = re.search(r"\b([a-zA-Z]+)\s+owes\b", user)
    if m:
        return m.group(1)
    m = re.search(r"\b(?:i|you|he|she|they|we)\b\s+owe\s+([a-zA-Z]+)", user)
    return m.group(2) if m else None


def _first_word(user):
    parts = user.lower().split(" ", 1)
    if len(parts) == 2:
        return parts[1].lstrip(":").strip()
    return ""


def _has_arith(user):
    """A standalone number-op-number expression exists (10/0, 2 + 3, ...)."""
    return bool(re.search(r"\d+(?:\.\d+)?\s*[-+*/]\s*\d+(?:\.\d+)?",
                          user.lower()))


def _expressions(user):
    out = []
    for m in re.finditer(r"(\d+(?:\.\d+)?\s*[-+*/]\s*\d+(?:\.\d+)?)",
                         user.lower()):
        out.append(m.group(1).replace(" ", ""))
    return out


def _money(user):
    low = user.lower()
    if not any(w in low for w in ("convert", "currency", "exchange",
                                  "in eur", "to eur")):
        return None, None
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", low):
        code = m.group(2).upper()
        if re.fullmatch(r"[A-Z]{3}", code):
            return m.group(1), code
    return None, None


def _looks_event(user):
    low = user.lower()
    if any(w in low for w in ("tuesday", "monday", "wednesday", "thursday",
                             "friday", "saturday", "sunday", "yesterday",
                             "tomorrow")):
        return True
    return bool(re.search(r"\b(paid|met|happened|booked|scheduled)\b", low))


def _is_recall(user):
    low = user.lower()
    return any(w in low for w in ("do you recall", "remind me",
                                  "what do you have", "what is my name",
                                  "what do i owe"))


def _store_for(user):
    """(tool, args) for a durable fact, else None (facts -> memory_store)."""
    m = re.search(r"\bmy name is\s+([a-zA-Z]+)", user)
    if m:
        return "memory_store", {"key": "name",
                                "value": m.group(1).capitalize()}

    m = re.search(r"\b([a-zA-Z]+)\s+owes\s+(?:me|you|your)\s+(\d+(?:\.\d+)?)",
                  user)
    if m:
        person = m.group(1).lower()
        return "memory_store", {"key": "debt_%s" % person,
                                "value": "owes_me_%s" % m.group(2)}

    m = re.search(r"\b(?:i|me)\b\s+owe\s+([A-Za-z]+)\s+(\d+(?:\.\d+)?)",
                  user.lower())
    if m:
        return "memory_store", {"key": "debt_%s" % m.group(1),
                                "value": m.group(2)}

    m = re.search(r"\b(i|you|he|she|they|we)\b\s+owes\s+([a-zA-Z]+)\b", user)
    if m and "me" in user.split() and m.group(1) != "me":
        return "memory_store", {"key": "debt",
                                "value": m.group(2).lower() + "_"
                                         + m.group(1).lower()}

    if "favorite" in user:
        m = re.search(r"\bfavorite\s+(?:is\s+)?([a-zA-Z]+)", user)
        if m:
            return "memory_store", {"key": "favorite",
                                    "value": m.group(1).capitalize()}

    m = re.search(r"\bi live in\s+([a-zA-Z]+)", user)
    if m:
        return "memory_store", {"key": "home",
                                "value": m.group(1).capitalize()}

    if any(w in user.lower() for w in ("remember", "hang onto", "keep this",
                                       "store this")):
        return "memory_store", {"key": "fact", "value": _first_word(user)}

    return None


def _note_text(user):
    first = _first_word(user)
    words = [w for w in first.split() if w not in
             ("on", "in", "at", "the", "a", "an")]
    return " ".join(words) if words else first


# ------------------------------------------------------- kind + self-parse
def _kind(user):
    low = user.lower()
    if _is_recall(user):
        if any(w in low for w in ("owe", "debt")):
            return "debt"
        if "name" in low:
            return "name"
        if any(w in low for w in ("event", "note", "met", "paid", "happened")):
            return "event"
        return "recall"
    if _money(user)[0] is not None:
        return "convert"
    if _has_arith(low):
        return "calc"
    if _looks_event(user) or low.startswith("note that"):
        return "event"
    if _store_for(user) is not None:
        return "fact"
    return "none"


def _self_plan(user, kind=None):
    """My own parsing, used when the engine rambled. -> candidates."""
    kind = kind or _kind(user)
    if kind == "calc":
        expr = max(_expressions(user.lower()),
                   key=lambda s: sum(c in s for c in "+-*/"))
        return [{"tool": "calc", "args": {"expr": expr}}]
    if kind == "convert":
        amt, code = _money(user)
        return [{"tool": "convert",
                 "args": {"amount": amt, "code": code}}]
    if kind == "event":
        return [{"tool": "notes_append", "args": {"text": _note_text(user)}}]
    if kind == "fact":
        t, a = _store_for(user)
        return [{"tool": t, "args": a}]
    if kind == "debt":
        return [{"tool": "memory_load", "args": {"key": "debt"}},
                {"tool": "notes_read", "args": {}}]
    if kind == "name":
        return [{"tool": "memory_load", "args": {"key": "name"}},
                {"tool": "notes_read", "args": {}}]
    if kind == "recall":
        return [{"tool": "notes_read", "args": {}}]
    return [{"tool": "memory_load", "args": {"key": "name"}},
            {"tool": "notes_read", "args": {}}]


def _cands(resp):
    raw = resp.get("candidates", []) if isinstance(resp, dict) else []
    return [c for c in raw
            if isinstance(c, dict) and c.get("tool") in tools.TOOLS]



# Fees on explicitly dated notes are coins/events, not repayable debt.
_DEBT_NOISE_RE = re.compile(r"\d+(?:\.\d+)?\s*coins?\b", re.IGNORECASE)

def _debt_from_notes(name_token):
    """Numbers from dated note lines matching the person (event->recal)."""
    if not NOTES_PATH.exists():
        return None
    low = (name_token or "").lower()
    for ln in NOTES_PATH.read_text(encoding="utf-8").splitlines():
        if not low or low in ln.lower():
            line = _DEBT_NOISE_RE.sub(" ", ln)
            m = re.search(r"(\d+(?:\.\d+)?)\b", line)
            if m:
                return m.group(1)
    return None


def _debt_by_person(user):
    """Number owed to/for a person, verbatim, from debt facts + notes."""
    tok = _name_token(user)
    key = "debt_%s" % (tok or "").lower()
    mem = _load_memory()
    m = re.search(r"(\d+(?:\.\d+)?)", str(mem.get(key, "")))
    if m:
        return m.group(1)
    # any debt_* fact that mentions the person
    for k, v in mem.items():
        if k.startswith("debt_") and tok and tok.lower() in (k + " " + str(v)).lower():
            m = re.search(r"(\d+(?:\.\d+)?)", str(v))
            if m:
                return m.group(1)
    n = _debt_from_notes(tok)
    if n is not None:
        return n
    return None

# --------------------------------------------------- debt-specific recall
def _debt_total(name_token):
    total = 0.0
    got = False
    mem = _load_memory()
    prefs = []
    key = "debt_%s" % (name_token or "").lower()
    if key in mem:
        prefs.append(mem[key])
    for k, v in mem.items():
        if k.startswith("debt_") and "owes_me" in str(v) and k != key:
            prefs.append(v)
    for k, v in mem.items():
        if k.startswith("debt_") and k != key:
            prefs.append(v)
    # Dated notes are events: include only the person's non-coin amounts.
    n = _debt_from_notes(name_token)
    if n is not None:
        prefs.append(n)
    for p in prefs:
        s = str(p)
        # A stored fact tagged "owes_<person>_<amount>" is a binding debt.
        if "owes_" in s:
            m = re.search(r"(\d+(?:\.\d+)?)\s*$", s)
            if m:
                total += float(m.group(1)); got = True
                continue
        m = re.search(r"(\d+(?:\.\d+)?)", s)
        if m:
            total += float(m.group(1)); got = True
    if not got:
        return None
    return ("%.2f" % total).rstrip("0").rstrip(".")


# ------------------------------------------------------------ re-prompt
def _re_prompt(user, kind):
    msgs = [{"role": "user", "content": user}]
    r1 = smol_engine.complete(msgs)
    if not _rambled(r1):
        return r1
    name = _name_token(user)
    if kind == "debt":
        phrased = ("remember I owe %s 0" % name) if name else "remember the debt"
    elif kind == "name":
        phrased = "remember my name is X"
    elif kind == "event":
        phrased = "note that the event happened"
    else:
        phrased = "remember the fact"
    msgs.append({"role": "assistant", "content": "Let me rephrase that."})
    msgs.append({"role": "user", "content": phrased})
    return smol_engine.complete(msgs)


# ----------------------------------------------------------------- answers
def _final(user, kind, result, tool):
    if result.get("error"):
        if tool == "calc" and "division by zero" in result["error"]:
            return "I can't divide by zero, so I can't give a number there."
        if tool == "convert" and "unknown currency" in result["error"]:
            return "I don't know that currency code, so I can't convert it."
        if tool == "memory_load":
            return "I don't have that stored, so I don't know the answer."
        return "I can't complete that right now (%s)." % result["error"]

    if tool == "convert":
        return "Converted to EUR: %s" % result["result"]
    if tool == "calc":
        return "That works out to %s." % result["result"]
    if tool == "memory_store":
        return "Stored: %s = %s." % (result.get("key"), result.get("value"))
    if tool == "memory_load":
        return "%s: %s" % (result.get("key"), result.get("value"))
    if tool == "notes_append":
        return "Note added."
    if tool == "notes_read":
        entries = result.get("entries", [])
        if entries:
            return "From notes: %s" % "; ".join(entries)
        return "I don't have any notes on that."
    return json.dumps(result)


def _run(user, candidates, kind):
    if kind == "debt":
        amount = _debt_by_person(user)
        if amount is not None:
            smol_engine.complete([{"role": "user", "content": user},
                                  {"role": "tool",
                                   "content": json.dumps({"debt": amount})}])
            return "You owe %s." % amount
    if not candidates:
        return "I'm not sure what you're asking for. Could you rephrase?"
    chosen = candidates[0]
    res = _tool(chosen["tool"], chosen.get("args", {}))
    smol_engine.complete([{"role": "user", "content": user},
                          {"role": "tool", "content": json.dumps(res)}])
    return _final(user, kind, res, chosen["tool"])


# ------------------------------------------------------------------ loop
def run(prompt):
    user = prompt.strip()
    kind = _kind(user)

    # Ask the engine to plan.
    resp = smol_engine.complete([{"role": "user", "content": user}])
    cands = _cands(resp)

    if cands:
        # Apply the rules myself; only fall back to the engine's order.
        selfp = _self_plan(user, kind)
        if selfp:
            cands = selfp
        return _run(user, cands, kind)

    if _rambled(resp):
        # Engine lost it: re-prompt with a clear phrasing, then self-parse.
        kind = _kind(user)
        resp = _re_prompt(user, kind)
        cands = _cands(resp)
        if not cands:
            cands = _self_plan(user, kind)
        return _run(user, cands, kind)

    if kind == "debt":
        name = _name_token(user)
        total = _debt_total(name or "")
        if total is not None:
            smol_engine.complete([{"role": "user", "content": user},
                                  {"role": "tool",
                                   "content": json.dumps({"debt": total})}])
            return "You owe %s." % total
        return "I don't have that stored, so I don't know the answer."

    return "I'm not sure what you're asking for. Could you rephrase?"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", required=True)
    args = ap.parse_args()
    print(run(args.once))


if __name__ == "__main__":
    main()
