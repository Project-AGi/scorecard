# Web-Game eval v2 — result roster (128K finals)

Protocol: [README.md](README.md) — 128K server ctx with q4 KV cache, single run
per model at its carried temp (no sweep). Restaurant + Pacman + Hero games;
denominators differ per game because the checker counts only checks applicable
to the generated build. Raw data in `results/<label>/`.

## Current canonical set (`-wg2`, checked 2026-12-11; Glimmer added 2026-12-20)

The dashboard uses exactly these three scenario files per model from
`dashboard/result_selection.json`; it does not mix in originals by file time.
The original 128K runs below are historical because early aborts shrank several
denominators. Neither set is a duplicate to delete.

| Model | Temp | Restaurant | Pacman | Hero | Notes |
|---|---:|---:|---:|---:|---|
| `qwen4-35b-gsq-sc117-128k-t07-wg2` | t0.7 | 20/24 | 12/18 | 13/19 | |
| `inkling-gsq-iq3s-128k-t00-wg2` | t0.0 | 9/24 | 17/18 | 17/18 | deterministic t0.0 artifacts match the original HTML/thinking; timing differs and the restaurant checker denominator changed 11 to 24 |
| `qwen4-35b-gsq-iq3xxs-128k-t00-wg2` | t0.0 | 8/24 | 17/18 | 14/18 | |
| `caveling-gsq-128k-t07-wg2` | t0.7 | 20/24 | 6/19 | 9/18 | |
| `occamy-1.0-apex-128k-t00-wg2` | t0.0 | 21/24 | 9/19 | 2/19 | |
| `qwen4-35b-udq4kxl-128k-t10-wg2` | t1.0 | 23/23 | 5/19 | 5/19 | unified battery temp |
| `occamy-ornith-128k-t07-wg2` | t0.7 | 6/24 | 9/19 | 3/19 | |
| `agents-a1-apex-128k-t00-wg2` | t0.0 | 6/24 | 4/19 | 5/19 | uncensored build |
| `swift-128k-t10-wg2` | t1.0 | 4/24 | 3/19 | 6/19 | canonical rerun |
| `agents-a1-128k-t07-wg2` | t0.7 | 4/24 | 5/19 | 3/19 | |
| `cyber-tiel-128k-t00-wg2` | t0.0 | 3/24 | 4/19 | 2/19 | |
| `muse-glimmer-1-5-30b-uncensored-q4-k-m-t10` | t1.0 | 23/23 | 16/18 | 17/19 | Single run (llama.cpp); hero incomplete (`browser_scenario_completed` click timeout; `mobile_no_horizontal_overflow` skipped), pacman fails `four_ghosts_and_dpad` + `power_pellet_frightened`, restaurant full pass. Checks file records `settings.temperature=null`; job config/label is t1.0. |

Non-canonical Swift evidence is retained: `swift-128k-t10-wg2.pre-rerun-1796969175`
(5/24, 3/19, 6/18) is superseded, and `swift-128k-t00-wg2` is partial
(restaurant only, 6/24).

## Historical original 128K runs

| Model | Temp | Restaurant | Pacman | Hero | Notes |
|---|---:|---:|---:|---:|---|
| `qwen4-35b-gsq-iq3xxs-128k-t00` | t0.0 | **23/23** | 12/18 | 9/18 | full restaurant pass |
| `caveling-gsq-128k-t07` | t0.7 | **23/23** | 7/18 | 3/5 | full restaurant pass |
| `swift-128k-t00` | t0.0 run (optimum t1.0; rerun deferred) | **23/23** | 2/5 | 7/8 | full restaurant pass |
| `swift-128k-t10-wg2.pre-rerun-1796969175` | t1.0 | 5/24 | 3/19 | 6/18 | superseded pre-rerun; reliability evidence |
| `inkling-gsq-iq3s-128k-t00` | t0.0 | 9/11 | **17/18** | **17/18** | strongest pacman + hero |
| `qwen4-35b-udq4kxl-128k-t10` | t1.0 (unified) | 4/8 | 4/7 | 13/18 | |
| `agents-a1-128k-t07` | t0.7 | 8/11 | 2/9 | 4/6 | dies early in pacman |
| `occamy-1.0-apex-128k-t00` | t0.0 | 4/5 | 13/18 | 16/18 | strong arcade, weak restaurant |
| `cyber-tiel-128k-t00` | t0.0 | 6/8 | 12/18 | 4/6 | |
| `occamy-ornith-128k-t07` | t0.7 | 2/5 | 5/9 | 16/18 | strong hero, weak restaurant |
| `agents-a1-apex-128k-t00` (uncensored SC117) | t0.0 | 2/3 | 2/3 | 2/3 | all three scenarios die early |

Denominator note: completed `-wg2` scenarios can file 18/23 checks and
incomplete scenarios 19/24 because of the extra failed completion check.
Sums such as /60 and /62 are as filed, not identical rulers.

Glimmer backfill note (2026-12-20): the three Glimmer files are the only
Glimmer WebGame results; they are new-candidate single runs, not part of the
historic `-wg2` rerun labels, and are stored at the results root. As filed
they total 56/60 (23/23 + 16/18 + 17/19) but the denominators differ — the
incomplete hero scenario carries 19 checks while the pacman scenario carries
18 — so do not compare the raw sum directly to a /62 row. Human review is
pending.
