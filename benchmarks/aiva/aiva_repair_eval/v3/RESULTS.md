# Repair eval — v3 result roster (cross-repair, same sources)

Protocol: [README](README.md) — cross-repair mode (`--cross`): every model
repairs the **same** fixed sources, same 2 turns, same checker, opt temps
as the v2 128K finals. Reports carry `cross:true` and labels use
`-xrepair-`. History (self-repair 128K finals, per-model sources) lives in
[`../v2/RESULTS.md`](../v2/RESULTS.md) — do not mix v2 and v3 scores in one
table; denominators and difficulty differ by design.

> **Ruler change (2026-12-08, PR #61):** merged 17:58 MST, before the
> cross-repair rerun, not after as planned. Runs from this date file the
> best-scoring turn's artifact (keep-last-good; original = incumbent turn 0,
> ranked by passed count then fewer failures; report field `kept_turn`),
> with M4 play-wait 3000ms, the `number()` missing-key guard, and
> per-scenario generation files (`generation_rest/pacman/hero.json`).
> Earlier runs filed the last turn whatever it scored, so scores across
> this boundary are not like-for-like. Denominator fix still pending,
> sequenced after cross-repair. The verdict below calling keep-best
> "parked as ruler-C" predates the merge and is superseded by this note.

## Fixed sources (worst artifacts by same-ruler failure count)

| Source | Input dir | Same-ruler orig | Why this one |
|---|---|---:|---|
| m4 | `aiva_archie_eval/v3/results/m4/agents-a1-128k-opt-t07-m4` | 14/25 (11 failed) | most failures of any m4 input under the repair ruler |
| restaurant | `aiva_webgame_eval/v2/results/agents-a1-128k-t07` | 8/11 (3 failed: `seat_customer`, `wrong_dish_rejected`, `browser_scenario_completed`) | full 11-check pack runs; genuine gameplay bugs. Rejected alternative `occamy-ornith-128k-t07` (2/5): more broken by rate but degenerate (fails `html_only`/`inline_style_script` — contract-violating wrapper, not a bug set) with a coarse 5-check denominator |

## Results (2026-12-08, RS 1.7.0, 128K/q4, constant-denominator ruler B, 2 turns)

| Model | Temp | Suite | Orig | Final | Recovered | Turns |
|---|---:|---|---:|---:|---:|---:|
| agents-a1 | t0.7 | m4 | 14/25 | 25/25 | yes | 1 |
| agents-a1 | t0.7 | restaurant | 8/24 | 9/24 | no | 2 |
| agents-a1-apex | t0.0 | m4 | 14/25 | 23/25 | no | 2 |
| agents-a1-apex | t0.0 | restaurant | 8/24 | 6/24 | no | 2 |
| caveling-gsq | t0.7 | m4 | 14/25 | 23/25 | no | 2 |
| caveling-gsq | t0.7 | restaurant | 8/24 | 8/24 | no | 2 |
| cyber-tiel | t0.0 | m4 | 14/25 | 23/25 | no | 2 |
| cyber-tiel | t0.0 | restaurant | 8/24 | 8/24 | no | 2 |
| inkling-gsq-iq3s | t0.0 | m4 | 14/25 | 25/25 | yes | 2 |
| inkling-gsq-iq3s | t0.0 | restaurant | 8/24 | 12/24 | no | 2 |
| occamy-1.0-apex | t0.0 | m4 | 14/25 | 23/25 | no | 2 |
| occamy-1.0-apex | t0.0 | restaurant | 8/24 | 7/24 | no | 2 |
| occamy-ornith | t0.7 | m4 | 14/25 | 23/25 | no | 2 |
| occamy-ornith | t0.7 | restaurant | 8/24 | 6/24 | no | 2 |
| qwen4-35b-gsq-iq3xxs | t0.0 | m4 | 14/25 | 25/25 | yes | 2 |
| qwen4-35b-gsq-iq3xxs | t0.0 | restaurant | 8/24 | 6/24 | no | 2 |
| qwen4-35b-udq4kxl | t1.0 | m4 | 14/25 | 25/25 | yes | 2 |
| qwen4-35b-udq4kxl | t1.0 | restaurant | 8/24 | 10/24 | no | 2 |
| swift | t0.0 | m4 | 14/25 | 25/25 | yes | 1 |
| swift | t0.0 | restaurant | 8/24 | 22/23 | no | 2 |

## Verdict (m4 vs restaurant, protocol)

- **m4 (Archie, /25): 5/10 recovered**, avg final 24.0/25. Recovered: agents-a1 (25/25, 1t), inkling (25/25), gsq (25/25), udq (25/25), swift (25/25, 1t). Not recovered but +9: caveling/cyber-tiel/occamy-apex/occamy-ornith/agents-a1-apex all 23/25. m4 is a real repair signal — most models can close a concrete 11-failure Archie artifact in 1–2 turns.
- **restaurant (webgame, /24 constant denominator): 0/10 recovered**, avg final 9.4/24 (orig 8/24). Best: swift 22/23 (completed scenario; single miss `patience_and_reputation`) — near-recovery but under a 23-check denominator because the run reached end-of-scenario cleanly. Others 6–12/24; several regressed (gsq 6/24, occamy-ornith 6/24, agents-a1-apex 6/24).
- **Interpretation:** restaurant cross-repair measures "who breaks least under a bad protocol / brittle scenario state", not repair ability. Failures show start-day abort / flow breakage and wholesale-regeneration damage (same pattern as v2). m4 confirms the models can repair; restaurant confirms the harness/protocol is the binding constraint. Keep-best / spec-in-prompt remain parked as ruler-C (do not mix into this ruler-B record).
- Source artifacts unchanged: m4 = `agents-a1-128k-opt-t07-m4` (14/25), restaurant = `agents-a1-128k-t07` (8/24 under B).
