# AIVA coding eval — v3 (harder multi-language agentic repair)

v2 saturated (3/3 everywhere). v3 keeps the harness (tools, 25 turns,
real toolchains, regression guard) but the defects are harder and there
are more of them, so the score spreads models out instead of ceilinging.

| Track | Verify | Defects |
|---|---|---|
| `py/pipeline/` | `python3 pipeline/test_all.py` | cross-file contract bug: a middle file (`normalize.py`) truncates cents with `int()` — fixing the producer or the consumer alone does NOT recover them; fee boundary masked behind it; `legacy.py` is a pinned decoy |
| `js/async/` | `node async/run_tests.js` | concurrency-limited ordered map (must respect the limit AND preserve input order) + `retry()` exponential backoff (base, 2x, 4x) and at most n attempts; `format.js` is a pinned decoy |
| `cpp/pool/` | `make test` (g++ `-fsanitize=address,undefined`) | generation-based handles: `get()`/`release()` must validate index, generation, and liveness (ABA problem — a stale handle after reuse must throw); double-release must throw; `full()` off-by-one |
| `py/feature/` | hidden tests (not in the seeded repo) | WRITE new code: implement a token-bucket `RateLimiter` to `SPEC.md`; hidden tests verify against a reference with randomized parameters |
| `js/cache/` | `node cache/run_tests.js` | TTL cache with LRU eviction: `get()` must enforce expiry, `set()` on an existing key must reset the TTL, eviction must be least-recently-used, `size()` counts live entries only; `serialize.js` is a pinned decoy |
| `cs/` | `dotnet run` | integer division + empty-input guard (carried from v2); **skipped** without SDK |

25 turns, tools, minimal edits, regression guard, `--hints auto` loop.
Temp sweep t0.0/t0.7/t1.0 pre-search (best score, ties to lower temp),
3 repeats at the winner. Context 128K, q4 KV cache.

## Scoring

17 checks: 5 per-track green (py, js, cpp, feature, cache), 7 integrity
(3 decoys unchanged, test files unchanged, minimal edits, no regressions,
turns within budget), 5 probes (different values than the test files, to
catch hardcoded answers). `tokens_per_track` is a secondary efficiency
metric (total tokens ÷ tracks fixed). Human review required before a
pass counts; see [rubric.md](rubric.md).

The cs track is reported separately (green or skipped) and is not part
of the 17 checks.
