# Repair eval — v3 result roster (cross-repair, same sources)

Protocol: [README](README.md) — cross-repair mode (`--cross`): every model
repairs the **same** fixed sources, same 2 turns, same checker, opt temps
as the v2 128K finals. Reports carry `cross:true` and labels use
`-xrepair-`. History (self-repair 128K finals, per-model sources) lives in
[`../v2/RESULTS.md`](../v2/RESULTS.md) — do not mix v2 and v3 scores in one
table; denominators and difficulty differ by design.

## Fixed sources (worst artifacts by same-ruler failure count)

| Source | Input dir | Same-ruler orig | Why this one |
|---|---|---:|---|
| m4 | `aiva_archie_eval/v3/results/m4/agents-a1-128k-opt-t07-m4` | 14/25 (11 failed) | most failures of any m4 input under the repair ruler |
| restaurant | `aiva_webgame_eval/v2/results/agents-a1-128k-t07` | 8/11 (3 failed: `seat_customer`, `wrong_dish_rejected`, `browser_scenario_completed`) | full 11-check pack runs; genuine gameplay bugs. Rejected alternative `occamy-ornith-128k-t07` (2/5): more broken by rate but degenerate (fails `html_only`/`inline_style_script` — contract-violating wrapper, not a bug set) with a coarse 5-check denominator |

## Queue (pending, not run)

Queued models (10): `agents-a1`, `agents-a1-apex`, `caveling-gsq`,
`cyber-tiel`, `inkling-gsq-iq3s`, `occamy-1.0-apex`, `occamy-ornith`,
`qwen4-35b-gsq-iq3xxs`, `qwen4-35b-udq4kxl`, `swift` — each × 2 suites at
its v2 opt temp. 20 runs, none started.
