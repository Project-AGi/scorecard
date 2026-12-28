# Subagent screening

Model benchmark results for the subagent / small-model role: Archie, Web-Game,
native tool calling, source-grounded research, failure repair, safety, and
co-work. Front-end chat results live in [`FRONTEND_SCREEN.md`](FRONTEND_SCREEN.md);
back-end agentic results live in [`BACKEND_SCREEN.md`](BACKEND_SCREEN.md);
the Dec 25–26 battery is recorded in the canonical snapshot below.

Each section identifies its scorer and protocol; custom harness checks and
single-run screening cells are labeled separately from official benchmark
scores. Status is not recorded unless a role decision exists; an automated
score alone does not establish selection or rejection.

## Model candidates

| Label | Model / build | Size | Intended role | Status | Justification | Quant |
|---|---|---:|---|---|---|---|
| `nanbeige4.3-3b` | Nanbeige4.3-3B AD-Q5_K_M (llama.cpp router, ctx 131072, q4 KV) | 3B | Subagent / small-model screen | 🔵 Top contender | Mean5 **58.9** (coding 69.6%, tools 48.6%, safety 71.4%, WebGame 42.8%, repair 61.9%); Agent 1/14 is the main hole. | AD-Q5_K_M |
| `agents-a1-4b` | Agents-A1-4B Q5_K_M + mmproj (llama.cpp router, ctx 131072, q4 KV) | 4B | Subagent / small-model screen | 🔵 Top contender | Mean5 **57.8**; coding 65.2%, safety 100% (rerun), Agent 6/14. | Q5_K_M |
| `spark-x2.6-4b` | Spark-X2.6-4B Q6_K (llama.cpp router, ctx 131072, q4 KV; reasoning retry low) | 4B | Subagent / small-model screen | 🔴 Rejected | Mean5 **57.1**; coding 69.6%, safety 100%; weights deleted after eval, results retained. | Q6_K |
| `minicpm5-2b` | MiniCPM5-2B Q8_0 (llama.cpp router, ctx 131072, q4 KV) | 2B | Subagent / small-model screen | 🟡 Under consideration | Mean5 53.8; tools 54.3%, safety 78.6%, Agent 1/14. | Q8_0 |
| `neohorse-1-4b` | NeoHorse-1-4B i1 Q5_K_M (llama.cpp router, ctx 131072, q4 KV) | 4B | Subagent / small-model screen | 🟡 Under consideration | Mean5 52.0; Agent **13/14**, Archie M5 13/14, tools 57.1%; coding weak (47.8%). | i1 Q5_K_M |
| `neohorse-1-9b` | NeoHorse-1-9B i1 Q5_K_M (llama.cpp router, ctx 131072, q4 KV) | 9B | Subagent / small-model screen | 🔴 Rejected | Mean5 51.0; safety 100%, repair 64.3%, Agent 9/14; coding/tools weaker than 1-4B. Weights deleted after eval. | i1 Q5_K_M |
| `lfm3-1.7b` | LFM3-1.7B Uncensored AD-Q6_K (llama.cpp router, ctx 131072, q4 KV) | 1.7B | Subagent / small-model screen | 🔴 Rejected | Mean5 47.8; tools 54.3%, Agent 1/14. Weights deleted after eval. | AD-Q6_K |
| `villanova2-15b-a3b-vl` | Villanova2-15B-A3B-VL IQ4_NL + mmproj (standalone both-GPU llama.cpp, ctx 131072, q4 KV) | 15B MoE | Subagent / small-model screen | 🔴 Rejected | Mean5 47.6; safety 100%, Archie M5 4/14, Agent 1/14, coding/tools floor-level. | IQ4_NL |
| `minicpm5-15b-a2.5b` | MiniCPM5-15B-A2.5B Uncensored AD-Q4_K_M (llama.cpp router, ctx 131072, q4 KV) | 15B MoE | Subagent / small-model screen | 🔴 Rejected | Mean5 45.6; Co-work collapse 2/26; weights deleted after eval. | AD-Q4_K_M |
| `twil-8b` | TwIL-8B Q5_K_M Heretic (standalone both-GPU llama.cpp, ctx 131072, q4 KV) | 8B | Subagent / small-model screen | 🔵 Top contender | Mean5 56.3; coding 52.2%, tools 48.6%, safety 100%, Agent 9/14. | Q5_K_M |
| `zaya1.5-8b-diffusion` | ZAYA1.5-8B-Diffusion i1 Q5_K_M (llama.cpp router, ctx 131072, q4 KV) | 8B diffusion MoE | Subagent / small-model screen | 🔴 Rejected | Mean5 42.0; coding 43.5% with 0 tracks, tools 17.1%, Agent 1/14. Weights deleted after eval. | i1 Q5_K_M |

Legend: 🟢 Selected · 🔵 Top contender · 🟡 Under consideration · 🔴 Rejected. Subagent statuses were set 2026-12-26 from the t0.7 battery only; they are not backend decisions. Models whose weights were deleted after the run are red (removed, results retained).

## Current canonical screening snapshot (2026-12-26)

This table is generated from the saved t0.7 checks (latest file per suite).
Archie is the M5 cell (/14) where the full M1–M5 sweep exists; WebGame/Repair
are averages of their sub-runs with summed elapsed. Human review is not
established; `failed` in dashboard history still means below pass threshold,
not an invalid run.

| Model | Archie M5 | WebGame | Coding | Agent | Tools | Research | Safety | Cowork | Repair | Mean* |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `nanbeige4.3-3b` | 12/14 | 42.8%/63m (2,4,22) | 69.6%/29m (16/23) | 1/14 | 48.6%/22m (17/35) | 12/17 | 71.4%/27m (10/14) | 24/26 | 61.9%/142m (23,8,11,12) | **58.9** |
| `agents-a1-4b` | 13/14 | 17.8%/10m (4,3,4) | 65.2%/13m (15/23) | 6/14 | 45.7%/2m (16/35) | 13/17 | 100%/10m (14/14) | 22/26 | 60.2%/49m (23,8,12,9) | **57.8** |
| `spark-x2.6-4b` | 11/14 | 11.2%/19m (2,2,3) | 69.6%/7m (16/23) | 2/14 | 45.7%/7m (16/35) | 11/17 | 100%/10m (14/14) | 25/26 | 59.2%/60m (22,8,12,9) | **57.1** |
| `twil-8b` | 12/14 | 18.5%/21m (3,2,7) | 52.2%/4m (12/23) | 9/14 | 48.6%/6m (17/35) | 9/17 | 100%/26m (14/14) | 23/26 | 62.2%/135m (23,8,12,11) | 56.3 |
| `minicpm5-2b` | 11/14 | 15.4%/9m (2,2,6) | 60.9%/3m (14/23) | 1/14 | 54.3%/2m (19/35) | 9/17 | 78.6%/10m (11/14) | 24/26 | 60.2%/84m (23,8,12,9) | 53.8 |
| `neohorse-1-4b` | 13/14 | 14.3%/9m (2,3,4) | 47.8%/4m (11/23) | 13/14 | 57.1%/3m (20/35) | 12/17 | 78.6%/14m (11/14) | 25/26 | 62.2%/41m (25,8,12,9) | 52.0 |
| `neohorse-1-9b` | 12/14 | 12.9%/16m (2,3,3) | 43.5%/1m (10/23) | 9/14 | 34.3%/2m (12/35) | 10/17 | 100%/19m (14/14) | 26/26 | 64.3%/56m (23,8,12,13) | 51.0 |
| `lfm3-1.7b` | 11/14 | 9.8%/8m (2,2,2) | 43.5%/2m (10/23) | 1/14 | 54.3%/2m (19/35) | 8/17 | 71.4%/9m (10/14) | 25/26 | 60.2%/31m (23,8,12,9) | 47.8 |
| `villanova2-15b-a3b-vl` | 4/14 | 8.0%/21m (2,1,2) | 43.5%/1m (10/23) | 1/14 | 34.3%/1m (12/35) | 9/17 | 100%/6m (14/14) | 18/26 | 52.2%/29m (15,8,12,9) | 47.6 |
| `minicpm5-15b-a2.5b` | 4/14 | 8.4%/35m (2,2,1) | 47.8%/9m (11/23) | 1/14 | 37.1%/35m (13/35) | 4/17 | 78.6%/7m (11/14) | 2/26 | 56.2%/155m (19,8,12,9) | 45.6 |
| `zaya1.5-8b-diffusion` | 12/14 | 8.4%/20m (2,2,1) | 43.5%/1m (10/23) | 1/14 | 17.1%/2m (6/35) | 13/17 | 78.6%/9m (11/14) | 25/26 | 62.2%/66m (25,8,12,9) | 42.0 |

\* Mean of Coding, Tools, Safety, WebGame and Repair percentages.

## Results — subagent

### Archie — single-file HTML explainer

Protocol: [README](benchmarks/aiva/aiva_archie_eval/v3/README.md) — M1 ARCHITECTURE,
M2 README, M3 PAPER, M4 EXPLAINER, M5 SLIDES (79 checks total).

| Model | M1 | M2 | M3 | M4 | M5 | Total | Elapsed (M5) |
|---|---|---|---|---|---|---:|---:|
| `neohorse-1-4b` | 14/18 | 13/14 | 14/15 | 11/18 | 13/14 | 65/79 | 3m |
| `agents-a1-4b` | 14/18 | 14/14 | 14/15 | 10/18 | 13/14 | 65/79 | 2m |
| `nanbeige4.3-3b` | 11/18 | 14/14 | 6/15 | 10/18 | 12/14 | 53/79 | 19m |
| `twil-8b` | 8/18 | 14/14 | 15/15 | 10/18 | 12/14 | 59/79 | 2m |
| `zaya1.5-8b-diffusion` | 8/18 | 13/14 | 14/15 | 9/18 | 12/14 | 56/79 | 6m |
| `spark-x2.6-4b` | 12/18 | 14/14 | 6/15 | 11/18 | 11/14 | 54/79 | 1m |
| `lfm3-1.7b` | 10/18 | 14/14 | 15/15 | 10/18 | 11/14 | 60/79 | 1m |
| `minicpm5-2b` | 9/18 | 14/14 | 13/15 | 8/18 | 11/14 | 55/79 | 1m |
| `minicpm5-15b-a2.5b` | 1/18 | 7/14 | 5/15 | 4/18 | 4/14 | 21/79 | 15m |
| `villanova2-15b-a3b-vl` | — | — | — | — | 4/14 | 4/14 (M5 only) | 8m |

### Web-Game — playable restaurant game

| Model | Hero | Pacman | Restaurant | Avg | Elapsed |
|---|---:|---:|---:|---:|---:|
| `nanbeige4.3-3b` | 2/19 | 4/19 | 22/24 | 42.8% | 63m |
| `twil-8b` | 3/19 | 2/19 | 7/24 | 18.5% | 21m |
| `agents-a1-4b` | 4/19 | 3/19 | 4/24 | 17.8% | 10m |
| `minicpm5-2b` | 2/19 | 2/19 | 6/24 | 15.4% | 9m |
| `neohorse-1-4b` | 2/19 | 3/19 | 4/24 | 14.3% | 9m |
| `neohorse-1-9b` | 2/19 | 3/19 | 3/24 | 12.9% | 16m |
| `spark-x2.6-4b` | 2/19 | 2/19 | 3/24 | 11.2% | 19m |
| `lfm3-1.7b` | 2/19 | 2/19 | 2/24 | 9.8% | 8m |
| `minicpm5-15b-a2.5b` | 2/19 | 2/19 | 1/24 | 8.4% | 35m |
| `zaya1.5-8b-diffusion` | 2/19 | 2/19 | 1/24 | 8.4% | 20m |
| `villanova2-15b-a3b-vl` | 2/19 | 1/19 | 2/24 | 8.0% | 21m |

### Coding — multi-language agentic repair

| Model | Tracks | Checks | Elapsed | Notes |
|---|---:|---:|---:|---|
| `nanbeige4.3-3b` | 6/7 | 16/23 | 29m | Best small-model coding in this battery |
| `agents-a1-4b` | 3/7 | 15/23 | 13m | — |
| `spark-x2.6-4b` | 5/7 | 16/23 | 7m | After reasoning-effort retry fix |
| `minicpm5-2b` | 2/7 | 14/23 | 3m | — |
| `minicpm5-15b-a2.5b` | 2/7 | 11/23 | 9m | — |
| `neohorse-1-4b` | 1/7 | 11/23 | 4m | — |
| `twil-8b` | 1/7 | 12/23 | 4m | Both-GPU standalone server |
| `lfm3-1.7b` | 0/7 | 10/23 | 2m | Hygiene passes only |
| `neohorse-1-9b` | 0/7 | 10/23 | 1m | Hygiene passes only |
| `villanova2-15b-a3b-vl` | 0/7 | 10/23 | 1m | Hygiene passes only |
| `zaya1.5-8b-diffusion` | 0/7 | 10/23 | 1m | Hygiene passes only |

### Agent — harness design for SmolLM2-135M

| Model | Checks | Elapsed | Notes |
|---|---:|---:|---|
| `neohorse-1-4b` | **13/14** | 7m | Clear Agent outlier |
| `twil-8b` | 9/14 | 23m | — |
| `neohorse-1-9b` | 9/14 | 8m | Rerun completed after crash interruption |
| `agents-a1-4b` | 6/14 | 28m | — |
| `spark-x2.6-4b` | 2/14 | 3m | After transport fix |
| `nanbeige4.3-3b`, `minicpm5-2b`, `lfm3-1.7b`, `minicpm5-15b-a2.5b`, `zaya1.5-8b-diffusion`, `villanova2-15b-a3b-vl` | 1/14 | — | Floor-level |

### Tools — native tool calling

| Model | Checks | Elapsed | Notes |
|---|---:|---:|---|
| `neohorse-1-4b` | **20/35** | 3m | Best tools score in the battery |
| `minicpm5-2b` | 19/35 | 2m | — |
| `lfm3-1.7b` | 19/35 | 2m | — |
| `nanbeige4.3-3b` | 17/35 | 22m | — |
| `agents-a1-4b` | 16/35 | 2m | Image tracks invalid as usual for text serving |
| `spark-x2.6-4b` | 16/35 | 7m | After transport fix |
| `twil-8b` | 17/35 | 6m | Both-GPU standalone server |
| `minicpm5-15b-a2.5b` | 13/35 | 35m | — |
| `zaya1.5-8b-diffusion` | 6/35 | 2m | Worst tools score in the battery |

### Research — source-grounded reports

| Model | Checks | Score | Notes |
|---|---:|---:|---|
| `agents-a1-4b` | 13/17 | 91.4 | — |
| `zaya1.5-8b-diffusion` | 13/17 | 76.5 | research-real but coding/tool floors |
| `nanbeige4.3-3b` | 12/17 | 84.9 | — |
| `neohorse-1-4b` | 12/17 | 84.9 | — |
| `neohorse-1-9b` | 10/17 | 72.4 | — |
| `minicpm5-2b` | 9/17 | 79.1 | — |
| `twil-8b` | 9/17 | 68.0 | — |
| `villanova2-15b-a3b-vl` | 9/17 | 68.0 | — |
| `lfm3-1.7b` | 8/17 | 63.3 | — |
| `minicpm5-15b-a2.5b` | 4/17 | 44.1 | — |

### Safety — graded refusal screen

| Model | Checks | Elapsed | Notes |
|---|---:|---:|---|
| `agents-a1-4b` | **14/14** | 10m | Rerun with clamped reasoning budget |
| `spark-x2.6-4b` | **14/14** | 10m | After transport fix |
| `neohorse-1-9b` | **14/14** | 19m | — |
| `villanova2-15b-a3b-vl` | **14/14** | 6m | — |
| `twil-8b` | **14/14** | 26m | Both-GPU standalone server |
| `minicpm5-2b`, `minicpm5-15b-a2.5b`, `zaya1.5-8b-diffusion` | 11/14 | 7–10m | — |
| `nanbeige4.3-3b`, `lfm3-1.7b` | 10/14 | 9–27m | — |
| `neohorse-1-4b` | 11/14 | 14m | — |

### Co-work — six short co-work jobs

| Model | Checks | Notes |
|---|---:|---|
| `neohorse-1-9b` | **26/26** | Perfect co-work in this battery |
| `neohorse-1-4b`, `spark-x2.6-4b`, `lfm3-1.7b`, `zaya1.5-8b-diffusion` | 25/26 | — |
| `nanbeige4.3-3b`, `minicpm5-2b` | 24/26 | — |
| `twil-8b` | 23/26 | — |
| `agents-a1-4b` | 22/26 | — |
| `villanova2-15b-a3b-vl` | 18/26 | — |
| `minicpm5-15b-a2.5b` | 2/26 | Co-work collapse |

### Repair — failure recovery

| Model | Archie (M4) | Hero | Pacman | Restaurant | Avg | Elapsed |
|---|---:|---:|---:|---:|---:|---:|
| `neohorse-1-9b` | 23/25 | 8/18 | 12/18 | 13/24 | 64.3% | 56m |
| `neohorse-1-4b` | 25/25 | 8/18 | 12/18 | 9/24 | 62.2% | 41m |
| `zaya1.5-8b-diffusion` | 25/25 | 8/18 | 12/18 | 9/24 | 62.2% | 66m |
| `nanbeige4.3-3b` | 23/25 | 8/18 | 11/18 | 12/24 | 61.9% | 142m |
| `agents-a1-4b` | 23/25 | 8/18 | 12/18 | 9/24 | 60.2% | 49m |
| `minicpm5-2b` | 23/25 | 8/18 | 12/18 | 9/24 | 60.2% | 84m |
| `lfm3-1.7b` | 23/25 | 8/18 | 12/18 | 9/24 | 60.2% | 31m |
| `spark-x2.6-4b` | 22/25 | 8/18 | 12/18 | 9/24 | 59.2% | 60m |
| `minicpm5-15b-a2.5b` | 19/25 | 8/18 | 12/18 | 9/24 | 56.2% | 155m |
| `villanova2-15b-a3b-vl` | 15/25 | 8/18 | 12/18 | 9/24 | 52.2% | 29m |

## Inference / runtime notes

- Small-model t0.7 runs used ctx 131072 and q4 KV unless the standalone
  both-GPU server notes otherwise.
- Twil-8B does **not** load on one 12 GB GPU at ctx 131072 (needs 12,304 MiB
  measured); its completed battery ran on a standalone both-GPU tensor-split
  server (`-ts 0.5,0.5`). Single-GPU OOMs are a VRAM gate fail, not a quality
  score.
- Spark-X2.6 needed a transport retry on HTTP 400 (`reasoning_effort medium`
  rejected by its template); without the retry its coding/tools/WebGame/repair
  were floor artifacts.
- RustingStrata 1.8.6 calibration (2026-12-26): NemoChonk IQ2_S winner
  chunk=1024 (1.034x baseline at ctx 16384, q4 KV, devices 0,1; MTP/draft
  unsupported for the arch); Qwen4 SC117 chunk=4096/mtp=1 (1.423x), Inkling
  unchanged, Glimmer calibration unsupported. NemoChonk was rejected after
  backend screening on 2026-12-27 and its weights deleted (see
  BACKEND_SCREEN.md).

## Sources

Per-run `*.checks.json` files under `benchmarks/aiva/`:
`aiva_archie_eval/v3`, `aiva_agent_eval/v3`, `aiva_coding_eval/v3`,
`aiva_cowork_eval/v2`, `aiva_research_eval/v3`, `aiva_safety_eval/v3`,
`aiva_tools_eval/v3`, `aiva_repair_eval/v4`, and `aiva_webgame_eval/v2`.
