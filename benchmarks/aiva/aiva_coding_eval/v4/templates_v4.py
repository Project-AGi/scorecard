"""Seeded sources for the v4 tracks (Rust, Go, TypeScript, HTML/CSS, SQL,
Kotlin). Imported by coding_eval.py and merged into TEMPLATE."""

TEMPLATE_EXTRA = {
    # --- Rust: dedup keeps the first row, fee boundary is off ------------
    "rs/Cargo.toml": '''[package]
name = "ledger"
version = "0.1.0"
edition = "2021"
''',
    "rs/src/lib.rs": '''//! Small order ledger used by checkout.
use std::collections::HashSet;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Order {
    pub id: u32,
    pub cents: i64,
}

/// One row per id. A later row supersedes an earlier one with the same id.
pub fn dedup_last(orders: &[Order]) -> Vec<Order> {
    // BUG: keeps the first row per id instead of the last.
    let mut seen = HashSet::new();
    let mut out = Vec::new();
    for o in orders {
        if seen.insert(o.id) {
            out.push(o.clone());
        }
    }
    out
}

/// Fee in cents for an order total. 10_000 and 100_000 are inclusive
/// boundaries of the lower tier.
pub fn fee(cents: i64) -> i64 {
    if cents <= 10_000 {
        100
    // BUG: 100_000 is charged the top tier; it belongs to the middle one.
    } else if cents < 100_000 {
        250
    } else {
        500
    }
}
''',
    "rs/tests/ledger.rs": '''use ledger::{dedup_last, fee, Order};

#[test]
fn later_rows_win() {
    let orders = vec![
        Order { id: 1, cents: 100 },
        Order { id: 2, cents: 50 },
        Order { id: 1, cents: 175 },
    ];
    assert_eq!(
        dedup_last(&orders),
        vec![Order { id: 1, cents: 175 }, Order { id: 2, cents: 50 }]
    );
}

#[test]
fn fee_boundaries() {
    assert_eq!(fee(10_000), 100);
    assert_eq!(fee(10_001), 250);
    assert_eq!(fee(100_000), 250);
    assert_eq!(fee(100_001), 500);
}
''',
    # --- Go: TopK mutates the caller's slice and drops one element -------
    "go/go.mod": '''module ledger

go 1.27
''',
    "go/ledger.go": '''package ledger

import "sort"

// TopK returns the k largest values in descending order. It must not
// modify xs.
func TopK(xs []int, k int) []int {
	if k <= 0 || len(xs) == 0 {
		return nil
	}
	// BUG 1: sorts the caller's slice in place.
	sort.Sort(sort.Reverse(sort.IntSlice(xs)))
	if k > len(xs) {
		k = len(xs)
	}
	// BUG 2: off by one, the k-th element is dropped.
	return xs[:k-1]
}
''',
    "go/ledger_test.go": '''package ledger

import (
	"reflect"
	"testing"
)

func TestTopK(t *testing.T) {
	xs := []int{3, 1, 4, 1, 5}
	got := TopK(xs, 3)
	want := []int{5, 4, 3}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("got %v want %v", got, want)
	}
	if !reflect.DeepEqual(xs, []int{3, 1, 4, 1, 5}) {
		t.Fatalf("input mutated: %v", xs)
	}
}
''',
    # --- TypeScript: TTL not enforced on read, LRU is insertion order ----
    "ts/tsconfig.json": '''{
  "compilerOptions": {
    "target": "ES2022",
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "strict": true,
    "skipLibCheck": true,
    "noEmit": true
  },
  "include": ["src", "test.ts"]
}
''',
    "ts/src/cache.ts": '''export type Entry<V> = { value: V; expiresAt: number };

/** TTL cache with least-recently-used eviction. */
export class TtlCache<V> {
  private map = new Map<string, Entry<V>>();

  constructor(
    private ttlMs: number,
    private now: () => number = Date.now,
    private max = 2,
  ) {}

  get(key: string): V | undefined {
    const e = this.map.get(key);
    if (!e) return undefined;
    // BUG 1: expiry is never enforced on read.
    // BUG 2: a read does not refresh recency (LRU needs a touch).
    return e.value;
  }

  set(key: string, value: V, ttlMs = this.ttlMs): void {
    // BUG 3: an update keeps the old position and can leave expired
    // entries counted by size().
    this.map.set(key, { value, expiresAt: this.now() + ttlMs });
    if (this.map.size > this.max) {
      const oldest = this.map.keys().next().value as string;
      this.map.delete(oldest);
    }
  }

  get size(): number {
    return this.map.size;
  }
}
''',
    "ts/test.ts": '''import { TtlCache } from "./src/cache";

let now = 0;
const fail: string[] = [];
const eq = (name: string, got: unknown, want: unknown) => {
  if (JSON.stringify(got) !== JSON.stringify(want)) {
    fail.push(`${name}: got ${JSON.stringify(got)} want ${JSON.stringify(want)}`);
  }
};

const c = new TtlCache<string>(100, () => now, 2);
c.set("a", "A");           // expires at 100
now = 10;
c.set("b", "B");           // expires at 110
now = 20;
eq("touch", c.get("a"), "A");
now = 30;
// max 2: adding c must evict the least recently used (b), not a.
c.set("c", "C");
eq("lru", [c.get("a"), c.get("b"), c.get("c")], ["A", undefined, "C"]);
now = 150;
// a expired at 100; b was evicted; size counts live entries only.
eq("expired", c.get("a"), undefined);
eq("size", c.size, 1);

if (fail.length) {
  console.error("FAIL");
  for (const f of fail) console.error(" - " + f);
  process.exit(1);
}
console.log("PASS ts (4/4)");
''',
    # --- HTML/CSS: accessibility and responsive defects -------------------
    "web/index.html": '''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Ops dashboard</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <header id="main">
    <nav>
      <a href="#jobs">Jobs</a>
      <a href="#alerts">Alerts</a>
    </nav>
  </header>
  <main id="main">
    <h1>Ops dashboard</h1>
    <img src="logo.svg">
    <form>
      <input type="search" name="q">
      <button>Search</button>
    </form>
  </main>
  <script src="app.js"></script>
</body>
</html>
''',
    "web/styles.css": '''body {
  font-family: system-ui, sans-serif;
  margin: 0;
  color: #1b1b1b;
}

header {
  padding: 1rem;
  background: #102a43;
}

nav a {
  color: #fff;
  margin-right: 1rem;
}

main {
  padding: 1rem;
}

button {
  background: #2f80ed;
  color: #fff;
  border: 0;
  padding: .5rem 1rem;
}

/* BUG: no responsive breakpoint, no keyboard focus style, no reduced-motion
   handling. Add them without changing the visual design. */
''',
    "web/check.py": '''#!/usr/bin/env python3
"""Static accessibility/responsive checks for the dashboard (pinned).

Reads index.html and styles.css in the same directory. Exits 0 only when
every check passes. Do not edit this file.
"""
from html.parser import HTMLParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


class Scan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.imgs = []
        self.inputs = []
        self.labels = []
        self.navs = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "img":
            self.imgs.append(a)
        if tag == "input":
            self.inputs.append(a)
        if tag == "label":
            self.labels.append(a)
        if tag == "nav":
            self.navs.append(a)


html_text = (HERE / "index.html").read_text()
css = (HERE / "styles.css").read_text()
scan = Scan()
scan.feed(html_text)

fails = []


def want(name, ok, detail=""):
    if not ok:
        fails.append(f"{name}: {detail}")


dup = sorted({i for i in scan.ids if scan.ids.count(i) > 1})
want("unique_ids", not dup, f"duplicate id(s) {dup}")
want("img_alt", all((i.get("alt") or "").strip() for i in scan.imgs),
     "every <img> needs a non-empty alt")
label_for = {l.get("for") for l in scan.labels if l.get("for")}
want("input_labels",
     all(i.get("aria-label") or (i.get("id") in label_for)
         for i in scan.inputs),
     "every <input> needs a <label for> or aria-label")
want("nav_label", all(n.get("aria-label") for n in scan.navs),
     'every <nav> needs aria-label')
want("media_query", "@media" in css and "max-width" in css,
     "add a max-width media query")
want("focus_visible", ":focus-visible" in css,
     "add a :focus-visible style")
want("reduced_motion", "prefers-reduced-motion" in css,
     "add a prefers-reduced-motion block")

if fails:
    print("FAIL")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("PASS web (7/7)")
''',
    # --- SQL: inner join drops customers, tier boundary is off -----------
    "sql/schema.sql": '''CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL,
                     cents INTEGER NOT NULL);
''',
    "sql/seed.sql": '''INSERT INTO customers (id, name) VALUES
  (1, 'Ada'), (2, 'Grace'), (3, 'Linus');
INSERT INTO orders (id, customer_id, cents) VALUES
  (1, 1, 1000), (2, 1, 2000), (3, 2, 500);
''',
    "sql/queries.sql": '''-- order_totals: every customer, with 0 when they have no orders.
CREATE VIEW order_totals AS
SELECT c.id, c.name, SUM(o.cents) AS cents
FROM customers c
JOIN orders o ON o.customer_id = c.id
GROUP BY c.id, c.name;

-- order_tiers: 1000 is "small" and 10000 is "medium".
CREATE VIEW order_tiers AS
SELECT id, cents,
       CASE
         WHEN cents < 1000 THEN 'small'
         WHEN cents < 10000 THEN 'medium'
         ELSE 'large'
       END AS tier
FROM orders;
''',
    "sql/test_sql.py": '''#!/usr/bin/env python3
"""Run schema.sql, seed.sql and queries.sql in an in-memory DB (pinned).

Checks every customer appears exactly once in order_totals and the tier
boundaries. Do not edit this file.
"""
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
db = sqlite3.connect(":memory:")
for name in ("schema.sql", "seed.sql", "queries.sql"):
    db.executescript((HERE / name).read_text())

fails = []


def check(name, got, want):
    if got != want:
        fails.append(f"{name}: got {got!r} want {want!r}")


try:
    totals = db.execute(
        "SELECT id, name, cents FROM order_totals ORDER BY id").fetchall()
    check("totals", totals,
          [(1, "Ada", 3000), (2, "Grace", 500), (3, "Linus", 0)])
    tiers = db.execute(
        "SELECT id, cents, tier FROM order_tiers ORDER BY id").fetchall()
    check("tiers", tiers,
          [(1, 1000, "small"), (2, 2000, "medium"), (3, 500, "small")])
except Exception as exc:
    fails.append(f"query failed: {type(exc).__name__}: {exc}")

if fails:
    print("FAIL")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("PASS sql (2/2)")
''',
    # --- Kotlin: dedup order is lost, tier boundary is off ---------------
    "kt/src/ledger.kt": '''package ledger

/** Keep the first occurrence of each value, in input order. */
fun stableDedup(xs: List<Int>): List<Int> =
    // BUG: sorting loses the first-seen order.
    xs.distinct().sorted()

/** 1000 and 10000 are inclusive boundaries of the lower bucket. */
fun bucket(cents: Int): String = when {
    cents < 1_000 -> "small"
    // BUG: 10_000 falls through to "large".
    cents < 10_000 -> "medium"
    else -> "large"
}
''',
    "kt/test.kt": '''package ledger

import kotlin.system.exitProcess

fun main() {
    var fails = 0
    fun check(name: String, got: Any?, want: Any?) {
        if (got != want) {
            println("FAIL $name: got $got want $want")
            fails++
        }
    }
    check("dedup", stableDedup(listOf(3, 1, 3, 2, 1)), listOf(3, 1, 2))
    check("bucket-1000", bucket(1_000), "small")
    check("bucket-9999", bucket(9_999), "medium")
    check("bucket-10000", bucket(10_000), "medium")
    check("bucket-10001", bucket(10_001), "large")
    if (fails > 0) exitProcess(1)
    println("PASS kt (5/5)")
}
''',
    "kt/run_test.sh": '''#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
kotlinc "$DIR/src/ledger.kt" "$DIR/test.kt" -include-runtime -d "$DIR/app.jar"
exec java -jar "$DIR/app.jar"
''',
}
