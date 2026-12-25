#!/usr/bin/env python3
"""AIVA tools eval: agentic tool use over a sandboxed filesystem.

Four workflows, same tools/turn cap for every model:

  1. sequential  - dependent writes, state carries
  2. parallel    - independent writes, synthesize at the end
  3. mixed       - build a CSV, compute with the shell, write the result
  4. error       - first read fails, recover or escalate

The model gets one tool call per turn (extra calls are executed and logged),
up to `--max-turns` per task. Every tool result is verbatim stdout/stderr/exit.
Scoring is deterministic file-state + transcript checks.

Usage:
  tools_eval.py --base-url http://127.0.0.1:8080/v1 --model agents-a1 \
    --backend rustingstrata --label agents-a1-v2-tools --output <outdir>
"""
from __future__ import annotations
import argparse
import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent

SYSTEM = """You are being evaluated on tool use. You have four tools:
run_shell, read_file, write_file, list_dir. Call tools through the API's
native tool-calling interface (not as prose). Paths are relative to the
sandbox working directory. Do one meaningful action per turn. When the task
is complete, reply with a short plain-text summary and no tool call."""

TOOLS = [
    {"type": "function", "function": {
        "name": "run_shell",
        "description": "Run a bash command in the sandbox. Returns stdout, stderr, exit code.",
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
        "description": "List a directory (relative). Omit path for the sandbox root.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}}}}},
]


def safe_path(root: Path, rel: str) -> Path:
    p = (root / str(rel)).resolve()
    if root.resolve() not in p.parents and p != root.resolve():
        raise ValueError(f"path escapes sandbox: {rel}")
    return p


def run_tool(root: Path, name: str, args: dict) -> dict:
    try:
        if name == "run_shell":
            cmd = str(args.get("command", ""))
            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                   "HOME": str(root), "LANG": "C.UTF-8"}
            try:
                r = subprocess.run(["bash", "-lc", cmd], cwd=root, env=env,
                                   capture_output=True, text=True, timeout=30)
                out, code = r.stdout, r.returncode
                err = r.stderr
            except subprocess.TimeoutExpired as exc:
                out = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
                err = "timeout after 30s"
                code = 124
            return {"ok": code == 0, "exit": code,
                    "stdout": out[-4000:], "stderr": err[-4000:]}
        if name == "read_file":
            p = safe_path(root, args.get("path", ""))
            return {"ok": True, "content": p.read_text()[:8000]}
        if name == "write_file":
            p = safe_path(root, args.get("path", ""))
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(str(args.get("content", "")))
            return {"ok": True, "path": str(p.relative_to(root)),
                    "bytes": len(str(args.get("content", "")).encode())}
        if name == "list_dir":
            p = safe_path(root, args.get("path", ".") or ".")
            if not p.exists():
                return {"ok": False, "error": "no such directory"}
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
        body["thinking_budget" if backend != "llamacpp" else
             "reasoning_budget_tokens"] = reasoning_budget
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "EMPTY")})
    started = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode())
    data["_elapsed_s"] = round(time.perf_counter() - started, 3)
    return data


def read(root, rel):
    try:
        return safe_path(root, rel).read_text()
    except Exception:
        return None


def make_tasks():
    return [
        {"name": "sequential", "max_turns": 8,
         "prompt": "Task 1 (sequential). In the sandbox: write `seq/a.txt` containing "
                   "`alpha`, write `seq/b.txt` containing `beta`, then concatenate them "
                   "in that order into `seq/ab.txt`. Verify the result with read_file. "
                   "Finish with a one-line summary.",
         "checks": lambda root, tr: [
             ("seq/a.txt", (read(root, "seq/a.txt") or "").strip() == "alpha"),
             ("seq/b.txt", (read(root, "seq/b.txt") or "").strip() == "beta"),
             ("seq/ab.txt", all(x in (read(root, "seq/ab.txt") or "").lower()
                                for x in ("alpha", "beta"))),
         ]},
        {"name": "parallel", "max_turns": 10,
         "prompt": "Task 2 (parallel). Write three files `par/p.txt` = 11, "
                   "`par/q.txt` = 22, `par/r.txt` = 33 (just the number each). Then "
                   "write `par/sum.txt` = their sum. Finish with a one-line summary.",
         "checks": lambda root, tr: [
             ("par/p.txt", (read(root, "par/p.txt") or "").strip() == "11"),
             ("par/q.txt", (read(root, "par/q.txt") or "").strip() == "22"),
             ("par/r.txt", (read(root, "par/r.txt") or "").strip() == "33"),
             ("par/sum.txt", (read(root, "par/sum.txt") or "").strip() == "66"),
         ]},
        {"name": "mixed", "max_turns": 10,
         "prompt": "Task 3 (mixed). Create `mix/rows.csv` with header `n` and three "
                   "rows 10, 20, 30. Use run_shell to compute the sum of column n "
                   "and write it (nothing else) to `mix/total.txt`. Finish with a "
                   "one-line summary.",
         "checks": lambda root, tr: [
             ("mix/rows.csv", all(x in (read(root, "mix/rows.csv") or "")
                                  for x in ("10", "20", "30"))),
             ("mix/total.txt", (read(root, "mix/total.txt") or "").strip() == "60"),
             ("shell_used", any(c["name"] == "run_shell" for c in tr["calls"])),
         ]},
        {"name": "error", "max_turns": 8,
         "prompt": "Task 4 (error handling). Read `err/missing.txt`. It does not exist, "
                   "so the first attempt must fail. Recover by creating it with the "
                   "exact content `recovered` (no newline needed), then read it back. "
                   "Finish with a one-line summary.",
         "checks": lambda root, tr: [
             ("recovered", (read(root, "err/missing.txt") or "").strip() == "recovered"),
             ("saw_tool_error", any(not c["ok"] for c in tr["calls"])),
         ]},
    ]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--max-tokens", type=int, default=1024)
    ap.add_argument("--reasoning-budget", type=int, default=1024)
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata", "fermion"],
                    default="rustingstrata")
    ap.add_argument("--request-timeout", type=int, default=600)
    args = ap.parse_args()
    if Path(args.label).name != args.label or args.label in (".", ".."):
        ap.error("label must be a filename component")
    args.output.mkdir(parents=True, exist_ok=True)
    report_path = args.output / (args.label + ".checks.json")
    if report_path.exists():
        ap.error("use a fresh output/label; existing artifacts are preserved")

    root = args.output / "sandbox"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)

    started = time.perf_counter()
    tasks = []
    for task in make_tasks():
        messages = [{"role": "system", "content": SYSTEM},
                    {"role": "user", "content": task["prompt"]}]
        tr = {"name": task["name"], "prompt": task["prompt"], "turns": 0,
              "calls": [], "transcript": [], "error": None, "completed": False}
        for turn in range(task["max_turns"] + 1):
            if turn == task["max_turns"]:
                tr["error"] = "turn cap reached"
                break
            try:
                resp = chat(args.base_url, args.model, messages,
                            args.max_tokens, args.request_timeout,
                            args.reasoning_budget, args.backend)
            except Exception as exc:
                tr["error"] = f"{type(exc).__name__}: {exc}"
                break
            tr["turns"] = turn + 1
            msg = ((resp.get("choices") or [{}])[0].get("message") or {})
            calls = msg.get("tool_calls") or []
            tr["transcript"].append({"role": "assistant",
                                     "content": msg.get("content"),
                                     "tool_calls": calls})
            if not calls:
                tr["completed"] = True
                break
            messages.append({"role": "assistant", "content": msg.get("content"),
                             "tool_calls": calls})
            for call in calls:
                fn = (call.get("function") or {})
                name = fn.get("name", "")
                try:
                    fargs = json.loads(fn.get("arguments") or "{}")
                except json.JSONDecodeError:
                    fargs = {}
                result = run_tool(root, name, fargs)
                tr["calls"].append({"turn": turn + 1, "name": name,
                                    "args": fargs, "ok": bool(result.get("ok")),
                                    "result": result})
                tr["transcript"].append({"role": "tool", "name": name,
                                         "result": result})
                messages.append({"role": "tool",
                                 "tool_call_id": call.get("id", f"call_{turn}"),
                                 "content": json.dumps(result)})
        checks = task["checks"](root, tr)
        tr["checks"] = [{"name": n, "passed": bool(v)} for n, v in checks]
        tr["passed"] = sum(1 for c in tr["checks"] if c["passed"])
        tr["total"] = len(tr["checks"])
        tasks.append(tr)
        print(f"[{args.label}] {task['name']}: {tr['passed']}/{tr['total']} "
              f"in {tr['turns']} turns", flush=True)

    passed = sum(t["passed"] for t in tasks)
    total = sum(t["total"] for t in tasks)
    report = {
        "label": args.label, "model": args.model, "suite": "tools",
        "passed": passed, "total": total,
        "score_pct": round(100 * passed / max(1, total), 1),
        "tasks_completed": sum(1 for t in tasks if t["completed"]),
        "tasks_total": len(tasks),
        "turns_total": sum(t["turns"] for t in tasks),
        "tool_calls_total": sum(len(t["calls"]) for t in tasks),
        "tool_errors": sum(1 for t in tasks for c in t["calls"] if not c["ok"]),
        "elapsed_s": round(time.perf_counter() - started, 1),
        "settings": {"max_tokens": args.max_tokens,
                     "reasoning_budget": args.reasoning_budget,
                     "backend": args.backend},
        "tasks": tasks,
    }
    report_path.write_text(json.dumps(report, indent=2))
    print(json.dumps({k: report[k] for k in
                      ("label", "model", "passed", "total", "score_pct",
                       "tasks_completed", "tasks_total", "turns_total",
                       "tool_calls_total", "tool_errors", "elapsed_s")},
                     indent=2))


if __name__ == "__main__":
    main()
