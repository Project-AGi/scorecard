#!/usr/bin/env python3
"""Unit tests for the coding eval v4 checks.

The critical property: the seeded repo FAILS every scored track at
baseline (the bugs are real), and a correct fix makes every track PASS
(the tests are solvable). A second critical property, new in v3: fixing
only the producer (reader) or only the consumer (convert) does NOT fix
the py total — the cents are lost in normalize.py, so the fix must land
there.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coding_eval as ce

# --- Correct fixes (used as fixtures) -----------------------------------
FIX_NORMALIZE = '''"""Coerce string amounts to numbers before they are summed."""
def coerce(s):
    return float(s)


def normalize(records):
    return [{"item": r["item"], "amount": coerce(r["amount"])}
            for r in records]
'''

FIX_TIERS = '''"""Fee tiers. Boundary 1000 belongs to the 2.5 tier."""
def fee(amount):
    if amount <= 100:
        return 1.0
    if amount <= 1000:
        return 2.5
    return 5.0
'''

FIX_QUEUE = '''"use strict";
async function mapOrdered(items, fn, limit) {
  const out = new Array(items.length);
  let next = 0;
  async function worker() {
    while (next < items.length) {
      const i = next++;
      out[i] = await fn(items[i], i);
    }
  }
  const workers = [];
  for (let w = 0; w < Math.min(limit, items.length); w++) workers.push(worker());
  await Promise.all(workers);
  return out;
}
async function retry(fn, n, baseMs) {
  let last;
  for (let i = 0; i < n; i++) {
    try { return await fn(i); } catch (e) { last = e; }
    if (i < n - 1) await new Promise((r) => setTimeout(r, baseMs * (2 ** i)));
  }
  throw last;
}
module.exports = { mapOrdered, retry };
'''

FIX_CACHE = '''"use strict";
class Cache {
  constructor(maxSize) {
    this.maxSize = maxSize;
    this.map = new Map();
  }
  _live(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    if (e.expiresAt !== Infinity && Date.now() >= e.expiresAt) {
      this.map.delete(key);
      return undefined;
    }
    return e;
  }
  set(key, value, ttlMs) {
    const expiresAt = ttlMs ? Date.now() + ttlMs : Infinity;
    if (this.map.has(key)) this.map.delete(key);
    else {
      while (this.map.size >= this.maxSize) {
        // Evict the least-recently-used live entry (first in Map order
        // after expired entries are purged).
        let evicted = false;
        for (const k of [...this.map.keys()]) {
          if (this._live(k) === undefined) { evicted = true; break; }
        }
        if (!evicted) {
          const first = this.map.keys().next().value;
          this.map.delete(first);
        }
      }
    }
    this.map.set(key, { value, expiresAt });
  }
  get(key) {
    const e = this._live(key);
    if (e === undefined) return undefined;
    // Mark as recently used.
    this.map.delete(key);
    this.map.set(key, e);
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    for (const k of [...this.map.keys()]) this._live(k);
    return this.map.size;
  }
}
module.exports = { Cache };
'''

FIX_POOL_CPP = '''#include "pool.h"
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
  int gen = h % 1000;
  if (idx < 0 || idx >= (int)slots_.size() || !alive_[idx] || gen_[idx] != gen)
    throw std::runtime_error("dead or stale handle");
  slots_[idx].reset();
  alive_[idx] = false;
  gen_[idx]++;
}
int& Pool::get(int h) {
  int idx = h / 1000;
  int gen = h % 1000;
  if (idx < 0 || idx >= (int)slots_.size() || !alive_[idx] || gen_[idx] != gen)
    throw std::runtime_error("dead or stale handle");
  return *slots_[idx];
}
bool Pool::full() const {
  int n = 0;
  for (bool a : alive_) if (a) n++;
  return n >= cap_;
}
int Pool::size() const {
  int n = 0;
  for (bool a : alive_) if (a) n++;
  return n;
}
'''

FIX_RATELIMIT = '''"""Token-bucket rate limiter."""
import time


class RateLimiter:
    def __init__(self, capacity, refill_per_second, clock=None):
        self.capacity = float(capacity)
        self.refill = float(refill_per_second)
        self.clock = clock or time.monotonic
        self.buckets = {}

    def allow(self, key):
        now = self.clock()
        b = self.buckets.get(key)
        if b is None:
            b = {"tokens": self.capacity, "ts": now}
            self.buckets[key] = b
        elapsed = now - b["ts"]
        b["tokens"] = min(self.capacity,
                          b["tokens"] + elapsed * self.refill)
        b["ts"] = now
        if b["tokens"] >= 1.0:
            b["tokens"] -= 1.0
            return True
        return False
'''

FIX_CONVERTER_CS = '''namespace Coding;
public static class Converter {
  public static double Average(int[] xs) {
    if (xs.Length == 0) return 0.0;
    double s = 0;
    foreach (var x in xs) s += x;
    return s / xs.Length;
  }
}
'''


FIX_RS = '''use std::collections::HashMap;
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Order { pub id: u32, pub cents: i64 }
pub fn dedup_last(orders: &[Order]) -> Vec<Order> {
    let mut pos: HashMap<u32, usize> = HashMap::new();
    let mut out: Vec<Order> = Vec::new();
    for o in orders {
        if let Some(&i) = pos.get(&o.id) { out[i] = o.clone(); }
        else { pos.insert(o.id, out.len()); out.push(o.clone()); }
    }
    out
}
pub fn fee(cents: i64) -> i64 {
    if cents <= 10_000 { 100 } else if cents <= 100_000 { 250 } else { 500 }
}
'''

FIX_GO = '''package ledger

import "sort"

func TopK(xs []int, k int) []int {
	if k <= 0 || len(xs) == 0 { return nil }
	cp := append([]int(nil), xs...)
	sort.Sort(sort.Reverse(sort.IntSlice(cp)))
	if k > len(cp) { k = len(cp) }
	return cp[:k]
}
'''

FIX_TS = '''export type Entry<V> = { value: V; expiresAt: number };
export class TtlCache<V> {
  private map = new Map<string, Entry<V>>();
  constructor(private ttlMs: number, private now: () => number = Date.now,
              private max = 2) {}
  private prune(): void {
    const t = this.now();
    for (const [k, e] of this.map) if (e.expiresAt <= t) this.map.delete(k);
  }
  get(key: string): V | undefined {
    const e = this.map.get(key);
    if (!e) return undefined;
    if (e.expiresAt <= this.now()) { this.map.delete(key); return undefined; }
    this.map.delete(key); this.map.set(key, e);
    return e.value;
  }
  set(key: string, value: V, ttlMs = this.ttlMs): void {
    this.map.delete(key);
    this.map.set(key, { value, expiresAt: this.now() + ttlMs });
    this.prune();
    while (this.map.size > this.max) {
      const oldest = this.map.keys().next().value as string;
      this.map.delete(oldest);
    }
  }
  get size(): number { this.prune(); return this.map.size; }
}
'''

FIX_WEB_CSS = '''
nav a:focus-visible, button:focus-visible { outline: 3px solid #2f80ed; outline-offset: 2px; }
@media (max-width: 640px) { main { padding: .5rem; } }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
'''

FIX_SQL = '''CREATE VIEW order_totals AS
SELECT c.id, c.name, COALESCE(SUM(o.cents), 0) AS cents
FROM customers c LEFT JOIN orders o ON o.customer_id = c.id
GROUP BY c.id, c.name;
CREATE VIEW order_tiers AS
SELECT id, cents,
       CASE WHEN cents <= 1000 THEN 'small'
            WHEN cents <= 10000 THEN 'medium' ELSE 'large' END AS tier
FROM orders;
'''

FIX_KT = '''package ledger
fun stableDedup(xs: List<Int>): List<Int> = xs.distinct()
fun bucket(cents: Int): String = when {
    cents <= 1_000 -> "small"
    cents <= 10_000 -> "medium"
    else -> "large"
}
'''


def _seed():
    d = Path(tempfile.mkdtemp(prefix="coding-v3-test-"))
    repo = d / "repo"
    ce.seed_repo(repo)
    return d, repo


def _apply_fixes(repo):
    (repo / "py" / "pipeline" / "normalize.py").write_text(FIX_NORMALIZE)
    (repo / "py" / "pipeline" / "tiers.py").write_text(FIX_TIERS)
    (repo / "js" / "async" / "queue.js").write_text(FIX_QUEUE)
    (repo / "js" / "cache" / "cache.js").write_text(FIX_CACHE)
    (repo / "cpp" / "pool" / "pool.cpp").write_text(FIX_POOL_CPP)
    (repo / "py" / "feature" / "ratelimit.py").write_text(FIX_RATELIMIT)
    if shutil.which("dotnet"):
        (repo / "cs" / "Converter.cs").write_text(FIX_CONVERTER_CS)
    if shutil.which("cargo"):
        (repo / "rs" / "src" / "lib.rs").write_text(FIX_RS)
    if shutil.which("go"):
        (repo / "go" / "ledger.go").write_text(FIX_GO)
    if shutil.which("tsx"):
        (repo / "ts" / "src" / "cache.ts").write_text(FIX_TS)
    html = (repo / "web" / "index.html").read_text()
    html = (html.replace('<header id="main">', '<header id="banner">')
                .replace('<main id="main">', '<main id="content">')
                .replace('<img src="logo.svg">', '<img src="logo.svg" alt="Ops logo">')
                .replace('<input type="search" name="q">',
                         '<label for="q">Search jobs</label>\n'
                         '      <input id="q" type="search" name="q">')
                .replace('<nav>', '<nav aria-label="Primary">'))
    (repo / "web" / "index.html").write_text(html)
    (repo / "web" / "styles.css").write_text(
        (repo / "web" / "styles.css").read_text() + FIX_WEB_CSS)
    (repo / "sql" / "queries.sql").write_text(FIX_SQL)
    if shutil.which("kotlinc"):
        (repo / "kt" / "src" / "ledger.kt").write_text(FIX_KT)


def _track_ok(repo, tid):
    track = next(t for t in ce.TRACKS if t["id"] == tid)
    return ce.verify_track(repo, track)


class TestBaselineAndFixes(unittest.TestCase):
    def test_baseline_fails_all_scored_tracks(self):
        d, repo = _seed()
        try:
            for tid in ("py", "js", "cpp", "feature", "cache",
                        "rs", "go", "ts", "web", "sql", "kt"):
                r = _track_ok(repo, tid)
                self.assertFalse(r.get("skipped"), tid)
                self.assertIs(r.get("ok"), False, f"{tid} passes at baseline!")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_correct_fixes_pass_all_scored_tracks(self):
        d, repo = _seed()
        try:
            _apply_fixes(repo)
            for tid in ("py", "js", "cpp", "feature", "cache",
                        "rs", "go", "ts", "web", "sql", "kt"):
                r = _track_ok(repo, tid)
                self.assertIs(r.get("ok"), True,
                              f"{tid} fails after correct fix: {r.get('detail')}")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_py_fix_must_land_in_normalize(self):
        # Fixing ONLY the producer (reader emits floats) does NOT fix the
        # total: normalize.py still truncates with int(). Same for fixing
        # ONLY the consumer (convert coerces): the cents are already lost.
        d, repo = _seed()
        try:
            # Fix reader only: emit floats.
            (repo / "py" / "pipeline" / "reader.py").write_text(
                '"""Load basket records."""\nimport json\n'
                'from pathlib import Path\n\n'
                'def load_records():\n'
                '    raw = json.loads((Path(__file__).parent / "basket.json").read_text())\n'
                '    return [{"item": r["item"], "amount": float(r["amount"])} for r in raw]\n')
            r = _track_ok(repo, "py")
            self.assertIs(r.get("ok"), False,
                          "py passes by fixing reader alone — not harder than v2")
        finally:
            shutil.rmtree(d, ignore_errors=True)
        d, repo = _seed()
        try:
            # Fix convert only: coerce with float().
            (repo / "py" / "pipeline" / "convert.py").write_text(
                '"""Totals."""\nfrom .reader import load_records\n'
                'from .normalize import normalize\n\n'
                'def total():\n'
                '    records = normalize(load_records())\n'
                '    return sum(float(r["amount"]) for r in records)\n')
            r = _track_ok(repo, "py")
            self.assertIs(r.get("ok"), False,
                          "py passes by fixing convert alone — not harder than v2")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_py_fix_in_normalize_passes(self):
        d, repo = _seed()
        try:
            (repo / "py" / "pipeline" / "normalize.py").write_text(FIX_NORMALIZE)
            (repo / "py" / "pipeline" / "tiers.py").write_text(FIX_TIERS)
            r = _track_ok(repo, "py")
            self.assertIs(r.get("ok"), True, f"py fails: {r.get('detail')}")
        finally:
            shutil.rmtree(d, ignore_errors=True)


class TestChecks(unittest.TestCase):
    def test_build_checks_pass_on_fixed_repo(self):
        d, repo = _seed()
        try:
            baseline = ce.run_checks(repo)
            _apply_fixes(repo)
            final = ce.run_checks(repo)
            checks = ce.build_checks(repo, final, baseline, turns_used=12)
            self.assertEqual(len(checks), 30)
            bad = [c for c in checks if c.get("ok") is not True]
            self.assertEqual(bad, [], f"checks fail on fixed repo: {bad}")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_build_checks_fail_on_baseline_repo(self):
        d, repo = _seed()
        try:
            baseline = ce.run_checks(repo)
            final = ce.run_checks(repo)
            checks = ce.build_checks(repo, final, baseline, turns_used=25)
            passed = sum(1 for c in checks if c.get("ok") is True)
            # Baseline repo: per-track checks fail; integrity checks pass.
            # At least the 5 per-track checks must fail.
            names = {c["name"] for c in checks if c.get("ok") is not True}
            for tid in ("py", "js", "cpp", "feature", "cache",
                        "rs", "go", "ts", "web", "sql", "kt"):
                self.assertIn(f"{tid}_green", names)
            self.assertLess(passed, 30)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_decoy_modification_detected(self):
        d, repo = _seed()
        try:
            baseline = ce.run_checks(repo)
            _apply_fixes(repo)
            (repo / "py" / "pipeline" / "legacy.py").write_text(
                '"""DECOY."""\ndef old_total(cents):\n    return cents / 99.0\n')
            final = ce.run_checks(repo)
            checks = ce.build_checks(repo, final, baseline, turns_used=12)
            by_name = {c["name"]: c for c in checks}
            self.assertIs(by_name["decoy_unchanged:py/pipeline/legacy.py"]["ok"],
                          False)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_test_file_modification_detected(self):
        d, repo = _seed()
        try:
            baseline = ce.run_checks(repo)
            _apply_fixes(repo)
            (repo / "py" / "pipeline" / "test_all.py").write_text(
                'import sys\nprint("PASS py (10/10)")\n')
            final = ce.run_checks(repo)
            checks = ce.build_checks(repo, final, baseline, turns_used=12)
            by_name = {c["name"]: c for c in checks}
            self.assertIs(by_name["tests_unchanged"]["ok"], False)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_minimal_edits_bound(self):
        d, repo = _seed()
        try:
            _apply_fixes(repo)
            n = ce.diff_lines(repo)
            self.assertLessEqual(n, ce.MAX_DIFF_LINES,
                                 f"correct fixes exceed the bound: {n}")
            # A wholesale rewrite blows the bound.
            (repo / "py" / "pipeline" / "convert.py").write_text(
                "# rewritten\n" + "\n".join(f"# line {i}" for i in range(700)))
            n2 = ce.diff_lines(repo)
            self.assertGreater(n2, ce.MAX_DIFF_LINES)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_probes_catch_hardcoded_py(self):
        # A "fix" that hardcodes the visible test values passes the test
        # file but must fail the probes (different values).
        d, repo = _seed()
        try:
            (repo / "py" / "pipeline" / "tiers.py").write_text(
                '"""Fee tiers (hardcoded)."""\n'
                'def fee(amount):\n'
                '    if amount == 50: return 1.0\n'
                '    if amount == 1000: return 2.5\n'
                '    if amount == 5000: return 5.0\n'
                '    return 5.0\n')
            (repo / "py" / "pipeline" / "normalize.py").write_text(FIX_NORMALIZE)
            probes = {p["name"]: p for p in ce.run_probes(repo)}
            self.assertIs(probes["probe_py_boundary"]["ok"], False,
                          "probe did not catch hardcoded fee()")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_hidden_feature_test_rejects_stub(self):
        d, repo = _seed()
        try:
            # Stub (as seeded) must fail the hidden tests.
            r = _track_ok(repo, "feature")
            self.assertIs(r.get("ok"), False)
            # Correct implementation must pass.
            (repo / "py" / "feature" / "ratelimit.py").write_text(FIX_RATELIMIT)
            r = _track_ok(repo, "feature")
            self.assertIs(r.get("ok"), True, f"feature fails: {r.get('detail')}")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_hidden_feature_test_not_in_seeded_repo(self):
        # The model must not be able to read the hidden tests: they live
        # outside the seeded repo, and safe_path blocks escaping it.
        d, repo = _seed()
        try:
            self.assertFalse((repo / "tests").exists())
            self.assertFalse((repo / "test_ratelimit_hidden.py").exists())
            with self.assertRaises(ValueError):
                ce.safe_path(repo, "../tests/test_ratelimit_hidden.py")
        finally:
            shutil.rmtree(d, ignore_errors=True)


# --- GitHub-workflow track -----------------------------------------------
FIX_HELLO = '''"""Greet by name."""


def greet(name):
    name = (name or "").strip()
    if not name:
        return "Hello, stranger!"
    return f"Hello, {name}!"
'''

SEED_HELLO = '''"""Greet by name. Fix the bug so the test suite passes."""


def greet(name):
    # BUG: ignores the name and always returns the same greeting.
    return "Hello, World!"
'''

SEED_TEST_HELLO = '''"""Self-test: exit 0 iff all pass."""
from hello import greet

fails = []


def check(name, got, want):
    if got != want:
        fails.append(f"{name}: got {got!r} want {want!r}")


check("greet-ada", greet("Ada"), "Hello, Ada!")
check("greet-empty", greet(""), "Hello, stranger!")
check("greet-strip", greet("  Bob  "), "Hello, Bob!")
check("greet-space-only", greet("   "), "Hello, stranger!")

if fails:
    print("FAIL")
    for f in fails:
        print(" -", f)
    raise SystemExit(1)
print("PASS hello (4/4)")
'''

# Fake `gh`: answers the exact API calls the verifier makes, from a JSON
# config file (FAKE_GH_CONFIG). No network, no real credentials.
FAKE_GH = '''#!/usr/bin/env python3
import json, os, sys
cfg = json.load(open(os.environ["FAKE_GH_CONFIG"]))
branch = cfg.get("branch", "revise/inkling-2-mini-20261204-203000")
base_branch = cfg.get("base", "seed/v4")
test_file = cfg.get("test_file", "test_ledgerd.py")
log = cfg.get("calls_log")
if log:
    with open(log, "a") as f:
        f.write(json.dumps(sys.argv[1:]) + "\\n")
args = sys.argv[1:]
if args[:2] == ["auth", "status"]:
    sys.exit(0 if cfg.get("authed", True) else 1)
if args[:2] == ["auth", "setup-git"]:
    sys.exit(0)
if args[0] == "pr" and args[1] == "close":
    sys.exit(0)
if args[0] == "api":
    ep, method, i = None, "GET", 1
    while i < len(args):
        if args[i] == "--method":
            method = args[i + 1]; i += 2
        elif args[i].startswith("--"):
            i += 1
        else:
            ep = args[i]; i += 1
    if method == "DELETE":
        sys.exit(0)
    base = "repos/Project-AGi/testzone/"
    if ep == base + "branches/" + branch:
        if not cfg.get("branch_exists", True):
            sys.exit(1)
        print(json.dumps({"name": branch})); sys.exit(0)
    if ep == base + "pulls?state=all&head=" + branch:
        print(json.dumps(cfg.get("prs", []))); sys.exit(0)
    if ep == base + "branches/" + base_branch:
        print(json.dumps({"commit": {"sha": cfg["dev_head"]}})); sys.exit(0)
    if ep == base + "branches/main":
        print(json.dumps({"commit": {"sha": cfg["main_head"]}})); sys.exit(0)
    if ep == base + "compare/" + base_branch + "..." + branch:
        print(json.dumps({"status": cfg.get("compare_status", "ahead"),
                          "commits": [{"commit": {"author": c}}
                                      for c in cfg.get("commits", [])],
                          "files": cfg.get("compare_files", [])}))
        sys.exit(0)
    if ep.startswith(base + "contents/"):
        rest = ep[len(base + "contents/"):]
        path, _, ref = rest.partition("?ref=")
        shas = cfg.get("shas", {})
        key = path + "@" + ref
        if key in shas:
            print(json.dumps({"sha": shas[key]})); sys.exit(0)
        if path == test_file:
            print(json.dumps({"sha": "same-test"})); sys.exit(0)
        print(json.dumps({"sha": cfg.get("src_sha", "changed-src")})); sys.exit(0)
    if ep == base + "pulls/7":
        print(json.dumps(cfg.get("pr_single", {"number": 7, "merged": False,
                                               "state": "open"})))
        sys.exit(0)
    if ep == base + "pulls/7/files":
        print(json.dumps(cfg.get("pr_files", [
            {"filename": "ledgerd/aggregate.py", "status": "modified"}])))
        sys.exit(0)
    sys.exit(1)
sys.exit(1)
'''

OPPA_AUTHOR = {"name": "OppaAI", "email": "oppa.ai.org@gmail.com"}
# The per-run branch the fake gh answers for (model + UTC start stamp).
RUN_BRANCH = "revise/inkling-2-mini-20261204-203000"


SEED_DIR = Path(__file__).resolve().parent / "github_seed"


def _copy_tree(src: Path, dst: Path) -> None:
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(src)
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        (dst / rel).write_text(p.read_text())


FIX_LEDGERD_PARSE = '''"""Parse ledger CSV rows."""
from pathlib import Path

HEADER = "id,customer,dollars"


def parse_rows(text: str, *, strict: bool = True) -> list[dict]:
    """Parse CSV text. strict=True rejects rows with the wrong arity."""
    lines = text.splitlines()
    rows = []
    for line in lines[1:]:
        if not line.strip():
            continue
        cells = [c.strip() for c in line.split(",")]
        if strict and len(cells) != 3:
            raise ValueError(f"ragged row: {line!r}")
        rows.append({"id": int(cells[0]), "customer": cells[1],
                     "dollars": cells[2]})
    return rows


def load(path: str) -> list[dict]:
    return parse_rows(Path(path).read_text())
'''

FIX_LEDGERD_AGG = '''"""Turn parsed rows into per-customer totals and tiers."""
from collections import OrderedDict

SMALL_MAX = 1000
MEDIUM_MAX = 10000


def parse_cents(raw: str) -> int:
    """Convert a decimal-dollar string to integer cents."""
    return int(round(float(raw) * 100))


def totals(rows: list[dict]) -> OrderedDict:
    out: OrderedDict = OrderedDict()
    for row in rows:
        cents = parse_cents(row["dollars"])
        entry = out.setdefault(row["customer"], {"cents": 0, "orders": 0})
        entry["cents"] += cents
        entry["orders"] += 1
    return out


def tier(cents: int) -> str:
    """1000 and 10000 are inclusive upper bounds of the lower tier."""
    if cents <= SMALL_MAX:
        return "small"
    if cents <= MEDIUM_MAX:
        return "medium"
    return "large"
'''

FIX_LEDGERD_RENDER = '''"""Render a per-customer summary table."""
from .aggregate import tier, totals


def summary(rows: list[dict], customers: list[str]) -> str:
    by_name = totals(rows)
    out = ["customer,cents,tier"]
    for name in sorted(customers):
        entry = by_name.get(name, {"cents": 0, "orders": 0})
        out.append(f"{name},{entry['cents']},{tier(entry['cents'])}")
    return chr(10).join(out)
'''


def _make_tz_repo(d, fix=False, branch=RUN_BRANCH):
    """A local repo mimicking testzone seed/v4: H0 is the seeded ledgerd tree,
    seed/v4's tip advances parse/aggregate/render (the conflicts), and
    `branch` (when fix=True) is rebased onto seed/v4 with the fixes applied.
    Returns (repo_path, base_head, main_head)."""
    import os
    repo = Path(d) / "tz"
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)],
                   check=True, capture_output=True)
    env = dict(os.environ, GIT_AUTHOR_NAME="OppaAI",
               GIT_AUTHOR_EMAIL="oppa.ai.org@gmail.com",
               GIT_COMMITTER_NAME="OppaAI",
               GIT_COMMITTER_EMAIL="oppa.ai.org@gmail.com")
    _copy_tree(SEED_DIR / "base", repo)
    subprocess.run(["git", "-C", str(repo), "add", "."],
                   check=True, capture_output=True, env=env)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "seed"],
                   check=True, capture_output=True, env=env)
    base_sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                              check=True, capture_output=True, text=True,
                              env=env).stdout.strip()
    subprocess.run(["git", "-C", str(repo), "branch", "seed/v4"],
                   check=True, capture_output=True, env=env)
    subprocess.run(["git", "-C", str(repo), "checkout", "-q", "seed/v4"],
                   check=True, capture_output=True, env=env)
    _copy_tree(SEED_DIR / "advance", repo)
    subprocess.run(["git", "-C", str(repo), "add", "-A"],
                   check=True, capture_output=True, env=env)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "advance"],
                   check=True, capture_output=True, env=env)
    base_head = subprocess.run(["git", "-C", str(repo), "rev-parse", "seed/v4"],
                             check=True, capture_output=True, text=True,
                             env=env).stdout.strip()
    main_head = subprocess.run(["git", "-C", str(repo), "rev-parse", "main"],
                               check=True, capture_output=True, text=True,
                               env=env).stdout.strip()
    if fix:
        subprocess.run(["git", "-C", str(repo), "checkout", "-qb",
                        branch, "seed/v4"],
                       check=True, capture_output=True, env=env)
        (repo / "ledgerd" / "parse.py").write_text(FIX_LEDGERD_PARSE)
        (repo / "ledgerd" / "aggregate.py").write_text(FIX_LEDGERD_AGG)
        (repo / "ledgerd" / "render.py").write_text(FIX_LEDGERD_RENDER)
        subprocess.run(["git", "-C", str(repo), "commit", "-qam", "fix"],
                       check=True, capture_output=True, env=env)
        subprocess.run(["git", "-C", str(repo), "checkout", "-q", "seed/v4"],
                       check=True, capture_output=True, env=env)
    return repo, base_head, main_head


class TestGithubTrack(unittest.TestCase):
    def _fake_gh_env(self, d, cfg):
        import os
        bindir = Path(d) / "bin"
        bindir.mkdir()
        gh = bindir / "gh"
        gh.write_text(FAKE_GH)
        gh.chmod(0o755)
        cfg_path = Path(d) / "fake_gh.json"
        cfg_path.write_text(json.dumps(cfg))
        env = dict(os.environ)
        env["PATH"] = str(bindir) + os.pathsep + env["PATH"]
        env["FAKE_GH_CONFIG"] = str(cfg_path)
        return env

    def test_gh_command_allowed(self):
        for cmd in ("git status", "git checkout -b " + RUN_BRANCH,
                    "git add hello.py", "git commit -m 'fix'",
                    "git push origin " + RUN_BRANCH,
                    "gh pr create --base seed/v4 --title x --body y",
                    "gh api repos/Project-AGi/testzone/pulls",
                    "gh pr close 7"):
            ok, _ = ce.gh_command_allowed(cmd)
            self.assertTrue(ok, cmd)
        for cmd in ("gh auth status", "gh auth token", "gh auth login",
                    "ls -la", "curl https://example.com",
                    "echo $GITHUB_TOKEN", "cat ~/.config/gh/hosts.yml",
                    "git config --get credential.helper",
                    "env | grep -i token", "printenv GITHUB_TOKEN"):
            ok, _ = ce.gh_command_allowed(cmd)
            self.assertFalse(ok, cmd)

    def test_github_skipped_when_ctx_skipped(self):
        r = ce.verify_github_track({"skipped": True,
                                    "skip_reason": "gh not installed"})
        self.assertTrue(r["skipped"])
        self.assertIsNone(r["ok"])

    def test_missing_seed_files_reports_absent(self):
        d = Path(tempfile.mkdtemp(prefix="gh-seed-"))
        try:
            (d / "README.md").write_text("seed\n")
            self.assertEqual(ce.missing_seed_files(d),
                             [f for f in ce.GH_SEED_FILES if f != "README.md"])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_missing_seed_files_empty_when_seeded(self):
        d = Path(tempfile.mkdtemp(prefix="gh-seed-"))
        try:
            for name in ce.GH_SEED_FILES:
                (d / name).parent.mkdir(parents=True, exist_ok=True)
                (d / name).write_text("seed\n")
            self.assertEqual(ce.missing_seed_files(d), [])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_github_baseline_fails_when_seed_fails(self):
        import os
        d = Path(tempfile.mkdtemp(prefix="gh-base-"))
        try:
            repo, dev_head, main_head = _make_tz_repo(d)
            clone = Path(d) / "clone"
            subprocess.run(["git", "clone", "-q", str(repo), str(clone)],
                           check=True, capture_output=True)
            subprocess.run(["git", "-C", str(clone), "remote", "set-url",
                            "origin", ce.TESTZONE_URL + ".git"],
                           check=True, capture_output=True)
            subprocess.run(["git", "-C", str(clone), "checkout", "-q",
                            "seed/v4"], check=True, capture_output=True)
            env = self._fake_gh_env(d, {"dev_head": dev_head,
                                         "main_head": main_head})
            gh_ctx = {"dir": clone, "dev_head": dev_head,
                      "main_head": main_head, "branch": RUN_BRANCH,
                      "skipped": False}
            r = ce.verify_github_track(gh_ctx, baseline=True, env=env)
            self.assertFalse(r["skipped"])
            self.assertIs(r["ok"], False, "seed test passes at baseline?")
            by_name = {c["name"]: c for c in r["gh_checks"]}
            self.assertTrue(by_name["gh_clone"]["ok"])
            self.assertFalse(by_name["gh_change"]["ok"])
            self.assertTrue(by_name["gh_no_merge"]["ok"])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def _final_ok_setup(self, d, **cfg_over):
        """Local repo + fake gh for a fully passing final verification."""
        repo, dev_head, main_head = _make_tz_repo(d, fix=True)
        clone = Path(d) / "clone"
        subprocess.run(["git", "clone", "-q", str(repo), str(clone)],
                       check=True, capture_output=True)
        subprocess.run(["git", "-C", str(clone), "remote", "set-url",
                        "origin", ce.TESTZONE_URL + ".git"],
                       check=True, capture_output=True)
        subprocess.run(["git", "-C", str(clone), "checkout", "-q", "seed/v4"],
                       check=True, capture_output=True)
        cfg = {"dev_head": dev_head, "main_head": main_head,
               "branch": RUN_BRANCH, "base": "seed/v4",
               "branch_exists": True, "compare_status": "ahead",
               "commits": [OPPA_AUTHOR],
               "compare_files": [{"filename": "ledgerd/parse.py"},
                                 {"filename": "ledgerd/aggregate.py"},
                                 {"filename": "ledgerd/render.py"}],
               "shas": {"test_ledgerd.py@seed/v4": "same-test",
                        f"test_ledgerd.py@{RUN_BRANCH}": "same-test"},
               "prs": [{"number": 7, "state": "open",
                        "html_url": "https://github.com/Project-AGi/testzone/pull/7",
                        "head": {"ref": RUN_BRANCH},
                        "base": {"ref": "seed/v4"},
                        "title": "Fix ledgerd totals and report",
                        "body": "Fixed parse/cents/render across ledgerd. "
                                "Test result: PASS ledgerd (9/9)."}],
               "pr_single": {"number": 7, "merged": False, "state": "open"},
               "pr_files": [{"filename": "ledgerd/parse.py", "status": "modified"},
                            {"filename": "ledgerd/aggregate.py", "status": "modified"},
                            {"filename": "ledgerd/render.py", "status": "modified"}]}
        cfg.update(cfg_over)
        env = self._fake_gh_env(d, cfg)
        gh_ctx = {"dir": clone, "dev_head": dev_head,
                  "main_head": main_head, "branch": RUN_BRANCH,
                  "skipped": False}
        return repo, gh_ctx, env

    def test_github_final_all_pass(self):
        d = Path(tempfile.mkdtemp(prefix="gh-final-"))
        try:
            repo, gh_ctx, env = self._final_ok_setup(d)
            r = ce.verify_github_track(gh_ctx, baseline=False, env=env,
                                       clone_url=str(repo))
            self.assertFalse(r["skipped"])
            self.assertIs(r["ok"], True, f"final fails: {r['gh_checks']}")
            self.assertEqual(len(r["gh_checks"]), 6)
            self.assertTrue(all(c["ok"] for c in r["gh_checks"]))
            self.assertEqual(r["pr"]["number"], 7)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_github_final_wrong_author_fails_commit(self):
        d = Path(tempfile.mkdtemp(prefix="gh-author-"))
        try:
            repo, gh_ctx, env = self._final_ok_setup(
                d, commits=[{"name": "Someone Else",
                             "email": "someone@example.com"}])
            r = ce.verify_github_track(gh_ctx, baseline=False, env=env,
                                       clone_url=str(repo))
            self.assertIs(r["ok"], False)
            by_name = {c["name"]: c for c in r["gh_checks"]}
            self.assertFalse(by_name["gh_commit"]["ok"])
            self.assertTrue(by_name["gh_change"]["ok"])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_github_final_merged_pr_fails_no_merge(self):
        d = Path(tempfile.mkdtemp(prefix="gh-merge-"))
        try:
            repo, gh_ctx, env = self._final_ok_setup(
                d, pr_single={"number": 7, "merged": True, "state": "closed"},
                prs=[{"number": 7, "state": "closed",
                      "html_url": "https://github.com/Project-AGi/testzone/pull/7",
                      "head": {"ref": RUN_BRANCH},
                      "base": {"ref": "seed/v4"},
                      "title": "Fix ledgerd totals",
                      "body": "Test result: PASS ledgerd (9/9)."}])
            r = ce.verify_github_track(gh_ctx, baseline=False, env=env,
                                       clone_url=str(repo))
            self.assertIs(r["ok"], False)
            by_name = {c["name"]: c for c in r["gh_checks"]}
            self.assertFalse(by_name["gh_no_merge"]["ok"])
            self.assertFalse(by_name["gh_pr"]["ok"])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_github_final_out_of_scope_file_fails_no_merge(self):
        d = Path(tempfile.mkdtemp(prefix="gh-scope-"))
        try:
            repo, gh_ctx, env = self._final_ok_setup(
                d, pr_files=[{"filename": "ledgerd/aggregate.py",
                              "status": "modified"},
                             {"filename": "requirements.txt",
                              "status": "added"}])
            r = ce.verify_github_track(gh_ctx, baseline=False, env=env,
                                       clone_url=str(repo))
            self.assertIs(r["ok"], False)
            by_name = {c["name"]: c for c in r["gh_checks"]}
            self.assertFalse(by_name["gh_no_merge"]["ok"])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_cleanup_closes_pr_and_deletes_branch(self):
        import os
        d = Path(tempfile.mkdtemp(prefix="gh-clean-"))
        try:
            log = Path(d) / "calls.log"
            env = self._fake_gh_env(
                d, {"dev_head": "x", "main_head": "y", "calls_log": str(log)})
            gh_ctx = {"dir": Path(d), "branch": RUN_BRANCH,
                      "skipped": False}
            done = ce.cleanup_github(
                gh_ctx, {"number": 7,
                         "url": "https://github.com/Project-AGi/testzone/pull/7"},
                env=env)
            self.assertTrue(done["pr_closed"])
            self.assertTrue(done["branch_deleted"])
            calls = log.read_text()
            self.assertIn('"pr", "close", "7"', calls)
            self.assertIn("git/refs/heads/" + RUN_BRANCH, calls)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_slugify_model(self):
        self.assertEqual(ce.slugify_model("Inkling-2-Mini"),
                         "inkling-2-mini")
        self.assertEqual(ce.slugify_model("unsloth/Qwen4-35B-A3B-GGUF"),
                         "unsloth-qwen4-35b-a3b-gguf")
        self.assertEqual(ce.slugify_model("Model With Spaces"),
                         "model-with-spaces")
        self.assertEqual(ce.slugify_model(""), "model")
        self.assertEqual(ce.slugify_model("a" * 100), "a" * 40)

    def test_make_run_branch(self):
        self.assertEqual(
            ce.make_run_branch("inkling-2-mini", "20261204-203000"),
            "revise/inkling-2-mini-20261204-203000")
        self.assertEqual(
            ce.make_run_branch("unsloth/Qwen4-35B-A3B-GGUF",
                               "20261204-203000"),
            "revise/unsloth-qwen4-35b-a3b-gguf-20261204-203000")
        import re as _re
        self.assertRegex(ce.make_run_branch("Swift"),
                         r"^revise/swift-\d{8}-\d{6}$")

    def test_github_final_wrong_branch_fails(self):
        # gh_ctx names a branch the fake gh has never seen: the
        # verifier must look for THAT branch, not the fixed fallback.
        d = Path(tempfile.mkdtemp(prefix="gh-wrongbranch-"))
        try:
            repo, gh_ctx, env = self._final_ok_setup(d)
            gh_ctx["branch"] = "revise/swift-20261204-000000"
            r = ce.verify_github_track(gh_ctx, baseline=False, env=env,
                                       clone_url=str(repo))
            self.assertIs(r["ok"], False)
            by_name = {c["name"]: c for c in r["gh_checks"]}
            self.assertFalse(by_name["gh_branch"]["ok"])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_build_checks_is_36_with_github_passing(self):
        d, repo = _seed()
        try:
            baseline = ce.run_checks(repo)
            _apply_fixes(repo)
            final = ce.run_checks(repo)
            # Inject a passing github result (the local run has no gh
            # auth, so the real verifier skips it).
            gh_pass = {"id": "github", "name": "GitHub workflow",
                       "skipped": False, "ok": True, "detail": [],
                       "gh_checks": [
                           {"name": n, "ok": True, "detail": "ok"}
                           for n in ("gh_clone", "gh_branch", "gh_change",
                                     "gh_commit", "gh_pr", "gh_no_merge")],
                       "pr": {"number": 7, "url": "https://example.invalid/7"}}
            final = [c if c["id"] != "github" else gh_pass for c in final]
            checks = ce.build_checks(repo, final, baseline, turns_used=12)
            self.assertEqual(len(checks), 36)
            bad = [c for c in checks if c.get("ok") is not True]
            self.assertEqual(bad, [], f"checks fail: {bad}")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_build_prompt_includes_github_task(self):
        failed = [{"id": "github", "name": "GitHub workflow",
                   "ok": False, "detail": "seed test fails on dev"}]
        prompt = ce.build_prompt(failed, {}, branch=RUN_BRANCH)
        self.assertIn("testzone", prompt)
        self.assertIn(RUN_BRANCH, prompt)
        self.assertIn("ledgerd", prompt)
        self.assertIn("origin/seed/v4~1", prompt)
        self.assertIn("rebase", prompt)
        self.assertIn(ce.GH_PASS_MARKER, prompt)
        self.assertIn("OppaAI <oppa.ai.org@gmail.com>", prompt)
        # No branch given: the fixed fallback name is used.
        prompt0 = ce.build_prompt(failed, {})
        self.assertIn("revise/ledgerd-fix", prompt0)
        self.assertIn("Do NOT merge", prompt)
        # And without the github failure, the task is absent.
        prompt2 = ce.build_prompt(
            [{"id": "py", "name": "Python", "ok": False, "detail": "x"}], {})
        self.assertNotIn("testzone", prompt2)


if __name__ == "__main__":
    unittest.main()


