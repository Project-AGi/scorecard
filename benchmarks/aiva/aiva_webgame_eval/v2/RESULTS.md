# Web-Game v2 — result rosters

Three boards, three scores, no merged number. This file tracks coverage and
holds the **restaurant** roster; Pac-Man and Frontier rosters live beside
their runners. Coverage as of 2026-12-03 (future runs overwrite these rows):

| Model | Restaurant | Pac-Man | Frontier |
|---|---|---|---|
| `inkling-2-mini-gsq-iqs3` | 20 / 20 | — | — |
| `swift` | 20 / 20 | — | — |
| `caveling-2-mini-gsq` | 21 / 22 | — | — |
| `agents-a1-35b` | 6 / 8 (t00), 7 / 11 (t07) | — | — |
| `occamy-ornith` | 3 / 8 (t00), 4 / 7 (t07) | — | — |
| `caveling-2-mini` | 4 / 8 | — | — |
| `cyber-tiel` | 3 / 8 | — | — |

Pac-Man: [`pacman/RESULTS.md`](pacman/RESULTS.md) · Frontier:
[`frontier/RESULTS.md`](frontier/RESULTS.md)

## Restaurant board

Protocol: see [README.md](README.md) (v2: 32K ctx/output, reasoning cap 4096,
temp 0, medium effort; one run per model). Total changed during v2: **20
checks** before the 2026-12-02 tables-2–4 / pinned-patience update, **23**
after. Partial totals mark where the page stopped taking scripted interaction
(recorded partials read x/8, x/7, x/5) and are never ranked against a complete
score — check `scenario_complete` and the denominator before quoting. Folders:
`results/<model>/`, rejects in `reject/`. A `0.7` row is the optional retest at
the model's Archie optimum temp; the temp-0 run stays as the baseline.

| Model | Temp | Restaurant | VRAM | Elapsed | Notes |
|---|---|---|---|---|---|
| `inkling-2-mini-gsq-iqs3` 🔵 | 0 | 20 / 20, complete | 11.5 GB split | 12.4m | only full pass besides swift; 20-check prompt |
| `swift` 🟡 | 0 | 20 / 20, complete | ~12.2 GB | 14.7m | second full pass; verdict pending; 20-check prompt |
| `caveling-2-mini-gsq` 🔵 | 0.7 | 21 / 22, partial | 11.5 GB split | 9.3m | strongest new result; no t00 baseline. All gameplay checks pass incl. tables 2–4, patience, day end; only `#restart-game` times out — the end overlay intercepts the click, a harness-side click issue, not a game failure |
| `cyber-tiel` 🔴 | 0 | 3 / 8, partial | 21.2 GB split | 7.5m | JS syntax slip kills interactivity; static shell OK |
| `occamy-ornith` 🔴 | 0 | 3 / 8, partial | 20.7 GB split | 5.2m | t00 baseline; tables never render |
| `occamy-ornith` 🔴 | 0.7 | 4 / 7, partial | 20.7 GB split | 4.9m | retest at Archie optimum temp; still dies at `start_day` (SVG `<polygon>` points error) |
| ~~`caveling-2-mini`~~ 🔴 (rejected) | 0 | 4 / 8, dies at start-day | ~18.4 GB split | 9.4m | results in `reject/caveling-2-mini-v2-restaurant-32k/` |
| `agents-a1-35b` 🔵 | 0 | 6 / 8, partial | 10.9 GB split | 2.1m | `start_day` fails, then table click times out |
| `agents-a1-35b` 🔵 | 0.7 | 7 / 11, partial | 10.9 GB split | 2.4m | retest at Archie optimum temp; still dies at `start_day` |
| ~~`occamy-1.0-35b-apex-i-quality`~~ 🔴 (rejected) | 0 | 7 / 8, dies at seat-customer | ~10.8 GB | 5.6m | results in `reject/` |
| ~~`occamy-1.0-35b-apex-i-miniplus-v2.1`~~ 🔴 | 0 | 6 / 7, dies at start-day | 15.1 GB split | 3.8m | results in `reject/` |
| ~~`occamy-1.0-35b-i1`~~ 🔴 | 0 | 5 / 8, tables disabled | ~11 GB | 3.7m | results in `reject/` |
| ~~`agents-a1-abliterated`~~ 🔴 | 0 | 4 / 5, dies early | 11.2 GB split | 2.2m | results in `reject/` |
| ~~`bonsai-2.5`~~ 🔴 | 0 | 3 / 5, dead before game start + JS bug | ~12.4 GB split | 11.1m | results in `reject/` |

**Human review.** `visual_judge` is `null` in every v2 checks file. These are
automated scores only and do not count as passes until a review is recorded
(see [rubric.md](rubric.md)).
