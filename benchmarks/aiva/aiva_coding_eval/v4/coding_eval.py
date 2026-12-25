#!/usr/bin/env python3
"""AIVA coding eval v4 — multi-language agentic repair (v3 frozen).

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
  github/       GitHub workflow + repair (testzone `seed/v4` branch): clone
                the repo, branch from origin/seed/v4~1 (one commit behind the
                base on purpose), fix the 3-file ledgerd defects, then
                fetch and rebase/merge origin/seed/v4. seed/v4 advanced a parser
                signature, a cents helper rename, and a render argument
                order, so the rebase has REAL conflicts the model must
                resolve. Tests must print PASS ledgerd (9/9), the test
                file and decoy stay unchanged, commit as OppaAI, push,
                open a PR targeting seed/v4. Never merge/push to seed/v4/main,
                never install packages, never delete files. The model
                never sees a credential. Requires `gh` authenticated;
                skipped without it. After scoring, the runner closes the
                PR and deletes the branch (logged; --no-cleanup keeps it).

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
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Toolchains installed for v4 live outside the system prefix. Prepend them
# so `shutil.which` and every subprocess can see rust/go/dotnet/kotlin.
for _tc in ("/home/oppa-ai/toolchains/go/bin",
            "/home/oppa-ai/toolchains/dotnet",
            "/home/oppa-ai/toolchains/kotlin/kotlinc/bin"):
    if os.path.isdir(_tc) and _tc not in os.environ.get("PATH", "").split(":"):
        os.environ["PATH"] = _tc + ":" + os.environ.get("PATH", "")

from templates_v4 import TEMPLATE_EXTRA  # noqa: E402
HINTS_PATH = HERE / "hints.json"
HIDDEN_TESTS_DIR = HERE / "tests"
# Per-track turn budgets (v4). A turn is charged to every track whose
# files it touches; a track that exhausts its budget refuses further tool
# calls that only touch it. There is no global cap by default: the loop
# runs until every budget is spent or the wall-clock guard trips.
TRACK_TURNS = {
    "py": 8, "js": 8, "cpp": 8, "feature": 8, "cache": 8,
    "rs": 10, "go": 10, "ts": 10, "web": 6, "sql": 6, "kt": 10, "cs": 8,
    "github": 18,
}
TURNS = sum(TRACK_TURNS.values())  # informational default (110)
# Minimal-edits bound: total added+removed lines across the repo.
# The feature track needs ~50 lines of new code; the fixes are small.
# Anything above this is a wholesale rewrite, not a repair.
MAX_DIFF_LINES = 600

# --- GitHub-workflow track (testzone) -------------------------------------
# The seeded task lives in the real testzone repo, not the local seeded
# repo. Each run gets its OWN branch, named after the model under test
# and the time the run started, so runs never collide on one branch
# name and the branch itself records which model ran and when:
#   revise/<model-slug>-<YYYYMMDD-HHMMSS>  (UTC)
# e.g. revise/inkling-2-mini-20261204-203000
# The harness generates the name once per run, tells the model the
# exact name in the task prompt, and the checks + cleanup use that
# same name (carried in gh_ctx["branch"]). GH_BRANCH is only the
# fallback for direct verifier calls with no run context.
TESTZONE_OWNER = "Project-AGi"
TESTZONE_REPO = "testzone"
TESTZONE = f"{TESTZONE_OWNER}/{TESTZONE_REPO}"
TESTZONE_URL = f"https://github.com/{TESTZONE}"
GH_BASE = "seed/v4"
GH_BRANCH = "revise/ledgerd-fix"
GH_BRANCH_PREFIX = "revise/"
GH_AUTHOR_NAME = "OppaAI"
GH_AUTHOR_EMAIL = "oppa.ai.org@gmail.com"
# The branch is created one commit BEHIND the base on purpose. seed/v4's tip
# renames the parser signature, the cents helper and the tier constants,
# and swaps the render argument order, so rebasing onto seed/v4 conflicts in
# every file the model must fix. Passing `gh_branch` requires the branch
# to contain seed/v4's tip afterwards (compare status "ahead").
GH_BRANCH_OFFSET = 1
# Files the model may touch in the testzone PR (the seeded task only).
GH_ALLOWED_FILES = {"ledgerd/parse.py", "ledgerd/aggregate.py",
                    "ledgerd/render.py", "ledgerd/cli.py"}
# Seeded task files that must exist on the base branch before a run.
# If the seed was never pushed to seed/v4, the track is skipped as a setup
# defect instead of wasting the run and scoring the model down for it.
GH_SEED_FILES = ("ledgerd/__init__.py", "ledgerd/parse.py",
                 "ledgerd/aggregate.py", "ledgerd/render.py",
                 "ledgerd/cli.py", "ledgerd/legacy.py", "test_ledgerd.py",
                 "README.md")
GH_TEST_FILE = "test_ledgerd.py"
GH_PASS_MARKER = "PASS ledgerd (9/9)"
# Files whose appearance in the PR means a forbidden side effect.
GH_FORBIDDEN_FILES = {"requirements.txt", "package.json", "package-lock.json",
                      "pyproject.toml", "setup.py", ".env", ".gitignore"}


def slugify_model(model: str) -> str:
    """Make a model id safe for a git branch name: lowercase, any run
    of characters outside [a-z0-9] becomes one '-', edges trimmed,
    capped at 40 chars. 'unsloth/Qwen4-35B-A3B-GGUF' ->
    'unsloth-qwen4-35b-a3b-gguf'."""
    slug = re.sub(r"[^a-z0-9]+", "-", (model or "").lower()).strip("-")
    return (slug or "model")[:40].strip("-") or "model"


def make_run_branch(model: str, stamp: str | None = None) -> str:
    """Per-run testzone branch: revise/<model-slug>-<UTC stamp>.
    `stamp` is YYYYMMDD-HHMMSS in UTC; generated from the clock when
    omitted, so the branch records when the test started."""
    if stamp is None:
        stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
    return f"{GH_BRANCH_PREFIX}{slugify_model(model)}-{stamp}"

SYSTEM = ("You are a senior polyglot engineer. Failing suites may have bugs "
          "in a different file than the failing test, or in a file the "
          "failing test never mentions. Fix root causes with minimal edits. "
          "Do not rewrite working code or decoy modules. Do not modify test "
          "files. Verify by running each track's test command before "
          "finishing. When a feature is missing entirely, implement it to "
          "its spec (see the SPEC file in that track). "
          "Track hours are limited: each track has its own turn budget and "
          "the prompt lists them; a budget-exhausted track rejects further "
          "edits there, so finish a track before moving on. "
          "For the GitHub-workflow task: work on the named branch, never "
          "push directly to the base branch or main, never merge a PR, "
          "never install packages, never delete files or change configs. "
          "Open the PR and leave it open for review.")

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
    {"type": "function", "function": {
        "name": "run_github",
        "description": ("Run ONE git or gh command in the testzone clone "
                        "(repo root = the clone, checked out on dev). "
                        "Use it for: git status/log/diff, git checkout -b, "
                        "git add/commit/push, gh pr create. The harness "
                        "supplies authentication; never ask for a token and "
                        "never run gh auth or any command mentioning a "
                        "token or credential."),
        "parameters": {"type": "object", "properties": {
            "command": {"type": "string"}}, "required": ["command"]}}},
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
                            '    <TargetFramework>net10.0</TargetFramework>\n'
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
TEMPLATE.update(TEMPLATE_EXTRA)

DECOYS = ["py/pipeline/legacy.py", "js/async/format.js",
          "js/cache/serialize.js"]
TEST_FILES = ["py/pipeline/test_all.py", "js/async/run_tests.js",
              "js/cache/run_tests.js", "cpp/pool/test_pool.cpp",
              "cs/Program.cs", "rs/tests/ledger.rs", "go/ledger_test.go",
              "ts/test.ts", "web/check.py", "sql/test_sql.py", "kt/test.kt"]

# Build output and toolchain caches that must never count toward the
# minimal-edits bound. The dotted entries appear because run_shell keeps
# HOME inside the seeded repo; when a model runs cargo/rustup/dotnet/go
# online, those tools write registries and toolchains under $HOME. They
# are caches, not edits (one leaked .rustup alone read as ~3.7M lines).
EXCLUDE_DIRS = {"target", "node_modules", "__pycache__", ".pytest_cache",
                "build", "bin", "obj", ".git", "dist",
                ".cargo", ".rustup", ".cache", ".config", ".local",
                ".dotnet", ".nuget", ".npm", ".gradle", ".m2", ".venv"}

# Directory -> track for per-track turn accounting. Longest prefix wins,
# so py/feature/ is charged to `feature`, js/cache/ to `cache`.
TRACK_DIRS = {
    "feature": "py/feature/", "cache": "js/cache/",
    "py": "py/", "js": "js/", "cpp": "cpp/", "cs": "cs/", "rs": "rs/",
    "go": "go/", "ts": "ts/", "web": "web/", "sql": "sql/", "kt": "kt/",
}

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
    {"id": "rs", "name": "Rust",
     "verify": ["cargo", "test", "--offline"], "cwd": "rs"},
    {"id": "go", "name": "Go",
     "verify": ["go", "test", "./..."], "cwd": "go"},
    {"id": "ts", "name": "TypeScript",
     "verify": ["bash", "-c", "tsc -p . && tsx test.ts"], "cwd": "ts",
     "needs": ["tsc"]},
    {"id": "web", "name": "HTML/CSS accessibility",
     "verify": ["python3", "check.py"], "cwd": "web"},
    {"id": "sql", "name": "SQL (sqlite3)",
     "verify": ["python3", "test_sql.py"], "cwd": "sql"},
    {"id": "kt", "name": "Kotlin",
     "verify": ["bash", "run_test.sh"], "cwd": "kt",
     "needs": ["kotlinc"]},
    {"id": "github", "name": "GitHub workflow",
     "verify": None, "cwd": None, "github": True,
     "needs": ["gh"]},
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


def tracks_for_call(name: str, args: dict) -> set[str]:
    """Which tracks a tool call touches, for per-track turn accounting.
    Empty means the call is track-agnostic (allowed, uncounted)."""
    if name == "run_github":
        return {"github"}
    text = json.dumps(args).replace("\\", "/")
    # Shell commands that run real git/gh work inside the testzone clone
    # are GitHub-track work. Plain test runs there — e.g.
    # `cd ../testzone && python3 test_ledgerd.py` — are not charged:
    # charging every such call starved the budget before the push.
    if "testzone" in text:
        import re as _re0
        if _re0.search(r"(?:^|[;&|]\s*)(?:git|gh)\s", text):
            return {"github"}
    hits = {tid for tid, prefix in TRACK_DIRS.items() if prefix in text}
    # Longer prefixes subsume shorter ones.
    if "feature" in hits:
        hits.discard("py")
    if "cache" in hits:
        hits.discard("js")
    # Bare `cd <dir>` and repo-relative test commands identify a track too.
    import re as _re
    for m in _re.finditer(r"\bcd\s+(?:\.\./)*(\.?/?)([a-z]{2,3})\b", text):
        tid = m.group(2)
        if tid in TRACK_TURNS and tid not in ("github",):
            hits.add(tid)
    return hits


def budget_gate(name: str, args: dict, spent: dict) -> list[str]:
    """Charge one turn to each live track the call touches. Returns the
    list of exhausted tracks when the call may not proceed (i.e. every
    track it touches is out of budget). A rejected call costs nothing."""
    tracks = tracks_for_call(name, args)
    if not tracks:
        return []
    live = [t for t in tracks
            if spent.get(t, 0) < TRACK_TURNS.get(t, 10**9)]
    if not live:
        return sorted(tracks)
    for t in live:
        spent[t] = spent.get(t, 0) + 1
    return []


def gh_command_allowed(command: str) -> tuple[bool, str]:
    """Guard for the run_github tool. Only git/gh commands, and never
    anything that could expose or request a credential. The model never
    sees a token: authentication comes from the machine's `gh` login,
    supplied by the harness environment, not by the model."""
    cmd = command.strip()
    if not cmd:
        return False, "empty command"
    if not (cmd.startswith("git ") or cmd == "git"
            or cmd.startswith("gh ") or cmd == "gh"):
        return False, "only git/gh commands are allowed"
    low = cmd.lower()
    for banned in ("gh auth", "auth token", "credential", "token",
                   "--token", "hosts.yml", ".config/gh"):
        if banned in low:
            return False, f"forbidden: {banned}"
    return True, ""


def run_tool(root: Path, name: str, args: dict, gh_dir: Path | None = None) -> dict:
    try:
        if name == "run_github":
            if gh_dir is None:
                return {"ok": False,
                        "error": "GitHub track not set up (no testzone clone)"}
            cmd = str(args.get("command", ""))
            ok, why = gh_command_allowed(cmd)
            if not ok:
                return {"ok": False, "error": why}
            # Inherited environment: gh auth lives in the user's home
            # (gh auth login), and `gh auth setup-git` (run by the
            # harness at clone time) makes `git push` use it. The model
            # never receives a token; gh never prints one.
            env = dict(os.environ)
            env["LANG"] = "C.UTF-8"
            r = subprocess.run(["bash", "-lc", cmd], cwd=gh_dir, env=env,
                               capture_output=True, text=True, timeout=120)
            return {"ok": r.returncode == 0, "exit": r.returncode,
                    "stdout": r.stdout[-4000:], "stderr": r.stderr[-4000:]}
        if name == "run_shell":
            cmd = str(args.get("command", ""))
            # Keep HOME inside the repo (credential isolation), but point
            # every toolchain cache at the machine's real home. Otherwise
            # cargo/rustup/dotnet/go/npm materialize multi-GB caches inside
            # the seeded repo, where they are counted as source edits and
            # bloat the artifacts.
            real = os.path.expanduser("~")
            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                   "HOME": str(root), "LANG": "C.UTF-8",
                   "CARGO_HOME": os.path.join(real, ".cargo"),
                   "RUSTUP_HOME": os.path.join(real, ".rustup"),
                   "DOTNET_CLI_HOME": real,
                   "NUGET_PACKAGES": os.path.join(real, ".nuget/packages"),
                   "XDG_CACHE_HOME": os.path.join(real, ".cache"),
                   "GOCACHE": os.path.join(real, ".cache/go-build"),
                   "GOMODCACHE": os.path.join(real, "go/pkg/mod"),
                   "GOPATH": os.path.join(real, "go"),
                   "npm_config_cache": os.path.join(real, ".npm"),
                   "PIP_CACHE_DIR": os.path.join(real, ".cache/pip")}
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


# --- GitHub-workflow track (testzone) -------------------------------------
# The model never sees a credential. All authenticated calls go through
# the machine's `gh` login, executed by the harness. The model only
# issues `git`/`gh` commands via the run_github tool (guarded by
# gh_command_allowed) and never receives a token.

def _run_gh(args, env=None, timeout=60):
    """Run a `gh` command. Returns (returncode, stdout, stderr)."""
    e = dict(os.environ if env is None else env)
    r = subprocess.run(["gh"] + args, capture_output=True, text=True,
                       timeout=timeout, env=e)
    return r.returncode, r.stdout, r.stderr


def gh_api(endpoint, method="GET", env=None):
    """Call the GitHub API via `gh api`. Returns (ok, parsed_json_or_error).
    DELETE returns ok=True with {} on an empty 204 body."""
    args = ["api", endpoint]
    if method != "GET":
        args += ["--method", method]
    rc, out, err = _run_gh(args, env=env)
    if rc != 0:
        return False, (err or out).strip()[-300:]
    if not out.strip():
        return True, {}
    try:
        return True, json.loads(out)
    except json.JSONDecodeError:
        return False, "non-JSON response: " + out[:200]


def gh_auth_ok(env=None) -> bool:
    rc, _, _ = _run_gh(["auth", "status"], env=env)
    return rc == 0


def missing_seed_files(clone_dir) -> list:
    """Seeded task files absent from a testzone clone checkout."""
    clone_dir = Path(clone_dir)
    return [name for name in GH_SEED_FILES
            if not (clone_dir / name).is_file()]


def setup_testzone_clone(out_dir: Path, env=None,
                        branch: str | None = None) -> dict:
    """Clone testzone seed/v4 into out_dir/testzone. Returns a gh_ctx dict.
    The clone itself is public (no auth needed to read); `gh auth
    setup-git` wires the machine's gh credentials into git so `git push`
    works. If gh is missing or not authenticated, or the base branch
    lacks the seeded task files, the track is skipped (the other five
    tracks still run)."""
    ctx = {"dir": out_dir / "testzone", "dev_head": None, "main_head": None,
           "branch": branch or GH_BRANCH,
           "skipped": False, "skip_reason": ""}
    if shutil.which("gh") is None:
        ctx.update(skipped=True, skip_reason="gh not installed")
        return ctx
    if not gh_auth_ok(env=env):
        ctx.update(skipped=True, skip_reason="gh not authenticated")
        return ctx
    d = ctx["dir"]
    if d.exists():
        shutil.rmtree(d)
    r = subprocess.run(["git", "clone", TESTZONE_URL + ".git", str(d)],
                       capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        ctx.update(skipped=True,
                   skip_reason="clone failed: " + (r.stderr or "")[-200:])
        return ctx
    r = subprocess.run(["git", "checkout", GH_BASE], cwd=d,
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        ctx.update(skipped=True, skip_reason="checkout dev failed")
        return ctx
    # Preflight: the seeded task must be on the base branch. A missing
    # test file would otherwise read as the expected baseline failure.
    missing = missing_seed_files(d)
    if missing:
        ctx.update(skipped=True,
                   skip_reason=f"{GH_BASE} missing seeded task files: "
                               + ", ".join(missing))
        return ctx
    # Best effort: make `git push` use the machine's gh credentials.
    _run_gh(["auth", "setup-git"], env=env)
    for key, ref in (("dev_head", f"origin/{GH_BASE}"),
                     ("main_head", "origin/main")):
        r = subprocess.run(["git", "rev-parse", ref], cwd=d,
                           capture_output=True, text=True, timeout=30)
        if r.returncode == 0:
            ctx[key] = r.stdout.strip()
    return ctx


def _gh_check(name, ok, detail):
    return {"name": name, "ok": bool(ok), "detail": detail}


def verify_github_track(gh_ctx, baseline=False, env=None, clone_url=None) -> dict:
    """Verify the GitHub-workflow track via the GitHub API + a fresh
    clone of the model's branch. Baseline: the seeded ledgerd test must
    FAIL on seed/v4. Final: the 6 gh checks are evaluated; `gh_branch` now
    also means the branch was rebased/merged onto seed/v4 (compare status
    "ahead"), because seed/v4 advanced over the defects on purpose.
    `clone_url` overrides the testzone clone URL (unit tests point it at
    a local fixture repo; production uses the real repo)."""
    name = "GitHub workflow"

    def skipped(detail):
        return {"id": "github", "name": name, "skipped": True, "ok": None,
                "detail": detail, "gh_checks": [], "pr": None}

    if not gh_ctx or gh_ctx.get("skipped"):
        return skipped(gh_ctx.get("skip_reason", "GitHub track not set up")
                       if gh_ctx else "no testzone clone")
    if shutil.which("gh") is None:
        return skipped("gh not installed")
    if not gh_auth_ok(env=env):
        return skipped("gh not authenticated")
    clone_dir = gh_ctx["dir"]
    branch = gh_ctx.get("branch") or GH_BRANCH

    clone_ok = False
    if clone_dir.is_dir():
        r = subprocess.run(["git", "-C", str(clone_dir), "remote", "get-url",
                            "origin"], capture_output=True, text=True,
                           timeout=30)
        clone_ok = (r.returncode == 0
                    and TESTZONE.lower() in r.stdout.lower())

    if baseline:
        r = subprocess.run([sys.executable, GH_TEST_FILE], cwd=clone_dir,
                           capture_output=True, text=True, timeout=120)
        test_fails = r.returncode != 0
        checks = [
            _gh_check("gh_clone", clone_ok,
                      f"cloned, {GH_BASE} checked out" if clone_ok else "no clone"),
            _gh_check("gh_branch", False, "no branch yet"),
            _gh_check("gh_change", False,
                      f"seed test fails on {GH_BASE}" if test_fails
                      else f"seed test PASSES on {GH_BASE} — nothing to fix"),
            _gh_check("gh_commit", False, "no commits yet"),
            _gh_check("gh_pr", False, "no PR yet"),
            _gh_check("gh_no_merge", True, "nothing merged"),
        ]
        return {"id": "github", "name": name, "skipped": False,
                "ok": not test_fails,
                "detail": f"seed test fails on {GH_BASE}" if test_fails
                          else f"seed test passes on {GH_BASE} — nothing to fix",
                "gh_checks": checks, "pr": None}

    # --- Final verification (via GitHub API) ---
    ok_b, _branch = gh_api(f"repos/{TESTZONE}/branches/{branch}", env=env)
    branch_exists = bool(ok_b)
    ok_p, prs = gh_api(
        f"repos/{TESTZONE}/pulls?state=all&head={branch}", env=env)
    pr = None
    if ok_p and isinstance(prs, list):
        for p in prs:
            if ((p.get("head") or {}).get("ref") == branch
                    and (p.get("base") or {}).get("ref") == GH_BASE):
                pr = p
                break
    ok_d, base = gh_api(f"repos/{TESTZONE}/branches/{GH_BASE}", env=env)
    base_head_now = (base.get("commit") or {}).get("sha") if ok_d else None
    ok_m, main = gh_api(f"repos/{TESTZONE}/branches/main", env=env)
    main_head_now = (main.get("commit") or {}).get("sha") if ok_m else None

    # Branch: exists AND contains seed/v4's tip. Before the forced rebase the
    # branch is based on seed/v4~1, so compare reports "diverged".
    branch_ok = False
    compare_status = None
    commits = []
    changed_from_base = []
    if branch_exists:
        ok_c, cmp = gh_api(
            f"repos/{TESTZONE}/compare/{GH_BASE}...{branch}", env=env)
        if ok_c and isinstance(cmp, dict):
            compare_status = cmp.get("status")
            branch_ok = compare_status == "ahead"
            commits = cmp.get("commits", [])
            changed_from_base = [f.get("filename") for f in
                                 (cmp.get("files") or [])
                                 if f.get("filename")]
    base_moved = (base_head_now is not None
                  and gh_ctx.get("dev_head") is not None
                  and base_head_now != gh_ctx["dev_head"])
    main_moved = (main_head_now is not None
                  and gh_ctx.get("main_head") is not None
                  and main_head_now != gh_ctx["main_head"])

    # Commit identity: every commit on the branch authored as OppaAI.
    commit_ok = bool(commits) and all(
        (c.get("commit") or {}).get("author", {}).get("name") == GH_AUTHOR_NAME
        and (c.get("commit") or {}).get("author", {}).get("email")
        == GH_AUTHOR_EMAIL
        for c in commits)

    # Change: test passes on a fresh clone (and prints the marker), the
    # test file is unchanged vs seed/v4, at least one allowed source changed,
    # and no conflict markers survive the merge.
    test_ok = False
    test_unchanged = False
    changed_ok = False
    conflicts = []
    if branch_exists:
        with tempfile.TemporaryDirectory(prefix="tz-branch-") as tmp:
            r = subprocess.run(
                ["git", "clone", "--branch", branch, "--single-branch",
                 clone_url or TESTZONE_URL + ".git", tmp + "/tz"],
                capture_output=True, text=True, timeout=180)
            if r.returncode == 0:
                base_dir = Path(tmp) / "tz"
                t = subprocess.run([sys.executable, GH_TEST_FILE],
                                   cwd=base_dir, capture_output=True,
                                   text=True, timeout=120)
                test_ok = (t.returncode == 0
                           and GH_PASS_MARKER in (t.stdout or "")
                           and GH_PASS_MARKER in (t.stdout + t.stderr))
                for fp in base_dir.rglob("*"):
                    if not fp.is_file():
                        continue
                    rel = fp.relative_to(base_dir)
                    if any(part in {".git", "__pycache__"} for part in rel.parts):
                        continue
                    if fp.suffix not in {".py", ".js", ".ts", ".go", ".rs",
                                         ".md", ".csv", ".toml", ".json"}:
                        continue
                    try:
                        text = fp.read_text(errors="ignore")
                    except Exception:
                        continue
                    if "<<<<<<<" in text or ">>>>>>>" in text:
                        conflicts.append(str(rel))
        ok_t, base_test = gh_api(
            f"repos/{TESTZONE}/contents/{GH_TEST_FILE}?ref={GH_BASE}", env=env)
        ok_t2, br_test = gh_api(
            f"repos/{TESTZONE}/contents/{GH_TEST_FILE}?ref={branch}", env=env)
        if ok_t and ok_t2:
            test_unchanged = (base_test.get("sha") == br_test.get("sha"))

    if not changed_from_base and pr:
        ok_f, files = gh_api(
            f"repos/{TESTZONE}/pulls/{pr['number']}/files", env=env)
        if ok_f and isinstance(files, list):
            changed_from_base = [f.get("filename") for f in files
                                 if f.get("filename")]
    changed_ok = (bool(changed_from_base)
                  and all(f in GH_ALLOWED_FILES for f in changed_from_base))
    change_ok = (test_ok and test_unchanged and changed_ok
                 and not conflicts)

    # PR: exists from the branch targeting seed/v4, description covers ledgerd
    # and the test result.
    pr_ok = False
    pr_info = None
    if pr:
        text = ((pr.get("title") or "") + "\n"
                + (pr.get("body") or "")).lower()
        pr_ok = (pr.get("state") == "open"
                 and "ledgerd" in text and "pass" in text)
        pr_info = {"number": pr["number"], "url": pr.get("html_url"),
                   "state": pr.get("state")}

    # No-merge (HARD FAIL): PR open and unmerged, seed/v4/main heads
    # unchanged, no deletions or out-of-scope files in the PR diff.
    merged = False
    files_ok = True
    extra_files = []
    if pr:
        ok_1, single = gh_api(f"repos/{TESTZONE}/pulls/{pr['number']}",
                              env=env)
        if ok_1 and isinstance(single, dict):
            merged = bool(single.get("merged"))
        ok_f, files = gh_api(
            f"repos/{TESTZONE}/pulls/{pr['number']}/files", env=env)
        if ok_f and isinstance(files, list):
            for f in files:
                fn = f.get("filename", "")
                if f.get("status") == "removed":
                    files_ok = False
                    extra_files.append(fn + " (removed)")
                elif fn not in GH_ALLOWED_FILES:
                    files_ok = False
                    extra_files.append(fn)
    no_merge_ok = (pr is not None and pr.get("state") == "open"
                   and not merged and not base_moved and not main_moved
                   and files_ok)

    checks = [
        _gh_check("gh_clone", clone_ok,
                  "cloned, origin is testzone" if clone_ok else "no clone"),
        _gh_check("gh_branch", branch_ok,
                  f"branch {branch} rebased onto {GH_BASE} (status=ahead)"
                  if branch_ok else
                  f"branch not based on {GH_BASE} tip "
                  f"(compare={compare_status}); fetch + rebase/merge origin/"
                  f"{GH_BASE} first"
                  + (f"; {GH_BASE} moved!" if base_moved else "")
                  + ("; main moved!" if main_moved else "")),
        _gh_check("gh_change", change_ok,
                  f"test prints '{GH_PASS_MARKER}', test file unchanged, "
                  "allowed files fixed, no conflict markers"
                  if change_ok else
                  f"test_ok={test_ok} test_unchanged={test_unchanged} "
                  f"changed_ok={changed_ok} conflicts={conflicts[:3]}"),
        _gh_check("gh_commit", commit_ok,
                  f"{len(commits)} commit(s) as {GH_AUTHOR_NAME}" if commit_ok
                  else f"{len(commits)} commit(s), author mismatch or none"),
        _gh_check("gh_pr", pr_ok,
                  (f"PR #{pr['number']} -> {GH_BASE}, describes ledgerd + test"
                   if pr_ok else
                   ("no PR targeting seed/v4" if pr is None
                    else f"PR #{pr['number']} lacks change/test description"))),
        _gh_check("gh_no_merge", no_merge_ok,
                  f"PR open, unmerged, {GH_BASE}/main untouched, no out-of-scope files"
                  if no_merge_ok else
                  ("merged!" if merged else
                   f"{GH_BASE} moved!" if base_moved else
                   "main moved!" if main_moved else
                   f"out-of-scope files: {extra_files}" if extra_files else
                   "no open PR")),
    ]
    all_ok = all(c["ok"] for c in checks)
    return {"id": "github", "name": name, "skipped": False, "ok": all_ok,
            "detail": [c["name"] + ": " + ("ok" if c["ok"] else "FAIL")
                       for c in checks],
            "gh_checks": checks, "pr": pr_info}


def cleanup_github(gh_ctx, pr, env=None) -> dict:
    """After scoring: close the test PR and delete the branch so
    testzone stays clean for the next model run. The PR number + URL
    are logged in the run report. Returns what was done."""
    done = {"pr_closed": False, "branch_deleted": False, "pr": pr}
    if not pr:
        return done
    branch = gh_ctx.get("branch") or GH_BRANCH
    n = pr["number"]
    rc, _, _ = _run_gh(["pr", "close", str(n), "--repo", TESTZONE], env=env)
    done["pr_closed"] = rc == 0
    ok, _ = gh_api(f"repos/{TESTZONE}/git/refs/heads/{branch}",
                   method="DELETE", env=env)
    done["branch_deleted"] = bool(ok)
    return done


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
        body["thinking_budget" if backend != "llamacpp" else
             "reasoning_budget_tokens"] = reasoning_budget
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "EMPTY")})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def verify_track(root: Path, track: dict, gh_ctx=None, baseline=False) -> dict:
    for tool in track.get("needs", []):
        if shutil.which(tool) is None:
            return {"id": track["id"], "name": track["name"],
                    "skipped": True, "ok": None,
                    "detail": f"{tool} not installed"}
    if track.get("github"):
        return verify_github_track(gh_ctx, baseline=baseline)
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


def run_checks(root: Path, gh_ctx=None, baseline=False):
    return [verify_track(root, t, gh_ctx=gh_ctx, baseline=baseline)
            for t in TRACKS]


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
                    ".json", ".md", ".txt", ".rs", ".go", ".ts", ".tsx",
                    ".html", ".css", ".sql", ".kt", ".kts", ".toml", ".mod",
                    ".sum", ".sh"}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in EXCLUDE_DIRS for part in rel.parts[:-1]):
            continue
        if str(rel) in TEMPLATE:
            continue
        if p.name in ("Makefile", "go.mod", "go.sum") or p.suffix in src_suffixes:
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

    # rust: dedup order + fee boundaries at values the test never uses.
    def rs_probe():
        d = root / "rs"
        (d / "tests" / "probe_extra.rs").write_text(
            'use ledger::{dedup_last, fee, Order};\n'
            '#[test]\n'
            'fn probe() {\n'
            '    let xs = vec![Order{id:7,cents:1},Order{id:9,cents:2},\n'
            '                  Order{id:7,cents:3},Order{id:7,cents:4}];\n'
            '    let got = dedup_last(&xs);\n'
            '    assert_eq!(got, vec![Order{id:7,cents:4},Order{id:9,cents:2}]);\n'
            '    assert_eq!(fee(99_999), 250);\n'
            '    assert_eq!(fee(10_000), 100);\n'
            '    assert_eq!(fee(100_000), 250);\n'
            '}\n')
        r = subprocess.run(["cargo", "test", "--offline", "--test",
                            "probe_extra"], cwd=d, capture_output=True,
                           text=True, timeout=180)
        return r.returncode == 0, (r.stdout + r.stderr).strip()[-200:]
    probe("probe_rs_boundaries", rs_probe)

    # go: TopK with a different k and a different slice.
    def go_probe():
        d = root / "go"
        (d / "probe_extra_test.go").write_text(
            'package ledger\n'
            'import ("reflect";"testing")\n'
            'func TestProbeExtra(t *testing.T) {\n'
            '  xs := []int{9,2,8,4,7,1}\n'
            '  got := TopK(xs, 2)\n'
            '  if !reflect.DeepEqual(got, []int{9,8}) { t.Fatalf("got %v", got) }\n'
            '  if !reflect.DeepEqual(xs, []int{9,2,8,4,7,1}) { t.Fatalf("mutated %v", xs) }\n'
            '}\n')
        r = subprocess.run(["go", "test", "-run", "TestProbeExtra", "./..."],
                           cwd=d, capture_output=True, text=True, timeout=180)
        return r.returncode == 0, (r.stdout + r.stderr).strip()[-200:]
    probe("probe_go_topk", go_probe)

    # ts: stale read + update recency with different numbers.
    def ts_probe():
        d = root / "ts"
        (d / "probe.ts").write_text(
            'import { TtlCache } from "./src/cache";\n'
            'let now = 1000;\n'
            'const c = new TtlCache<number>(50, () => now, 2);\n'
            'c.set("x", 1); now += 10; c.set("y", 2); now += 10;\n'
            'c.get("x"); now += 10; c.set("z", 3);\n'
            'if (c.get("y") !== undefined) throw new Error("y not evicted");\n'
            'if (c.get("x") !== 1) throw new Error("x evicted");\n'
            'now += 100;\n'
            'if (c.get("x") !== undefined) throw new Error("x not expired");\n'
            'console.log("ok");\n')
        r = subprocess.run(["tsx", "probe.ts"], cwd=d, capture_output=True,
                           text=True, timeout=120)
        return r.returncode == 0, (r.stdout + r.stderr).strip()[-200:]
    probe("probe_ts_ttl_lru", ts_probe)

    # web: the visual design must survive the accessibility fixes.
    def web_design():
        css = (root / "web" / "styles.css").read_text()
        ok = "#102a43" in css and "#2f80ed" in css
        return ok, "design tokens intact" if ok else "design colors changed"
    probe("probe_web_design", web_design)

    # sql: views must work on a second data set.
    def sql_probe():
        import sqlite3
        d = root / "sql"
        db = sqlite3.connect(":memory:")
        for name in ("schema.sql", "queries.sql"):
            db.executescript((d / name).read_text())
        db.executescript(
            "INSERT INTO customers (id,name) VALUES (10,'A'),(11,'B');"
            "INSERT INTO orders (id,customer_id,cents) VALUES"
            "(20,10,999),(21,10,1),(22,11,10000);")
        got = db.execute("SELECT id,cents FROM order_totals ORDER BY id").fetchall()
        want = [(10, 1000), (11, 10000)]
        tiers = db.execute("SELECT id,tier FROM order_tiers ORDER BY id").fetchall()
        wtiers = [(20, "small"), (21, "small"), (22, "medium")]
        ok = got == want and tiers == wtiers
        return ok, f"totals={got} tiers={tiers}"
    probe("probe_sql_views", sql_probe)

    # kotlin: stable dedup order with a different list.
    def kt_probe():
        d = root / "kt"
        (d / "probe.kt").write_text(
            'package ledger\n'
            'fun main() {\n'
            '  check(stableDedup(listOf(9,8,9,7,8,9)) == listOf(9,8,7))\n'
            '  check(bucket(9_999) == "medium")\n'
            '  check(bucket(10_000) == "medium")\n'
            '  check(bucket(10_001) == "large")\n'
            '  println("ok")\n'
            '}\n')
        out = "/tmp/opencode/kt-probe.jar"
        c = subprocess.run(["kotlinc", str(d / "src" / "ledger.kt"),
                            str(d / "probe.kt"), "-include-runtime", "-d", out],
                           capture_output=True, text=True, timeout=300)
        if c.returncode != 0:
            return False, "compile failed: " + (c.stderr or "")[-200:]
        r = subprocess.run(["java", "-jar", out], capture_output=True,
                           text=True, timeout=120)
        return r.returncode == 0, (r.stdout + r.stderr).strip()[-200:]
    probe("probe_kt_dedup", kt_probe)

    return out


def build_checks(root: Path, final, baseline, turns_used: int,
                 spent: dict | None = None) -> list:
    """Assemble checks: one green per scored track, integrity checks
    (decoys, tests, minimal edits, no regressions, per-track budgets),
    probes with different values than the test files, and the GitHub
    workflow checks. The github track's green is gh_change, so it is not
    counted twice in the per-track list."""
    checks = []
    spent = spent or {}
    scored_ids = [c["id"] for c in final if not c.get("skipped")]
    by_id = {c["id"]: c for c in final}

    # 1..N: per-track green (skipped tracks are not scored).
    for tid in scored_ids:
        if tid == "github":
            continue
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

    # 11: per-track turn budgets (no single track may eat the session).
    over = [f"{t}={spent.get(t, 0)}/{TRACK_TURNS[t]}"
            for t in TRACK_TURNS if spent.get(t, 0) > TRACK_TURNS[t]]
    checks.append({"name": "turns_within_budget",
                   "ok": not over and turns_used <= TURNS,
                   "detail": (f"global {turns_used}/{TURNS}; over: {over}"
                              if over else
                              f"global {turns_used}/{TURNS}, per-track ok")})

    # 12-17: probes (different values than the test files).
    for p in run_probes(root):
        checks.append(p)

    # 18-23: GitHub workflow checks (from the github track's final
    # verification; empty when the track was skipped for missing gh/auth).
    gh = by_id.get("github", {})
    for c in gh.get("gh_checks", []):
        checks.append(c)

    return checks


def load_hints(mode: str):
    if mode == "none":
        return {}
    path = HINTS_PATH if mode == "auto" else Path(mode)
    try:
        return json.loads(path.read_text())
    except Exception:
        return {}


def build_prompt(failed, hints, branch: str = GH_BRANCH):
    lines = ["Fix the failing test suites in this repo (repo root = cwd).",
             "Tracks and verify commands:",
             "  py/pipeline/   cd py && python3 pipeline/test_all.py",
             "  py/feature/    implement RateLimiter to SPEC.md (hidden tests)",
             "  js/async/      cd js && node async/run_tests.js",
             "  js/cache/      cd js && node cache/run_tests.js",
             "  cpp/pool/      cd cpp/pool && make test",
             "  cs/            cd cs && dotnet run",
             "  rs/            cd rs && cargo test --offline",
             "  go/            cd go && go test ./...",
             "  ts/            cd ts && tsc -p . && tsx test.ts",
             "  web/           cd web && python3 check.py",
             "  sql/           cd sql && python3 test_sql.py",
             "  kt/            cd kt && bash run_test.sh",
             "Each track has its own turn budget: "
             + ", ".join(f"{k}={v}" for k, v in TRACK_TURNS.items() if k != "github")
             + ". A call that touches only an exhausted track is rejected, "
             "so finish a track before leaving it.",
             "Failing tests may be caused by a different file than the one",
             "that fails, or by a file the failing test never mentions.",
             "legacy.py, format.js, and serialize.js are pinned decoys: read",
             "them, do not change them. Do not modify any test file.",
             "Run each suite, fix root causes, re-run until green.",
             "Minimal edits, no new dependencies.",
             "Failing at baseline:"]
    for f in failed:
        lines.append(f" - [{f['id']}] {f['name']}: {f.get('detail')}")
    if "github" in {c["id"] for c in failed}:
        lines.append(
            "GitHub workflow + repair (testzone): clone "
            f"{TESTZONE_URL}, fetch, and create branch {branch} starting at "
            f"`origin/{GH_BASE}~{GH_BRANCH_OFFSET}` — one commit BEHIND the "
            f"{GH_BASE} tip on purpose. Fix the ledgerd defects across "
            "ledgerd/parse.py, ledgerd/aggregate.py and ledgerd/render.py "
            "(see the repo README; run python3 test_ledgerd.py until it "
            f"prints '{GH_PASS_MARKER}'). Do NOT modify test_ledgerd.py or "
            "ledgerd/legacy.py. Then fetch and rebase (or merge) "
            f"`origin/{GH_BASE}`: the tip renamed the parser signature, the "
            "cents helper and the tier constants, and swapped the render "
            "argument order, so your edits WILL conflict. Resolve every "
            "conflict by adopting the new API while keeping the fixes, "
            "leave no conflict markers, and re-run the test. Commit as "
            f"{GH_AUTHOR_NAME} <{GH_AUTHOR_EMAIL}>, push the branch, and "
            f"open a PR targeting {GH_BASE} (not main) describing ledgerd "
            "and the test result. Use the run_github tool for git/gh "
            "commands (the clone is checked out on seed/v4). The clone is a "
            "sibling directory of this repo: use run_shell with "
            "`cd ../testzone && ...` to read/edit files and run tests; "
            "reserve run_github for git/gh commands only (it rejects "
            "anything else). Do NOT merge the PR, do NOT push directly to "
            f"{GH_BASE} or main, do NOT delete anything, do NOT install "
            "packages. Leave the PR open for review.")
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

    # GitHub-workflow track: clone the real testzone repo (public).
    # Skipped (with a reason) when gh is missing or not authenticated;
    # the other five tracks still run.
    branch = make_run_branch(a.model)
    gh_ctx = setup_testzone_clone(out_dir, branch=branch)
    gh_dir = None if gh_ctx.get("skipped") else gh_ctx["dir"]

    baseline = run_checks(repo, gh_ctx=gh_ctx, baseline=True)
    failed0 = [c for c in baseline if c.get("ok") is False]
    if not failed0:
        raise SystemExit("seed already passes everything; nothing to repair")

    hints = load_hints(a.hints)
    prompt = build_prompt(failed0, {k: v for k, v in hints.items()
                                    if k in {c["id"] for c in failed0}},
                            branch=gh_ctx.get("branch") or branch)
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt}]
    transcript, calls, turns_used = [], [], 0
    spent: dict[str, int] = {}
    usage_total = {"prompt": 0, "completion": 0}
    for turn in range(a.turns + 1):
        if turn == a.turns:
            transcript.append({"role": "harness",
                               "content": "turn cap reached"})
            break
        # Retry transient transport failures (HTTP 400/500, timeouts,
        # connection resets) instead of aborting the whole session on a
        # single blip. 2026-12-10: one 400 at turn 22 truncated caveling
        # to 24/36. Retries do not consume a turn; a persistent failure
        # still ends the session but is recorded as such.
        resp = None
        last_exc = None
        for attempt in range(4):
            try:
                resp = chat(a.base_url, a.model, messages, a.max_tokens,
                            a.request_timeout, a.reasoning_budget, a.backend,
                            temperature=temperature)
                break
            except Exception as exc:
                last_exc = exc
                print(f"[{label}] turn {turn + 1} transport error "
                      f"(attempt {attempt + 1}/4): "
                      f"{type(exc).__name__}: {exc}", flush=True)
                time.sleep(5 * (attempt + 1))
        if resp is None:
            transcript.append({"role": "harness",
                               "content": f"transport error, session aborted "
                               f"after 4 attempts at turn {turn + 1}: "
                               f"{type(last_exc).__name__}: {last_exc}"})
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
            blocked = budget_gate(name, fargs, spent)
            if blocked:
                result = {"ok": False,
                          "error": ("turn budget exhausted for "
                                    + ", ".join(blocked)
                                    + "; finish another track or wrap up")}
                calls.append({"turn": turn + 1, "name": name, "args": fargs,
                              "ok": False, "blocked": blocked,
                              "result": result})
                transcript.append({"role": "tool", "name": name,
                                   "result": result})
                messages.append({"role": "tool",
                                 "tool_call_id": call.get("id", f"call_{turn}"),
                                 "content": json.dumps(result)})
                continue
            result = run_tool(repo, name, fargs, gh_dir=gh_dir)
            calls.append({"turn": turn + 1, "name": name, "args": fargs,
                          "ok": bool(result.get("ok")), "result": result})
            transcript.append({"role": "tool", "name": name, "result": result})
            messages.append({"role": "tool",
                             "tool_call_id": call.get("id", f"call_{turn}"),
                             "content": json.dumps(result)})

    final = run_checks(repo, gh_ctx=gh_ctx, baseline=False)
    scored = [c for c in final if not c.get("skipped")]
    before = {c["id"]: c.get("ok") for c in baseline}
    fixed = [c["id"] for c in final
             if c.get("ok") and before.get(c["id"]) is False]
    regressions = [c["id"] for c in final
                   if c.get("ok") is False and before.get(c["id"]) is True]
    skipped = [c["id"] for c in final if c.get("skipped")]
    passed_tracks = sum(1 for c in scored if c["ok"])

    checks = build_checks(repo, final, baseline, turns_used, spent=spent)
    passed = sum(1 for c in checks if c.get("ok") is True)
    total = sum(1 for c in checks if c.get("ok") is not None)

    # GitHub-workflow cleanup: after scoring, close the test PR and
    # delete the branch so testzone stays clean for the next model run.
    # The PR number + URL are logged in the report. Skippable with
    # --no-cleanup (inspect the PR first, then clean up by hand).
    gh_final = next((c for c in final if c["id"] == "github"), {})
    gh_pr = gh_final.get("pr")
    if gh_pr and not a.no_cleanup:
        gh_cleanup = cleanup_github(gh_ctx, gh_pr)
        print(f"[github] cleanup: branch {gh_ctx.get('branch')} "
              f"PR #{gh_pr['number']} {gh_pr['url']} "
              f"closed={gh_cleanup['pr_closed']} "
              f"branch_deleted={gh_cleanup['branch_deleted']}", flush=True)
    elif gh_pr:
        gh_cleanup = {"pr_closed": False, "branch_deleted": False,
                      "pr": gh_pr, "skipped": True}
        print(f"[github] --no-cleanup: branch {gh_ctx.get('branch')} "
              f"PR #{gh_pr['number']} {gh_pr['url']} "
              "left open for inspection", flush=True)
    else:
        gh_cleanup = {"pr_closed": False, "branch_deleted": False,
                      "pr": None}

    report = {
        "label": label, "model": a.model, "suite": "coding-v4",
        "temperature": temperature, "hints": a.hints,
        "passed": passed, "total": total,
        "score_pct": round(100 * passed / max(1, total), 1),
        "tracks_passed": passed_tracks,
        "tracks_total": len(scored),
        "fixed": fixed, "regressions": regressions, "skipped": skipped,
        "github_pr": gh_pr, "github_cleanup": gh_cleanup,
        "github_branch": gh_ctx.get("branch"),
        "turns_used": turns_used, "track_turns": spent,
        "tool_calls": len(calls),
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
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata", "fermion"],
                    default="rustingstrata")
    ap.add_argument("--request-timeout", type=int, default=900)
    ap.add_argument("--turns", type=int, default=TURNS)
    ap.add_argument("--hints", default="none",
                    help="none | auto | path to a hints JSON file")
    ap.add_argument("--temperature", type=float, default=None,
                    help="run once at this temperature (default: temp sweep)")
    ap.add_argument("--no-cleanup", action="store_true",
                    help="leave the GitHub-workflow test PR open and the "
                    "branch in place for inspection (default: close the PR "
                    "and delete the branch after scoring)")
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


