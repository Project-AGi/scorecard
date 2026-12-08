# Web-Game eval v2 — result roster (128K finals)

Protocol: [README.md](README.md) — 128K server ctx with q4 KV cache, single run
per model at its optimum temp (no sweep). Temp caveat (2026-12-08): `udq4kxl`
ran at t1.0 but its confirmed optimum is now t0.0 (69 vs 68); `swift` ran at
t0.0 but its optimum is t1.0 (68 vs 67). Rerun deferred. Restaurant + Pacman + Hero games;
denominators differ per game because the checker counts only checks applicable
to the generated build. Raw data in `results/<label>/`.

| Model | Temp | Restaurant | Pacman | Hero | Notes |
|---|---:|---:|---:|---:|---|
| `qwen4-35b-gsq-iq3xxs-128k-t00` | t0.0 | **23/23** | 12/18 | 9/18 | full restaurant pass |
| `caveling-gsq-128k-t07` | t0.7 | **23/23** | 7/18 | 3/5 | full restaurant pass |
| `swift-128k-t00` | t0.0 run (optimum t1.0; rerun deferred) | **23/23** | 2/5 | 7/8 | full restaurant pass |
| `inkling-gsq-iq3s-128k-t00` | t0.0 | 9/11 | **17/18** | **17/18** | strongest pacman + hero |
| `qwen4-35b-udq4kxl-128k-t10` | t1.0 run (optimum now t0.0; rerun deferred) | 4/8 | 4/7 | 13/18 | |
| `agents-a1-128k-t07` | t0.7 | 8/11 | 2/9 | 4/6 | dies early in pacman |
| `occamy-1.0-apex-128k-t00` | t0.0 | 4/5 | 13/18 | 16/18 | strong arcade, weak restaurant |
| `cyber-tiel-128k-t00` | t0.0 | 6/8 | 12/18 | 4/6 | |
| `occamy-ornith-128k-t07` | t0.7 | 2/5 | 5/9 | 16/18 | strong hero, weak restaurant |
| `agents-a1-apex-128k-t00` (uncensored SC117) | t0.0 | 2/3 | 2/3 | 2/3 | all three scenarios die early |
