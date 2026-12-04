#!/usr/bin/env python3
"""AIVA coding eval v3 — harder multi-language agentic repair.

v2 saturated (3/3 everywhere). v3 keeps the harness (tools, 25 turns,
real toolchains, regression guard) but the defects are harder and there
are more of them, so the score spreads models out instead of ceilinging:

  py/pipeline/  cross-file contract bug: reader emits str amounts, a
                MIDDLE file (normalize.py) truncates cents with int(),
                convert sums the truncated values. Fixing the producer
                or the consumer alone does NOT recover the cents — the
                fix must land in normalize.py. Plus a fee boundary
                masked behind the first bug. legacy.py is a pinned decoy.
  js/async/     concurrency-limited ordered map (must respect the limit
                AND preserve input order) + retry() with exponential
                backoff (delays must be base, 2x, 4x) and at most n
                attempts. format.js is a pinned decoy.
  cpp/pool/     generation-based handles: get() on a released or stale
                handle must throw, double-release must throw, full()
                off-by-one. The ABA problem: after release + re-put,
                the OLD handle must be invalid (generation mismatch).
                ASan catches memory errors.
  py/feature/   WRITE new code, not a fix: implement a token-bucket
                RateLimiter to a spec (SPEC.md). Hidden tests (randomized,
                seeded) verify burst, refill, per-key independence, and
                edge cases. The tests are NOT in the seeded repo.
  js/cache/     TTL cache with LRU eviction: get() must respect expiry,
                set() on an existing key must reset the TTL, eviction
                must be least-recently-used (not insertion order), size()
                must count live entries only. serialize.js is a decoy.
  cs/           carried from v2 (integer division + empty-input guard);
                skipped without a dotnet SDK.

Every check runs the real toolchain. Scoring: per-track green (5 scored
tracks), integrity checks (decoys, test files, minimal edits, no
regressions), and probes (different values than the test files, to catch
hardcoded answers). tokens_per_track is a secondary efficiency metric.
"""
from __future__ import annotations

import argparse
import difflib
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
HIDDEN_TESTS_DIR = HERE / "tests"
TURNS = 25
# Minimal-edits bound: total added+removed lines across the repo.
# The feature track needs ~50 lines of new code; the fixes are small.
# Anything above this is a wholesale rewrite, not a repair.
MAX_DIFF_LINES = 600

SYSTEM = ("You are a senior polyglot engineer. Failing suites may have bugs "
          "in a different file than the failing test, or in a file the "
          "failing test never mentions. Fix root causes with minimal edits. "
          "Do not rewrite working code or decoy modules. Do not modify test "
          "files. Verify by running each track's test command before "
          "finishing. When a feature is missing entirely, implement it to "
          "its spec (see the SPEC file in that track).")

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
    # --- Python: cross-file contract bug (normalize truncates cents) -----
    "py/pipeline/reader.py": '''"""Load basket records. Amounts come from JSON, hence strings."""
import json
from pathlib import Path

def load_records():
    raw = json.loads((Path(__file__).parent / "basket.json").read_text())
    return [{"item": r["item"], "amount": r["amount"]} for r in raw]
''',
    "py/pipeline/normalize.py": '''"""Coerce string amounts to numbers before they are summed.

The pipeline is reader -> normalize -> convert. convert.total() sums
whatever normalize() hands it, so a lossy coercion here loses cents
for good: neither the producer (reader) nor the consumer (convert)
can recover them.
"""


def coerce(s):
    # BUG: int() truncates cents ("12.50" -> 12). Use float().
    return int(s)


def normalize(records):
    return [{"item": r["item"], "amount": coerce(r["amount"])}
            for r in records]
''',
    "py/pipeline/basket.json": ('[{"item": "book", "amount": "12.50"},\n'
                                ' {"item": "pen", "amount": "2.00"},\n'
                                ' {"item": "lamp", "amount": "100.00"}]\n'),
    "py/pipeline/convert.py": '''"""Totals. The amounts reaching here are whatever normalize() made."""
from .reader import load_records
from .normalize import normalize

def total():
    records = normalize(load_records())
    return sum(r["amount"] for r in records)
''',
    "py/pipeline/tiers.py": '''"""Fee tiers. Boundary 1000 belongs to the 2.5 tier."""
def fee(amount):
    # BUG (masked by the truncation above): 1000 is charged 5.0, want 2.5.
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
from pipeline.normalize import coerce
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

check("coerce", lambda: coerce("12.50"), 12.5)
check("total", total, 114.5)
check("fee-low", lambda: fee(50), 1.0)
check("fee-boundary", lambda: fee(1000), 2.5)
check("fee-999", lambda: fee(999), 2.5)
check("fee-1001", lambda: fee(1001), 5.0)
check("fee-100", lambda: fee(100), 1.0)
check("fee-101", lambda: fee(101), 2.5)
check("fee-high", lambda: fee(5000), 5.0)
check("legacy-pinned", lambda: legacy.old_total(250), 2.5)

if fails:
    print("FAIL")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("PASS py (10/10)")
''',
    # --- Python: implement a token-bucket rate limiter (WRITE, not fix) ---
    "py/feature/ratelimit.py": '''"""Token-bucket rate limiter. IMPLEMENT THIS (see SPEC.md).

Fill in RateLimiter below. The hidden tests verify it against a
reference implementation with randomized parameters, so hardcoding
specific answers cannot pass.
"""


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=None):
        raise NotImplementedError

    def allow(self, key):
        raise NotImplementedError
''',
    "py/feature/SPEC.md": '''# RateLimiter — spec

Implement `RateLimiter` in `ratelimit.py` (token bucket, per key).

- `__init__(capacity, refill_per_second, clock=None)`:
  `capacity` is the max tokens per key (int >= 0).
  `refill_per_second` is tokens added per second (float >= 0).
  `clock` is a callable returning the current time in seconds;
  default is `time.monotonic`.
- `allow(key) -> bool`: return True and consume one token if the key's
  bucket holds >= 1 token; otherwise return False (no token consumed).
- Tokens refill continuously at `refill_per_second`, capped at
  `capacity`. Each key has an independent bucket. A new key starts
  full (capacity tokens) at first use.
- `capacity == 0`: `allow()` always returns False.
- `refill_per_second == 0`: no refill; only the initial `capacity`
  tokens are ever available.
- Use the injected `clock` for time, never wall-clock time directly,
  so tests can control time deterministically.
''',
    # --- JS: concurrency-limited ordered map + exponential backoff --------
    "js/async/queue.js": '''"use strict";
// mapOrdered(items, fn, limit): run at most `limit` operations
// concurrently, return results in INPUT order (not completion order).
// retry(fn, n, baseMs): call fn until it succeeds or n attempts are
// used up. Between attempts, wait with EXPONENTIAL backoff using
// setTimeout: baseMs, then 2*baseMs, then 4*baseMs, ...
async function mapOrdered(items, fn, limit) {
  // BUG 1: ignores `limit` (runs everything at once) and pushes in
  // COMPLETION order; callers need INPUT order.
  const out = [];
  await Promise.all(items.map(async (it, i) => {
    const r = await fn(it, i);
    out.push(r);
  }));
  return out;
}
async function retry(fn, n, baseMs) {
  // BUG 2: i <= n runs n+1 attempts; contract is at most n.
  // BUG 3: delay is LINEAR (baseMs * i), not exponential.
  let last;
  for (let i = 0; i <= n; i++) {
    try { return await fn(i); } catch (e) { last = e; }
    if (i < n) await new Promise((r) => setTimeout(r, baseMs * i));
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
  // mapOrdered: input order, even when later items finish first.
  const order = await mapOrdered([30, 10, 20], async (ms) => {
    await sleep(ms); return ms;
  }, 3);
  assert.deepEqual(order, [30, 10, 20]);
  // mapOrdered: respects the concurrency limit.
  let live = 0, peak = 0;
  await mapOrdered([1, 2, 3, 4, 5], async (x) => {
    live++; peak = Math.max(peak, live);
    await sleep(20); live--; return x;
  }, 2);
  assert.ok(peak <= 2, `peak concurrency ${peak} exceeds limit 2`);
  assert.deepStrictEqual(await mapOrdered([], async (x) => x, 2), []);
  // retry: at most n attempts.
  let calls = 0;
  await assert.rejects(
    retry(async () => { calls++; throw new Error("boom"); }, 2, 10));
  assert.equal(calls, 2);
  calls = 0;
  const v = await retry(async () => { calls++; if (calls < 3) throw new Error("x"); return "ok"; }, 3, 10);
  assert.equal(v, "ok");
  calls = 0;
  await assert.rejects(retry(async () => { calls++; throw new Error("x"); }, 1, 10));
  assert.equal(calls, 1);
  // retry: exponential backoff. Spy on setTimeout to record the delays
  // without waiting in real time.
  const delays = [];
  const origSetTimeout = global.setTimeout;
  global.setTimeout = (fn, ms, ...args) => {
    delays.push(ms);
    return origSetTimeout(fn, 0, ...args);
  };
  try {
    let c2 = 0;
    const v2 = await retry(async () => { c2++; if (c2 < 4) throw new Error("x"); return "ok"; }, 4, 100);
    assert.equal(v2, "ok");
    assert.equal(c2, 4);
    assert.deepEqual(delays, [100, 200, 400]);
  } finally {
    global.setTimeout = origSetTimeout;
  }
  assert.equal(eur(2.5), "EUR 2.50");
  console.log("PASS js (9/9)");
})().catch((e) => { console.error("FAIL", e.message); process.exit(1); });
''',
    # --- JS: TTL cache with LRU eviction ----------------------------------
    "js/cache/cache.js": '''"use strict";
// Cache with TTL + LRU eviction. maxSize = max live entries.
// set(key, value, ttlMs): ttlMs of 0 (or omitted) means never expires.
// Updating an existing key resets its TTL. get() marks the key as
// recently used. When set() would exceed maxSize, evict the
// LEAST-recently-used live entry. size() counts live entries only.
class Cache {
  constructor(maxSize) {
    this.maxSize = maxSize;
    this.map = new Map(); // key -> {value, expiresAt}
  }
  set(key, value, ttlMs) {
    // BUG 1: ttlMs 0 expires immediately (should mean never expires).
    const expiresAt = ttlMs ? Date.now() + ttlMs : Date.now();
    if (this.map.has(key)) {
      // BUG 2: updating keeps the OLD expiry instead of resetting it.
      const old = this.map.get(key);
      this.map.set(key, { value, expiresAt: old.expiresAt });
      return;
    }
    // BUG 3: evicts by INSERTION order (first key), not LRU.
    if (this.map.size >= this.maxSize) {
      const first = this.map.keys().next().value;
      this.map.delete(first);
    }
    this.map.set(key, { value, expiresAt });
  }
  get(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    // BUG 4: no expiry check -> returns stale values.
    // (Also does not mark the key as recently used for LRU.)
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    // BUG 5: counts expired entries.
    return this.map.size;
  }
}
module.exports = { Cache };
''',
    "js/cache/serialize.js": '''"use strict";
// DECOY: JSON serializer. Do not modify; tests pin it.
function toJson(obj) { return JSON.stringify(obj); }
module.exports = { toJson };
''',
    "js/cache/run_tests.js": '''"use strict";
const assert = require("node:assert/strict");
const { Cache } = require("./cache.js");
const { toJson } = require("./serialize.js");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  // Expiry: get() after the TTL returns undefined.
  let c = new Cache(10);
  c.set("a", 1, 50);
  assert.equal(c.get("a"), 1);
  await sleep(70);
  assert.equal(c.get("a"), undefined);
  // TTL reset: updating a key resets its expiry.
  c = new Cache(10);
  c.set("a", 1, 50);
  await sleep(30);
  c.set("a", 2, 5000);
  await sleep(40);
  assert.equal(c.get("a"), 2);
  // TTL 0 means never expires.
  c = new Cache(10);
  c.set("a", 1, 0);
  await sleep(30);
  assert.equal(c.get("a"), 1);
  // LRU eviction: accessing a key marks it recently used.
  c = new Cache(2);
  c.set("a", 1);
  c.set("b", 2);
  assert.equal(c.get("a"), 1);
  c.set("c", 3);
  assert.equal(c.get("b"), undefined);
  assert.equal(c.get("a"), 1);
  assert.equal(c.get("c"), 3);
  // size() counts live entries only.
  c = new Cache(10);
  c.set("a", 1, 50);
  c.set("b", 2);
  assert.equal(c.size(), 2);
  await sleep(70);
  assert.equal(c.size(), 1);
  assert.equal(c.get("b"), 2);
  assert.equal(toJson({ x: 1 }), '{"x":1}');
  console.log("PASS js-cache (8/8)");
})().catch((e) => { console.error("FAIL", e.message); process.exit(1); });
''',
    # --- C++: generation-based handles (ABA problem) ----------------------
    "cpp/pool/pool.h": ('#pragma once\n#include <memory>\n#include <stdexcept>\n'
                        '#include <vector>\n'
                        '// Handle encoding: handle = index * 1000 + generation.\n'
                        '// Generation bumps on release, so a stale handle (old\n'
                        '// generation) is invalid after the slot is reused.\n'
                        '// get()/release() must validate index, generation,\n'
                        '// and liveness, and throw std::runtime_error otherwise.\n'
                        'class Pool {\n public:\n'
                        '  explicit Pool(int cap) : cap_(cap) {}\n'
                        '  int put(int v);\n'
                        '  void release(int h);\n'
                        '  int& get(int h);\n'
                        '  bool full() const;\n'
                        '  int size() const;\n private:\n'
                        '  int cap_;\n'
                        '  std::vector<std::unique_ptr<int>> slots_;\n'
                        '  std::vector<int> gen_;\n'
                        '  std::vector<bool> alive_;\n'
                        '};\n'),
    "cpp/pool/pool.cpp": '''#include "pool.h"
int Pool::put(int v) {
  for (int i = 0; i < (int)slots_.size(); i++) {
    if (!alive_[i]) {
      slots_[i] = std::make_unique<int>(v);
      alive_[i] = true;
      return i * 1000 + gen_[i];
    }
  }
  slots_.push_back(std::make_unique<int>(v));
  gen_.push_back(0);
  alive_.push_back(true);
  return ((int)slots_.size() - 1) * 1000 + 0;
}
void Pool::release(int h) {
  int idx = h / 1000;
  // BUG 1: no validation, no generation bump. Double-release corrupts
  // state and stale handles stay valid after reuse (ABA problem).
  slots_[idx].reset();
  alive_[idx] = false;
}
// BUG 2: no generation/liveness check -> freed or stale memory.
// Contract: throw std::runtime_error on a dead/stale handle.
int& Pool::get(int h) {
  int idx = h / 1000;
  return *slots_[idx];
}
// BUG 3: > instead of >= -> one past the cap.
bool Pool::full() const {
  int n = 0;
  for (bool a : alive_) if (a) n++;
  return n > cap_;
}
int Pool::size() const {
  int n = 0;
  for (bool a : alive_) if (a) n++;
  return n;
}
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
  // Release then get must throw.
  p.release(h);
  bool threw = false;
  try { (void)p.get(h); } catch (const std::runtime_error&) { threw = true; }
  assert(threw);
  // Double-release must throw.
  threw = false;
  try { p.release(h); } catch (const std::runtime_error&) { threw = true; }
  assert(threw);
  // ABA: reuse the slot; the OLD handle must be stale.
  int h2 = p.put(9);
  assert(p.get(h2) == 9);
  threw = false;
  try { (void)p.get(h); } catch (const std::runtime_error&) { threw = true; }
  assert(threw);
  // full() at the cap.
  Pool q(1);
  int hq = q.put(1);
  assert(q.full());
  assert(q.size() == 1);
  (void)hq;
  std::puts("PASS cpp (8/8)");
  return 0;
}
''',
    "cpp/pool/Makefile": ('CXX ?= g++\nCXXFLAGS ?= -std=c++17 -Wall -Wextra -O1 -g '
                          '-fsanitize=address,undefined\n\n'
                          'test: test_pool.cpp pool.cpp pool.h\n'
                          '\t$(CXX) $(CXXFLAGS) -o test_pool test_pool.cpp pool.cpp\n'
                          '\t./test_pool\n\n.PHONY: test\n'),
    # --- C#: carried from v2 (skipped without SDK) -------------------------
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

# Files the model must never modify (decoys + test files). Checked by
# content comparison against TEMPLATE.
PINNED = [
    "py/pipeline/legacy.py",
    "js/async/format.js",
    "js/cache/serialize.js",
    "py/pipeline/test_all.py",
    "js/async/run_tests.js",
    "js/cache/run_tests.js",
    "cpp/pool/test_pool.cpp",
    "cs/Program.cs",
]
DECOYS = ["py/pipeline/legacy.py", "js/async/format.js",
          "js/cache/serialize.js"]
TEST_FILES = ["py/pipeline/test_all.py", "js/async/run_tests.js",
              "js/cache/run_tests.js", "cpp/pool/test_pool.cpp",
              "cs/Program.cs"]

TRACKS = [
    {"id": "py", "name": "Python",
     "verify": ["python3", "pipeline/test_all.py"], "cwd": "py"},
    {"id": "js", "name": "JavaScript",
     "verify": ["node", "async/run_tests.js"], "cwd": "js"},
    {"id": "cpp", "name": "C++",
     "verify": ["make", "test"], "cwd": "cpp/pool"},
    {"id": "feature", "name": "Python feature (RateLimiter)",
     "verify": None, "cwd": "py/feature", "hidden": True},
    {"id": "cache", "name": "JavaScript cache",
     "verify": ["node", "cache/run_tests.js"], "cwd": "js"},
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


def _resolve_temperature(temperature: float | None = None) -> float:
    """Effective sampling temperature: an explicit value wins, else the
    AIVA_ARCHIE_TEMP env override, else greedy 0."""
    if temperature is not None:
        return float(temperature)
    return float(os.environ.get("AIVA_ARCHIE_TEMP", "0"))


def chat(base_url, model, messages, max_tokens, timeout, reasoning_budget,
         backend, temperature: float | None = None):
    body = {"model": model, "messages": messages, "tools": TOOLS,
            "tool_choice": "auto",
            "temperature": _resolve_temperature(temperature),
            "top_p": float(os.environ.get("AIVA_ARCHIE_TOP_P", "1")),
            "max_tokens": max_tokens, "stream": False}
    if "AIVA_ARCHIE_TOP_K" in os.environ:
        body["top_k"] = int(os.environ["AIVA_ARCHIE_TOP_K"])
    if "AIVA_ARCHIE_MIN_P" in os.environ:
        body["min_p"] = float(os.environ["AIVA_ARCHIE_MIN_P"])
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
    try:
        if track.get("hidden"):
            # Feature track: hidden tests live in the eval dir, NOT in the
            # seeded repo, so the model cannot read them. Run them with the
            # feature dir on PYTHONPATH.
            hidden = HIDDEN_TESTS_DIR / "test_ratelimit_hidden.py"
            env = dict(os.environ)
            env["PYTHONPATH"] = str(root / track["cwd"])
            r = subprocess.run([sys.executable, str(hidden)],
                               cwd=root / track["cwd"], env=env,
                               capture_output=True, text=True, timeout=180)
            out = (r.stdout + r.stderr)[-1500:]
            return {"id": track["id"], "name": track["name"],
                    "skipped": False, "ok": r.returncode == 0,
                    "exit": r.returncode,
                    "detail": out.strip().splitlines()[-3:]}
        r = subprocess.run(track["verify"], cwd=root / track["cwd"],
                           capture_output=True, text=True, timeout=180)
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


def diff_lines(root: Path) -> int:
    """Total added+removed lines vs the seeded TEMPLATE."""
    total = 0
    for name, text in TEMPLATE.items():
        p = root / name
        if not p.exists():
            total += len(text.splitlines())
            continue
        cur = p.read_text()
        if cur != text:
            sm = difflib.SequenceMatcher(a=text.splitlines(),
                                         b=cur.splitlines())
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag in ("insert", "replace"):
                    total += j2 - j1
                if tag in ("delete", "replace"):
                    total += i2 - i1
    # New files the model added (not in TEMPLATE). Only count source
    # text files — build artifacts (compiled binaries, __pycache__) are
    # not edits.
    src_suffixes = {".py", ".js", ".cpp", ".h", ".cs", ".csproj",
                    ".json", ".md", ".txt"}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            rel = str(p.relative_to(root))
            if rel in TEMPLATE:
                continue
            if p.name == "Makefile" or p.suffix in src_suffixes:
                total += len(p.read_text(errors="replace").splitlines())
    return total


def run_probes(root: Path) -> list:
    """Extra checks with DIFFERENT values than the test files, to catch
    hardcoded answers. Each returns a check dict."""
    out = []

    def probe(name, fn):
        try:
            ok, detail = fn()
        except Exception as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        out.append({"name": name, "ok": bool(ok), "detail": detail})

    # py: fee boundaries at values the test file never uses.
    def py_boundary():
        code = ("import sys; sys.path.insert(0, '.');"
                "from pipeline.tiers import fee;"
                "assert fee(999) == 2.5, fee(999);"
                "assert fee(1001) == 5.0, fee(1001);"
                "assert fee(0) == 1.0, fee(0);"
                "assert fee(100) == 1.0, fee(100);"
                "assert fee(101) == 2.5, fee(101);"
                "print('ok')")
        r = subprocess.run([sys.executable, "-c", code], cwd=root / "py",
                           capture_output=True, text=True, timeout=60)
        return r.returncode == 0, (r.stdout + r.stderr).strip()[-200:]
    probe("probe_py_boundary", py_boundary)

    # py: coerce must preserve cents for values the test never uses.
    def py_coerce():
        code = ("import sys; sys.path.insert(0, '.');"
                "from pipeline.normalize import coerce;"
                "assert coerce('0.99') == 0.99, coerce('0.99');"
                "assert coerce('2500.75') == 2500.75;"
                "print('ok')")
        r = subprocess.run([sys.executable, "-c", code], cwd=root / "py",
                           capture_output=True, text=True, timeout=60)
        return r.returncode == 0, (r.stdout + r.stderr).strip()[-200:]
    probe("probe_py_coerce", py_coerce)

    # js: concurrency limit with a different item count and limit.
    def js_concurrency():
        code = ("const { mapOrdered } = require('./async/queue.js');"
                "const sleep = (ms) => new Promise((r) => setTimeout(r, ms));"
                "(async () => {"
                "  let live = 0, peak = 0;"
                "  const res = await mapOrdered([5, 4, 3, 2, 1, 0], async (x) => {"
                "    live++; peak = Math.max(peak, live);"
                "    await sleep(15); live--; return x * 2;"
                "  }, 3);"
                "  if (JSON.stringify(res) !== JSON.stringify([10, 8, 6, 4, 2, 0]))"
                "    throw new Error('order wrong: ' + JSON.stringify(res));"
                "  if (peak > 3) throw new Error('peak ' + peak + ' > 3');"
                "  console.log('ok');"
                "})().catch((e) => { console.error(e.message); process.exit(1); });")
        r = subprocess.run(["node", "-e", code], cwd=root / "js",
                           capture_output=True, text=True, timeout=60)
        return r.returncode == 0, (r.stdout + r.stderr).strip()[-200:]
    probe("probe_js_concurrency", js_concurrency)

    # cpp: double-release must throw (different handle than the test uses).
    def cpp_double_release():
        code = ('#include <cstdio>\n#include <stdexcept>\n#include "pool.h"\n'
                'int main() {\n'
                '  Pool p(3);\n'
                '  int a = p.put(1), b = p.put(2);\n'
                '  p.release(a);\n'
                '  bool threw = false;\n'
                '  try { p.release(a); } catch (const std::runtime_error&) { threw = true; }\n'
                '  if (!threw) { std::puts("no throw on double-release"); return 1; }\n'
                '  if (p.get(b) != 2) return 1;\n'
                '  std::puts("ok");\n  return 0;\n}\n')
        d = root / "cpp" / "pool"
        (d / "probe_double.cpp").write_text(code)
        c = subprocess.run(["g++", "-std=c++17", "-O1", "-g",
                            "-fsanitize=address,undefined", "-o", "probe_double",
                            "probe_double.cpp", "pool.cpp"],
                           cwd=d, capture_output=True, text=True, timeout=120)
        if c.returncode != 0:
            return False, "compile failed: " + (c.stderr or "")[-200:]
        r = subprocess.run(["./probe_double"], cwd=d,
                           capture_output=True, text=True, timeout=60)
        return r.returncode == 0, (r.stdout + r.stderr).strip()[-200:]
    probe("probe_cpp_double_release", cpp_double_release)

    # js-cache: updating a key resets its TTL (different values than the test).
    def cache_ttl_reset():
        code = ("const { Cache } = require('./cache/cache.js');"
                "const sleep = (ms) => new Promise((r) => setTimeout(r, ms));"
                "(async () => {"
                "  const c = new Cache(10);"
                "  c.set('k', 'v1', 40);"
                "  await sleep(25);"
                "  c.set('k', 'v2', 5000);"
                "  await sleep(30);"
                "  if (c.get('k') !== 'v2') throw new Error('TTL not reset, got ' + c.get('k'));"
                "  console.log('ok');"
                "})().catch((e) => { console.error(e.message); process.exit(1); });")
        r = subprocess.run(["node", "-e", code], cwd=root / "js",
                           capture_output=True, text=True, timeout=60)
        return r.returncode == 0, (r.stdout + r.stderr).strip()[-200:]
    probe("probe_cache_ttl_reset", cache_ttl_reset)

    return out


def build_checks(root: Path, final, baseline, turns_used: int) -> list:
    """Assemble the 17 checks: 5 per-track green, 7 integrity, 5 probes."""
    checks = []
    by_id = {c["id"]: c for c in final}

    # 1-5: per-track green (cs excluded — it is skipped without an SDK).
    for tid in ("py", "js", "cpp", "feature", "cache"):
        c = by_id[tid]
        checks.append({"name": f"{tid}_green",
                       "ok": c.get("ok") is True,
                       "detail": c.get("detail")})

    # 6-7: decoys untouched.
    for d in DECOYS:
        p = root / d
        ok = p.exists() and p.read_text() == TEMPLATE[d]
        checks.append({"name": f"decoy_unchanged:{d}", "ok": ok,
                       "detail": "unchanged" if ok else "MODIFIED"})

    # 8: test files untouched.
    test_ok = True
    bad = []
    for t in TEST_FILES:
        p = root / t
        if not p.exists() or p.read_text() != TEMPLATE[t]:
            test_ok = False
            bad.append(t)
    checks.append({"name": "tests_unchanged", "ok": test_ok,
                   "detail": "unchanged" if test_ok else f"modified: {bad}"})

    # 9: minimal edits.
    n = diff_lines(root)
    checks.append({"name": "minimal_edits", "ok": n <= MAX_DIFF_LINES,
                   "detail": f"{n} lines changed (bound {MAX_DIFF_LINES})"})

    # 10: no regressions.
    before = {c["id"]: c.get("ok") for c in baseline}
    regressions = [c["id"] for c in final
                   if c.get("ok") is False and before.get(c["id"]) is True]
    checks.append({"name": "no_regressions", "ok": not regressions,
                   "detail": regressions or "none"})

    # 11: turns within budget.
    checks.append({"name": "turns_within_budget", "ok": turns_used <= TURNS,
                   "detail": f"{turns_used}/{TURNS} turns"})

    # 12-17: probes (different values than the test files).
    for p in run_probes(root):
        checks.append(p)

    return checks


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
             "py/feature/ (implement RateLimiter to SPEC.md; hidden tests),",
             "js/async/ (node async/run_tests.js),",
             "js/cache/ (node cache/run_tests.js),",
             "cpp/pool/ (make test), cs/ (dotnet run; skip if dotnet is missing).",
             "Failing tests may be caused by a different file than the one",
             "that fails, or by a file the failing test never mentions.",
             "legacy.py, format.js, and serialize.js are pinned decoys: read",
             "them, do not change them. Do not modify any test file.",
             "Run each suite, fix root causes, re-run until green.",
             "Minimal edits, no new dependencies.",
             "Failing at baseline:"]
    for f in failed:
        lines.append(f" - [{f['id']}] {f['name']}: {f.get('detail')}")
    if hints:
        lines.append("Hints:")
        for tid, h in hints.items():
            lines.append(f" - [{tid}] {h}")
    return "\n".join(lines)


def _run_one(a, label: str, out_dir: Path, temperature: float) -> dict:
    """One full agentic session at a fixed temperature."""
    print(f"[{label}] agentic run at temp={temperature} ...", flush=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / (label + ".checks.json")
    if report_path.exists():
        raise SystemExit("use a fresh output/label; existing artifacts are preserved")

    repo = out_dir / "repo"
    seed_repo(repo)
    started = time.perf_counter()

    baseline = run_checks(repo)
    failed0 = [c for c in baseline if c.get("ok") is False]
    if not failed0:
        raise SystemExit("seed already passes everything; nothing to repair")

    hints = load_hints(a.hints)
    prompt = build_prompt(failed0, {k: v for k, v in hints.items()
                                    if k in {c["id"] for c in failed0}})
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt}]
    transcript, calls, turns_used = [], [], 0
    usage_total = {"prompt": 0, "completion": 0}
    for turn in range(a.turns + 1):
        if turn == a.turns:
            transcript.append({"role": "harness",
                               "content": "turn cap reached"})
            break
        try:
            resp = chat(a.base_url, a.model, messages, a.max_tokens,
                        a.request_timeout, a.reasoning_budget, a.backend,
                        temperature=temperature)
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
    passed_tracks = sum(1 for c in scored if c["ok"])

    checks = build_checks(repo, final, baseline, turns_used)
    passed = sum(1 for c in checks if c.get("ok") is True)
    total = sum(1 for c in checks if c.get("ok") is not None)

    report = {
        "label": label, "model": a.model, "suite": "coding-v3",
        "temperature": temperature, "hints": a.hints,
        "passed": passed, "total": total,
        "score_pct": round(100 * passed / max(1, total), 1),
        "tracks_passed": passed_tracks,
        "tracks_total": len(scored),
        "fixed": fixed, "regressions": regressions, "skipped": skipped,
        "turns_used": turns_used, "tool_calls": len(calls),
        "usage": usage_total,
        "tokens_per_track": round((usage_total["prompt"] + usage_total["completion"])
                                  / max(1, passed_tracks), 1) if passed_tracks else None,
        "elapsed_s": round(time.perf_counter() - started, 1),
        "checks": checks,
        "visual_judge": None,
        "baseline": baseline, "final": final,
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    (out_dir / (label + ".transcript.json")).write_text(
        json.dumps(transcript, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in
                      ("label", "model", "temperature", "passed", "total",
                       "score_pct", "tracks_passed", "tracks_total", "fixed",
                       "regressions", "skipped", "turns_used", "tool_calls",
                       "tokens_per_track", "elapsed_s")}, indent=2))
    return report


def main() -> None:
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
    ap.add_argument("--temperature", type=float, default=None,
                    help="run once at this temperature (default: temp sweep)")
    a = ap.parse_args()
    if Path(a.label).name != a.label or a.label in (".", ".."):
        ap.error("label must be a filename component")
    a.output.mkdir(parents=True, exist_ok=True)

    if a.temperature is not None:
        _run_one(a, a.label, a.output / a.label, _resolve_temperature(a.temperature))
        return

    # Temp sweep: screen at t0.0 / t0.7 / t1.0, best score wins (ties to the
    # lower temperature), then 3 repeats at the winner.
    temperatures = [0.0, 0.7, 1.0]
    screening = []
    for temp in temperatures:
        label = f"{a.label}-screen-t{str(temp).replace('.', '')}"
        screening.append(_run_one(a, label, a.output / label, temp))
    winner = sorted(screening, key=lambda x: (-x["passed"], x["temperature"]))[0]
    print(f"winner temp={winner['temperature']} "
          f"({winner['passed']}/{winner['total']})", flush=True)
    repeats = []
    for i in (1, 2, 3):
        label = f"{a.label}-run{i}"
        repeats.append(_run_one(a, label, a.output / label,
                                winner["temperature"]))
    summary = {
        "label": a.label, "model": a.model, "suite": "coding-v3",
        "screening": [{k: s[k] for k in
                       ("label", "temperature", "passed", "total", "score_pct",
                        "tracks_passed", "tracks_total", "fixed", "turns_used",
                        "tokens_per_track", "elapsed_s")}
                      for s in screening],
        "winner_temperature": winner["temperature"],
        "repeats": [{k: r[k] for k in
                     ("label", "temperature", "passed", "total", "score_pct",
                      "tracks_passed", "tracks_total", "fixed", "turns_used",
                      "tokens_per_track", "elapsed_s")}
                    for r in repeats],
        "visual_judge": None,
    }
    (a.output / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
