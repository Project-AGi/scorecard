# Archie Eval v2 — results by model

Protocol: [README](README.md) — 32K server ctx, sampling pre-search
(t0/t0.7/t1.0, 1 run each, ties → lower temp), locked ×3 at winner,
reasoning budget 4096. Folders: `results/<model>/` (screening `t0/t07/t10`
+ locked `run1/run2/run3`).

| Model | Screen t0 / t0.7 / t1.0 | Winner | Locked ×3 | Elapsed/run | VRAM | Notes |
|---|---|---|---|---|---|---|---|
| `inkling-gsq-iq3s` | 24 / 22 / 22 | t00 | 24, 24, 24 | 6.6m | 11.5 GB split | clean sweep |
| ~~`occamy-1.0-abliterated-safetensors.i1-Q4_K_M` (+ `occamy-1.0-abliterated-safetensors.mmproj-f16.gguf`)~~ (rejected — fails standalone: locked 21/22/21, never reaches 24; best render unreadable text soup with dead controls) | 23 / 22 / 24 | t10 | 21, 22, 21 | 2.7m | ~11 GB | results in `reject/occamy-i1/` |
| `occamy-apex` | 22 / 21 / 22 | t00 (tie) | 22, 21, 21 | 2.9m | ~10.8 GB | t00_run1 fully workable |
| `occamy-abl-miniplus-v2.1` | 22 / 21 / 23 | t10 | 21, 22, 19 | 2.4m | 15.1 GB split | run3 dipped (prose leak) |
| `agents-a1` | 22 / 24 / 24 | t07 (tie) | 23, 23, 21 | 1.8m | 10.9 GB split | |
| `agents-a1-abl` | 23 / 24 / 22 | t07 | 24, 23, 21 | 1.7m | 11.2 GB split | |
| `swift` | … | … | … | … | … | pending |
| `bonsai-2.5` | … | … | … | … | … | pending (llama.cpp) |
