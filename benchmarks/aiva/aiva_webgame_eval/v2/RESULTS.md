# Web-Game eval v2 — result roster (128K finals)

Protocol: [README.md](README.md) — 128K server ctx with q4 KV cache, single run
per model at its optimum temp (no sweep). Restaurant + Pacman + Hero games;
denominators differ per game because the checker counts only checks applicable
to the generated build. Raw data in `results/<label>/`.

| Model | Temp | Restaurant | Pacman | Hero | Notes |
|---|---|---:|---:|---:|---|
| `agents-a1-apex-128k-t00` | t0.0 | 6/7 | 4/9 | 4/8 | |
| `occamy-1.0-apex-128k-t00` | t0.0 | 4/5 | 13/18 | 16/18 | strongest pacman + hero of the six |
| `occamy-ornith-128k-t07` | t0.7 | 2/5 | 5/9 | 16/18 | carried-over temp |
| `cyber-tiel-128k-t00` | t0.0 | 6/8 | 12/18 | 4/6 | |
| `agents-a1-128k-t07` | t0.7 | 8/11 | 2/9 | 4/6 | best restaurant of the six |
| `qwen4-ablit-128k-t00` | t0.0 | 6/11 | 4/5 | 18/18 | only full-pass hero (18/18) |
