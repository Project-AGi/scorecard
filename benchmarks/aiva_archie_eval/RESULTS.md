# AIVA Archie Eval — Results

Single-file HTML explainer generation ("How Grace Works"), 21 automated checks
(structural + browser interaction). Full protocol in [README.md](README.md).

## Run 3 — 16K context (ctx 16384, 16K output cap, reasoning cap 4096, RustingStrata, temp 0)

Ranked best → worst:

| Rank | Model | Checks (3 runs) | Elapsed (avg) | TTFT | Decode tok/s | VRAM peak (G0/G1) | Controls work | Notes |
|---:|---|---:|---:|---:|---:|---:|---|---|
| 1 | bonsai-2.5 | 21/21 ×3 | 530s | 136s | — (llama.cpp) | 6.4–6.9 / 4.8–4.9 GB | yes | Most consistent; clean finish; zero errors. Slowest (513–550s). |
| 2 | swift1.5-qwen3.8-27B | 21/21 ×3 | 662s | 208s | 27–30 | 6.1–6.6 / 7.3–7.5 GB | yes | Perfect scores all 3 runs. Slowest decode (27–30 tok/s). Highest VRAM. |
| 3 | agents-a1-abliterated-35b | 20,20,21/21 | 98s | 10–31s | 98–101 | 5.8 / 5.8 GB | yes (run3) | Fast, improving across runs. Run3 hit 21/21. Best speed. |
| 4 | occamy-i1 | 20/21 ×3 | 151s | 40s | 139 | 11.5–11.7 / 11.5–11.6 GB | Step only (Play dead) | Very consistent (20/21 all 3). Richest illustrations (14 SVGs). High VRAM (~23GB both GPUs). |
| 5 | occamy-apex | 21,20,19/21 | 157s | 5–49s | 97–121 | 11.5–11.6 / 11.5 GB | yes (run1) | Degrading (21→19). 5 console errors on run3. No better than occamy-i1. |
| 6 | joyfox-qwen3.6-35b-a3b-rp | 19,15,17/21 | 119s | 5–29s | 114–132 | 11.5–11.6 / 11.5 GB | yes (run1) | Highly unstable. Run1 short (4.5K tok, stop); runs 2/3 truncated (15.6K, length). |
| 7 | ornith-1.5-35b-a3b-heretic | 17/21 ×3 | 131s | 38s | 164–173 | 8.9 / 9.2 GB | STUCK | Planning prose, no HTML. Fastest decode but unusable. Consistent failure. |
| 8 | inkling-2-mini | 17/21 ×3 | 423s | 98–106s | — | 11.0 / 7.5 GB | STUCK | Planning prose. Slowest non-swift (421–446s). Low throughput. |

Per-run detail (elapsed, TTFT, decode tok/s, completion tokens, VRAM peak, finish reason) is in each run's `generation.json` under `results/<model>-16k-x3/run{1,2,3}/`.

## Run 2 — 32K context (ctx 32768, 16K output cap)

Ranked best → worst:

| Rank | Model | Checks | Bytes | SVG | @keyframes | rAF | Buttons | Console errors | Controls work |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | bonsai-2.5 | 21/21 | 27.2KB | 1 | 1 | 2 | 4 | 0 | yes |
| 2 | inkling-2-mini | 21/21 | 30.2KB | 1 | 1 | 2 | 4 | 0 | yes |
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