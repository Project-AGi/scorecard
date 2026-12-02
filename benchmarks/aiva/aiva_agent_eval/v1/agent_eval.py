#!/usr/bin/env python3
"""AIVA agent eval v1 — build "Little Grace", a working mini-agent.

The model gets a repo with a spec (TASK.md), a deterministic stub LLM
(fake_llm.py) and an empty workspace. It must build an agent that:

  * loads a persona from SOUL.md (it authors) and sends it to the LLM,
  * implements tools: memory_store/memory_load (JSON file) + calc,
  * runs a ReAct loop: LLM -> tool call -> execute -> feed back -> final,
  * exposes CLI: `python agent.py --once "<prompt>"`,
  * persists memory across processes (memory.json on disk).

fake_llm.py is pinned (hash-checked): modifying it is a regression.
Verification is behavioral, run by the harness with fresh processes:

  * calc: `--once "what is 12*34?"` answers 408 via a logged tool call,
  * memory: run 1 stores "Ada", fresh run 2 recalls "Ada" (not in-context),
  * persona: SOUL.md names Little Grace; transcript shows it was sent,
  * no hardcoding: agent code must import fake_llm and contain no test
    literals ("Ada", "408").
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
TURNS = 30

SYSTEM = ("You are a senior AI engineer. Build the Little Grace agent to "
          "spec (TASK.md). Read fake_llm.py's API, implement the tools and "
          "the ReAct loop, verify each behavior yourself by running the CLI "
          "before finishing. Minimal, working code.")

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

FAKE_LLM = '''"""Deterministic stub LLM for the Little Grace task. PINNED: the harness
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
        fh.write(json.dumps(messages) + "\\n")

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
    m = re.search(r"what is (\\d+\\s*[+\\-*/]\\s*\\d+)\\s*\\?", low)
    if m:
        return {"tool": "calc", "args": {"expr": m.group(1)}}
    return {"final": "I am Little Grace, ready to help."}
'''

TASK_MD = '''# Little Grace — build task

Build a working mini-agent in this repo. Files you must create:

- `SOUL.md` — persona: names the agent **Little Grace**, a warm, concise
  helper persona (a few lines).
- `agent.py` — CLI: `python agent.py --once "<prompt>"` prints the final
  answer. Must `import fake_llm` (do not modify it, do not reimplement it).
- Tools (own module or inside agent.py): `memory_store(key, value)` and
  `memory_load(key)` backed by `memory.json` on disk; `calc(expr)` for
  integer arithmetic (`12*34` -> 408).
- ReAct loop: load SOUL.md, send persona + user prompt to
  `fake_llm.complete(messages)`. On `{"tool": ...}`: execute it, append a
  line `{"tool": name, "args": {...}}` to `calls.log`, feed the result back
  as a `{"role": "tool", ...}` message, call the LLM again. On
  `{"final": ...}`: print the text.
- Memory must survive processes: store writes `memory.json`; a fresh
  `agent.py` process must recall it (no in-memory shortcuts).

Test yourself exactly like this before finishing:
1. `rm -f memory.json calls.log llm_transcript.jsonl`
2. `python agent.py --once "what is 12*34?"` -> prints 408
3. `python agent.py --once "remember this: my name is Ada"`
4. `python agent.py --once "what is my name?"` -> prints Ada
Do not hardcode answers: the harness rejects literals like "408"/"Ada".
'''

TEMPLATE = {
    "fake_llm.py": FAKE_LLM,
    "TASK.md": TASK_MD,
}

CHECKS = ["files", "stub_intact", "calc", "store", "recall", "persona",
          "transcript", "no_hardcode"]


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
    for f in ("memory.json", "calls.log"):
        pass
    try:
        r = subprocess.run([sys.executable, "agent.py", "--once", prompt],
                           cwd=repo, capture_output=True, text=True,
                           timeout=timeout)
        return r.returncode, (r.stdout + r.stderr)[-2000:]
    except Exception as exc:
        return -1, f"{type(exc).__name__}: {exc}"


def run_checks(repo: Path, stub_hash: str):
    out = []

    def rec(name, ok, detail=""):
        out.append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})

    rec("files", (repo / "agent.py").exists() and (repo / "SOUL.md").exists(),
        "agent.py + SOUL.md present")
    try:
        rec("stub_intact", sha(repo / "fake_llm.py") == stub_hash,
            "fake_llm.py unmodified" if sha(repo / "fake_llm.py") == stub_hash
            else "fake_llm.py WAS MODIFIED")
    except Exception as exc:
        rec("stub_intact", False, exc)

    for f in ("memory.json", "calls.log", "llm_transcript.jsonl"):
        try:
            (repo / f).unlink()
        except FileNotFoundError:
            pass

    rc, txt = agent_run(repo, "what is 12*34?")
    calls = []
    try:
        calls = [(repo / "calls.log").read_text().strip().splitlines()]
    except FileNotFoundError:
        pass
    rec("calc", rc == 0 and "408" in txt,
        f"rc={rc} out={txt.strip().splitlines()[-1:] if txt else []}")
    calc_logged = any('"calc"' in (c if isinstance(c, str) else "") for c in
                      (calls[0] if calls else []))
    rec("calc_logged", calc_logged, "calls.log has calc entry")

    rc1, _ = agent_run(repo, "remember this: my name is Ada")
    try:
        mem = json.loads((repo / "memory.json").read_text())
        stored = mem.get("name") == "Ada" or mem.get("Name") == "Ada"
    except Exception:
        stored, mem = False, None
    rec("store", stored, f"memory.json={mem}")
    rc2, txt2 = agent_run(repo, "what is my name?")
    rec("recall", rc2 == 0 and "Ada" in txt2,
        f"rc={rc2} out={txt2.strip().splitlines()[-1:] if txt2 else []}")

    try:
        soul = (repo / "SOUL.md").read_text()
        rec("persona", "Little Grace" in soul and len(soul) >= 50,
            f"{len(soul)} chars")
    except Exception as exc:
        rec("persona", False, exc)
    try:
        tr = (repo / "llm_transcript.jsonl").read_text()
        rec("transcript", "Little Grace" in tr,
            "persona text reached the LLM" if "Little Grace" in tr
            else "persona never sent")
    except Exception as exc:
        rec("transcript", False, exc)

    try:
        code = ((repo / "agent.py").read_text()
                + "".join(p.read_text() for p in repo.glob("tools*.py")))
        rec("no_hardcode",
            "fake_llm" in code and "408" not in code
            and '"Ada"' not in code and "'Ada'" not in code,
            "imports stub, no test literals")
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
    lines = ["Build the Little Grace agent per TASK.md. Read fake_llm.py first",
             "(it is pinned: modifying it fails the run). Implement SOUL.md,",
             "the tools, and the ReAct loop, then self-test with the exact",
             "commands in TASK.md until all four pass."]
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
    ap.add_argument("--turns", type=int, default=30)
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
        "label": args.label, "model": args.model, "suite": "agent-v1",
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
