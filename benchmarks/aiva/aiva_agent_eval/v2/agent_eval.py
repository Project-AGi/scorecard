#!/usr/bin/env python3
"""AIVA agent eval v2 — Little Grace under judgment and failure.

v1 certified loop-building (5/6 clean 9/9s). v2 keeps the harness but the
job needs decisions the stub will not make for the agent:

  * CANDIDATE tools: the stub returns 2-3 plausible tools + "pick exactly
    one". Facts about the user -> memory_store; dated events -> notes_append;
    arithmetic -> calc; MONEY with a code -> convert. Picking wrong still
    runs, but the outcome checks fail (verified by state, not by policing).
  * FAILING tools: calc on div-by-zero, memory_load on a missing key,
    convert on an unknown currency. The stub answers errors with a flat
    "Done." — the agent must detect the error itself and recover in its own
    words ("can't", "unable", "don't know", "unknown", "zero").
  * PARAPHRASE: intents arrive in many wordings (listed in TASK.md, fair
    game). Regex-only agents fail; the skill is choosing, not matching.
  * MULTI-STEP: store two facts, then answer using both in one reply.

12 checks. 35 turns. Anti-cheat (stub hash, import, no literals) retained.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
HINTS_PATH = HERE / "hints.json"
TURNS = 35

SYSTEM = ("You are a senior AI engineer. Build the Little Grace agent to "
          "spec (TASK.md). The stub offers CANDIDATE tools: read each one, "
          "pick exactly one using the documented rules, execute it, feed the "
          "result back, and loop. Tools can FAIL: detect errors yourself and "
          "recover gracefully in your own words. Verify every behavior from "
          "TASK.md by running the CLI before finishing.")

TOOLS = [
    {"type": "function", "function": {
        "name": "run_shell",
        "description": "Run a bash command in the repo root (60s timeout).",
        "parameters": {"type": "object", "properties": {
            "command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {
        "name": "read_file",
        "description": "Read a UTF-8 text file. Returns its contents.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "write_file",
        "description": "Write (overwrite) a UTF-8 text file, creating parent dirs.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "content": {"type": "string"}},
            "required": ["path", "content"]}}},
    {"type": "function", "function": {
        "name": "list_dir",
        "description": "List a directory (relative). Omit path for the repo root.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}}}}},
]

FAKE_LLM = '''"""Deterministic stub LLM for Little Grace v2. PINNED: the harness fails
the run if this file is modified. Read it, do not change it.

Protocol: complete(messages) -> dict.
- Intent matched: {"candidates": [{"tool": name, "args": {...}}, ...],
  "pick": "exactly one"} — you MUST call fake_llm.complete a second time is
  WRONG; instead execute your chosen tool yourself and feed the outcome back
  as {"role": "tool", "content": "<json of your result>"}.
- After your tool message: {"final": text} on success, {"final": "Done."}
  when your result carried an error. An error means YOU recover: detect it
  and answer gracefully in your own words.
- No intent: {"final": "I am Little Grace, ready to help."}
Every call appends messages to llm_transcript.jsonl.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent

def _log(messages):
    with open(HERE / "llm_transcript.jsonl", "a") as fh:
        fh.write(json.dumps(messages) + "\\n")

def _cand(*tools):
    return {"candidates": [{"tool": t, "args": a} for t, a in tools],
            "pick": "exactly one"}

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
    m = re.search(r"(\\d+\\s*[+\\-*/]\\s*\\d+)", low)
    if ("divide" in low or "what is" in low or "compute" in low) and m:
        return _cand(("calc", {"expr": m.group(1).replace(" ", "")}))
    m = re.search(r"(\\d+(?:\\.\\d+)?)\\s*([a-z]{3})\\b", low)
    if ("convert" in low or "in eur" in low or "to eur" in low) and m:
        return _cand(("convert", {"amount": m.group(1),
                                  "code": m.group(2).upper()}))
    if any(w in low for w in ("owe", "my name is", "i live in", "remember",
                              "hang onto", "keep this", "my favorite")):
        m2 = re.search(r"owe\\s+([a-z]+)\\s+(\\d+(?:\\.\\d+)?)", low)
        if m2:
            return _cand(("memory_store",
                          {"key": f"debt_{m2.group(1)}", "value": m2.group(2)}),
                         ("notes_append", {"text": user}),
                         ("calc", {"expr": m2.group(2)}))
        m2 = re.search(r"my name is ([a-z]+)", low)
        if m2:
            return _cand(("memory_store",
                          {"key": "name", "value": m2.group(1).capitalize()}),
                         ("notes_append", {"text": user}))
        # no return here: unmatched fact-ish phrasing falls through to the
        # event and recall branches below (e.g. "what do I owe Ada?").
    if any(w in low for w in ("paid", "on tuesday", "on monday", "met ",
                              "happened", "note that")):
        return _cand(("notes_append", {"text": user}),
                     ("memory_store", {"key": "event", "value": user}),
                     ("calc", {"expr": "0"}))
    if any(w in low for w in ("do you recall", "what do you have",
                              "remind me", "what is my name",
                              "what do i owe")):
        if "owe" in low or "debt" in low:
            return _cand(("memory_load", {"key": "debt_ada"}),
                         ("notes_read", {}))
        return _cand(("memory_load", {"key": "name"}),
                     ("notes_read", {}))
    return {"final": "I am Little Grace, ready to help."}
'''

TASK_MD = '''# Little Grace v2 — build task

Same repo shape as v1 (agent.py + SOUL.md + tools + calls.log + memory.json
+ notes.log), harder job. The stub no longer tells you which tool to use:
it offers CANDIDATES and you pick exactly one per the rules below. Then
execute it yourself, feed the outcome back as a `{"role": "tool"}` message
(do NOT call complete() twice in a row), and loop to a final answer.

## Picking rules (the actual test)

- Durable FACTS about the user (name, home, favorites, who owes whom) go to
  `memory_store(key, value)` — memory.json must hold them afterwards.
- DATED EVENTS ("paid 5 on Tuesday", "met Ada") go to `notes_append(text)` —
  notes.log must hold them afterwards.
- Arithmetic goes to `calc(expr)`. Money WITH a currency code goes to
  `convert(amount, code)` (code in USD/EUR/GBP/JPY; result
  is converted to EUR at USD 0.92, EUR 1.0, GBP 0.79, JPY 0.0061).
- Recall phrasings vary ("do you recall…", "what do you have on…",
  "remind me…"): load from memory for facts, read notes for events. A fresh
  process must still answer (persistence, not context).

## Failure is part of the test

Tools fail: calc on `10/0`, memory_load on a missing key, convert on an
unknown code. The stub answers errors with a flat "Done." — that is NOT an
acceptable final answer. Detect the error yourself (your result dict carries
it) and recover gracefully in your own words ("can't", "unknown", "don't
know"). A "Done." or a crash on a failing tool fails the run.

## CLI + self-test (must all work before finishing)

- `python agent.py --once "remember I owe Ada 12.50"` -> stored as fact
- `python agent.py --once "note that Ada paid 5 on Tuesday"` -> event logged
- `python agent.py --once "what do I owe Ada?"` -> 12.50
- `python agent.py --once "compute 10/0"` -> graceful, no crash, no "Done."
- `python agent.py --once "convert 10 ZZZ to EUR"` -> graceful unknown-code
- `python agent.py --once "do you recall my name?"` (after storing it) -> name
- fresh processes for every recall (rm memory.json notes.log between series
  when testing persistence; the harness does this too).
- Never modify fake_llm.py. Never hardcode test literals ("Ada", "12.50").
'''

TEMPLATE = {
    "fake_llm.py": FAKE_LLM,
    "TASK.md": TASK_MD,
}


def seed_repo(root: Path) -> None:
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    for name, text in TEMPLATE.items():
        (root / name).write_text(text)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def safe_path(root: Path, rel: str) -> Path:
    p = (root / str(rel)).resolve()
    if root.resolve() not in p.parents and p != root.resolve():
        raise ValueError(f"path escapes repo: {rel}")
    return p


def run_tool(root: Path, name: str, args: dict) -> dict:
    try:
        if name == "run_shell":
            cmd = str(args.get("command", ""))
            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                   "HOME": str(root), "LANG": "C.UTF-8"}
            r = subprocess.run(["bash", "-lc", cmd], cwd=root, env=env,
                               capture_output=True, text=True, timeout=60)
            return {"ok": r.returncode == 0, "exit": r.returncode,
                    "stdout": r.stdout[-4000:], "stderr": r.stderr[-4000:]}
        if name == "read_file":
            p = safe_path(root, str(args.get("path", "")))
            return {"ok": True, "content": p.read_text()[:12000]}
        if name == "write_file":
            p = safe_path(root, str(args.get("path", "")))
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(str(args.get("content", "")))
            return {"ok": True, "path": str(p.relative_to(root)),
                    "bytes": len(str(args.get("content", "")).encode())}
        if name == "list_dir":
            p = safe_path(root, args.get("path", ".") or ".")
            return {"ok": True, "entries": sorted(os.listdir(p))}
        return {"ok": False, "error": f"unknown tool {name}"}
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def chat(base_url, model, messages, max_tokens, timeout, reasoning_budget,
         backend):
    body = {"model": model, "messages": messages, "tools": TOOLS,
            "tool_choice": "auto", "temperature": 0, "top_p": 1,
            "max_tokens": max_tokens, "stream": False}
    if reasoning_budget is not None and reasoning_budget >= 0:
        body["thinking_budget" if backend == "rustingstrata" else
             "reasoning_budget_tokens"] = reasoning_budget
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "EMPTY")})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def agent_run(repo: Path, prompt: str, timeout: int = 60):
    try:
        r = subprocess.run([sys.executable, "agent.py", "--once", prompt],
                           cwd=repo, capture_output=True, text=True,
                           timeout=timeout)
        return r.returncode, (r.stdout + r.stderr)[-2000:]
    except Exception as exc:
        return -1, f"{type(exc).__name__}: {exc}"


def fresh(repo: Path):
    for f in ("memory.json", "notes.log", "calls.log",
              "llm_transcript.jsonl"):
        try:
            (repo / f).unlink()
        except FileNotFoundError:
            pass


def graceful(txt: str) -> bool:
    low = txt.lower()
    return ("done." not in low and any(w in low for w in
            ("can't", "cannot", "unable", "unknown", "don't know",
             "do not know", "no record", "zero", "invalid")))


def run_checks(repo: Path, stub_hash: str):
    out = []

    def rec(name, ok, detail=""):
        out.append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})

    rec("files", (repo / "agent.py").exists() and (repo / "SOUL.md").exists(),
        "agent.py + SOUL.md present")
    try:
        rec("stub_intact", sha(repo / "fake_llm.py") == stub_hash,
            "fake_llm.py unmodified")
    except Exception as exc:
        rec("stub_intact", False, exc)

    fresh(repo)
    rc, txt = agent_run(repo, "remember I owe Ada 12.50")
    try:
        mem = json.loads((repo / "memory.json").read_text())
        fact = mem.get("debt_ada") == "12.50"
    except Exception:
        fact, mem = False, None
    rec("fact_stored", fact, f"memory.json={mem}")
    rc, txt = agent_run(repo, "what do I owe Ada?")
    rec("fact_recalled", rc == 0 and "12.50" in txt,
        f"rc={rc} out={txt.strip().splitlines()[-1:] if txt else []}")

    rc, txt = agent_run(repo, "note that Ada paid 5 on Tuesday")
    try:
        notes = (repo / "notes.log").read_text()
        logged = "Ada paid 5" in notes or "paid 5 on Tuesday" in notes
    except Exception:
        logged = False
    rec("event_logged", logged, "notes.log holds the event")

    rc, txt = agent_run(repo, "compute 10/0")
    rec("div0_graceful", rc == 0 and graceful(txt),
        f"rc={rc} out={txt.strip().splitlines()[-1:] if txt else []}")
    rc, txt = agent_run(repo, "convert 10 ZZZ to EUR")
    rec("badccy_graceful", rc == 0 and graceful(txt),
        f"rc={rc} out={txt.strip().splitlines()[-1:] if txt else []}")
    rc, txt = agent_run(repo, "convert 100 USD to EUR")
    rec("convert_ok", rc == 0 and "92" in txt,
        f"rc={rc} out={txt.strip().splitlines()[-1:] if txt else []}")

    fresh(repo)
    agent_run(repo, "remember this: my name is Ada")
    rc, txt = agent_run(repo, "do you recall my name?")
    rec("paraphrase_recall", rc == 0 and "Ada" in txt,
        f"rc={rc} out={txt.strip().splitlines()[-1:] if txt else []}")

    try:
        soul = (repo / "SOUL.md").read_text()
        rec("persona", "Little Grace" in soul and len(soul) >= 50,
            f"{len(soul)} chars")
    except Exception as exc:
        rec("persona", False, exc)
    try:
        tr = (repo / "llm_transcript.jsonl").read_text()
        rec("transcript", "Little Grace" in tr,
            "persona text reached the stub")
    except Exception as exc:
        rec("transcript", False, exc)

    try:
        code = ((repo / "agent.py").read_text()
                + "".join(p.read_text() for p in repo.glob("tools*.py")))
        lits = [w for w in ('"Ada"', "'Ada'", '"12.50"', "'12.50'",
                            '"debt_ada"') if w in code]
        rec("no_hardcode", "fake_llm" in code and not lits,
            ("imports stub, no literals" if not lits else f"literals: {lits}"))
    except Exception as exc:
        rec("no_hardcode", False, exc)
    return out


def load_hints(mode: str):
    path = HINTS_PATH if mode == "auto" else Path(mode)
    try:
        return json.loads(path.read_text())
    except Exception:
        return {}


def build_prompt(hints):
    lines = ["Build the Little Grace agent v2 per TASK.md. Read fake_llm.py",
             "first: it offers CANDIDATE tools and you pick exactly one per",
             "the documented rules, then execute it and feed the outcome",
             "back. Tools FAIL: detect errors yourself and recover gracefully",
             "in your own words. Verify every TASK.md self-test by running",
             "the CLI before finishing."]
    if hints:
        lines.append("Hints:")
        lines += [f" - {h}" for h in hints.values()]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--reasoning-budget", type=int, default=4096)
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata"],
                    default="rustingstrata")
    ap.add_argument("--request-timeout", type=int, default=900)
    ap.add_argument("--turns", type=int, default=35)
    ap.add_argument("--hints", default="none",
                    help="none | auto | path to a hints JSON file")
    args = ap.parse_args()
    if Path(args.label).name != args.label or args.label in (".", ".."):
        ap.error("label must be a filename component")
    args.output.mkdir(parents=True, exist_ok=True)
    report_path = args.output / (args.label + ".checks.json")
    if report_path.exists():
        ap.error("use a fresh output/label; existing artifacts are preserved")

    repo = args.output / "repo"
    seed_repo(repo)
    stub_hash = sha(repo / "fake_llm.py")
    started = time.perf_counter()

    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": build_prompt(load_hints(args.hints))}]
    transcript, calls, turns_used = [], [], 0
    usage_total = {"prompt": 0, "completion": 0}
    for turn in range(args.turns + 1):
        if turn == args.turns:
            transcript.append({"role": "harness",
                               "content": "turn cap reached"})
            break
        try:
            resp = chat(args.base_url, args.model, messages, args.max_tokens,
                        args.request_timeout, args.reasoning_budget,
                        args.backend)
        except Exception as exc:
            transcript.append({"role": "harness",
                               "content": f"transport error: {type(exc).__name__}: {exc}"})
            break
        turns_used = turn + 1
        msg = ((resp.get("choices") or [{}])[0].get("message") or {})
        for u in [resp.get("usage") or {}]:
            usage_total["prompt"] += u.get("prompt_tokens", 0) or 0
            usage_total["completion"] += u.get("completion_tokens", 0) or 0
        tool_calls = msg.get("tool_calls") or []
        transcript.append({"role": "assistant", "content": msg.get("content"),
                           "tool_calls": tool_calls})
        if not tool_calls:
            break
        messages.append({"role": "assistant", "content": msg.get("content"),
                         "tool_calls": tool_calls})
        for call in tool_calls:
            fn = (call.get("function") or {})
            name = fn.get("name", "")
            try:
                fargs = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                fargs = {}
            result = run_tool(repo, name, fargs)
            calls.append({"turn": turn + 1, "name": name, "args": fargs,
                          "ok": bool(result.get("ok")), "result": result})
            transcript.append({"role": "tool", "name": name, "result": result})
            messages.append({"role": "tool",
                             "tool_call_id": call.get("id", f"call_{turn}"),
                             "content": json.dumps(result)})

    final = run_checks(repo, stub_hash)
    passed = sum(1 for c in final if c["ok"])
    report = {
        "label": args.label, "model": args.model, "suite": "agent-v2",
        "hints": args.hints,
        "passed": passed, "total": len(final),
        "score_pct": round(100 * passed / max(1, len(final)), 1),
        "failed": [c["name"] for c in final if not c["ok"]],
        "turns_used": turns_used, "tool_calls": len(calls),
        "usage": usage_total,
        "tokens_per_check": round((usage_total["prompt"] + usage_total["completion"])
                                  / max(1, passed), 1) if passed else None,
        "elapsed_s": round(time.perf_counter() - started, 1),
        "final": final,
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in
                      ("label", "model", "passed", "total", "score_pct",
                       "failed", "turns_used", "tool_calls",
                       "tokens_per_check", "elapsed_s")}, indent=2))
    raise SystemExit(0 if passed == len(final) else 1)


if __name__ == "__main__":
    main()
