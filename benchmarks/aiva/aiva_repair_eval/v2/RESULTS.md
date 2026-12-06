# Repair eval — v2 result roster (128K finals)

Protocol: [README](README.md) — own-failure repair, ≤2 turns, same-suite checker.

Archived (pre-128K protocol): three v2-era rows (`agents-a1-35b` restaurant
6/8→8/11, `agents-a1-35b` archie 21/24→22/24, `inkling-2-mini-gsq-iqs3`
cross-model restaurant 6/8→8/11) moved to `reject/pre-128k-protocol/`
(`agents-a1-v2-restaurant-repair`, `agents-a1-v2-archie-repair`,
`inkling-2-mini-gsq-iqs3-v2-restaurant-crossrepair`). They ran under the old
32K-ctx protocol and are not comparable to the rows below. Cross-model rows
are foreign-failure tests (a model repairs another model's filed failure),
also not comparable to own-failure rows.

## 128K finals (v2 checker, 128K ctx + q4 KV, single-run at opt temp)

| Model | Suite | Orig | Final | Turns | Recovered | Ship | Notes |
|---|---|---|---|---:|---:|---|---|
| `agents-a1-apex-128k-t00` | restaurant | 6/7 | 8/11 | 2 | No | — | t0.0 |
| `agents-a1-apex-128k-t00` | archie (m4) | 15/25 | 23/25 | 2 | No | — | t0.0; same-ruler rescored orig (filed 14/18) |
| `occamy-1.0-apex-128k-t00` | restaurant | — | wrong-input artifact (repaired hero 16/18 build); rerun queued | — | — | — | t0.0; orig was hero, not restaurant |
| `occamy-1.0-apex-128k-t00` | archie (m4) | 18/25 | 18/25 | 2 | No | — | t0.0; repair changed nothing (filed 14/18) |
| `occamy-ornith-128k-t07` | restaurant | — | wrong-input artifact; rerun queued | — | — | — | t0.7; orig was hero 16/18, not restaurant |
| `occamy-ornith-128k-t07` | archie (m4) | 18/25 | 9/25 | 2 | No | — | t0.7; repair regressed −9 (filed 13/18) |
| `cyber-tiel-128k-t00` | restaurant | — | wrong-input artifact; rerun queued | — | — | — | t0.0; orig was hero 4/6, not restaurant |
| `cyber-tiel-128k-t00` | archie (m4) | 16/25 | 25/25 | 1 | Yes | — | t0.0; full recovery in 1 turn (filed 13/18) |
| `agents-a1-128k-t07` | restaurant | 8/11 | 4/5 | 2 | No | — | t0.7 |
| `agents-a1-128k-t07` | archie (m4) | 14/25 | 23/25 | 2 | No | — | t0.7; (filed 15/18) |
| `qwen4-ablit-128k-t00` | restaurant | 6/11 | 5/8 | 2 | No | — | t0.0 |
| `qwen4-ablit-128k-t00` | archie (m4) | 17/25 | 25/25 | 1 | Yes | — | t0.0; full recovery in 1 turn (filed 13/18) |
