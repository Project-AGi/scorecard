# AIVA Archie Eval — Results

Single-file HTML explainer generation ("How Grace Works"), 21 automated checks
(structural + browser interaction). Full protocol in [README.md](README.md).

## Model roster

| Label | Full name | Inference engine | Quant / notes |
|---|---|---|---|
| bonsai-2.5 | Ternary Bonsai 2.5 27B Q2_0-MTP + mmproj BF16 | llama.cpp b12826 | ternary, `--reasoning-budget 2048` |
| swift1.5-qwen3.8-27b | Swift 1.5 Qwen 3.8 27B GSQ-RCO IQ3_S MTP + mmproj BF16 | RustingStrata 1.4.2 | IQ3_S, kv q8, dev0,1 |
| agents-a1-abliterated-35b | Agents-A1-abliterated-Q4_K (35B, Huihui) + mmproj BF16 | RustingStrata 1.4.2 | Q4_K, kv q8, dev0,1, vrm6144 |
| occamy1.0-i1 | Occamy 1.0 i1 Q4_K_M + mmproj F16 | RustingStrata 1.4.2 | Q4_K_M, ngram-map-k4v |
| occamy1.0-apex | Occamy 1.0 APEX Q6_K + mmproj F16 | RustingStrata 1.4.2 | Q6_K, ngram-mod |
| joyfox-qwen3.6-35b | JoyFox-Qwen3.6-35B-A3B-RP-Aggressive i1-Q6_K + mmproj F16 | RustingStrata 1.4.2 | Q6_K, MTP+ngram |
| ornith1.5-35b | Ornith-1.5-35B-A3B-Heretic-MTP-APEX-GSQ-RCO-IQ3_S + mmproj BF16 | RustingStrata 1.4.2 | IQ3_S, MTP+ngram |
| inkling-2-mini-ad-q4k | Inkling-2-Mini-Uncensored-AD-Q4_K + mmproj BF16 | RustingStrata 1.4.2 | AD-Q4_K, ngram-simple |

## Run 3 — 16K context (ctx 16384, 16K output cap, reasoning cap 4096, RustingStrata, temp 0)

Ranked best → worst:

| Rank | Model | Checks (3 runs) | Elapsed (avg) | TTFT | Decode tok/s | VRAM peak (G0/G1) | Controls work | Notes |
|---:|---|---:|---:|---:|---:|---:|---|---|
| 1 | bonsai2.5-27b | 21/21 ×3 | 530s | 136s | — (llama.cpp) | 6.4–6.9 / 4.8–4.9 GB | yes | Most consistent; clean finish; zero errors. Slowest (513–550s). |
| 2 | swift1.5-qwen3.8-27b | 21/21 ×3 | 662s | 208s | 27–30 | 6.1–6.6 / 7.3–7.5 GB | yes | Perfect scores all 3 runs. Slowest decode (27–30 tok/s). Highest VRAM. |
| 3 | agents-a1-abliterated-35b | 20,20,21/21 | 98s | 10–31s | 98–101 | 5.8 / 5.8 GB | yes (run3) | Fast, improving across runs. Run3 hit 21/21. Best speed. |
| 4 | occamy1.0-i1 | 20/21 ×3 | 151s | 40s | 139 | 11.5–11.7 / 11.5–11.6 GB | Step only (Play dead) | Very consistent (20/21 all 3). Richest illustrations (14 SVGs). High VRAM (~23GB both GPUs). |
| 5 | occamy1.0-apex | 21,20,19/21 | 157s | 5–49s | 97–121 | 11.5–11.6 / 11.5 GB | yes (run1) | Degrading (21→19). 5 console errors on run3. No better than occamy1.0-i1. |
| 6 | joyfox-qwen3.6-35b | 19,15,17/21 | 119s | 5–29s | 114–132 | 11.5–11.6 / 11.5 GB | yes (run1) | Highly unstable. Run1 short (4.5K tok, stop); runs 2/3 truncated (15.6K, length). |
| 7 | ornith1.5-35b | 17/21 ×3 | 131s | 38s | 164–173 | 8.9 / 9.2 GB | STUCK | Planning prose, no HTML. Fastest decode but unusable. Consistent failure. |
| 8 | inkling-2-mini-ad-q4k | 17/21 ×3 | 423s | 98–106s | — | 11.0 / 7.5 GB | STUCK | Planning prose. Slowest non-swift (421–446s). Low throughput. |

### Per-run detail (Run 3, 16K context)

| Model | Run | Checks | Elapsed | TTFT | Decode tok/s | Comp tok | Finish | VRAM peak (G0/G1 MiB) |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| agents-a1-abliterated-35b | 1 | 20/21 | 101s | 31.1s | 98.4 | 6,849 | stop | 5,857 / 5,855 |
| agents-a1-abliterated-35b | 2 | 20/21 | 78s | 10.4s | 100.0 | 6,780 | stop | 5,847 / 5,849 |
| agents-a1-abliterated-35b | 3 | 21/21 | 117s | 16.4s | 100.8 | 10,134 | stop | 5,818 / 5,849 |
| bonsai-2.5 | 1 | 21/21 | 550s | 143.7s | — (llama.cpp) | — | stop | 6,856 / 4,925 |
| bonsai-2.5 | 2 | 21/21 | 517s | 133.4s | — (llama.cpp) | — | stop | 6,859 / 4,791 |
| bonsai-2.5 | 3 | 21/21 | 513s | 130.9s | — (llama.cpp) | — | stop | 6,425 / 4,791 |
| joyfox | 1 | 19/21 | 68s | — | — | 4,474 | stop | 11,458 / 11,489 |
| joyfox | 2 | 15/21 | 147s | 29.2s | 132.4 | 15,558 | length | 11,437 / 11,489 |
| joyfox | 3 | 17/21 | 142s | 5.3s | 113.8 | 15,558 | length | 11,596 / 11,493 |
| occamy-apex | 1 | 21/21 | 130s | 9.4s | 96.7 | 11,620 | stop | 11,590 / 11,455 |
| occamy-apex | 2 | 20/21 | 165s | 5.2s | 97.7 | 15,558 | length | 11,497 / 11,455 |
| occamy-apex | 3 | 19/21 | 177s | 49.1s | 121.3 | 15,558 | length | 11,640 / 11,455 |
| occamy-i1 | 1 | 20/21 | 151s | 40.3s | 138.7 | 15,325 | stop | 11,544 / 11,563 |
| occamy-i1 | 2 | 20/21 | 151s | 40.5s | 138.8 | 15,325 | stop | 11,591 / 11,563 |
| occamy-i1 | 3 | 20/21 | 151s | 40.2s | 138.9 | 15,325 | stop | 11,655 / 11,563 |
| ornith | 1 | 17/21 | 128s | 38.3s | 172.6 | 15,558 | length | 8,869 / 9,211 |
| ornith | 2 | 17/21 | 134s | 38.4s | 163.5 | 15,558 | length | 8,854 / 9,211 |
| ornith | 3 | 17/21 | 131s | 38.3s | 167.6 | 15,558 | length | 8,857 / 9,211 |
| swift | 1 | 21/21 | 639s | 203.4s | 29.9 | 13,033 | stop | 6,124 / 7,289 |
| swift | 2 | 21/21 | 678s | 201.2s | 27.3 | 13,033 | stop | 6,582 / 7,289 |
| swift | 3 | 21/21 | 669s | 218.9s | 29.0 | 13,033 | stop | 6,411 / 7,451 |
| inkling-2-mini-ad-q4k | 1 | 17/21 | 436s | 106.3s | — | — | None | 11,000 / 7,529 |
| inkling-2-mini-ad-q4k | 2 | 17/21 | 421s | 99.0s | — | — | None | 11,097 / 7,529 |
| inkling-2-mini-ad-q4k | 3 | 17/21 | 411s | 97.9s | — | — | None | 10,844 / 7,491 |

Per-run raw data (elapsed, TTFT, tokens, VRAM, finish reason) is in each run's `generation.json` under `results/<model>-16k-x3/run{1,2,3}/`.

## Run 2 — 32K context (ctx 32768, 16K output cap)

Ranked best → worst:

| Rank | Model | Checks | Bytes | SVG | @keyframes | rAF | Buttons | Console errors | Controls work |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | bonsai-2.5 | 21/21 | 27.2KB | 1 | 1 | 2 | 4 | 0 | yes |
| 2 | inkling-2-mini-ad-q4k | 21/21 | 30.2KB | 1 | 1 | 2 | 4 | 0 | yes |
| 3 | swift1.5-qwen3.8-27B | 21/21 | 24.7KB | 1 | 0 | 4 | 4 | 0 | yes |
| 4 | agents-a1-abliterated-35b | 20/21 | 19.2KB | 9 | 1 | 0 | 4 | 0 | Play only (Step stuck) |
| 5 | occamy-i1 | 20/21 | 32.6KB | 10 | 0 | 1 | 3 | 0 | yes |
| 6 | occamy-apex | 20/21 | 34.8KB | 1 | 0 | 2 | 3 | 5 | controls STUCK |
| 7 | ornith-1.5-35b-a3b-heretic | 19/21 | 24.7KB | 16 | 1 | 4 | 3 | 1 | controls STUCK |
| 8 | joyfox-qwen3.6-35b-a3b-rp | 7/21 | 38.2KB | 1 | 0 | 0 | 0 | 0 | STUCK (only 2/9 required words) |

## Run 1 — 4K context (ctx 4096, 16K output cap)

| Rank | Model | Checks | Bytes | SVG | @keyframes | rAF | Buttons | Console errors | Controls work |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | bonsai-2.5 | 21/21 | 27.2KB | 1 | 1 | 2 | 4 | 0 | yes |
| 2 | swift1.5-qwen3.8-27B | 21/21 | 21.3KB | 1 | 2 | 2 | 4 | 0 | yes |
| 3 | agents-a1-abliterated-35b | 20/21 | 22.2KB | 1 | 1 | 4 | 4 | 0 | yes |
| 4 | joyfox-qwen3.6-35b-a3b-rp | 20/21 | 10.7KB | 0 | 0 | 2 | 4 | 0 | yes |
| 5 | occamy-apex | 20/21 | 31.2KB | 11 | 4 | 2 | 4 | 0 | STUCK |
| 6 | occamy-i1 | 20/21 | 31.1KB | 14 | 2 | 2 | 3 | 0 | STUCK |
| 7 | ornith-1.5-35b-a3b-heretic | 17/21 | 43.5KB | 0 | 0 | 0 | 0 | 0 | STUCK (planning prose, no HTML) |

Notes: Run 1 used 4K context; Run 2 used 32K context; Run 3 used 16K context with 4096 reasoning budget. JoyFox is unstable across runs (5/21 → 20/21 → 7/21 → 19/15/17). Ornith outputs planning prose instead of HTML in all runs. Swift and bonsai are the only models with perfect 21/21 on all runs.