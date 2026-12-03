# Repair eval — v2 result roster

Protocol: [README](README.md) — own-failure repair, ≤2 turns, same-suite checker.

| Model | Suite | Orig | Final | Turns | Recovered | Ship | Notes |
|---|---|---|---|---|---|---|---|
| `agents-a1-35b` | restaurant | 6/8 | 8/11 | 2 | No | — | scenario still incomplete (`start_day` then click timeout); two more checks pass before the stop |
| `agents-a1-35b` | archie | 21/24 | 22/24 | 2 | No | — | fixed `mentions_launch_sh`; `browser_zero_errors`/`has_real_motion` still fail |
| `inkling-2-mini-gsq-iqs3` (cross-model) | restaurant (foreign: `agents-a1-35b` build) | 6/8 | 8/11 | 2 | No | — | fixed `start_day`; scenario advances to 8/11, but `seat_customer`, `wrong_dish_rejected`, and `browser_scenario_completed` still fail |

Cross-model rows are foreign-failure tests: the model repairs another model's filed failure, so they are not comparable to own-failure rows.
