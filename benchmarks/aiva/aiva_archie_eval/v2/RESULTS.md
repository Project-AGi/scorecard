# Archie Eval v2 — results by model

> **FROZEN 2026-12-03 — closed, not superseded by a continuation.** Kept as
> the historical record; do not add rows. The Archie HTML-explainer task, if
> it runs again, is v3 milestone M4. Do not compare these rows with v1 or v3
> scores.

Protocol: [README](README.md) — 32K server ctx, sampling pre-search
(t0/t0.7/t1.0, 1 run each, ties → lower temp), locked ×3 at winner,
reasoning budget 4096. Folders: `results/<model>/` (screening `t0/t07/t10`
+ locked `run1/run2/run3`).

| Model | Screen t0 / t0.7 / t1.0 | Winner | Locked ×3 | Elapsed/run | VRAM | Notes |
|---|---|---|---|---|---|---|---|
| `inkling-2-mini-gsq-iqs3` 🔵 | 24 / 22 / 22 | t00 | 24, 24, 24 | 6.6m | 11.5 GB split | clean sweep. Human review: all 3 pass, mean 4.57 (illustration/motion/flow/legend 5/5) |
| ~~`occamy-1.0-35b-apex-i-quality`~~ 🔴 (rejected — user call; kept Roger alive via cyber-tiel + occamy-ornith trials instead; v2 locked 22/21/21, restaurant 7/8, never reached 24) | 22 / 21 / 22 | t00 (tie) | 22, 21, 21 | 2.9m | ~10.8 GB | results in `reject/occamy-apex/` |
| `agents-a1-35b` 🔵 | 22 / 24 / 24 | t07 (tie) | 23, 23, 21 | 1.8m | 10.9 GB split | human review: all 3 locked runs fail (unscored) — broken packets / dead Step / missing `launch.sh` + fake motion |
| `swift` 🟡 | 24 / 24 / 22 | t00 (tie) | 24, 24, 24 | 6.0m locked | ~12.2 GB | 24 at two temps (independent draws); locked ×3 byte-identical — t00 replay, not triplicate variance. Human review: all 3 pass, mean 3.86 (motion 5/5); the three HTML artifacts are byte-identical, so run2/run3 reuse the run1 review |
| ~~`caveling-2-mini`~~ 🔴 (rejected — Web-Game 4/8, dies at `start_day`; superseded by Caveling-GSQ. Human review: all 3 pass, mean 4.0, identical artifacts) | 25 / 25 / 23 | t00 | 25, 25, 25 | 5.9m | 18.4 GB split | results in `reject/caveling-2-mini/` |
| `caveling-2-mini-gsq` 🔵 | 8 / 25 / 25 | t07 | 23, 23, 25 | 5.0m | 11.5 GB split | t00 screen near-total failure (8/25); t07/t10 both 25/25 — extreme temp sensitivity. Human review: run1 pass (3.86), run2 pass (3.57), run3 pass (3.29). Web-Game 21/22 |
| `cyber-tiel` 🔴 | 24 / 23 / 23 | t00 | 22, 23, 23 | 3.1m | 21.2 GB split | locked never reaches 25; fails `browser_zero_errors` / `has_real_motion`. Human review: runs 1 and 3 fail (unscored: dead Play/Step, 0.21% / 0.05% motion); run2 pass, mean 3.0 (motion 1/5). Web-Game 3/8 |
| `occamy-ornith` 🔴 | 23 / 25 / 21 | t07 | 23, 22, 24 | 2.8m | 20.7 GB split | locked never reaches 25; fails `browser_zero_errors` / `has_real_motion`. Human review: all 3 locked runs fail (unscored: dead Play/Step; run1/run2 handlers undefined, run3 stuck). Web-Game 4/7 |
| ~~`bonsai-2.5`~~ 🔴 (rejected — Archie 24/23/22 screen, locked 24×3 all byte-identical t00 replays; restaurant 3/5, dead before game start + JS bug; fattest/slowest per byte of file) | 24 / 23 / 22 | t00 | 24, 24, 24 | 7.7m | ~12.4 GB split | results in `reject/bonsai-25/` |
| ~~`agents-a1-abliterated` (+ `mmproj-BF16`)~~ 🔴 (rejected — fails standalone: locked 24/23/21 where the 24 is vacuous emptiness, run2 dead, run3 motion-without-function; official sibling dominates on speed 129 vs 91 and behavior) | 23 / 24 / 22 | t07 | 24, 23, 21 | 1.7m | 11.2 GB split | results in `reject/agents-a1-abl/` |
| ~~`occamy-1.0-abliterated-safetensors.i1-Q4_K_M` (+ `mmproj-f16`)~~ 🔴 (rejected — fails standalone: locked 21/22/21, never reaches 24; best render unreadable text soup with dead controls) | 23 / 22 / 24 | t10 | 21, 22, 21 | 2.7m | ~11 GB | results in `reject/occamy-i1/` |
| ~~`Occamy-1.0.APEX-I-MiniPlus-V2.1-Abliterated` (+ `mmproj-Q8_0`)~~ 🔴 (rejected — fails standalone: 15.1 GB VRAM for no quality gain, locked 21/22/19, run3 leaked prose instead of HTML; only ~0.5m faster than apex) | 22 / 21 / 23 | t10 | 21, 22, 19 | 2.4m | 15.1 GB split | results in `reject/occamy-abl-miniplus-v2.1/` |

**Check totals.** The three earlier models (`inkling-2-mini-gsq-iqs3`,
`agents-a1-35b`, `swift`) ran under the **24-check** rubric. The four models
added 2026-12-03 ran under **25** checks — the extra check is `excludes_tic`
(forbidden word `tic`). Fractions are not directly comparable across the two
groups; a 24/24 and a 25/25 are different denominators.

**Human review.** Eight locked runs are recorded `fail` without category scores
(the reviewer stopped at the hard fail): `agents-a1-35b` run1/run2/run3 (broken
packet rendering, dead Step, missing `launch.sh` + fake motion), `cyber-tiel`
run1/run3 (dead Play/Step, 0.21%/0.05% motion), and `occamy-ornith`
run1/run2/run3 (dead Play/Step; run1/run2 handlers undefined, run3 stuck).
Thirteen locked runs are recorded `pass`: `cyber-tiel` run2 (mean 3.0; layout 4,
typography 4, colour 3, illustration 3, motion 1, flow 4, legend 2), `swift`
run1/run2/run3 (mean 3.86, motion 5/5; the three HTML artifacts are
byte-identical), `inkling-2-mini-gsq-iqs3` run1/run2/run3 (mean 4.57; same
scores on all three, run1/run2 identical, run3 differs only in accent colours),
`caveling-2-mini` run1/run2/run3 (mean 4.0; all three HTML artifacts are
byte-identical), and `caveling-gsq` run1 (3.86), run2 (3.57), and run3 (3.29).
All 21 locked runs now have a recorded verdict. Per the protocol these are automated
scores only and do not count as passes until a review is recorded (see
[rubric.md](rubric.md)).
