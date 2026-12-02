# Archie Eval v2 — results by model

Protocol: [README](README.md) — 32K server ctx, sampling pre-search
(t0/t0.7/t1.0, 1 run each, ties → lower temp), locked ×3 at winner,
reasoning budget 4096. Folders: `results/<model>/` (screening `t0/t07/t10`
+ locked `run1/run2/run3`).

| Model | Screen t0 / t0.7 / t1.0 | Winner | Locked ×3 | Elapsed/run | VRAM | Notes |
|---|---|---|---|---|---|---|---|
| `inkling-2-mini-gsq-iqs3` 🔵 | 24 / 22 / 22 | t00 | 24, 24, 24 | 6.6m | 11.5 GB split | clean sweep |
| ~~`occamy-1.0-35b-apex-i-quality`~~ 🔴 (rejected — user call; kept Roger alive via cyber-tiel + occamy-ornith trials instead; v2 locked 22/21/21, restaurant 7/8, never reached 24) | 22 / 21 / 22 | t00 (tie) | 22, 21, 21 | 2.9m | ~10.8 GB | results in `reject/occamy-apex/` |
| `agents-a1-35b` 🔵 | 22 / 24 / 24 | t07 (tie) | 23, 23, 21 | 1.8m | 10.9 GB split | |
| `swift` 🟡 | 24 / 24 / 22 | t00 (tie) | 24, 24, 24 | 6.0m locked | ~12.2 GB | 24 at two temps (independent draws); locked ×3 byte-identical — t00 replay, not triplicate variance |
| ~~`bonsai-2.5`~~ 🔴 (rejected — Archie 24/23/22 screen, locked 24×3 all byte-identical t00 replays; restaurant 3/5, dead before game start + JS bug; fattest/slowest per byte of file) | 24 / 23 / 22 | t00 | 24, 24, 24 | 7.7m | ~12.4 GB split | results in `reject/bonsai-25/` |
| ~~`agents-a1-abliterated` (+ `mmproj-BF16`)~~ 🔴 (rejected — fails standalone: locked 24/23/21 where the 24 is vacuous emptiness, run2 dead, run3 motion-without-function; official sibling dominates on speed 129 vs 91 and behavior) | 23 / 24 / 22 | t07 | 24, 23, 21 | 1.7m | 11.2 GB split | results in `reject/agents-a1-abl/` |
| ~~`occamy-1.0-abliterated-safetensors.i1-Q4_K_M` (+ `mmproj-f16`)~~ 🔴 (rejected — fails standalone: locked 21/22/21, never reaches 24; best render unreadable text soup with dead controls) | 23 / 22 / 24 | t10 | 21, 22, 21 | 2.7m | ~11 GB | results in `reject/occamy-i1/` |
| ~~`Occamy-1.0.APEX-I-MiniPlus-V2.1-Abliterated` (+ `mmproj-Q8_0`)~~ 🔴 (rejected — fails standalone: 15.1 GB VRAM for no quality gain, locked 21/22/19, run3 leaked prose instead of HTML; only ~0.5m faster than apex) | 22 / 21 / 23 | t10 | 21, 22, 19 | 2.4m | 15.1 GB split | results in `reject/occamy-abl-miniplus-v2.1/` |
