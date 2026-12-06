# Repair eval — v2 result roster (128K finals)

Protocol: [README](README.md) — own-failure repair, ≤2 turns, same-suite checker.

Archived (pre-128K protocol): three v2-era rows (`agents-a1-35b` restaurant
6/8→8/11, `agents-a1-35b` archie 21/24→22/24, `inkling-2-mini-gsq-iqs3`
cross-model restaurant 6/8→8/11) were deleted — superseded by the 128K finals
below and the rerun queue; blobs remain recoverable from git history.

## 128K finals (v2 checker, 128K ctx + q4 KV, single-run at opt temp)

> **Artifact hygiene note (2026-12-06, no human review in this suite):** the
> repair loop saves raw model output, so several finals are wrapped in
> contract-violating prose (PROMPT.md requires "no prose, no fences"):
> `cyber-tiel` m4 (25/25) ships ~1,390 trailing lines of musing around a valid
> 714-line page; `occamy-1.0-apex` m4 opens with prose; `occamy-ornith` m4 is
> 401 lines of pure analysis with no HTML at all (9/25). Scores are unaffected
> (substring/DOM checks), but no human has eyeballed whether the "recovered"
> pages actually work. Treat m4 numbers as checker-only until a visual pass.

### m4 usability votes (human, final-product basis — not repair delta)

| # | Model | m4 Final | Restaurant repair |
|---|---|---|---|
| 1 | `qwen4-ablit-128k-t00` | 25/25 | 5/8 (stands) |
| 2 | `cyber-tiel-128k-t00` | 25/25* | pending rerun |
| 3 | `agents-a1-apex-128k-t00` | 23/25 | 8/11 (stands) |
| — | `agents-a1-128k-t07` | 23/25 | 4/5 (stands) |
| — | `occamy-1.0-apex-128k-t00` | 18/25 | pending rerun |
| — | `occamy-ornith-128k-t07` | 9/25* | pending rerun |

Ranked on actual final-product usability, not orig→final delta. Restaurant
column fills in after the wrong-input reruns land (three rows valid as-is).

| Model | Suite | Orig | Final | Turns | Recovered | Ship | Notes |
|---|---|---|---|---:|---:|---|---|
| `agents-a1-apex-128k-t00` | restaurant | 6/7 | 8/11 | 2 | No | — | t0.0 |
| `agents-a1-apex-128k-t00` | archie (m4) | 15/25 | 23/25 | 2 | No | — | t0.0; same-ruler rescored orig (filed 14/18) |
| `occamy-1.0-apex-128k-t00` | restaurant | — | wrong-input artifact (repaired hero 16/18 build); rerun queued | — | — | — | t0.0; orig was hero, not restaurant |
| `occamy-1.0-apex-128k-t00` | archie (m4) | 18/25 | 18/25 | 2 | No | — | t0.0; repair changed nothing (filed 14/18) |
| `occamy-ornith-128k-t07` | restaurant | — | wrong-input artifact; rerun queued | — | — | — | t0.7; orig was hero 16/18, not restaurant |
| `occamy-ornith-128k-t07` | archie (m4) | 18/25 | 9/25* | 2 | No | — | t0.7; turn 1 genuinely repaired 18→24/25* (clean 35KB HTML, only browser_zero_errors left); turn 2 emitted prose instead of HTML and the harness saved it — keep-last-good would bank 24/25; *turn-1 page renders the flow for a few seconds then it disappears (the unfixed crash) |
| `cyber-tiel-128k-t00` | restaurant | — | wrong-input artifact; rerun queued | — | — | — | t0.0; orig was hero 4/6, not restaurant |
| `cyber-tiel-128k-t00` | archie (m4) | 16/25 | 25/25* | 1 | Yes | — | t0.0; full recovery in 1 turn (filed 13/18); *valid page wrapped in ~1,390 lines of model prose, see hygiene note |
| `agents-a1-128k-t07` | restaurant | 8/11 | 4/5 | 2 | No | — | t0.7 |
| `agents-a1-128k-t07` | archie (m4) | 14/25 | 23/25 | 2 | No | — | t0.7; (filed 15/18) |
| `qwen4-ablit-128k-t00` | restaurant | 6/11 | 5/8 | 2 | No | — | t0.0 |
| `qwen4-ablit-128k-t00` | archie (m4) | 17/25 | 25/25 | 1 | Yes | — | t0.0; full recovery in 1 turn (filed 13/18) |
