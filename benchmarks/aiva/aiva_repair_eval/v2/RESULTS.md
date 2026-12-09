# Repair eval — v2 result roster (128K finals)

Protocol: [README](README.md) — own-failure repair, ≤2 turns, same-suite checker.

> **Ruler change (2026-12-08, PR #61):** merged 17:58 MST. Runs from this
> date file the best-scoring turn's artifact (keep-last-good; original =
> incumbent turn 0, ranked by passed count then fewer failures; report
> field `kept_turn`), with M4 play-wait 3000ms, the `number()`
> missing-key guard, and per-scenario generation files
> (`generation_rest/pacman/hero.json`). The 128K finals below filed the
> last turn whatever it scored (see the `occamy-ornith` m4 row), so
> scores across this boundary are not like-for-like. Denominator fix
> still pending, sequenced after cross-repair.

Archived (pre-128K protocol): three v2-era rows (`agents-a1-35b` restaurant
6/8→8/11, `agents-a1-35b` archie 21/24→22/24, `inkling-2-mini-gsq-iqs3`
cross-model restaurant 6/8→8/11) were deleted — superseded by the 128K finals
below and the rerun queue; blobs remain recoverable from git history.

## 128K finals (v2 checker, 128K ctx + q4 KV, single-run at carried temp — see caveat)

Temp caveat (2026-12-08): `udq4kxl` rows ran at unified t1.0 (Archie t0.0 leads
69 vs 68 by 1pt, t1.0 retained — no rerun pending); `swift` ran at t0.0 but its
optimum is t1.0 (68 vs 67, rerun deferred).

> **Artifact hygiene note (2026-12-06, no human review in this suite):** the
> repair loop saves raw model output, so several finals are wrapped in
> contract-violating prose (PROMPT.md requires "no prose, no fences"):
> `cyber-tiel` m4 (25/25) ships ~1,390 trailing lines of musing around a valid
> 714-line page; `occamy-1.0-apex` m4 opens with prose; `occamy-ornith` m4 is
> 401 lines of pure analysis with no HTML at all (9/25). Scores are unaffected
> (substring/DOM checks), but no human has eyeballed whether the "recovered"
> pages actually work. Treat m4 numbers as checker-only until a visual pass.

### 128K results (2026-12-07, auto checker only)

| Model | Suite | Orig | Final | Turns | Elapsed | Notes |
|---|---|---|---:|---:|---:|---|
| `qwen4-35b-gsq-iq3xxs-128k-t00` | restaurant | 23/23 | **23/23** | **0** | 276s | input already passed; 0-turn clean rescore (`--allow-clean-input`) |
| `qwen4-35b-gsq-iq3xxs-128k-t00` | archie (m4) | 14/18 (filed) | **25/25** | 1 | 219s | full recovery in one turn |
| `qwen4-35b-udq4kxl-128k-t10` | restaurant | 22/23 | 22/23 | 2 | 945s | no recovery; run at unified t1.0 |
| `qwen4-35b-udq4kxl-128k-t10` | archie (m4) | 14/18 (filed) | **25/25** | 1 | 318s | full recovery in one turn; run at unified t1.0 |
| `caveling-gsq-128k-t07` | archie (m4) | — | **25/25** | 1 | 247s | full recovery; restaurant was clean so no repair-rest delta |
| `inkling-gsq-iq3s-128k-t00` | restaurant | — | 13/15 | 2 | 959s | |
| `inkling-gsq-iq3s-128k-t00` | archie (m4) | — | **25/25** | 1 | 211s | full recovery in one turn |
| `swift-128k-t00` | archie (m4) | — | **25/25** | 1 | 425s | full recovery; restaurant was clean; run at t0.0 (optimum t1.0; rerun deferred) |
| `cyber-tiel-128k-t00` | restaurant | 5/8 | 5/8 | 2 | 581s | no recovery |
| `cyber-tiel-128k-t00` | archie (m4) | 13/18 (filed) | **25/25** | 1 | 337s | full recovery; trailing-prose hygiene caveat below |
| `agents-a1-128k-t07` | restaurant | 8/11 | 8/11 | 2 | 362s | no recovery |
| `agents-a1-128k-t07` | archie (m4) | 15/18 (filed) | 23/25 | 2 | 231s | |
| `occamy-1.0-apex-128k-t00` | restaurant | 6/10 | 6/10 | 2 | 548s | |
| `occamy-1.0-apex-128k-t00` | archie (m4) | 14/18 (filed) | 18/25 | 2 | 388s | repair changed nothing |
| `occamy-ornith-128k-t07` | restaurant | 7/11 | 7/11 | 2 | 578s | |
| `occamy-ornith-128k-t07` | archie (m4) | 13/18 (filed) | 9/25 | 2 | 292s | turn 1 genuinely repaired 18→24/25; turn 2 emitted prose instead of HTML and the harness saved it (keep-last-good would bank 24/25) |
| `agents-a1-apex-128k-t00` (uncensored SC117) | restaurant | 6/7 | 8/11 | 2 | 380s | no full recovery |

`qwen4-35b-gsq-iq3xxs` and `qwen4-35b-udq4kxl` are the only models to fully
recover their archie-m4 failures (25/25); `caveling`, `inkling`, `cyber-tiel`,
and `swift` also hit 25/25 on m4. Restaurant repair remains the weak spot:
only `gsq` is clean, and the rest recover zero checks.

> **Artifact hygiene note (no human review in this suite):** the repair loop
> saves raw model output, so several m4 finals are wrapped in
> contract-violating prose (PROMPT.md requires "no prose, no fences"):
> `cyber-tiel` ships ~1,390 trailing lines around a valid page; `occamy-ornith`
> turn 2 is pure analysis with no HTML. Scores are unaffected
> (substring/DOM checks), but no human has eyeballed whether the "recovered"
> pages actually work. Treat m4 numbers as checker-only until a visual pass.
