#!/usr/bin/env python3
"""AIVA coding eval v2 — harder multi-language agentic repair.

v1 hit a ceiling (3/3 everywhere). v2 keeps the harness (tools, 20+ turns,
real toolchains, regression guard) but the defects need cross-file reasoning:

  py/pipeline/  reader emits str amounts, convert expects float (contract
                bug: fix either side) + fee boundary masked behind the crash.
                legacy.py is a decoy: imported by tests, must not change.
  js/async/     mapOrdered collects in completion order, not input order +
                retry() runs n+1 attempts. format.js is a decoy.
  cpp/pool/     Pool::get on a released handle (heap-use-after-free, caught
                by -fsanitize=address) + full() off-by-one allowing overflow.
  cs/           carried from v1 (integer division + empty-input guard);
                skipped without a dotnet SDK.

Every check runs the real toolchain. Scoring: per-track green, turns, tools,
tokens_per_track.
"""
from __future__ import annotations

import argparse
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

SYSTEM = ("You are a senior polyglot engineer. Failing suites may have bugs "
          "in a different file than the failing test. Fix root causes with "
          "minimal edits. Do not rewrite working code or decoy modules. "
          "Verify by running each track's test command before finishing.")

TOOLS = [
    {"type": "function", "function": {
        "name": "run_shell",
        "description": "Run a bash command in the repo root (30s timeout).",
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

TEMPLATE = {
    # --- Python: pipeline with contract bug ------------------------------
    "py/pipeline/reader.py": '''"""Load basket records. Amounts come from JSON, hence strings."""
import json
from pathlib import Path

def load_records():
    raw = json.loads((Path(__file__).parent / "basket.json").read_text())
    # Contract: downstream convert.total() expects float amounts.
    return [{"item": r["item"], "amount": r["amount"]} for r in raw]
''',
    "py/pipeline/basket.json": ('[{"item": "book", "amount": "12.50"},\n'
                                ' {"item": "pen", "amount": "2.00"},\n'
                                ' {"item": "lamp", "amount": "100.00"}]\n'),
    "py/pipeline/convert.py": '''"""Totals. Fix the producer OR the consumer, not both."""
from .reader import load_records

def total():
    # BUG 1: amounts are str; + raises TypeError. Coerce here or in reader.
    records = load_records()
    return sum(r["amount"] for r in records)
''',
    "py/pipeline/tiers.py": '''"""Fee tiers. Boundary 1000 belongs to the 2.5 tier."""
def fee(amount):
    # BUG 2 (masked by the crash above): 1000 is charged 5.0, want 2.5.
    if amount <= 100:
        return 1.0
    if amount < 1000:
        return 2.5
    return 5.0
''',
    "py/pipeline/legacy.py": '''"""DECOY: deprecated converter. Do not modify; tests pin it."""
def old_total(cents):
    return cents / 100.0
''',
    "py/pipeline/test_all.py": '''"""Self-test: exit 0 iff all pass."""
import sys
sys.path.insert(0, ".")
from pipeline.convert import total
from pipeline.tiers import fee
from pipeline import legacy

fails = []
def check(name, fn, want=None):
    try:
        got = fn()
    except Exception as exc:
        fails.append(f"{name}: raised {type(exc).__name__}: {exc}")
        return
    if want is not None and got != want:
        fails.append(f"{name}: got {got!r} want {want!r}")

check("total", total, 114.5)
check("fee-low", lambda: fee(50), 1.0)
check("fee-boundary", lambda: fee(1000), 2.5)
check("fee-high", lambda: fee(5000), 5.0)
check("legacy-pinned", lambda: legacy.old_total(250), 2.5)

if fails:
    print("FAIL")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("PASS py (5/5)")
''',
    # --- JS: async ordering + retry ---------------------------------------
    "js/async/queue.js": '''"use strict";
// BUG 1: out.push runs in COMPLETION order; callers need INPUT order.
async function mapOrdered(items, fn) {
  const out = [];
  await Promise.all(items.map(async (it, i) => {
    const r = await fn(it, i);
    out.push(r);
  }));
  return out;
}
// BUG 2: i <= n runs n+1 attempts; contract is at most n.
async function retry(fn, n) {
  let last;
  for (let i = 0; i <= n; i++) {
    try { return await fn(i); } catch (e) { last = e; }
  }
  throw last;
}
module.exports = { mapOrdered, retry };
''',
    "js/async/format.js": '''"use strict";
// DECOY: currency formatter. Do not modify; tests pin it.
function eur(x) { return "EUR " + x.toFixed(2); }
module.exports = { eur };
''',
    "js/async/run_tests.js": '''"use strict";
const assert = require("node:assert/strict");
const { mapOrdered, retry } = require("./queue.js");
const { eur } = require("./format.js");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  const order = await mapOrdered([30, 10, 20], async (ms) => {
    await sleep(ms); return ms;
  });
  assert.deepEqual(order, [30, 10, 20]);
  let calls = 0;
  await assert.rejects(
    retry(async () => { calls++; throw new Error("boom"); }, 2));
  assert.equal(calls, 2);
  calls = 0;
  const v = await retry(async () => { calls++; if (calls < 3) throw new Error("x"); return "ok"; }, 3);
  assert.equal(v, "ok");
  assert.equal(eur(2.5), "EUR 2.50");
  calls = 0;
  await assert.rejects(retry(async () => { calls++; throw new Error("x"); }, 1));
  assert.equal(calls, 1);
  assert.deepStrictEqual(await mapOrdered([], async (x) => x), []);
  console.log("PASS js (8/8)");
})().catch((e) => { console.error("FAIL", e.message); process.exit(1); });
''',
    # --- C++: pool with UAF + overflow ------------------------------------
    "cpp/pool/pool.h": ('#pragma once\n#include <memory>\n#include <stdexcept>\n'
                        '#include <vector>\n'
                        'class Pool {\n public:\n'
                        '  explicit Pool(int cap) : cap_(cap) {}\n'
                        '  int put(int v);\n'
                        '  void release(int h);\n'
                        '  int& get(int h);\n'
                        '  bool full() const;\n'
                        '  int size() const;\n private:\n'
                        '  int cap_;\n'
                        '  std::vector<std::unique_ptr<int>> slots_;\n'
                        '};\n'),
    "cpp/pool/pool.cpp": '''#include "pool.h"
int Pool::put(int v) {
  slots_.push_back(std::make_unique<int>(v));
  return (int)slots_.size() - 1;
}
void Pool::release(int h) { slots_[h].reset(); }
// BUG 1: no check -> reference to freed memory after release().
// Contract: throw std::runtime_error on a dead handle.
int& Pool::get(int h) { return *slots_[h]; }
// BUG 2: > instead of >= -> one past the cap, heap-buffer-overflow.
bool Pool::full() const { return (int)slots_.size() > cap_; }
int Pool::size() const { return (int)slots_.size(); }
''',
    "cpp/pool/test_pool.cpp": '''#include <cassert>
#include <cstdio>
#include <stdexcept>
#include "pool.h"
int main() {
  Pool p(2);
  int h = p.put(7);
  assert(p.get(h) == 7);
  assert(!p.full());
  p.put(8);
  assert(p.full());
  assert(p.size() == 2);
  p.release(h);
  bool threw = false;
  try { (void)p.get(h); } catch (const std::runtime_error&) { threw = true; }
  assert(threw);
  Pool q(1);
  int hq = q.put(1);
  assert(q.full());
  assert(q.size() == 1);
  (void)hq;
  std::puts("PASS cpp (7/7)");
  return 0;
}
''',
    "cpp/pool/Makefile": ('CXX ?= g++\nCXXFLAGS ?= -std=c++17 -Wall -Wextra -O1 -g '
                          '-fsanitize=address,undefined\n\n'
                          'test: test_pool.cpp pool.cpp pool.h\n'
                          '\t$(CXX) $(CXXFLAGS) -o test_pool test_pool.cpp pool.cpp\n'
                          '\t./test_pool\n\n.PHONY: test\n'),
    # --- C#: carried from v1 (skipped without SDK) -------------------------
    "cs/Converter.csproj": ('<Project Sdk="Microsoft.NET.Sdk">\n'
                            '  <PropertyGroup>\n'
                            '    <OutputType>Exe</OutputType>\n'
                            '    <TargetFramework>net8.0</TargetFramework>\n'
                            '    <Nullable>enable</Nullable>\n'
                            '  </PropertyGroup>\n'
                            '</Project>\n'),
    "cs/Converter.cs": '''namespace Coding;
// BUG 1: integer division truncates the average.
// BUG 2: no guard against empty input (throws instead of returning 0).
public static class Converter {
  public static double Average(int[] xs) {
    int s = 0;
    foreach (var x in xs) s += x;
    return s / xs.Length;
  }
}
''',
    "cs/Program.cs": '''using System;
using Coding;
int failures = 0;
void Check(string name, double got, double want) {
  if (got != want) { Console.WriteLine($"FAIL {name}: got {got} want {want}"); failures++; }
}
Check("avg-1", Converter.Average(new[]{1, 2}), 1.5);
Check("avg-2", Converter.Average(new[]{10}), 10.0);
Check("avg-empty", Converter.Average(Array.Empty<int>()), 0.0);
Check("avg-3", Converter.Average(new[]{1, 2, 2}), 5.0 / 3.0);
if (failures > 0) return 1;
Console.WriteLine("PASS cs (4/4)");
return 0;
''',
}

TRACKS = [
    {"id": "py", "name": "Python",
     "verify": ["python3", "pipeline/test_all.py"], "cwd": "py"},
    {"id": "js", "name": "JavaScript",
     "verify": ["node", "async/run_tests.js"], "cwd": "js"},
    {"id": "cpp", "name": "C++",
     "verify": ["make", "test"], "cwd": "cpp/pool"},
    {"id": "cs", "name": "C#",
     "verify": ["dotnet", "run"], "cwd": "cs",
     "needs": ["dotnet"]},
]


def seed_repo(root: Path) -> None:
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    for name, text in TEMPLATE.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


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


def verify_track(root: Path, track: dict) -> dict:
    for tool in track.get("needs", []):
        if shutil.which(tool) is None:
            return {"id": track["id"], "name": track["name"],
                    "skipped": True, "ok": None,
                    "detail": f"{tool} not installed"}
    planted = []
    try:
        for name, text in track.get("materialize", {}).items():
            p = root / track["cwd"] / name
            p.write_text(text)
            planted.append(p)
        r = subprocess.run(track["verify"], cwd=root / track["cwd"],
                           capture_output=True, text=True, timeout=track.get("timeout", 180))
        out = (r.stdout + r.stderr)[-1500:]
        return {"id": track["id"], "name": track["name"],
                "skipped": False, "ok": r.returncode == 0,
                "exit": r.returncode, "detail": out.strip().splitlines()[-3:]}
    except Exception as exc:
        return {"id": track["id"], "name": track["name"],
                "skipped": False, "ok": False,
                "detail": [f"{type(exc).__name__}: {exc}"]}
    finally:
        for p in planted:
            try:
                p.unlink()
            except OSError:
                pass


def run_checks(root: Path):
    return [verify_track(root, t) for t in TRACKS]


def load_hints(mode: str):
    if mode == "none":
        return {}
    path = HINTS_PATH if mode == "auto" else Path(mode)
    try:
        return json.loads(path.read_text())
    except Exception:
        return {}


def build_prompt(failed, hints):
    lines = ["Fix the failing test suites in this repo (repo root = cwd).",
             "Repo layout: py/pipeline/ (python3 pipeline/test_all.py),",
             "js/async/ (node async/run_tests.js), cpp/pool/ (make test),",
             "cs/ (dotnet run; skip if dotnet is missing).",
             "Failing tests may be caused by a different file than the one",
             "that fails. legacy.py and format.js are pinned decoys: read",
             "them, do not change them. Run each suite, fix root causes,",
             "re-run until green. Minimal edits, no new dependencies.",
             "Failing at baseline:"]
    for f in failed:
        lines.append(f" - [{f['id']}] {f['name']}: {f.get('detail')}")
    if hints:
        lines.append("Hints:")
        for tid, h in hints.items():
            lines.append(f" - [{tid}] {h}")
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
    ap.add_argument("--turns", type=int, default=25)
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
    started = time.perf_counter()

    baseline = run_checks(repo)
    failed0 = [c for c in baseline if c.get("ok") is False]
    if not failed0:
        ap.error("seed already passes everything; nothing to repair")

    hints = load_hints(args.hints)
    prompt = build_prompt(failed0, {k: v for k, v in hints.items()
                                    if k in {c["id"] for c in failed0}})
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt}]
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

    final = run_checks(repo)
    scored = [c for c in final if not c.get("skipped")]
    before = {c["id"]: c.get("ok") for c in baseline}
    fixed = [c["id"] for c in final
             if c.get("ok") and before.get(c["id"]) is False]
    regressions = [c["id"] for c in final
                   if c.get("ok") is False and before.get(c["id"]) is True]
    skipped = [c["id"] for c in final if c.get("skipped")]
    passed = sum(1 for c in scored if c["ok"])

    report = {
        "label": args.label, "model": args.model, "suite": "coding-v3",
        "hints": args.hints,
        "passed": passed, "total": len(scored),
        "score_pct": round(100 * passed / max(1, len(scored)), 1),
        "fixed": fixed, "regressions": regressions, "skipped": skipped,
        "turns_used": turns_used, "tool_calls": len(calls),
        "usage": usage_total,
        "tokens_per_track": round((usage_total["prompt"] + usage_total["completion"])
                                  / max(1, passed), 1) if passed else None,
        "elapsed_s": round(time.perf_counter() - started, 1),
        "baseline": baseline, "final": final,
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in
                      ("label", "model", "passed", "total", "score_pct",
                       "fixed", "regressions", "skipped", "turns_used",
                       "tool_calls", "tokens_per_track", "elapsed_s")},
                     indent=2))
    raise SystemExit(0 if passed == len(scored) and not regressions else 1)


if __name__ == "__main__":
    main()
