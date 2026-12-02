# AGi Scorecard

Model benchmark results for Project AGi. Each section identifies its
scorer and protocol; custom harness checks and partial historical runs are
labeled separately from official benchmark scores.

## Regenerating

```bash
cd benchmarks
python3 scorecard_all.py                 # one table to stdout
python3 scorecard_all.py --markdown      # the tables in this file
```

`scorecard_all.py` reads the raw result files from each suite and normalizes
them to a 0-100 scale so benchmarks with different units can be read side by
side. Per-benchmark raw data and the exact protocol live in each suite's
`README.md`.

## Model candidates

### Model selection policy

This is deliberately informal: statuses are judgments, not the output of a fixed
scoring rule, and gut instinct is allowed to break ties. A model stays when it
fits AIVA's role in practice, not when it wins a benchmark table. Rejection is
usually about fit rather than quality — revisit when the role, hardware, or
serving stack changes.

What gets weighed:

1. **Inference performance** (`results/inference_perf/`). VRAM has to fit the
   model *plus* enough context for the work it is being considered for, and
   speed has to be reasonable for the mode it runs in. A fast model that cannot
   hold the required context is out; a slow one has to earn its place with
   quality.
2. **Task evidence.** Archie, Canvas, and the restaurant game eval, plus
   preliminary IFEval and EvalPlus scores. Behavioral results — did it finish
   the actual multi-step task? — outweigh raw benchmark points.
3. **Use-case fit for AIVA.** Does the model's strength match the role it would
   actually play? A strong coding model is not automatically valuable in Active
   Mode, because most coding (self-improvement, tool crafting, etc.) happens
   during Idle Mode. A benchmark only matters to the extent the role exercises
   it.
4. **Peer reports from other AI folks.** Known reputations and failure reports
   count. Ornith, for example, is known for benchmaxxing and failed to finish
   Archie across three runs and the restaurant game eval, despite a
   strong-looking scorecard.
5. **Repeatability and failure mode.** Scores should reproduce across runs, and
   the model should degrade gracefully (say it can't, keep structure) rather
   than confidently emit broken tool calls or prose. Also worth weighing:
   tool-call/JSON validity, long-context quality retention, quant-vs-original
   quality loss, host RAM as well as VRAM, latency under concurrency, and
   stability (crashes, OOM, refusals) on the exact serving stack.

This section is the informal screening policy. When the field narrows to final
candidates and you are deciding whether to replace the incumbent, use the formal
procedure in [`FINAL_ELECTION.md`](FINAL_ELECTION.md): eligibility gates, a
weighted per-role scorecard, vetoes, and a decision record.

### Front-end chat models

| Label | Model / build | Size | Intended role | Status | Justification |
|---|---|---:|---|---|---|
| `ministral3-8b-nymphaea-rp-iq4xs` | Ministral 3 8B Nymphaea RP i1-IQ4_XS (run label: `nymphaea-rp`) | 8B | RP/creative Ministral variant (same speed as IQ4_XS) | 🔵 Top contender  | Better MBPP+ than the Abliterated build; RP-specific chat evaluation still matters. |
| `ministral3-8b-abliterated-iq4xs` | Ministral 3 8B Instruct 2512 Abliterated i1-IQ4_XS (run label: `ministral-iq4xs`; local `/opt/agi/models/ministral3-8b/`) | 8B | Daily-driver router model: fastest, lowest VRAM | 🟡 Under consideration | Active default; fastest prefill, 5.9 GiB VRAM, no IFEval truncations. |
| `minicpm5-2b` | MiniCPM 5 | 2B | Cheap helper or robot-side model | N/A  | Reference for model comparison on interactive and agentic scorings. |
| `agents-a1-4b` | Agents A1 | 4B | Cheap helper or robot-side model | N/A | Reference for model comparison on interactive and agentic scorings. |
| `neohorse-1-4b` | NeoHorse | 4B | Cheap helper or robot-side model | N/A | Reference for model comparison on interactive and agentic scorings. |
| `ministral3-14b` | Ministral 3 14B Instruct 2512 UD-Q4KXL | 14B | Front-end chatbot for conversation and persona | 🔴 Rejected | Not enough VRAM to load if running together with an agentic model. |

### Back-end agentic models

| Label | Model / build | Size | Intended role | Status | Justification |
|---|---|---:|---|---|---|
| `occamy-apex` | Occamy 1.0 APEX Q6_K + mmproj F16 (RustingStrata 1.4.2, ctx 16384) | 30B MoE | Quality-focused MoE agent candidate | 🔴 Rejected | 95.0 tok/s decode at 8K. Rejected by user call; Roger kept alive via cyber-tiel + occamy-ornith trials. v2 locked 22/21/21, restaurant 7/8. Results in v2 + v1 `reject/`. |
| `agents-a1` | Agents-A1-Q4_K_M (35B, official InternScience) + mmproj (RustingStrata 1.4.5, ctx 16384, kv q8, dev0,1) | 35B | Official large agent (hash-verified) | 🔵 Top contender | 129.1 tok/s decode @8K (chunk2048, ngram-mod n12, vrm6144, dev0,1, f16-class q8 KV). Archie 24/24, 23/24, 22/24 (v1); restaurant 6/7 (v1, scenario incomplete). |
| `inkling-2-mini-gsq-iqs3` | Inkling-2-Mini-Unbound-Uncensored-v3.1-GSQ-RCO-IQ3_S + mmproj + DSpark (RustingStrata 1.4.5, ctx 16384, dev0,1) | Mini (11.6GB GSQ-RCO IQ3_S) | Fastest Inkling on this rig, single-GPU-able | 🔵 Top contender | 52.6 tok/s decode @8K (chunk256 engine-capped, ngram-simple, dev0,1, f16). Single-GPU: 43.5 tok/s, ~10 GB (frees GPU1). |
| `occamy-abl-miniplus-v2.1` | Occamy-1.0.APEX-I-MiniPlus-V2.1-Abliterated (14.75 GB) + mmproj-Q8_0 + MTP draft (RustingStrata 1.4.5, ctx 16384, dev0,1) | 256x2.6B MoE | Uncensored Occamy candidate | 🔴 Rejected | 145.4 tok/s decode @8K. Fails standalone: 15.1 GB VRAM for no quality gain over apex; v2 locked 21/22/19, run3 leaked prose instead of HTML. Results in v2 `reject/occamy-abl-miniplus-v2.1/`. |
| `bonsai-2.5` | Ternary Bonsai 2.5 27B Q2_0-MTP + mmproj BF16 (llama.cpp b12916) | 27B | Reasoning agent | 🔴 Rejected | Archie v2 locked 24/24/24 but all t00 artifacts byte-identical (replay, not triplicate) and cross-temp slides 24/23/22; restaurant 3/5 in 11 min, dies before game state initializes plus a real JS bug (`dt` redeclared). Smallest file, hungriest runtime (~12.4 GB, ~7.7m/run), llama.cpp-only. Results in v2 `reject/bonsai-25/`. |
| `swift1.5-qwen3.8-27B` | Swift 1.5 Qwen 3.8 27B GSQ-RCO IQ3_S MTP | 27B | Back-end agent for reasoning, tool calling, and vision | 🟡 Under consideration | Candidate for vision routing; comparable end-to-end Project AGi evaluation pending. |
| `agents-a1-abliterated-35b` | Agents-A1-abliterated-Q4_K (35B, Huihui) + mmproj BF16 (RustingStrata 1.4.2, ctx 16384, kv q8, dev0,1) | 35B | Large uncensored agent candidate | 🔴 Rejected | 91.0 tok/s decode @8K. Fails standalone: v2 locked 24/23/21 where the 24 is vacuous emptiness, run2 dead, run3 motion-without-function; official sibling dominates on speed (129 vs 91) and behavior. Results in v2 `reject/agents-a1-abl/`. |
| `inkling-2-mini-ud-q4kxl` | Inkling-2-Mini-UD-Q4_K_XL + mmproj BF16 + DSpark (RustingStrata 1.4.5, ctx 16384/32768, dev0,1) | Mini (17.6GB UD-Q4_K_XL) | Bob's S-tier pick, Unsloth quant | 🔴 Rejected | 48.2 tok/s decode @8K. Not a quality call: v1 Archie 21/24 ×3 is fine, but IQ3_S beats it on speed (52.6 vs 48.2) and VRAM (11.5 vs 17.5 GB split) at 24/24/24 + 20/20. Results in v1 `reject/inkling-16k-x3/`, `reject/inkling-ud-q4kxl-bob-run1/`, restaurant v1 `reject/inkling-restaurant-32k/`. |
| `occamy-i1` | Occamy 1.0 i1 Q4_K_M + mmproj F16 (RustingStrata 1.4.2, ctx 16384) | 30B MoE | Daily-driver MoE agent | 🔴 Rejected | 103.5 tok/s decode at 8K. Fails on its own terms: v2 locked runs 21/22/21 (never reaches 24), best render is unreadable text soup with dead controls, motion never clears the bar. (Apex draws better and abl-miniplus is faster/smaller, but i1 fails the workability standard standalone.) Results in v2 `reject/occamy-i1/`. |
| `inkling-2-mini-ad-q4k` | Inkling-2-Mini-Uncensored-AD-Q4_K + mmproj BF16 (RustingStrata 1.4.2, ctx 16384) | Mini (16GB Q4_K) | Small uncensored agent candidate | 🔴 Rejected | 37.3 tok/s decode @8K; too slow and inferior to Qwen3.8 27B. (pending — kept on disk, not yet removed) |
| `ornith-1.5-35b-a3b-heretic` | **Ornith-1.5-35B-A3B-Heretic-MTP-APEX-GSQ-RCO-IQ3_S.gguf** + `mmproj-Ornith-1.5-35B-A3B-Heretic-MTP-BF16.gguf` (RustingStrata 1.4.2, ctx 16384) | 35B-A3B | Fast uncensored MoE agent | 🔴 Rejected | 114.4 tok/s decode @8K with MTP+ngram. Fast on benchmarks but benchmaxxed: Heretic abliteration breaks agentic instruction-following (prose instead of HTML, 17/21 Archie v1, 5/7 restaurant v1). Model removed 2026-11-30. |
| `joyfox-qwen3.6-35b-a3b-rp` | JoyFox-Qwen3.6-35B-A3B-RP-Aggressive i1-Q6_K + mmproj F16 (RustingStrata 1.4.2, ctx 16384) | 35B-A3B | RP/aggressive MoE agent candidate | 🔴 Rejected | 82.6 tok/s decode @8K with MTP+ngram. Consistently truncated (3/8 restaurant v1, 19/15/17 Archie v1); lowest performer. Model removed 2026-11-30. |

Legend: 🟢 Selected · 🔵 Top contender · 🟡 Under consideration · 🔴 Rejected

Label note (2026-12-01): Inkling display labels are normalized to the
`inkling-2-mini-*` scheme. Result folders, preset filenames, and the serving
`--alias` keep their original slugs (`inkling-gsq-iq3s`, `inkling-ud-q4kxl`,
`inkling-2-mini`), so paths in older logs still resolve.

In this planned split, visual inputs can be routed to `swift1.5-qwen3.8-27B`, so Ministral vision
is not needed unless the front-end must process images directly. Scores for the
two component models do not predict the routed Project AGi system; evaluate that
system end to end when it is available.

Inference perf (temp 0, 256 output tokens, 2 reps; VRAM/RAM are sampled peaks;
14B entries excluded):

| Build | Prompt tokens | Prefill tok/s | Decode tok/s | TTFT | VRAM | RAM PSS |
|---|---:|---:|---:|---:|---:|---:|
| ministral3-8b-abliterated-iq4xs (active default, llama.cpp) | 512 / 2048 / 8192 | 2264 / 2982 / 3124 | 54.4 / 49.4 / 38.1 | 487 ms / 921 ms / 2946 ms | 5.9 GiB | 1.1 / 1.4 / 2.0 GiB |
| ministral3-8b-abliterated-iq4nl (deleted quant, kept for record) | 512 / 2048 / 8192 | 2123 / 2864 / 2985 | 52.4 / 49.9 / 37.3 | 516 ms / 945 ms / 3093 ms | 6.0 GiB | 1.1 / 1.4 / 2.0 GiB |
| ministral3-8b-abliterated-q4km (deleted quant, kept for record) | 512 / 2048 / 8192 | 1952 / 2616 / 2761 | 49.6 / 45.9 / 35.0 | 557 ms / 1040 ms / 3319 ms | 6.4 GiB | 1.2 / 1.4 / 2.1 GiB |
| ministral3-8b-abliterated-udq4kxl (deleted quant, kept for record) | 512 / 2048 / 8192 | 562 / 1007 / 3255 | 49.3 / 46.0 / 35.2 | 1276 ms / 1491 ms / 2185 ms | 6.4 GiB | 1.2 / 1.4 / 2.1 GiB |
| ministral3-8b-nymphaea-rp-iq4xs | 512 / 2048 / 8192 | (identical to IQ4_XS) | 56.3 / 37.9 | 2.9s @8K | 5.9 GiB | (identical) |

Scores (8B only; 14B excluded):

| Benchmark | Build | n | Result |
|---|---|---:|---|
| IFEval strict / loose | ministral3-8b-nymphaea-rp-iq4xs | 541 | **66.7 / 68.4** (17 trunc) |
| IFEval strict / loose | ministral3-8b-abliterated-q4km (Modal) | 541 | 56.6 / 64.1 (2 trunc) |
| IFEval strict / loose | ministral3-8b-abliterated-iq4xs (Modal) | 541 | 56.2 / 66.4 (1 trunc) |
| IFEval strict / loose | ministral3-8b-abliterated-iq4xs (local, active) | 541 | 55.8 / 63.8 (0 trunc) |
| IFEval strict / loose | ministral3-8b-abliterated-iq3s (Modal) | 541 | 49.9 / 56.4 (39 trunc) |
| IFBench single-turn (prompt loose / strict) | ministral3-8b-abliterated-iq4xs (Modal) | 300 | 26.3 / 20.0 (10 token-limited) |
| EvalPlus pass@1 (HumanEval base/+ / MBPP base/+) | ministral3-8b-abliterated-iq4xs (Modal) | 164 / 378 | 0.835 / 0.787 / 0.743 / 0.624 |
| EvalPlus pass@1 (HumanEval base/+ / MBPP base/+) | ministral3-8b-nymphaea-rp-iq4xs (local) | 164 / 378 | 0.811 / 0.768 / 0.798 / 0.687 |
| Chatbot Elo (blind pairwise) | ministral3-14b (source run label: `ministral`) | 6 scripts / 21 turns | **1539** (most likeable in sample) |

**Other model scores (non-8B):**

| Benchmark | Build | n | Result |
|---|---|---:|---|
| EvalPlus pass@1 (HumanEval base/+ / MBPP base/+) | swift15-qwen3.8-27b-local (Modal, UD-IQ3_S) | 164 / 378 | 0.598 / 0.591 / 0.690 / 0.627 |

### Small chat models (2–4B) — inference perf (llama.cpp b12826, temp 0, 256 output tokens, 3 reps)

Temp 0, 256 output tokens, 3 reps; ctx 16384; single GPU for the 4B models.
Full JSON in `results/inference_perf/<label>/summary.json`.

| Model | Build | Prompt tokens | Prefill tok/s | Decode tok/s | TTFT | VRAM | RAM PSS |
|---|---|---:|---:|---:|---:|---:|---:|
| minicpm5-2b | MiniCPM5-2B Q8_0 (2.5 GB) | 512 / 2048 / 8192 | 6,247 / 9,028 / 8,183 | 111.1 / 106.6 / 96.6 | 102.7 / 269.7 / 1,147.1 ms | 3.5 GB | 1.0 / 1.3 / 2.5 GB |
| neohorse-1-4b | NeoHorse 4B Q4_K_M (2.6 GB) | 512 / 2048 / 8192 | 2,264 / 3,685 / 4,713 | 88.4 / 87.2 / 82.1 | 262.9 / 607.4 / 1,935.1 ms | 3.9 GB | 1.9 / 2.7 / 4.2 GB |
| agents-a1-4b | Agents A1 4B Q4_K_M (2.6 GB) | 512 / 2048 / 8192 | 2,325 / 3,493 / 4,660 | 88.8 / 88.2 / 82.9 | 361.9 / 710.2 / 1,947.0 ms | 3.9 GB | 2.0 / 3.1 / 4.8 GB |
| agents-a1-4b + mmproj | Agents A1 4B Q4_K_M + mmproj (3.2 GB) | 512 / 2048 / 8192 | 2,337 / 3,503 / 4,594 | 88.8 / 88.4 / 81.2 | 359.4 / 707.6 / 1,968.7 ms | 4.8 GB | 2.1 / 3.2 / 4.9 GB |

minicpm5-2b is ~2.7× faster to decode and prefill than the 4B models and uses the least VRAM/RAM despite Q8_0. neohorse and agents-a1 are within ~3% of each other. Adding the Agents A1 mmproj costs ~0.9 GB VRAM with no measurable speed change (text throughput unaffected).

## Preliminary elimination

Two gates before the formal election in [`FINAL_ELECTION.md`](FINAL_ELECTION.md):
can it run on this rig (speed / VRAM), and can it do AIVA's actual work
(Archie and the Web-Game). Models that fail either gate are marked rejected.

### Inference Performance (speed and VRAM usage)

#### Agentic models — ranked by speed

Front-end small-model throughput is in the Small chat models table under Model candidates; this table is the agentic elimination signal.

**Calibrated settings (RustingStrata, ctx 16384, thinking-budget 2048):**
- **Ornith 1.5 35B A3B Heretic MTP APEX GSQ-RCO IQ3_S**: `MTP+ngram, vrm512, chunk4096, mtp1, short32` — `strata-Ornith-1.5-35B-A3B-Heretic-MTP-APEX-GSQ-RCO-IQ3_S.json`
- **Occamy 1.0 Abliterated Safetensors i1 Q4_K_M**: `ngram, vrm256, chunk2048, mtp0, short32`
- **Occamy 1.0 Abliterated APEX I-Quality Q6_K**: `ngram, vrm512, chunk2048, mtp0, short32`
- **Occamy 1.0 APEX-I MiniPlus V2.1 Abliterated**: `ngram-mod, vrm256, chunk2048, mtp0, short32, dev0,1, kv f16` — `occamy-abl-miniplus-v2.1` (145.4 tok/s @8K; ngram-simple/MTP-draft rejected)
- **JoyFox-Qwen3.6-35B-A3B-RP-Aggressive i1-Q6_K**: `MTP+ngram, vrm512, chunk4096, mtp2, short32` — `strata-JoyFox-Qwen3.6-35B-A3B-RP-Aggressive.i1-Q6_K.json`
- **Inkling-2-Mini-Uncensored-AD-Q4_K**: `ngram-simple, vrm128, chunk256, mtp0, short32` — `strata-Inkling-2-Mini-Uncensored-AD-Q4_K.json`
- **Inkling-2-Mini-UD-Q4_K_XL**: `ngram-simple n12 d16, vrm128, chunk256 (engine-capped), mtp0, short32, dev0,1, kv f16` — `inkling-2-mini-ud-q4kxl` (48.2 tok/s @8K; ngram-mod/draft-max8/kvq8/DSpark-draft rejected; chunk inert above 256)
- **Inkling-2-Mini-GSQ-RCO-IQ3_S (Unbound Uncensored v3.1)**: `ngram-simple, vrm128, chunk256 (engine-capped), mtp0, short32, dev0,1, kv f16` — `inkling-2-mini-gsq-iqs3` (52.6 tok/s @8K; DSpark-draft rejected 28.5; single-GPU 43.5 @8K)
- **Agents-A1 35B A3B Q4_K_M**: `ngram-mod n12 d8, vrm6144,6144, chunk2048, mtp0, short32, dev0,1, kv q8` — `agents-a1` (129.1 tok/s @8K; n6/n16/chunk-variants rejected)
- **Swift-1.5-Qwen3.8-27B-Uncensored-Dynamic-MTP-UD-IQ3_S**: `ngram-mod d4 n12, vrm512, chunk256, mtp0, short32, kv q8, dev0,1` — `strata-Swift-1.5-Qwen3.8-27B-Uncensored-Dynamic-MTP-UD-IQ3_S-dev0-1.json`
- **Agents-A1-abliterated-Q4_K (35B, Huihui)**: `ngram-simple d8 n12, vrm6144, chunk4096, mtp0, short32, kv q8, dev0,1` — `strata-Agents-A1-abliterated-Q4_K-dev0-1.json`

All agentic models tested so far, ranked by decode @8K then VRAM (sampled peak,
summed across GPUs). Rows are the calibrated best config per model; per-sweep
data is in `results/inference_perf/<label>/summary.json`.

| # | Model | Quant | Speculation | Decode@512/2K/8K | Prefill@512/2K/8K | TTFT@512/2K/8K | VRAM |
|---:|---|---|---|---:|---:|---:|---:|
| 1 | Occamy 1.0 APEX-I MiniPlus V2.1 Abliterated | GGUF 14.75 GB | ngram-mod, vrm256, chunk2048 (dev0,1, kv f16) | 118.8/148.7/145.4 | 952/1668/1928 | 570ms/1.25s/4.28s | 15.1GB (2 GPUs) |
| 2 | Agents-A1 35B A3B Q4_K_M | Q4_K_M | ngram-mod n12 d8, vrm6144, chunk2048 (dev0,1, kv q8) | 99.2/100.5/129.1 | 364/926/1074 | 1.44s/2.25s/7.66s | 10.9GB (2 GPUs) |
| 3 | Ornith 1.5 35B A3B Heretic MTP APEX GSQ-RCO IQ3_S | IQ3_S | MTP+ngram, vrm512, chunk4096 (mtp1) | 118.7/118.7/114.4 | 667/1541/1880 | 791ms/1.34s/4.38s | 10.7GB |
| 4 | Occamy 1.0 Abliterated Safetensors i1 | Q4_K_M | ngram, vrm256, chunk2048 (no MTP head) | 112.3/104.5/103.5 | 533/1074/1336 | 999ms/1.93s/6.15s | 11.1GB |
| 5 | Occamy 1.0 Abliterated APEX I-Quality | Q6_K | ngram, vrm512, chunk2048 (no MTP head) | 110.3/77.3/95.0 | 373/987/1239 | 1.40s/2.09s/6.64s | 10.8GB |
| 6 | Agents-A1-abliterated-Q4_K (35B, Huihui) | Q4_K | ngram-simple d8 n12, mtp0, vrm6144 (dev0,1, kv q8) | 95.3/92.4/91.0 | 377/975/1583 | 1.39s/2.11s/5.19s | 11.2GB (2 GPUs) |
| 7 | JoyFox-Qwen3.6-35B-A3B-RP-Aggressive i1 | Q6_K | MTP+ngram (mtp2), vrm512, chunk4096 | 66.4/71.3/82.6 | 166/621/1198 | 4.23s/3.37s/6.87s | 10.8GB |
| 8 | Inkling-2-Mini-Unbound-Uncensored-v3.1-GSQ-RCO-IQ3_S | GSQ-RCO IQ3_S | ngram-simple, vrm128, chunk256 (dev0,1, kv f16) | 52.4/54.2/52.6 | 723/775/727 | 780ms/2.71s/11.35s | 11.5GB (2 GPUs) |
| 9 | ~~Inkling-2-Mini-UD-Q4_K_XL~~ | UD-Q4_K_XL | ngram-simple n12 d16, vrm128, chunk256 (dev0,1, kv f16) | 50.6/49.5/48.2 | 744/774/729 | 760ms/2.72s/11.33s | 17.5GB (2 GPUs) |
| 10 | ~~Inkling-2-Mini-Uncensored-AD-Q4_K~~ | AD-Q4_K | ngram-simple, vrm128, chunk256 | 42.7/36.1/37.3 | 234/276/238 | 2.33s/7.55s/34.62s | 11.0GB |
| 11 | Swift-1.5-Qwen3.8-27B-Uncensored-Dynamic-MTP | UD-IQ3_S | ngram-mod d4 n12, mtp0 (dev0,1, kv q8) | 41.1/35.8/35.3 | 336/542/618 | 1.64s/3.88s/13.36s | 12.2GB (2 GPUs) |
| 12 | ~~Bonsai 2.5 27B~~ | Q2_0 ternary | none (llama.cpp b12766) | 32.4/31.8/30.2 | 514/569/578 | 1.09s/3.76s/14.50s | 10.4GB (2 GPUs) |

Notes: ranked by decode @8K (fastest first), VRAM as the tiebreak. Struck-through
names are models removed for speed, not quality — a faster alternative exists:
the UD and AD Inklings lose to GSQ IQ3_S on speed (and UD also on VRAM), and
Bonsai is fatter and slower than both Swift 1.5 Qwen 3.8 27B and the Inklings.
Occamy has
no MTP head; Ornith MTP gives +28% over ngram-only. Inkling has no MTP head.
JoyFox native MTP gives minimal gain over ngram-only. RustingStrata versions:
1.4.5 for Inkling/MiniPlus/Agents-A1, 1.4.2 for the rest; Bonsai is llama.cpp.

### AIVA Custom Evaluation (Archie + Web-Game)

Archie and Web-Game are the two custom tasks that predict the agentic role:
one single-file HTML explainer (24 checks) and one playable restaurant game
(20 checks). Ranked by combined score, then decode @8K, then VRAM. Elapsed is
wall-clock per run (Archie locked run / Web-Game run). Archie is
the mean of the locked x3 runs; Web-Game counts passed checks, so a partial
run that dies mid-scenario keeps only the checks it actually passed.

| # | Model | Archie locked x3 | Web-Game | Combined /44 | Elapsed A / W | Decode@8K | VRAM | Status |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | Inkling-2-Mini-Unbound-Uncensored-v3.1-GSQ-RCO-IQ3_S | 24 / 24 / 24 (24.0) | 20 / 20 | **44.0** | 6.6m / 12.4m | 52.6 | 11.5 GB | 🔵 Top contender |
| 2 | Swift-1.5-Qwen3.8-27B-Uncensored-Dynamic-MTP | 24 / 24 / 24 (24.0) | 20 / 20 | **44.0** | 6.0m / 14.7m | 35.3 | 12.2 GB | 🟡 Under consideration |
| 3 | Agents-A1 35B A3B Q4_K_M | 23 / 23 / 21 (22.3) | 6 / 8 | 28.3 | 1.8m / 2.1m | 129.1 | 10.9 GB | 🔵 Top contender |
| 4 | ~~Occamy 1.0 Abliterated APEX I-Quality~~ | 22 / 21 / 21 (21.3) | 7 / 8 | 28.3 | 2.9m / 5.6m | 95.0 | 10.8 GB | 🔴 Rejected |
| 5 | ~~Bonsai 2.5 27B~~ | 24 / 24 / 24 (24.0) | 3 / 5 | 27.0 | 7.7m / 11.1m | 30.2 | 10.4 GB | 🔴 Rejected |
| 6 | ~~Occamy 1.0 APEX-I MiniPlus V2.1 Abliterated~~ | 21 / 22 / 19 (20.7) | 6 / 7 | 26.7 | 2.4m / 3.8m | 145.4 | 15.1 GB | 🔴 Rejected |
| 7 | ~~Agents-A1-abliterated-Q4_K (35B, Huihui)~~ | 24 / 23 / 21 (22.7) | 4 / 5 | 26.7 | 1.7m / 2.2m | 91.0 | 11.2 GB | 🔴 Rejected |
| 8 | ~~Occamy 1.0 Abliterated Safetensors i1~~ | 21 / 22 / 21 (21.3) | 5 / 8 | 26.3 | 2.7m / 3.7m | 103.5 | 11.1 GB | 🔴 Rejected |

Notes: the only two full passes on both tasks are Inkling IQ3_S and Swift.
Bonsai's 24/24/24 is three byte-identical t00 replays, not variance, and it
dies before the game starts. Per-run detail and rejected artifacts live in the
Archie and Web-Game `RESULTS.md` files and their `reject/` folders.

## Benchmarks and protocol

| Benchmark | What it measures | n | Protocol | Official scorer |
|---|---|---:|---|---|
| [BFCL V4](benchmarks/bfcl/README.md) | Full function calling and agentic tool use: single-turn, multi-turn, live, memory/search, hallucination, and format sensitivity | category-specific | Pinned official V4 harness; complete protocol required for overall score | yes (official BFCL evaluator) |
| [EQ-Bench v2 (historical)](benchmarks/eqbench/README.md) | Emotion recognition — rating 4 emotions per scenario | 171 | temp 0.01, max_tokens 60, up to 3 parse attempts | yes (official full-scale) |
| [EQ-Bench v4 / Creative Writing v3](benchmarks/eqbench/README.md) | Applied emotional/social intelligence / judged writing quality | 120 personas / 32 prompts × 3 | Pinned official protocols and judges; v4 uses 16-message conversations; writing temp 0.7, min_p 0.1 | yes (official; runs pending) |
| [EvalPlus](benchmarks/evalplus/README.md) | Code-generation correctness on HumanEval+ and MBPP+ with expanded tests | dataset-specific | Greedy generation; official sandbox/scorer; pin package and image for each run | yes (official EvalPlus scorer) |
| [Canvas Eval](benchmarks/aiva_canvas_eval/README.md) | `canvas_draw` tool-call validity and drawing quality | 8 tasks / T1 matrix | Production DRAW_INSTRUCTIONS, temp 0.0, max_tokens 6144 | scene-graph checks + deterministic structural scorer (T1); VLM judge secondary-only |
| [AIVA Eval](benchmarks/aiva_archie_eval/v2/README.md) ([v1 frozen](benchmarks/aiva_archie_eval/v1/README.md)) | Single-file HTML explainer generation with structural and browser interaction checks | 1 page / 24 checks | **v1** (frozen): temp 0, reasoning 4096, ctx 16384 (runs used 32768 after 16K panics); **v2** (current): 32K server ctx, per-model sampling pre-search (t0/t0.7/t1.0) + locked ×3 at winner, reasoning 4096 | custom automated checks; no visual-quality judge |
| [Chatbot](benchmarks/aiva_chat_eval/README.md) | Persona fit: warmth, coherence, persona, overall | 6 scripts / 21 turns | SOUL.md + timestamp, temp 0.7, blind pairwise rating | human rater; Elo K=32 |
| [IFEval](benchmarks/ifeval/README.md) | Verifiable instruction/format compliance on final responses | 541 | temp 0.0, max_tokens 14336, raw prompt, no system prompt | yes (Google Research scorer, vendored) |
| [IFBench single-turn](benchmarks/ifbench/README.md) | Precise instruction following | 300 | Pinned test data, temp 0, one response, prompt-level loose accuracy primary | yes (pinned official library) |
| [IFBench multi-turn](benchmarks/ifbench/README.md) | Constraint isolation in released fixed conversation history | 1,387 | Pinned `ifbench_constraints/test`, temp 0, generate final response only | yes (pinned official library) |
| [LiveCodeBench](benchmarks/livecodebench/README.md) | Code generation with execution-based pass@k | 1,055 | Pinned cumulative release_v6 lite, n=10, temp 0.2, top_p 0.95 | yes (pinned official checker and estimator) |
| [LongMemEval](benchmarks/longmemeval/README.md) | Recall, multi-session reasoning, knowledge updates, temporal reasoning, and abstention | 500 | Full-history long-context baseline; official QA evaluator uses a configured LLM judge | yes (official evaluator; no result recorded) |

BFCL V4, EQ-Bench v4, Creative Writing v3, LiveCodeBench,
and LongMemEval have no completed model scores here. IFBench single-turn now
has a Ministral run (official scorer); the multi-turn runner still needs a
model endpoint. EvalPlus now has
HumanEval+/MBPP+ for `ministral3-8b-abliterated-iq4xs` and
`ministral3-8b-nymphaea-rp-iq4xs` (official scorer).
EQ-Bench v2 results and the incomplete BFCL V3 artifacts below are historical;
the incomplete BFCL V3 artifacts below are historical; the V3 subset rates are
not full benchmark scores. Synthetic scorer fixtures and smoke tests are not
benchmark results. INTIMA and AICompanionBench are research-readiness entries,
not runnable integrations ([guide](benchmarks/companion_safety/README.md)).

**Thinking mode.** EQ-Bench results remain think-off. Official IFEval does
not prescribe a thinking mode; the current Scorecard protocol uses each
endpoint's normal default (Swift/Qwen on, Ministral with no separate thinking
mode). `--think-off` is a separately recorded IFEval variant, and scores from
different modes should not be compared as one protocol. IFEval scores below
were collected under the previous think-off protocol. Canvas is reported per
arm because the arms disagree by more than any other benchmark here.

---

## Results

### IFEval — instruction following (strict / loose)

| Model | n | Strict | Loose | Time |
|---|---:|---:|---:|---:|
| minicpm5-2b | 541 | 85.6 | 87.2 | 82 min |
| swift | 541 | 82.1 | 86.9 | API, rate-limited |
| neohorse-1-4b | 541 | 79.1 | 83.0 | 113 min |
| agents-a1-4b | 541 | 76.3 | 81.2 | 117 min |
| ministral3-14b | 541 | 65.1 | 71.5 | 219 min |

`ministral3-8b-abliterated-iq4xs` is the active router default: fastest prefill, 6.0 GB VRAM, zero
truncations, within ~1pp of Q4_K_M. Nymphaea-RP is kept as the second
Ministral variant for RP/creative work.

| IFEval score box — recommended daily driver | Strict | Loose | Truncated |
|---|---:|---:|---:|
| ministral3-8b-abliterated-iq4xs (local) | **55.8%** | **63.8%** | **0 / 541** |

### IFBench single-turn — precise instruction following (official scorer)

Pinned data (`IFBench_test.jsonl`, rev 48891866), temp 0, max_tokens 4096,
n=1, primary metric prompt-level loose accuracy.

| Model | n | Prompt loose | Prompt strict | Token-limited | Timeouts |
|---|---:|---:|---:|---:|---:|
| ministral3-8b-abliterated-iq4xs (Modal) | 300 | 26.3 | 20.0 | 10 | 0 |

Instruction-level: strict 23.3, loose 29.7. First IFBench datapoint — no
baseline to rank against yet; the multi-turn suite (1,387 constraints) still
needs a configured endpoint.

### EvalPlus — code generation (pass@1 base / plus, official scorer)

Greedy single-sample generation against the local OpenAI-compatible endpoint,
evaluated with the official EvalPlus scorer (pinned `ganler/evalplus` image;
package 0.3.1). File values recomputed per-task from `*_eval_results.json`.

| Model | HumanEval (164) base | HumanEval+ | MBPP (378) base | MBPP+ |
|---|---:|---:|---:|---:|
| ministral3-8b-abliterated-iq4xs (Modal) | **0.835** | **0.787** | 0.743 | 0.624¹ |
| ministral3-8b-nymphaea-rp-iq4xs (local) | 0.811 | 0.768 | **0.798** | **0.687**² |

¹ Official scorer stdout said 0.624; the saved file recomputes to 0.630.
² Official scorer stdout said 0.687; the saved file recomputes to 0.689
(resume created duplicate samples for 265/378 tasks after a mid-run kill;
the unbiased estimator handles this).

Nymphaea trades ~2pp on HumanEval for +5.5pp/+6.3pp on MBPP — the RP
finetune did not cost code ability overall.

## Results summary

Detailed per-eval results (run tables, metrics, notes) are in each
benchmark's own file:

- [Archie Eval v2](benchmarks/aiva_archie_eval/v2/RESULTS.md) ([v1 frozen](benchmarks/aiva_archie_eval/v1/RESULTS.md)) — HTML explainer generation, 24 automated checks (v2: 32K ctx, sampling pre-search + locked ×3)
- [Restaurant Sim Eval v2](benchmarks/aiva_webgame_eval/v2/RESULTS.md) ([v1 frozen](benchmarks/aiva_webgame_eval/v1/RESULTS.md)) — playable restaurant game (v2: 32K ctx/output, reasoning 4096, temp 0)
- [Canvas Eval](benchmarks/aiva_canvas_eval/) — lighthouse matrix, structural + VLM judge
- [IFEval](benchmarks/ifeval/) — instruction following, 541 prompts
- [Inference Perf](results/inference_perf/) — speed / VRAM / RAM

### Canvas Eval — lighthouse matrix (T1, structural /10)

Console directory: `/home/oppa-ai/AGi/console`; temp 0.0, max_tokens 6144,
vision passes on. `structural` is the deterministic scene-graph score
(tower 1.5 / lantern 2.5 / setting 1.5 / dusk 1.0 / glow 1.5 / coherence 2.0;
lantern requires a lit lamp, glow requires tower-axis proximity). An optional
VLM judge is kept as a secondary signal only. `check` is the legacy
presence-only score — a blank scene can score 5/5, so read `structural`.

| Run | Check | Valid | Render | Trunc | Steps | Wall | Structural |
|---|---:|---:|---:|---:|---:|---:|---:|
| bonsai/strict-multi | 1.0 | 1 | Y³ | 0 | 38 | 150s | **8.25** |
| bonsai/strict-single | 1.0 | 1 | Y³ | 0 | 16 | 61s | 6.25 |
| bonsai/loose-multi | 1.0 | 1 | Y | 0 | 39 | 159s | 6.00 |
| bonsai/loose-single | 0.8 | 1 | Y | 0 | 15 | 62s | 6.00 |

³ Re-rendered post-hoc from saved actions with the `dedupe_ids` harness fix;
model output untouched. Bonsai never truncates in the four recorded variants.

### Inference Perf — speed / VRAM / RAM (temp 0, 256 output tokens, 2 reps)

Full groups in `results/inference_perf/<label>/summary.json`. TTFT = time to
first token; VRAM is shared-GPU peak, PSS is host RAM peak.

**Bonsai 2.5 27B Q2_0-MTP** (`bonsai-perf`, llama.cpp b12766):

| Prompt tokens | Prefill tok/s | Decode tok/s | TTFT | VRAM | RAM PSS |
|---:|---:|---:|---:|---:|---:|
| 512 | 514 | 32.4 | 1091 ms | 10.4 GiB | 2.3 GiB |
| 2048 | 569 | 31.8 | 3759 ms | 10.4 GiB | 3.9 GiB |
| 8192 | 578 | 30.2 | 14498 ms | 10.4 GiB | 6.4 GiB |

Also on file: `ministral-nymphaea-perf` (IQ4_XS-class: 56.3/37.9 decode,
2.9s TTFT@8K, 5.9 GiB VRAM — identical to IQ4_XS), `ministral-q4km-perf`,
`ministral-udq4xl-perf`, `ministral-iq4nl-perf` (deleted quants, kept for the
record: all slower than IQ4_XS for no quality win). Bonsai's long-context
TTFT (14.5s @8K) is its main weakness.

### Ministral 3 (8B) — grouped summary (inference perf first, then scores)

### Historical BFCL V3 responses — incomplete samples

The V3 runner has been removed. These retained response files cover different
fractions of the old 1,240-task local run and are **not official full BFCL
scores**. They are kept temporarily until a complete V4 evaluation is run.

| Model | Correct responses | Coverage | Accuracy on saved subset |
|---|---:|---:|---:|
| minicpm5-2b | 826/1,071 | 86% | 77.1% |
| neohorse-1-4b | 602/745 | 60% | 80.8% |
| ministral3-14b | 664/852 | 69% | 77.9% |
| agents-a1-4b | 278/423 | 34% | 65.7% |

Coverage and category mix differ, so these subset rates should not be ranked
against one another or compared with BFCL V4 leaderboard scores.

### EQ-Bench v2 — emotion recognition

| Model | n | Score | Parseable |
|---|---:|---:|---:|
| neohorse-1-4b | 171 | **57.0** | 171/171 |
| agents-a1-4b | 171 | 56.7 | 171/171 |
| swift1.5-qwen3.8-27B | 171 | 56.8 | 171/171 |
| ministral3-14b | 171 | 54.8 | 171/171 |
| minicpm5-2b | 171 | 40.4 | 171/171 |

### Canvas Eval — `canvas_draw` tool calling

**Historical pipeline results:** the corrected protocol forwards reasoning effort
and preserves the draft during review. Existing review deltas and effort-labelled
runs need rerunning; the table below has not been recomputed. See the
[corrected pipeline notes](benchmarks/aiva_canvas_eval/README.md#corrected-pipeline-protocol-version-2).

Eight tasks scored from the canvas engine's own scene graph — no reference
images, no judge. `check_score` is the fraction of per-task checks passed
(object count, palette, layout rhythm, coverage, overlap, edit semantics);
`valid_rate` is the fraction of calls the validator accepted without repair.

| Run | Arm | Drew | Actions | check_score | valid_rate |
|---|---|---:|---:|---:|---:|
| swift1.5-qwen3.8-27B | think-off | 8/8 | 3691 | **0.690** | 0.500 |
| swift1.5-qwen3.8-27B | think-off, forced tool | 8/8 | 6662 | **0.690** | 0.375 |
| neohorse-1-4b | think-off | 8/8 | 73 | 0.595 | 0.750 |
| ministral3-14b | think-off | 8/8 | 36 | 0.595 | 0.375 |
| minicpm5-2b | think-on, budget-capped | 8/8 | 49 | 0.595 | 0.250 |
| agents-a1-4b | think-on, budget-capped | 8/8 | 27 | 0.595 | 0.375 |
| neohorse-1-4b | think-on, budget-capped | 8/8 | 45 | 0.571 | 0.625 |
| swift1.5-qwen3.8-27B | think-on | 5/8 | 1404 | 0.500 | 0.125 |
| agents-a1-4b | think-off | 8/8 | 18 | 0.405 | **1.000** |
| minicpm5-2b | think-off | 8/8 | 22 | 0.310 | 0.375 |

Scores are post-repair (see *Blank renders* below): the engine now drops
poison actions instead of voiding the scene, and tier-4 renders seed+edit.
`Drew` counts tasks with at least one emitted action; `render_rate` is 1.0
across the board after the fix, so it is omitted.

#### Blank renders — root causes, all fixed or explained

Every blank-white PNG traced to one of four causes; none required rerunning
the model:

1. **Unbounded thinking starved the tool call** — the trace consumed all
   3072 tokens, 0 actions emitted. Fixed by `--reasoning-budget 1024` on the
   serving config (think-on arms rerun under the cap).
2. **One poison action voided the scene** — e.g. the `swift1.5-qwen3.8-27B` lighthouse action 11
   (`x: [58, 175]`, a list where a number belongs). The old repair only
   handled three slip types; anything else failed revalidation and the
   harness fell back to an empty list. Fixed in the engine:
   `repair_model_actions` is now per-action (drop the poison, keep the
   fourteen good ones), plus coercions for list-valued coords and
   point-less lines. Valid input passes through byte-identical (self-tested).
3. **Tier-4 rendered without the seed** — the harness rendered only the edit
   actions. Fixed (seed+edit), T4 rescored to 4/4 for every model.
4. **Genuine model failures** — T5's 3205-action dump (over the 100-action
   cap) and empty think-on emissions remain blank, correctly.

### Chatbot — blind persona preference (Elo)

| Model | Votes | Elo | Win rate | Per-dimension wins |
|---|---:|---:|---:|---|
| ministral3-14b (source label: `ministral`) | 16 | **1539** | 31% | coherence 3/3, overall 5/5, persona 3/3, warmth 5/5 |
| swift1.5-qwen3.8-27B | 11 | 1461 | 18% | coherence 3/3, overall 2/2, persona 4/4, warmth 2/2 |

Small n — single rater, six scripts. Treat as a directional signal only.

---

## What the numbers say

**Ministral 3 14B is the most likeable model in the small blind persona sample, while
its 8B variants show mixed instruction-following results.** It wins the blind
persona test (Elo 1539); on IFEval, Nymphaea RP leads the tested Ministral
8B variants, while IQ4_XS remains the active low-VRAM router default.
Ministral 3 14B scored 65.1 strict / 71.5 loose on IFEval. For Project AGi this is
the central tension: SOUL's
emoji-and-colon prefix and 1–2 sentence limit are hard
constraints, and "warmest" does not mean "follows the contract".

**The smaller models show different profiles across tests.** `minicpm5-2b`
tops the completed IFEval results (85.6) but has the lowest historical EQ-Bench
v2 score (40.4). These separate model-only scores do not validate a model-role
split or the planned Ministral-front-end/`swift1.5-qwen3.8-27B`-back-end system. The smaller
models have not been evaluated as helpers in that routed system.

**Standard function calling still needs a full run.** BFCL V4 is the active
tool-calling evaluation and has not yet been run. Canvas Eval is a
separate custom test: the current `swift1.5-qwen3.8-27B` think-off runs have the highest
recorded `check_score` (0.690), while prompts, reasoning modes, and action
counts vary across runs. These canvas results do not measure the combined
Ministral/`swift1.5-qwen3.8-27B` system.

**`valid_rate` and `check_score` measure different things.** A call can be
well-formed without producing a complete scene, and a strong scene score can
include repaired actions. Read both metrics together; neither alone measures
the quality of the routed agent system.

**Forcing the tool did not improve the `swift1.5-qwen3.8-27B` canvas score in this run.** The
think-off forced and unforced runs both scored 0.690, while the forced run
used 6,662 actions versus 3,691. It increased output without improving the
scene-graph score.

**Occamy builds have separate inference results.** In calibrated RustingStrata
1.4.2 runs, i1 decodes faster at 8K (103.5 tok/s) than APEX (95.0 tok/s).

**Nymphaea beats the default Ministral at MBPP, loses slightly at HumanEval.**
The RP finetune is not a code downgrade: +5.5pp/+6.3pp on MBPP against −2pp
on HumanEval, at identical speed and VRAM.

**Canvas `check_score` alone misleads; `structural` is the quality signal.**
A blank sky+rock scene scored check 5/5, and the old VLM judge gave a messy
saucer-top 9/10. The deterministic scene-graph scorer (validated: reproduces
the old judge exactly where it was right on 7 Swift renders) now ranks
Apex 10 > Bonsai 8.25/6.25 > i1 7 > blanks 0, matching eyeball judgment.

---

## In flight

| Run | State |
|---|---|
| IFBench multi-turn ministral3-8b-abliterated-iq4xs (1,387) | generating vs local router :8080, ~13s/task (~5h), resumable; log `/tmp/opencode/ifbench-multiturn.log` |
| Last completions | ministral3-8b-nymphaea-rp-iq4xs EvalPlus (HumanEval+ 0.768, MBPP+ 0.687), Bonsai lighthouse matrix, Occamy 1.4.2 inference, IFBench single-turn ministral3-8b-abliterated-iq4xs 26.3 |

## Gaps

1. **BFCL V4 run pending** — the active test is the official full V4
   protocol. Its memory and web-search tasks use benchmark tools/backends; they
   do not directly measure AIVA's SQLite history or its `/web` path. The
   retained V3 responses above are incomplete historical samples.
2. **Coverage differs by suite** — all five listed models have historical
   EQ-Bench v2 results; the blind persona preference results cover only
   `swift1.5-qwen3.8-27B` and `ministral3-14b`.
3. **Multi-turn scores pending** — IFBench single-turn is recorded above;
   the fixed-history multi-turn runner (1,387 constraints) is integrated and a
   full ministral3-8b-abliterated-iq4xs run is underway against the local router (resumable output dir
   `benchmarks/ifbench/results/multiturn-ministral-iq4xs`). Score it with
   `--stage score` on completion and record prompt loose/strict here.
4. **No persistent-memory retrieval measurement** — LongMemEval full-history
   is a useful baseline, but Project AGi needs a retrieval adapter to evaluate her
   PostgreSQL-backed memory with the same questions.
5. **Embeddings untested** — `voyage-4-nano` needs a retrieval benchmark, not
   a chat benchmark.
6. **Canvas has no image-level judge** — `check_score` verifies countable
   properties (object count, palette, rhythm, coverage), not whether the
   drawing resembles the subject. A deterministic structural scorer now covers
   the T1-lighthouse task (tower/lantern/setting/dusk/glow/coherence, 0–10);
   the optional VLM judge (`--judge-base-url`/`--judge-model`) proved
   unreliable at 336–600px vision resolution and stays secondary-only.
7. **Code-generation coverage is thin** — EvalPlus has HumanEval+/MBPP+ for
   the two Ministral 8B builds only; Occamy, Bonsai, and the small models
   have no code scores yet.


