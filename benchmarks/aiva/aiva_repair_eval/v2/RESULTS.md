# Repair eval — v2 result roster

Protocol: [README](README.md) — own-failure repair, ≤2 turns, same-suite checker.

| Model | Suite | Orig | Final | Turns | Recovered | Ship | Notes |
|---|---|---|---|---|---|---|---|
| `agents-a1-35b` | restaurant | 6/8 | 8/11 | 2 | No | — | scenario still incomplete (`start_day` then click timeout); two more checks pass before the stop |
| `agents-a1-35b` | archie | 21/24 | 22/24 | 2 | No | — | fixed `mentions_launch_sh`; `browser_zero_errors`/`has_real_motion` still fail |
| `inkling-2-mini-gsq-iqs3` (cross-model) | restaurant (foreign: `agents-a1-35b` build) | 6/8 | 8/11 | 2 | No | — | fixed `start_day`; scenario advances to 8/11, but `seat_customer`, `wrong_dish_rejected`, and `browser_scenario_completed` still fail |

Cross-model rows are foreign-failure tests: the model repairs another model's filed failure, so they are not comparable to own-failure rows.

## 128K finals (v2 checker, 128K ctx + q4 KV, single-run at opt temp)

| Model | Suite | Orig | Final | Turns | Recovered | Ship | Notes |
|---|---|---|---|---:|---:|---|---|
| `agents-a1-apex-128k-t00` | restaurant | 6/7 | 8/11 | 2 | No | — | t0.0 |
| `agents-a1-apex-128k-t00` | archie (m4) | 14/18 | 23/25 | 2 | No | — | t0.0 |
| `occamy-1.0-apex-128k-t00` | restaurant | 16/18 | 4/7 | 2 | No | — | t0.0; final below orig (repair landed on a different build state) |
| `occamy-1.0-apex-128k-t00` | archie (m4) | 14/18 | 18/25 | 2 | No | — | t0.0 |
| `occamy-ornith-128k-t07` | restaurant | 16/18 | 4/7 | 2 | No | — | t0.7 (carried-over temp) |
| `occamy-ornith-128k-t07` | archie (m4) | 13/18 | 9/25 | 2 | No | — | t0.7 |
| `cyber-tiel-128k-t00` | restaurant | 4/6 | 4/5 | 2 | No | — | t0.0 |
| `cyber-tiel-128k-t00` | archie (m4) | 13/18 | 25/25 | 1 | Yes | — | t0.0; full recovery in 1 turn |
| `agents-a1-128k-t07` | restaurant | 8/11 | 4/5 | 2 | No | — | t0.7 |
| `agents-a1-128k-t07` | archie (m4) | 15/18 | 23/25 | 2 | No | — | t0.7 |
| `qwen4-ablit-128k-t00` | restaurant | 6/11 | 5/8 | 2 | No | — | t0.0 |
| `qwen4-ablit-128k-t00` | archie (m4) | 13/18 | 25/25 | 1 | Yes | — | t0.0; full recovery in 1 turn |
