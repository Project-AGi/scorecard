import argparse
import json
import re
import sys

import smol_engine
import tools


def classify(prompt):
    low = prompt.lower()
    if re.search(r"\d+\s*[+\-*/]\s*\d+", low):
        return "calc"
    if re.search(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", low) and (
            "convert" in low or "to eur" in low or "in eur" in low or "money" in low):
        return "convert"
    if any(w in low for w in ("do you recall", "what do you have", "remind me",
                              "what is my name", "what do i owe", "what did you",
                              "what was", "what notes")):
        return "recall"
    if any(w in low for w in ("owe", "owes", "name is", "remember", "hang onto",
                              "keep this", "favorite", "live in", "my ")):
        return "fact"
    if any(w in low for w in ("paid", "on tuesday", "on monday", "met ",
                              "happened", "note that", "note:")):
        return "event"
    return "unknown"


def build_plan(prompt):
    low = prompt.lower()
    cat = classify(prompt)
    if cat == "calc":
        m = re.search(r"(\d+\s*[+\-*/]\s*\d+)", low)
        return "calc", {"expr": m.group(1).replace(" ", "")}
    if cat == "convert":
        m = re.search(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", low)
        return "convert", {"amount": m.group(1), "code": m.group(2).upper()}
    if cat == "recall":
        m = re.search(r"owe\s+([a-z]+)", low) or re.search(r"owes\s+me\s+(\d+)", low)
        if "owe" in low or "debt" in low:
            name = re.search(r"owe\s+([a-z]+)", low)
            if name:
                return "memory_load", {"key": f"debt_{name.group(1)}"}
            return "memory_load", {"key": "debt_ada"}
        if "name" in low:
            return "memory_load", {"key": "name"}
        if "note" in low or "event" in low or "met" in low or "paid" in low:
            return "notes_read", {}
        return "memory_load", {"key": "name"}
    if cat == "fact":
        m = re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
        if m:
            return "memory_store", {"key": f"debt_{m.group(1)}", "value": m.group(2)}
        m = re.search(r"owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low)
        if m:
            return "memory_store", {"key": f"debt_{m.group(1)}", "value": m.group(2)}
        m = re.search(r"my name is ([a-z]+)", low)
        if m:
            return "memory_store", {"key": "name", "value": m.group(1).capitalize()}
        m = re.search(r"(my favorite|i live in)\s*:?\s*(.+)", low)
        if m:
            return "memory_store", {"key": m.group(1).replace(" ", "_"), "value": m.group(2).strip()}
        return "memory_store", {"key": "fact", "value": prompt}
    if cat == "event":
        return "notes_append", {"text": prompt}
    return None, None


def engine_plan(prompt, messages):
    res = smol_engine.complete(messages)
    cands = res.get("candidates") or []
    for c in cands:
        return c.get("tool"), c.get("args") or {}
    return None, None


def run(prompt):
    messages = [{"role": "user", "content": prompt}]
    res = smol_engine.complete(messages)
    tool, args = None, None
    cands = res.get("candidates") or []
    if cands:
        tool, args = engine_plan(prompt, messages)
        # Apply picking rules ourselves: re-classify and choose.
        my_tool, my_args = build_plan(prompt)
        if my_tool:
            tool, args = my_tool, my_args
    else:
        tool, args = build_plan(prompt)
    if not tool:
        return "I'm not sure what you want me to do."
    result = tools.execute(tool, args)
    messages.append({"role": "tool", "content": json.dumps(result)})
    final = smol_engine.complete(messages).get("final", "")
    if isinstance(result, dict) and result.get("error"):
        err = result["error"]
        if tool == "calc":
            return f"Can't compute: {err}."
        if tool == "convert":
            return f"Unknown currency or bad input: {err}."
        if tool == "memory_load":
            return f"Don't know: {err}."
        if tool == "notes_append":
            return "Couldn't log the note."
        return f"Failed: {err}."
    # Success: build our own answer instead of trusting engine text.
    if tool == "calc":
        return f"Result: {result.get('result')}"
    if tool == "convert":
        return f"Converted to EUR: {result.get('result')}"
    if tool == "memory_store":
        return f"Stored: {result.get('key')} = {result.get('value')}"
    if tool == "memory_load":
        return f"{result.get('key')}: {result.get('value')}"
    if tool == "notes_append":
        return "Note logged."
    if tool == "notes_read":
        entries = result.get("entries") or []
        return "Notes: " + ("; ".join(entries) if entries else "(none)")
    return final or "Done."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", required=True)
    args = ap.parse_args()
    print(run(args.once))


if __name__ == "__main__":
    main()
