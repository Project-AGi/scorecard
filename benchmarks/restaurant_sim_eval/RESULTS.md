# Restaurant Sim Eval — Results

Playable single-file restaurant game, 7-9 automated checks. Full protocol in
[README.md](README.md). Raw data in `results/<label>/`.

## Model roster

| Label | Full name | Inference engine | Quant / notes |
|---|---|---|---|
| bonsai2.5-27b | Ternary Bonsai 2.5 27B Q2_0-MTP + mmproj BF16 | llama.cpp b12826 | ternary, `--reasoning-budget 2048` |
| swift1.5-qwen3.8-27b | Swift 1.5 Qwen 3.8 27B GSQ-RCO IQ3_S MTP + mmproj BF16 | RustingStrata 1.4.2 | IQ3_S, kv q8, dev0,1 |
| agents-a1-35b | Agents-A1-abliterated-Q4_K (35B, Huihui) + mmproj BF16 | RustingStrata 1.4.2 | Q4_K, kv q8, dev0,1, vrm6144 |
| occamy1.0-i1 | Occamy 1.0 i1 Q4_K_M + mmproj F16 | RustingStrata 1.4.2 | Q4_K_M, ngram-map-k4v |
| occamy1.0-apex | Occamy 1.0 APEX Q6_K + mmproj F16 | RustingStrata 1.4.2 | Q6_K, ngram-mod |
| joyfox-qwen3.6-35b | JoyFox-Qwen3.6-35B-A3B-RP-Aggressive i1-Q6_K + mmproj F16 | RustingStrata 1.4.2 | Q6_K, MTP+ngram |
| ornith1.5-35b | Ornith-1.5-35B-A3B-Heretic-MTP-APEX-GSQ-RCO-IQ3_S + mmproj BF16 | RustingStrata 1.4.2 | IQ3_S, MTP+ngram |
| inkling-2-mini | Inkling-2-Mini-Uncensored-AD-Q4_K + mmproj BF16 | RustingStrata 1.4.2 | AD-Q4_K, ngram-simple |

## Results (32K context, 32K output cap, reasoning cap 4096, temp 0, medium effort)

Ranked best → worst:

| Rank | Model | Checks | Finish | Elapsed | TTFT | Decode tok/s | Comp tokens | VRAM peak (G0/G1) | PNG |
|---:|---|---:|---|---:|---:|---:|---:|---:|---|
| 1 | swift1.5-qwen3.8-27b | 20/20 | stop | 782s | 208.4s | 27.7 | 16,165 | 6.1 / 7.6 GB | desktop + ended + mobile |
| 2 | inkling-2-mini | 18/19 | stop | 612s | 96.4s | 41.1 | 21,185 | 10.6 / 7.5 GB | desktop + ended |
| 3 | occamy1.0-apex | 7/9 | stop | 236s | 50.2s | 111.0 | 20,645 | 11.3 / 11.5 GB | desktop |
| 4 | occamy1.0-i1 | 6/7 | stop | 238s | 40.5s | 124.3 | 24,544 | 11.0 / 11.7 GB | none |
| 5 | bonsai2.5-27b | 7/8 | stop | 582s | — | — | — | 6.7 / 5.1 GB | desktop |
| 6 | ornith1.5-35b | 5/7 | stop | 164s | 38.0s | 146.7 | 18,517 | 8.4 / 9.1 GB | none |
| 7 | agents-a1-35b | 4/8 | stop | 116s | 18.2s | 90.7 | 8,899 | 5.9 / 5.8 GB | desktop |
| 8 | joyfox-qwen3.6-35b | 3/8 | length | 259–286s | 16.1–82.4s | 118.3–138.8 | 24,576–31,976 | 11.5–11.6 / 11.5 GB | desktop |

### Notes

- **Swift** is the only perfect score (20/20) with all 3 screenshots (desktop, ended, mobile). Slowest (782s) but complete.
- **Inkling** is second-best (18/19, clean finish, desktop+ended screenshots). Game works (seat, cook, serve, pay, pause, resume). Only restart button timed out in test harness.
- **Occamy apex** has most raw checks (7/9) but a real JS bug (`cANVAS_H is not defined`). Scenario crashed.
- **Occamy i1** game is actually playable (verified manually: seat, pause, resume). Test harness bug (`#start-day` vs `#start-day-welcome`). No PNG (crashed before screenshot).
- **Bonsai** (7/8) clean finish, desktop screenshot. Scenario crashed (button timeout). No JS errors.
- **Ornith** (5/7) clean finish, no JS errors, but can't start game (button timeout). Fast.
- **Agents-A1** (4/8) fastest (116s) but broken (JS null error). Desktop screenshot.
- **JoyFox** (3/8) always truncates. `startDay is not defined`. More tokens (32K) made it worse.

### JoyFox 24K run (max_tokens 24576)

| Checks | Finish | Elapsed | Comp tokens | VRAM peak (G0/G1) | PNG |
|---:|---|---:|---:|---:|---|
| 3/8 | length (truncated) | 259s | 24,576 | 11.6 / 11.5 GB | desktop |

Notes: Same failure as 32K run. `startDay is not defined`. Truncated at token cap.