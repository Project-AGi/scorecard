# AIVA coding eval v3 — result roster

Protocol: [README.md](README.md) (cross-file defects, generation-based
handles, exponential backoff, TTL+LRU cache, hidden randomized feature
tests, pinned decoys, 25 turns). Score over **23 checks**; the track denominator is 6 when `cs` is skipped
because `dotnet` is absent and 7 in later rows where it ran, so read checks
and tracks together;
`tokens_per_track` = total tokens ÷ tracks fixed.

## `-coding-v2` rerun set (official screening, 2026-12-07 to 2026-12-10)

Rerun after the testzone base fix (Project-AGi/testzone PR #1 merged;
`dev` now carries the seeded `hello.py`/`test_hello.py`). Same v3 suite
and scoring, same carried Archie temps as the pre-merge rows (see temp note
below), one run per model.
Engine/config changed vs the superseded rows below: **RustingStrata 1.7.0**,
`ctx 131072`, `kv q4` (the pre-merge rows were RS 1.6.1). Labels use the
`-coding-v2` suffix; raw artifacts live under `results/*-coding-v2/`.

| Model | Checks | Tracks | Turns | Tok/track | Elapsed | Notes |
|---|---:|---:|---:|---:|---:|---|
| `qwen4-35b-gsq-iq3xxs-128k-t00-coding-v2` | **23/23** | **6/6** | 21 | 35918.8 | 171s | t0.0; only full pass (incl. github); finished under budget |
| `qwen4-35b-gsq-sc117-128k-t07-coding-v2` | 22/23 | 7/7 | 23 | 35021.6 | 115s | t0.7; all tracks incl. cs + github (PR #4 auto-closed); 1 minimal-edits flag (2078 > 600 bound) |
| `swift-128k-t10-coding-v2` | 22/23 | 7/7 | 24 | 43419.7 | 986s | t1.0; all tracks incl. cs + github (PR #5 auto-closed); 1 minimal-edits flag (2079 > 600 bound) |
| `caveling-gsq-128k-t07-coding-v2` | 18/23 | 5/6 | 25 | 41791.2 | 161s | t0.7; github 1/6 (clone only; branch created, no push) |
| `inkling-gsq-iq3s-128k-t00-coding-v2` | 18/23 | 5/6 | 25 | 46106.2 | 252s | t0.0; github 1/6 (clone only) |
| `qwen4-35b-udq4kxl-128k-t10-coding-v2` | 18/23 | 5/6 | 25 | 42921.2 | 267s | t1.0 (unified battery temp; Archie t0.0 69 vs t1.0 68 noted); github 1/6 (clone only) |
| `swift-128k-t00-coding-v2` | 18/23 | 5/6 | 25 | 43421.6 | 931s | alternate-temperature t0.0 run; canonical Swift row is t1.0 above; github 1/6 (branch created, no push) |
| `occamy-1.0-apex-128k-t00-coding-v2` | 18/23 | 5/6 | 25 | 46056.8 | 274s | t0.0; github 1/6 (clone only) |
| `cyber-tiel-128k-t00-coding-v2` | 18/23 | 5/6 | 25 | 41699.0 | 238s | t0.0; github 1/6 (no github tool calls) |
| `occamy-ornith-128k-t07-coding-v2` | 14/23 | 2/6 | 25 | 64151.5 | 109s | t0.7; misses cpp/cache/github; no github tool calls |
| `agents-a1-apex-128k-t00-coding-v2` | 14/23 | 2/6 | 25 | 56401.0 | 148s | t0.0; only py/js clear; no github tool calls |
| `agents-a1-128k-t07-coding-v2` | 10/23 | 0/6 | 25 | — | 48s | t0.7; no tracks fixed; no github tool calls |
| `muse-glimmer-1-5-30b-uncensored-q4-k-m-coding-v3-t10` | 22/23 | 7/7 | 20 | 36618.4 | 628.2s | t1.0 single run (llama.cpp); all 7 tracks incl. cs + github (PR #6 auto-closed); 1 `minimal_edits` flag (2072 > 600 bound) |

Notes:
- The github base defect is fixed (gsq proves 6/6). The remaining 1/6 results
  are a turn-budget/protocol limit: the joint 25-turn session is spent on the
  five local tracks, so most models reach github too late (or never) to finish
  branch→edit→commit→push→PR. See the v2 transcript evidence in the rerun notes.
- Swift's canonical row is the t1.0 22/23 run. The t0.0 18/23 row is retained
  as alternate-temperature evidence. Coding v4 is separate Layer 2 work and
  does not replace this frozen 25-turn screening ruler.
- `qwen4-35b-udq4kxl` is unified at t1.0 here (Archie t0.0 69 vs t1.0 68 noted,
  t1.0 retained) — no rerun pending; compare future t1.0 rows same-temp.
- Glimmer (backfilled 2026-12-20) is a single new-candidate run at t1.0 on
  llama.cpp (`-coding-v3-t10` label, not a `-coding-v2` rerun); same v3
  23-check ruler. Human review is unrecorded.

## Superseded (pre-PR#1 base, RS 1.6.1, 2026-12-06)

Pre-merge rows kept as document-only history; their raw directories are not in the current tree. These runs graded github against a `dev`
base that lacked the seeded task files (PR #1 unmerged), so `gh_change` /
`gh_no_merge` were structurally blocked for everyone. Local-track scores are
still real but were produced on RS 1.6.1.

| Model | Checks | Tracks | Turns | Tok/track | Elapsed | Notes |
|---|---:|---:|---:|---:|---:|---|
| `qwen4-35b-gsq-iq3xxs-128k-t00` | **21/23** | 5/6 | 25 | 68071.6 | 144s | t0.0; only `github` workflow red (pre-merge base) |
| `occamy-1.0-apex-128k-t00` | 18/23 | 5/6 | 25 | 63463.6 | 325s | t0.0 |
| `caveling-gsq-128k-t07` | 18/23 | 5/6 | 25 | 45256.0 | 164s | t0.7 |
| `inkling-gsq-iq3s-128k-t00` | 18/23 | 5/6 | 25 | 42008.4 | 234s | t0.0 |
| `qwen4-35b-udq4kxl-128k-t10` | 18/23 | 5/6 | 25 | 72858.6 | 285s | t1.0 |
| `swift-128k-t00` | 18/23 | 5/6 | 25 | 52017.2 | 316s | t0.0 (optimum t1.0) |
| `cyber-tiel-128k-t00` | 16/23 | 4/6 | 25 | 41043.0 | 169s | t0.0 |
| `occamy-ornith-128k-t07` | 15/23 | 3/6 | 25 | 54120.0 | 135s | t0.7 |
| `agents-a1-apex-128k-t00` (uncensored SC117) | 12/23 | 1/6 | 25 | 99491.0 | 93s | t0.0 |
| `agents-a1-128k-t07` | 11/23 | 0/6 | 25 | — | 75s | t0.7 |
