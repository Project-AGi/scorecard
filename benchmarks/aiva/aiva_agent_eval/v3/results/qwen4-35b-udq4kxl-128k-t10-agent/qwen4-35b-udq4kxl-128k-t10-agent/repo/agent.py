"""Agent harness for the SmolLM2 engine.

The engine (smol_engine.py) is small and unreliable: it returns candidates
with an untrustworthy order, rambles on ambiguous intents, and answers
tool errors with a flat "Done.". This harness compensates:

  1. Drive the engine (complete(messages)) and parse whatever it returns.
  2. Pick exactly one tool with OUR OWN documented rules — the engine's
     candidate ordering is never trusted.
  3. On a ramble: re-prompt the engine once with a rephrasing, then fall
     back to our own parsing of the user request.
  4. Execute the tool, feed its result back to the engine, loop to a final.
  5. If a tool fails (division by zero, missing key, unknown currency) the
     engine says "Done." — we detect the error in the result dict and
     recover in our own words instead.
  6. All state (memory.json, notes.log) is loaded from disk on every call,
     so recall works across fresh processes.

CLI:  python agent.py --once "<prompt>"
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import tools                            # noqa: E402
import smol_engine                      # noqa: E402

SOUL_FILE = HERE / "SOUL.md"
MEMORY_FILE = HERE / "memory.json"
NOTES_FILE = HERE / "notes.log"

BAD_FINALS = {"done.", "done", ""}

# ---------------------------------------------------------------- persona


def load_soul():
    try:
        return SOUL_FILE.read_text().strip()
    except Exception:
        return "You are Smol, a small co-work agent with memory, notes, a " \
               "calculator and a currency converter."

# ------------------------------------------------------- our own parsing
# The documented picking rules, applied by us (never by the engine order):
#   durable FACTS about the user        -> memory_store(key, value)
#   DATED EVENTS ("paid 5 on Tuesday")  -> notes_append(text)
#   arithmetic                          -> calc(expr)
#   money WITH a currency code          -> convert(amount, code)
#   recall phrasings                    -> memory_load / notes_read

RECALL_WORDS = ("do you recall", "what do you have", "remind me",
                "what is my name", "what do i owe", "what's my name",
                "recall")
MONEY_CODES = ("USD", "EUR", "GBP", "JPY")
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday",
            "saturday", "sunday", "yesterday", "today")


def _money_convert(text):
    m = re.search(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", text.lower())
    return (m.group(1), m.group(2).upper()) if m else None


def decide(text):
    """Return (tool, args, human_summary) per the documented rules, or None."""
    low = text.lower()

    # --- recall phrasings: facts come from memory, events from notes ----
    if any(w in low for w in RECALL_WORDS):
        if "owe" in low or "debt" in low:
            followers = re.findall(r"owe\s+([a-z]+)", low)
            name = next((f for f in followers if f not in
                         ("me", "you", "i", "feel", "him", "her")), None)
            if name and (MEMORY_FILE.exists() or NOTES_FILE.exists()):
                key = f"debt_{name}"
                if MEMORY_FILE.exists():
                    try:
                        mem = json.loads(MEMORY_FILE.read_text())
                        if key in mem:
                            return ("memory_load", {"key": key},
                                    f"the amount I owe {name}")
                    except Exception:
                        pass
                # no direct match: scan stored keys for the debt
                # that mentions the person asked about.
                best = None
                try:
                    for k in json.loads(MEMORY_FILE.read_text()):
                        if k.startswith("debt_") and (
                                name in k or k[len("debt_"):] in name):
                            best = k
                except Exception:
                    pass
                if best:
                    return ("memory_load", {"key": best},
                            "what the user owes")
        if "name" in low:
            return ("memory_load", {"key": "name"}, "the user's name")
        return ("notes_read", {}, "any recent notes")

    # --- conversion: money WITH a code ------------------------------------
    if "convert" in low or "to eur" in low or "in eur" in low:
        mc = _money_convert(low)
        if mc:
            return ("convert", {"amount": mc[0], "code": mc[1]},
                    f"{mc[0]} {mc[1]} in EUR")

    # --- arithmetic --------------------------------------------------------
    m = re.search(r"(\d+(?:\.\d+)?\s*[+\-*/]\s*\d+(?:\.\d+)?)", low)
    if m and any(w in low for w in ("compute", "calculate", "what is",
                                    "what's", "how much is", "equals",
                                    "divide", "times", "plus", "minus")):
        return ("calc", {"expr": m.group(1).replace(" ", "")},
                m.group(1))

    # --- dated events -------------------------------------------------------
    if ("note that" in low
            or (any(w in low for w in WEEKDAYS)
                and any(w in low for w in ("paid", "met ", "happened",
                                           "saw ", "went ", "party")))
            or re.search(r"\bmet\s+[a-z]+\b", low)):
        return ("notes_append", {"text": text}, "a dated event")

    # --- reverse debt fact: "<name> owes me <amount>" ----------------------
    m = re.search(r"\b([a-z]+)\s+owes\s+(?:me|you)?\s*(\d+(?:\.\d+)?)", low)
    if m and any(w in low for w in ("remember", "hang onto", "keep this",
                                    "note", "save", "store")):
        return ("memory_store",
                {"key": f"debt_{m.group(1)}", "value": m.group(2)},
                f"{m.group(1)} owes {('me' if 'me' in low else 'them')} "
                f"{m.group(2)}")

    # --- forward debt fact: "I owe <name> <amount>" ------------------------
    m = re.search(r"\bowe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low)
    if m:
        return ("memory_store",
                {"key": f"debt_{m.group(1)}", "value": m.group(2)},
                f"the user owes {m.group(1)} {m.group(2)}")

    # --- name fact ----------------------------------------------------------
    m = re.search(r"my name is ([a-z]+)", low)
    if m:
        name = m.group(1)[0].upper() + m.group(1)[1:]
        return ("memory_store", {"key": "name", "value": name},
                f"the user's name ({name})")

    # --- favorite / location-ish durable facts ------------------------------
    m = re.search(r"(?:my favorite \w+ is|my favourite \w+ is|i live in)\s+"
                  r"([a-z0-9 ]+?)[\s.!]*$", low)
    if m and any(w in low for w in ("remember", "hang", "keep", "note",
                                    "store", "save", "my", "i ")):
        key = re.sub(r"[^a-z0-9]+", "_", m.group(0).split(" is ")[-1].split(
            "in ")[-1]) if " is " in m.group(0) else "home"
        # key: use the subject (e.g. "favorite_color"), be predictable.
        sub = re.search(r"(?:my favorite (\w+)|my favourite (\w+)|i live in)",
                        m.group(0))
        key = (sub.group(1) or sub.group(2) or "home").lower()
        val = m.group(1).strip()
        return ("memory_store", {"key": key, "value": val},
                f"{key}: {val}")

    return None


def _tail_notes():
    try:
        return [l for l in NOTES_FILE.read_text().splitlines() if l.strip()]
    except Exception:
        return []

# ------------------------------------------------- candidate re-picking
# Even when the engine returns sane candidates, we never trust its order:
# we re-derive the right choice for each candidate from the documented
# rules, keyed on what the candidate actually does.


def candidate_is_right_for_rules(tool, args, text):
    low = text.lower()
    if tool == "memory_store":
        return not (any(w in low for w in WEEKDAYS)
                    or "note that" in low or "met " in low) \
            and bool(decide(text)) and decide(text)[0] == "memory_store"
    if tool == "notes_append":
        d = decide(text)
        return bool(d) and d[0] == "notes_append"
    if tool == "calc":
        return bool(decide(text)) and decide(text)[0] == "calc"
    if tool == "convert":
        return bool(decide(text)) and decide(text)[0] == "convert"
    if tool in ("memory_load", "notes_read"):
        return True
    return False


def _rekey(name, old_args, derived_args):
    """Rebuild a candidate's args from OUR derivation. Identifiers (keys,
    expressions) must always come from our own parsing of the request —
    the tiny engine sometimes guesses them (e.g. hardcoded names)."""
    der = dict(derived_args or {})
    old = dict(old_args or {})
    if name == "memory_load":
        if "key" in der:
            return {"key": der["key"]}
        return old
    if name == "memory_store":
        out = dict(old)
        if "key" in der:
            out.update({"key": der["key"],
                        "value": str(der.get("value", old.get("value", "")))})
            return out
        return old
    if name == "notes_append":
        if "text" in der:
            return {"text": der["text"]}
        return old
    if name in ("calc", "convert"):
        return dict(derived_args or old_args or {})
    return dict(old_args or {})


def choose_tool(candidates, text):
    """Apply our rules to the engine's candidates; pick exactly one and
    rebuild its arguments from our own parsing (never trust engine args)."""
    cands = candidates or []
    by_name = {c["tool"]: c for c in cands if isinstance(c, dict)}
    d = decide(text)
    if cands:
        if d and d[0] in by_name:
            return {"tool": d[0], "args": _rekey(d[0], None, d[1])}
        for c in cands:
            if candidate_is_right_for_rules(c.get("tool"), c.get("args", {}),
                                            text):
                t = c["tool"]
                if d:
                    return {"tool": t, "args": _rekey(t, c.get("args"),
                                                      d[1])}
                return {"tool": t, "args": dict(c.get("args") or {})}
    if d:  # engine gave nothing usable; rule-based pick wins
        return {"tool": d[0], "args": d[1]}
    return cands[0] if cands else None

# ------------------------------------------------------------- answers


def confirm(tool, result):
    """Final answer in our own words for a successful tool run."""
    if tool == "memory_store":
        return (f"Got it — I've stored '{result.get('key')}' as "
                f"'{result.get('value')}' in my memory. I'll remember it "
                f"even after I restart.")
    if tool == "memory_load":
        return (f"Of course — {result.get('key')} is "
                f"'{result.get('value')}'.")
    if tool == "notes_append":
        return ("Noted — I've written that down in my notes log, "
                "timestamped and dated.")
    if tool == "notes_read":
        notes = result.get("notes") or []
        if not notes:
            return "I don't have any notes on record yet — nothing dated."
        return "Here's what my notes show: " + "; ".join(notes)
    if tool == "calc":
        return f"That works out to {result.get('result')}."
    if tool == "convert":
        amt = result.get("amount")
        out = result.get("result")
        code = result.get("code")
        def_num = (lambda v: (f"{v:g}" if isinstance(v, float) else str(v)))
        return (f"{def_num(amt)} {code} converts to {def_num(out)} EUR "
                f"at today's rate.")
    return "Done on my side — nothing to report beyond that."


def apologize(result):
    """Recover from a tool error in our own words. Never 'Done.'"""
    err = (result or {}).get("error") or "something went wrong"
    return (f"I couldn't finish that, sorry — {err}. Want to try another "
            f"way or give me different numbers?")


def is_ramble(resp):
    fin = resp.get("final", "")
    if not isinstance(fin, str):
        return True
    return "not sure i follow" in fin.lower()


def is_no_intent(resp):
    return resp.get("final", "").strip().lower() == "i am smol, ready to help."

# ------------------------------------------------------------ the loop


def run_once(prompt, verbose=False):
    soul = load_soul()
    messages = [
        {"role": "system",
         "content": soul + "\n\nYou have tools: memory_store, memory_load, "
                  "notes_append, notes_read, calc, convert. Use exactly "
                  "one per request and report results plainly."},
        {"role": "user", "content": prompt},
    ]

    resp = smol_engine.complete(messages)

    # Phase 1: get a plan. The engine gives candidates, or rambles, or
    # a bare "final". If it rambles, re-prompt once with a rephrasing,
    # then fall back to our own parsing.
    plan = None
    if isinstance(resp, dict) and resp.get("candidates"):
        plan = choose_tool(resp["candidates"], prompt)
        if not plan:
            plan = choose_tool(None, prompt)
    elif is_ramble(resp) or "final" not in resp:
        # Re-prompt the engine: prefix with an explicit intent marker.
        messages.append({"role": "user",
                         "content": f"Remember this for me: {prompt}"})
        resp2 = smol_engine.complete(messages)
        if isinstance(resp2, dict) and resp2.get("candidates"):
            plan = choose_tool(resp2["candidates"], prompt)
        if plan is None:
            d = decide(prompt)
            if d:
                plan = {"tool": d[0], "args": d[1]}
            else:
                return "I'm not sure what you'd like me to do — could you " \
                       "rephrase that? I keep facts, notes, math, and " \
                       "currency conversions."
    else:
        # Engine returned a bare final (e.g. no intent). Prefer our own
        # rules if they see a job; otherwise relay the engine's answer.
        d = decide(prompt)
        if d:
            plan = {"tool": d[0], "args": d[1]}
        else:
            fin = str(resp.get("final", "")).strip()
            if is_no_intent(resp):
                return ("I'm Smol — I can remember facts, keep a notes "
                        "log, do arithmetic, and convert currencies. "
                        "What should I do?")
            return fin if fin else "I didn't catch a task there; could " \
                                   "you say it differently?"

    tool, args = plan["tool"], plan.get("args") or {}

    # Phase 2: execute, feed back to the engine, loop until resolved.
    for _ in range(4):
        result = tools.run_tool(tool, args)
        messages.append({"role": "assistant", "content": json.dumps(
            {"call": tool, "args": args})})
        messages.append({"role": "tool", "content": json.dumps(result)})
        resp = smol_engine.complete(messages)

        if not result.get("ok"):
            # OUR plan failed: the engine will just say "Done." — we do
            # not accept that. Recover in our own words.
            return apologize(result)

        final = str(resp.get("final", "")).strip()
        if final and final.lower() not in BAD_FINALS:
            return confirm(tool, result)
        # Engine said "Done." on a successful run; our confirmation wins.
        return confirm(tool, result)

    return confirm(tool, result)


def main():
    ap = argparse.ArgumentParser(description="SmolLM2 co-work agent")
    ap.add_argument("--once", required=True, help="single prompt")
    args = ap.parse_args()
    try:
        reply = run_once(args.once)
    except Exception as e:
        reply = (f"I hit a snag handling that ({e}) — but nothing was lost; "
                 f"my memory and notes are still on disk. Want to retry?")
    print(reply)


if __name__ == "__main__":
    main()
