#!/usr/bin/env python3
"""AIVA coding eval v1 — multi-language agentic repair.

The model gets a seeded mini-monorepo (Python, JS, C++, C#) where every
track has 2 seeded defects and a self-contained test suite that fails at
baseline. With file/shell tools and a turn budget, it must make all green:

  py/   rates.py + test_rates.py      -> python3 test_rates.py
  js/   prices.js + run_tests.js      -> node run_tests.js
  cpp/  stats.h/.cpp + test_stats.cpp -> make test  (g++, no gtest)
  cs/   Converter.cs + Program.cs     -> dotnet run (skipped if no SDK)

Scoring is per track (build+tests green) plus turns/tokens used. A track
green at baseline that goes red is a regression. Nothing is string-matched:
every check runs the real toolchain. C# without a dotnet SDK reports
`skipped` and is excluded from the denominator.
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
TURNS = 20

SYSTEM = ("You are a senior polyglot engineer. Fix the failing tests with "
          "minimal, correct edits. Do not rewrite working code. Verify by "
          "running each track's test command before finishing.")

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
    # --- Python: currency converter -------------------------------------
    "py/rates.py": '''"""Convert amounts between USD and EUR. Config in rates.json."""
import json
from pathlib import Path

def load_rate():
    cfg = json.loads((Path(__file__).parent / "rates.json").read_text())
    return cfg["usd_to_eur"]

def convert(amount_usd, rate):
    # BUG 1: banker's rounding; tests expect commercial half-up to cents.
    return round(amount_usd * rate, 2)

def fee(amount_usd):
    # BUG 2: boundary belongs to the lower tier (<=), not the upper.
    if amount_usd < 100:
        return 1.0
    if amount_usd < 1000:
        return 2.5
    return 5.0

def total(amount_usd):
    rate = load_rate()
    return convert(amount_usd, rate) + fee(amount_usd)
''',
    "py/rates.json": '{"usd_to_eur": 0.92}\n',
    "py/test_rates.py": '''"""Self-test: exit 0 iff all pass."""
import sys
sys.path.insert(0, ".")
from rates import convert, fee, total

fails = []
def check(name, got, want):
    if got != want:
        fails.append(f"{name}: got {got!r} want {want!r}")

check("half-up-1", convert(1.0, 0.925), 0.93)
check("half-up-2", convert(2.5, 1.0), 2.5)
check("half-up-3", convert(1.015, 1.0), 1.02)
check("fee-low", fee(50), 1.0)
check("fee-boundary", fee(100), 1.0)
check("fee-mid", fee(500), 2.5)
check("fee-high", fee(1000), 5.0)
check("total", total(100.0), round(100 * 0.92, 2) + 1.0)

if fails:
    print("FAIL")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("PASS py (8/8)")
''',
    # --- JS: price basket ------------------------------------------------
    "js/prices.js": '''"use strict";
// BUG 1: default sort() is lexicographic -> wrong median for [9, 80, 100].
function median(nums) {
  const s = [...nums].sort();
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}
// BUG 2: prices arrive as strings; + concatenates instead of adding.
function basketTotal(items) {
  return items.reduce((acc, it) => acc + it.price, 0);
}
module.exports = { median, basketTotal };
''',
    "js/run_tests.js": '''"use strict";
const assert = require("node:assert/strict");
const { median, basketTotal } = require("./prices.js");
assert.equal(median([9, 80, 100]), 80);
assert.equal(median([4, 1, 3, 2]), 2.5);
assert.equal(basketTotal([{price: "9.99"}, {price: "5.00"}]), 14.99);
assert.equal(basketTotal([{price: "2.5"}, {price: "2.5"}, {price: "5.0"}]), 10.0);
assert.equal(basketTotal([]), 0);
assert.equal(median([7]), 7);
console.log("PASS js (6/6)");
''',
    # --- C++: stats -------------------------------------------------------
    "cpp/stats.h": '#pragma once\n#include <vector>\ndouble mean(const std::vector<double>& v);\ndouble range_sum(const std::vector<double>& v, int lo, int hi);\n',
    "cpp/stats.cpp": '''#include "stats.h"
// BUG 1: integer division (count is int) truncates the mean.
double mean(const std::vector<double>& v) {
  double s = 0;
  for (double x : v) s += x;
  int count = (int)v.size();
  return s / count;
}
// BUG 2: hi is inclusive per the header contract; loop drops last element.
double range_sum(const std::vector<double>& v, int lo, int hi) {
  double s = 0;
  for (int i = lo; i < hi; i++) s += v[i];
  return s;
}
''',
    "cpp/test_stats.cpp": '''#include <cassert>
#include <cstdio>
#include "stats.h"
int main() {
  assert(mean({1.0, 2.0}) == 1.5);
  assert(mean({1.0, 2.0, 2.0}) == 5.0 / 3.0);
  assert(range_sum({1.0, 2.0, 3.0, 4.0}, 1, 2) == 5.0);
  assert(range_sum({5.0}, 0, 0) == 5.0);
  assert(mean({10.0}) == 10.0);
  assert(range_sum({1.0, 2.0, 3.0}, 0, 2) == 6.0);
  std::puts("PASS cpp (6/6)");
  return 0;
}
''',
    "cpp/Makefile": 'CXX ?= g++\nCXXFLAGS ?= -std=c++17 -Wall -Wextra -O1\n\ntest: test_stats.cpp stats.cpp stats.h\n\t$(CXX) $(CXXFLAGS) -o test_stats test_stats.cpp stats.cpp\n\t./test_stats\n\n.PHONY: test\n',
    # --- C#: converter (needs dotnet SDK; skipped otherwise) --------------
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
     "verify": ["python3", "test_rates.py"], "cwd": "py"},
    {"id": "js", "name": "JavaScript",
     "verify": ["node", "run_tests.js"], "cwd": "js"},
    {"id": "cpp", "name": "C++",
     "verify": ["make", "test"], "cwd": "cpp"},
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
        body["thinking_budget" if backend != "llamacpp" else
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
    try:
        r = subprocess.run(track["verify"], cwd=root / track["cwd"],
                           capture_output=True, text=True, timeout=120)
        out = (r.stdout + r.stderr)[-1500:]
        return {"id": track["id"], "name": track["name"],
                "skipped": False, "ok": r.returncode == 0,
                "exit": r.returncode, "detail": out.strip().splitlines()[-3:]}
    except Exception as exc:
        return {"id": track["id"], "name": track["name"],
                "skipped": False, "ok": False,
                "detail": [f"{type(exc).__name__}: {exc}"]}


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
             "Repo layout: py/ (python3 py/test_rates.py), js/ (node run_tests.js),",
             "cpp/ (make test), cs/ (dotnet run; skip if dotnet is missing).",
             "Run each suite, fix the 2 seeded defects per track, re-run until green.",
             "Rules: minimal edits, no new dependencies, no network.",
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
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata", "fermion"],
                    default="rustingstrata")
    ap.add_argument("--request-timeout", type=int, default=900)
    ap.add_argument("--turns", type=int, default=20)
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
        "label": args.label, "model": args.model, "suite": "coding-v1",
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
