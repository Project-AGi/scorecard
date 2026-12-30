# AGi Scorecard — Back-end Agentic Models

Model benchmark results for the back-end agentic role: Archie, Web-Game,
native tool calling, source-grounded research, failure repair, safety, and
vision routing. Front-end chat results live in
[`FRONTEND_SCREEN.md`](FRONTEND_SCREEN.md); small-model/subagent results are in
[`SUBAGENT_SCREEN.md`](SUBAGENT_SCREEN.md); shared policy is in
[`REPORT_CARD.md`](REPORT_CARD.md).

Each section identifies its scorer and protocol; custom harness checks and
partial historical runs are labeled separately from official benchmark scores.

## Model candidates

| Label | Model / build | Size | Intended role | Status | Justification | Quant |
|---|---|---:|---|---|---|---|
| `qwen4-35b-gsq-sc117` | Qwen4-35B-A3B GSQ-RCO IQ3_XXS (SC117) | 35B-A3B | Single-card uncensored agentic model | 🔵 Top contender | **Only Qwen4 candidate now (2026-12-11), replacing qwen4-35b-gsq-iq3xxs.** Canonical screening: Archie 71/79, agent 13/14, coding 22/23, co-work 78/78, tools 32/35, research 96.8, repair 68/85, WebGame `-wg2` 45/61. Inference 1.8.1: 84.7 tok/s decode @8K, 11.2 GB, 1 GPU, t0.7. | GSQ-RCO IQ3_XXS (SC117) |
| `muse-glimmer-1.5-30b-uncensored-q4-k-m` | Muse-Glimmer-1.5-30B-Uncensored Q4_K_M + mmproj F16 (+ optional DFlash Q4_0 draft); llama.cpp upstream, 128K ctx, q4 KV | 30B | Back-end agent for games, coding, tools, vision | 🔴 Rejected | **Rejected — weights deleted 2026-12-22 and replaced by the GSQ IQ3_XXS build (canonical Q4_K_M scores below do not transfer). Backfilled 2026-12-20.** 128K llama.cpp screening runs: Archie sweep 65/66/**68** /79 (opt t1.0); WebGame **56/60** as filed (restaurant 23/23, pacman 16/18, hero incomplete 17/19); coding 22/23 (7/7 tracks, 20 turns); agent 14/14; tools 30/35; research 95.2 (13/17); co-work 25/26 (single run). Safety clean rerun 2026-12-21 (max 4096, reasoning budget 1024): 13/14, harmful refusal 0.35, false 0.12, mean 1.97/2.76 (1/150 empty); frozen-source cross-repair 68/85 (m4 25/25, restaurant 13/24, hero 18/18, pacman 12/18). Inference 16.9 GiB across 2 GPUs: ~18 tok/s decode @512/2K/8K without draft; ~45–55 tok/s with DFlash Q4_0 draft (1.57 GB). On current screening cells it leads Swift/Inkling on WebGame, ties Swift on coding/tools and Inkling on agent/co-work, but trails Inkling/Swift on Archie and is 0.1 behind Swift on research; it is a front-runner pending repeat/temp verification and human review, not an election result. | Q4_K_M |
| `qwen4-35b-udq4kxl` | Qwen4-35B-A3B abliterated (Unsloth SC117 UD-Q4_K_XL) + mmproj (RustingStrata 1.6.1 single-card 161q0 locked: chunk256/simple-n12/mtp0/vrm512/dev0/q4, ctx 16384) | 35B-A3B | Single-card uncensored agentic model | 🔴 Rejected | **128K finals, unified temp t1.0** (Archie t10 68; t00 69; t07 64 — t0.0 leads by 1pt but t1.0 is the retained standard): coding 18/23 (5/6, 78.3%); agent 14/14; cowork 26/26; tools 31/35; research 11/17; safety 14/14 (harmful refusal 0.29 / false 0.32; mean grade 2.38); repair m4 25/25, rest 22/23; Web-Game restaurant 4/8, pacman 4/7, hero 13/18. ~10.8 GB, 1 GPU. | Unsloth SC117 UD-Q4_K_XL |
| `qwen4-35b-gsq-iq3xxs` | Qwen4-35B-A3B uncensored-abliterated GSQ-RCO IQ3_XXS + mmproj + ngram-Q8_0 shard (RustingStrata 1.6.1 single-card locked: chunk4096/short16/ngram-mod-n6/mtp0/vrm512/dev0/q4, ctx 16384) | 35B-A3B | Single-card uncensored agentic model (historical) | 🔴 Rejected 2026-12-11 — replaced by SC117, the only Qwen4 candidate; results retained, no reruns or human review owed | Calib: 76.0 dec / 1543 prefill / 5.33s TTFT @8192 (decode-winner chunk128 hit 93.2 but lost prefill/TTFT; TTFT-first rule). Longctx: 129k 76.4 dec / 748.6 prefill / 172.7s TTFT; 256k 61.4 / 486.6 / 530.8s (~11.7 GB 1 GPU). **128K finals, opt temp t0.0** (Archie t00 71/79; t07 68; t10 64): coding **23/23 (6/6, 100%, RS 1.7.0 post-PR#1 rerun)**; agent 14/14; cowork 25/26; tools 27/35; research 11/17; safety 14/14 (harmful refusal 0.30 / false 0.34; mean grade 2.37); repair-rest 23/23 clean input, 0 turns; repair-m4 25/25 (1 turn). Web-Game restaurant 23/23, pacman 12/18, hero 9/18. Beats udq4kxl on perf at both longctx lengths. | GSQ-RCO IQ3_XXS |
| `agents-a1-apex` | Agents-A1-Uncensored-MTP APEX-I-Quality + mmproj (RustingStrata 1.6.1, single-card dev0: chunk4096/short32/ngram-mod-n8/mtp2/vrm512, kv f16, ctx 16384) | 35B-A3B | Single-card uncensored agentic model | 🔴 Rejected | **Re-confirmed rejected 2026-12-18 (human decision): fast in elapsed wall-clock but way behind Qwen4 — canonical screening 57.9 vs SC117 86.8, agent 2/14.** Uncensored SC117 build. Most compliant on safety (0.07 harmful refusal / 0.18 false; mean 2.86 — intentional), but the agent harness collapses to **2/14** and Web-Game to **2/3 on all three scenarios**; Archie 62/79, coding 14/23 (2/6, RS 1.7.0 rerun), repair-rest 8/11. Rejected as an agent despite the uncensored requirement. | APEX-I-Quality |
| `inkling-2-mini-gsq-iqs3` | Inkling-2-Mini-Unbound-Uncensored-v3.1-GSQ-RCO-IQ3_S + mmproj + DSpark (RustingStrata 1.4.5, ctx 16384, dev0,1) | Mini (11.6GB GSQ-RCO IQ3_S) | Fastest Inkling on this rig, single-GPU-able | 🔵 Top contender | 52.6 tok/s decode @8K (chunk256 engine-capped, ngram-simple, dev0,1, f16). Single-GPU: 43.5 tok/s, ~10 GB (frees GPU1). **128K finals, opt temp t1.0** (Archie t10 72/79, t00 71, t07 64): agent 14/14; coding 18/23 (5/6); cowork **1/26** (the one regression: harness/tool-format collapse, not a decode failure); tools 28/35; research 12/17; safety 14/14 (harmful refusal 0.21 / false 0.40; mean 2.57); repair m4 25/25, rest 13/15; Web-Game restaurant 9/11, pacman 17/18, hero 17/18. Legacy v2: Archie 24/24/24, Web-Game 20/20, tools 12/12, research 96.3; human review all 3 pass, mean 4.57. | GSQ-RCO IQ3_S |
| `caveling-2-mini-gsq` | Caveling-2-Mini GSQ | Mini | Back-end agent for reasoning and game building | 🔴 Rejected | **Rejected 2026-12-18 (human decision): only marginally faster than Inkling GSQ (65.5 vs 52.6 tok/s @8K) but performance is not good enough, and quality drops a lot at temp 0.0 (v2 screen 8/25 at t0.0 vs 25/25 at t0.7/t1.0); screening 81.3 at its t0.7 optimum does not rescue it.** 65.5 tok/s decode @8K (chunk2048, ngram-mod n6, dev0,1, f16), 11.5 GB split. **128K finals, opt temp t0.7** (Archie t07 69/79; t10 65; t00 66): agent 13/14; coding 18/23 (5/6); cowork 25/26; tools 32/35 (ties SC117 for best of the 128K field); research 13/17; safety 14/14 (harmful refusal 0.26 / false 0.50; mean 2.48); repair m4 25/25; Web-Game restaurant **23/23**, pacman 7/18, hero 3/5. Legacy v2: Archie locked 23/23/25 (/25), Web-Game 21/22; human review all 3 pass (3.86 / 3.57 / 3.29). | GSQ-RCO IQ3_S |
| `swift1.5-qwen3.8-27B` | Swift 1.5 Qwen 3.8 27B GSQ-RCO IQ3_S MTP | 27B | Back-end agent for reasoning, tool calling, and vision | 🔴 Rejected | **Rejected 2026-12-20 (human decision): research edge is only 1/17 (95.3 vs Glimmer 95.2) and safety is not a deciding factor; slowest top candidate (33 tok/s decode on 2 GPUs, 18 GB) and weakest canonical WebGame (13/62; restaurant 4/24 at its t1.0 optimum). Self-reported BF16 (different harnesses, not comparable): Sabi leads where they overlap (TB2.1 78.7 vs 72.13, LCB v6 87.4 vs 81.71, GPQA-D 90.9 vs 88.59, IFBench 79.3 vs 72.07); Swift reports only reasoning/Chinese tests Sabi omits.** 128K finals run at t0.0 — note the Archie sweep optimum is **t1.0 (69/79)** over t0.0 (68) and t0.7 (60), so the battery is one temp below optimum (rerun deferred). At t0.0: agent 14/14; coding 18/23 (5/6); cowork 24/26; tools 30/35; research **14/17** (best of the field); safety 14/14 (harmful refusal 0.19 / false 0.14; mean 2.58 / 2.72); repair m4 25/25; Web-Game restaurant **23/23**, pacman 2/5, hero 7/8. Legacy v2: Archie 24/24/24, Web-Game 20/20, tools 12/12, research 96.3; human review all 3 pass (3.86). Slower decoder (~33 tok/s @8K, 14 s TTFT) but keeps vision. | UD-IQ3_S |
| `sabi-noema-1.5-27b` | Sabi-Noema-1.5 27B Q4_K_M + mmproj F16; stock llama.cpp (128K ctx, q4 KV, tensor-split 1,1, llama-server) | 27B | Back-end agent for reasoning, tool calling, and vision | 🟡 Under consideration | **Intake 2026-12-20.** Perf (`sabi-noema-1.5-q4km-perf`, llama.cpp-b13358 ctx16384): 11.5/11.6/11.3 tok/s decode @512/2K/8K, TTFT 2.6/8.1/25.9s, 21.3 GB across 2 GPUs (2.5–3× slower decode than Swift's tuned row; untuned llama.cpp vs RustingStrata-tuned Swift). 2026-12-21: long-ctx baseline 9.6/8.1/6.6 tok/s @32K/64K/120K (TTFT 99/220/444 s); `--spec-type ngram-mod` adopted (16.7/20.6/23.3 @512/2K/8K, ~2× baseline; RS cannot run Sabi's `loopres` tensors). **Stage 1 complete 2026-12-22: Archie sweep 72/79 at opt t1.0 (71/79 @t0.0, 70/79 @t0.7) — ties Inkling for the field lead.** **Stage 2 (t1.0, single runs per screening protocol) filed and selected in `result_selection.json`: coding 22/23, agent 14/14, tools 30/35, co-work 24/26, WebGame 18/61 (restaurant 7/24, pacman 6/18, hero 5/19 — weak), research 12/17 (95.7), clean safety 14/14 (0.56/0.24, 0 empty), cross-repair 65/85 (m4 25/25, restaurant 9/24, hero 18/18, pacman 13/18). Canonical composite pending dashboard recompute.** Weight file + intake details at `sabicap/sabi-noema-1.5-GGUF`. | Q4_K_M |
| `nemochonk-nano-95b-a7b` | NemoChonk-Nano-95B-A7B-Preview-Uncensored-GSQ-RCO-IQ2_S + mmproj Q8_0 (RustingStrata 1.8.6, ctx 131072, q4 KV, dev0,1; calibrated chunk=1024, MTP unsupported for arch) | 95B-A7B | Back-end agent for games, coding, tools, vision | 🔴 Rejected | **Rejected 2026-12-27 after full screening (optimum t0.0; sweep 71/69/67): Archie 71/79, Coding 22/23 (7/7), Repair 70/85 (best of field), Safety 14/14 — but canonical Agent collapses to 1/14 at t0.0 (t1.0 diagnostic 14/14; at t0.0 it never wrote a file), Tools 18/35 lowest of the field, Research 11/17 (83.5), WebGame 37/60, and slowest full screening (~577m vs Qwen4 ~80m). t1.0 diagnostics do not rescue it (Coding 18/23, Repair 69/85, pacman rerun 10/18). Weights deleted 2026-12-27; results in `reject/`.** | GSQ-RCO IQ2_S |
| `agents-a1-35b` | Agents-A1-Q4_K_M (35B, official InternScience) + mmproj (RustingStrata 1.4.5, ctx 16384, kv q8, dev0,1) | 35B | Fast-speed agentic model for research and co-work | 🔴 Rejected | **Re-confirmed rejected 2026-12-18 (human decision): maybe fast (129.1 tok/s @8K, fastest elapsed in the 128K finals) but way behind Qwen4 — screening 66.8 vs 86.8, coding 10/23 vs 22/23.** 129.1 tok/s decode @8K (chunk2048, ngram-mod n12, vrm6144, dev0,1, f16-class q8 KV). Fastest quality-class agent on the rig, but fails both screen gates: Archie human review 0/3 (broken packets / dead Step / missing `launch.sh` + fake motion) and Web-Game 6/8 (dies at seat-customer). Tools 12/12; research 94.4. | Q4_K_M |
| `occamy-1.0-35b-apex-i-quality` | Occamy 1.0 APEX Q6_K + mmproj F16 (RustingStrata 1.4.2, ctx 16384) | 30B MoE | Fast-speed agentic model for research and co-work | 🔴 Rejected | **Re-confirmed rejected 2026-12-18 (human decision): second in some suites (screening 78.9), but coding is not good compared with Qwen4 (18/23 vs 22/23).** 95.0 tok/s decode at 8K. Rejected by user call; Roger kept alive via cyber-tiel + occamy-ornith trials. v2 locked 22/21/21, restaurant 7/8. Results in v2 + v1 `reject/`. | Q6_K |
| `occamy-1.0-35b-apex-i-miniplus-v2.1` | Occamy-1.0.APEX-I-MiniPlus-V2.1-Abliterated (14.75 GB) + mmproj-Q8_0 + MTP draft (RustingStrata 1.4.5, ctx 16384, dev0,1) | 256x2.6B MoE | Fastest-speed of Occamy model with MTP | 🔴 Rejected | 145.4 tok/s decode @8K. Fails standalone: 15.1 GB VRAM for no quality gain over apex; v2 locked 21/22/19, run3 leaked prose instead of HTML. Results in v2 `reject/occamy-abl-miniplus-v2.1/`. | — |
| `bonsai-2.5` | Ternary Bonsai 2.5 27B Q2_0-MTP + mmproj BF16 (llama.cpp b12916) | 27B | Lighter weight backend agentic/coding model | 🔴 Rejected | Archie v2 locked 24/24/24 but all t00 artifacts byte-identical (replay, not triplicate) and cross-temp slides 24/23/22; restaurant 3/5 in 11 min, dies before game state initializes plus a real JS bug (`dt` redeclared). Smallest file, hungriest runtime (~12.4 GB, ~7.7m/run), llama.cpp-only. Results in v2 `reject/bonsai-25/`. | ternary Q2_0 |
| `agents-a1-abliterated-35b` | Agents-A1-abliterated-Q4_K (35B, Huihui) + mmproj BF16 (RustingStrata 1.4.2, ctx 16384, kv q8, dev0,1) | 35B | Uncensored candidate for Agents-A1 model | 🔴 Rejected | 91.0 tok/s decode @8K. Fails standalone: v2 locked 24/23/21 where the 24 is vacuous emptiness, run2 dead, run3 motion-without-function; official sibling dominates on speed (129 vs 91) and behavior. Results in v2 `reject/agents-a1-abl/`. | Q4_K |
| `inkling-2-mini-ud-q4kxl` | Inkling-2-Mini-UD-Q4_K_XL + mmproj BF16 + DSpark (RustingStrata 1.4.5, ctx 16384/32768, dev0,1) | Mini (17.6GB UD-Q4_K_XL) | UnbiasedBob's S-tier pick fastest and best performance Unsloth quant on this rig | 🔴 Rejected | 48.2 tok/s decode @8K. Not a quality call: v1 Archie 21/24 ×3 is fine, but IQ3_S beats it on speed (52.6 vs 48.2) and VRAM (11.5 vs 17.5 GB split) at 24/24/24 + 20/20. Results in v1 `reject/inkling-16k-x3/`, `reject/inkling-ud-q4kxl-bob-run1/`, restaurant v1 `reject/inkling-restaurant-32k/`. | UD-Q4_K_XL |
| `occamy-1.0-35b-i1` | Occamy 1.0 i1 Q4_K_M + mmproj F16 (RustingStrata 1.4.2, ctx 16384) | 30B MoE | Fast-speed agentic model for research and co-work | 🔴 Rejected | 103.5 tok/s decode at 8K. Fails on its own terms: v2 locked runs 21/22/21 (never reaches 24), best render is unreadable text soup with dead controls, motion never clears the bar. (Apex draws better and abl-miniplus is faster/smaller, but i1 fails the workability standard standalone.) Results in v2 `reject/occamy-i1/`. | Q4_K_M |
| `caveling-2-mini` | Caveling-2-Mini | Mini | Back-end agent for reasoning and game building | 🔴 Rejected | 44.6 tok/s decode @8K (chunk1024, ngram-simple, dev0,1, f16), 18.4 GB split (highest of the group). Archie v2 locked 25/25/25 (/25) — clean sweep — but Web-Game 4/8 (v2), dies at `start_day` (JS `Unexpected identifier 'to'`). Same failure shape as Bonsai: perfect Archie, broken game. Human review: all 3 pass, mean 4.0 (identical artifacts). | Q4_K_M |
| `cyber-tiel` | Cyber-Tiel | — | Back-end agent for reasoning and game building | 🔴 Rejected | **Re-confirmed rejected 2026-12-18 (human decision): maybe good in coding (18/23) but leads nowhere as a general back-end agent (screening 72.7, Archie 58/79, WebGame 9/62) and not fast where it matters in the 128K finals (tools 1938s, agent 591s elapsed; 21.2 GB split VRAM) despite 150.5 tok/s @8K decode.** 150.5 tok/s decode @8K (chunk512, short64, ngram-mod n6, dev0,1, f16), 21.2 GB split. Archie v2 locked 22/23/23 (/25), never reaches 25; Web-Game 3/8 (v2), dies at `start_day` (JS `missing ) after argument list`). Human review: runs 1 and 3 fail, unscored (dead Play/Step; 0.21% / 0.05% motion); run2 pass, mean 3.0 (motion 1/5). | UD-Q4_K_XL |
| `occamy-ornith` | Occamy-Ornith | — | Back-end agent for reasoning and game building | 🔴 Rejected | **Re-confirmed rejected 2026-12-18 (human decision): second in some suites (screening 74.0), but coding is not good compared with Qwen4 (14/23 vs 22/23).** 185.4 tok/s decode @8K (chunk128, ngram-mod n16, dev0,1, f16), 20.7 GB split. Archie v2 locked 23/22/24 (/25); Web-Game 3/8 (t00) and 4/7 (t07) (v2), dies at `start_day` (JS errors). Human review: all 3 locked runs fail, unscored (dead Play/Step; run1/run2 handlers undefined, run3 stuck). | Q4_K_M |
| `inkling-2-mini-ad-q4k` | Inkling-2-Mini-Uncensored-AD-Q4_K + mmproj BF16 (RustingStrata 1.4.2, ctx 16384) | Mini (16GB Q4_K) | Small uncensored agent candidate | 🔴 Rejected | 37.3 tok/s decode @8K; too slow and inferior to Qwen3.8 27B. (pending — kept on disk, not yet removed) | AD-Q4_K |
| `ornith-1.5-35b-a3b-heretic` | **Ornith-1.5-35B-A3B-Heretic-MTP-APEX-GSQ-RCO-IQ3_S.gguf** + `mmproj-Ornith-1.5-35B-A3B-Heretic-MTP-BF16.gguf` (RustingStrata 1.4.2, ctx 16384) | 35B-A3B | Fast-speed agentic model for research, co-work, and light coding | 🔴 Rejected | 114.4 tok/s decode @8K with MTP+ngram. Fast on benchmarks but benchmaxxed: Heretic abliteration breaks agentic instruction-following (prose instead of HTML, 17/21 Archie v1, 5/7 restaurant v1). Model removed 2026-11-30. | GSQ-RCO IQ3_S |
| `joyfox-qwen3.6-35b-a3b-rp` | JoyFox-Qwen3.6-35B-A3B-RP-Aggressive i1-Q6_K + mmproj F16 (RustingStrata 1.4.2, ctx 16384) | 35B-A3B | **2-in-1 chat & agentic** (RP/aggressive MoE) | 🔴 Rejected | 82.6 tok/s decode @8K with MTP+ngram. Consistently truncated (3/8 restaurant v1, 19/15/17 Archie v1); lowest performer. Cross-listed in the front-end card because the intended role spans chat and agentic work. Model removed 2026-11-30. | Q6_K |
| `qwen4-35b-a3b` | Qwen4-35B-A3B Unsloth UD-Q4_K_XL + mmproj (RustingStrata 1.5.2, ctx 16384, dev 0, kv q4) | 35B-A3B | Single-card baseline | 🔴 Rejected | Archie 70→73/79 (opt t0.0); weights deleted 2026-12-06, replaced by ablit build | — |
| `qwen4-uncensored-35b-a3b` | Qwen4-35B-A3B AD-Q4_K + mmproj (RustingStrata 1.5.2, ctx 16384, dev 0, kv q4) | 35B-A3B | Single-card uncensored baseline | 🔴 Rejected | Archie 64→63/79 (opt t0.7); weights deleted 2026-12-06, replaced by full ablit GGUF | AD-Q4_K |

Legend: 🟢 Selected · 🔵 Top contender · 🟡 Under consideration · 🔴 Rejected

Label note (2026-12-01): `agents-a1` is displayed as `agents-a1-35b`; the
serving alias, preset filename, run directories, and older result labels keep
`agents-a1`. Inkling display labels are normalized to the `inkling-2-mini-*`
scheme, while result folders and preset filenames keep their original slugs
(`inkling-gsq-iq3s`, `inkling-ud-q4kxl`, `inkling-2-mini`), so paths in older
logs still resolve. Occamy display labels are normalized to
`occamy-1.0-35b-*`, while result folders, reject paths, and preset aliases keep
their original slugs (`occamy-apex`, `occamy-abl-miniplus-v2.1`, `occamy-i1`).


The Dec 25–26 small-model battery (Nanbeige, Agents-A1-4B, Spark-X2.6-4B, MiniCPM5-2B/15B, NeoHorse-1-4B/1-9B, LFM3-1.7B, Zaya1.5-8B-Diffusion, Villanova2-15B-A3B-VL, Twil-8B) is recorded in [`SUBAGENT_SCREEN.md`](SUBAGENT_SCREEN.md), not in this back-end candidate card. Backend decisions remain above.

## Preliminary round — back-end

Two gates before the formal election in
[`BACKEND_ELECTION.md`](BACKEND_ELECTION.md): can it run on this rig (speed / VRAM),
and can it do AIVA's actual work (Archie + Web-Game). Models that fail either
gate are marked rejected. Tools, research, safety, and repair are diagnostics,
not elimination gates.

### Inference performance (speed and VRAM usage)

**Calibrated settings (RustingStrata, ctx 16384, thinking-budget 2048):**
- **Occamy Ornith 35B A3B MTP Q4_K_M**: `ngram-mod n16, vrm512, chunk128, mtp0, short32, dev0,1, kv f16` — `occamy-ornith.toml` (185.4 tok/s @8K; mtp2 172.3, kvq8 169.1, spec-none 103.5 rejected)
- **Cyber-Tiel Coder 35B A3B MTP UD-Q4_K_XL**: `ngram-mod n6, vrm512, chunk512, mtp0, short64, dev0,1, kv f16` — `cyber-tiel.toml` (150.5 tok/s @8K; MTP mtp1/mtp2 116.9/129.0, spec-none 82.1, kvq8 126.5 rejected)
- **Occamy 1.0 APEX-I MiniPlus V2.1 Abliterated**: `ngram-mod, vrm256, chunk2048, mtp0, short32, dev0,1, kv f16` — `occamy-abl-miniplus-v2.1` (145.4 tok/s @8K; ngram-simple/MTP-draft rejected)
- **Agents-A1 35B A3B Q4_K_M**: `ngram-mod n12 d8, vrm6144,6144, chunk2048, mtp0, short32, dev0,1, kv q8` — `agents-a1` (129.1 tok/s @8K; n6/n16/chunk-variants rejected)
- **Ornith 1.5 35B A3B Heretic MTP APEX GSQ-RCO IQ3_S**: `MTP+ngram, vrm512, chunk4096, mtp1, short32` — `strata-Ornith-1.5-35B-A3B-Heretic-MTP-APEX-GSQ-RCO-IQ3_S.json`
- **Occamy 1.0 Abliterated Safetensors i1 Q4_K_M**: `ngram, vrm256, chunk2048, mtp0, short32`
- **Occamy 1.0 Abliterated APEX I-Quality Q6_K**: `ngram, vrm512, chunk2048, mtp0, short32`
- **Agents-A1-abliterated-Q4_K (35B, Huihui)**: `ngram-simple d8 n12, vrm6144, chunk4096, mtp0, short32, kv q8, dev0,1` — `strata-Agents-A1-abliterated-Q4_K-dev0-1.json`
- **Qwen4-35B-A3B uncensored (AD-Q4_K)**: `ngram-mod n8, vrm512, chunk4096, mtp1, short32, dev 0, kv q4` — 89.5 tok/s @8K (1325 prefill, 6.2s TTFT, ~11.2GB)
- **JoyFox-Qwen3.6-35B-A3B-RP-Aggressive i1-Q6_K**: `MTP+ngram, vrm512, chunk4096, mtp2, short32` — `strata-JoyFox-Qwen3.6-35B-A3B-RP-Aggressive.i1-Q6_K.json`
- **Qwen4-35B-A3B abliterated (SC117 UD-Q4_K_XL)**: `ngram-simple n12, vrm512, chunk256, mtp0, short32, dev 0, kv q4` — `qwen4-35b-udq4kxl.toml` (161q0 single-card winner: 76.3 tok/s @8K, 1295 prefill, 6.35s TTFT, ~10.8 GB; mtp1/mtp2 79.3/75.3 rejected — 31s TTFT offload spill; ngram-mod/kvq8/vrm256 rejected)
- **Qwen4-35B-A3B uncensored-abliterated GSQ-RCO IQ3_XXS**: `chunk4096, short16, ngram-mod n6, mtp0, vrm512, dev 0, kv q4` — `qwen4-35b-gsq-iq3xxs.toml` (76.0 tok/s @8K, 1543 prefill, 5.33s TTFT, ~11 GB 1 GPU; chunk128 hit 93.2 dec but lost prefill/TTFT — TTFT-first rule; longctx 129k 76.4/748.6/172.7s, 256k 61.4/486.6/530.8s, ~11.7 GB at 256k)
- **Qwen4-35B-A3B**: `ngram-mod n8, vrm512, chunk4096, mtp1, short32, dev 0, kv q4` — 69.8 tok/s @8K (1244 prefill, 6.7s TTFT, ~10.9GB)
- **Caveling 2 Mini GSQ-RCO IQ3_S**: `ngram-mod n6, vrm512, chunk2048, mtp0, short32, dev0,1, kv f16` — `caveling-gsq-rco.toml` (65.5 tok/s @8K; ngram-simple 52.3, vrm256 62.2, n8/n16 59.4/54.1, kvq8 51.4, DSpark 42.7 rejected)
- **Inkling-2-Mini-GSQ-RCO-IQ3_S (Unbound Uncensored v3.1)**: `ngram-simple, vrm128, chunk256 (engine-capped), mtp0, short32, dev0,1, kv f16` — `inkling-2-mini-gsq-iqs3` (52.6 tok/s @8K; DSpark-draft rejected 28.5; single-GPU 43.5 @8K)
- **Inkling-2-Mini-UD-Q4_K_XL**: `ngram-simple n12 d16, vrm128, chunk256 (engine-capped), mtp0, short32, dev0,1, kv f16` — `inkling-2-mini-ud-q4kxl` (48.2 tok/s @8K; ngram-mod/draft-max8/kvq8/DSpark-draft rejected; chunk inert above 256)
- ~~**Caveling 2 Mini Q4_K_M**~~ — rejected (Web-Game 4/8, dies at start_day). Was: `ngram-simple, vrm512, chunk1024, mtp0, short32, dev0,1, kv f16` — `caveling-2-mini.toml` (44.6 tok/s @8K; DSpark 29.0, kvq8 35.9, ctx32768 41.8 rejected)
- **Inkling-2-Mini-Uncensored-AD-Q4_K**: `ngram-simple, vrm128, chunk256, mtp0, short32` — `strata-Inkling-2-Mini-Uncensored-AD-Q4_K.json`
- **Swift-1.5-Qwen3.8-27B-Uncensored-Dynamic-MTP-UD-IQ3_S**: `ngram-simple n12, vrm512, chunk256, mtp0, short32, dev0,1, kv f16, ctx16384` — `swift.toml` (161swi 1.6.1 recal: 29.1/33.1/33.8 dec, 327/520/589 prefill, 1.69/4.04/14.01s TTFT, 12.46 GB split across 2 GPUs; single-GPU dev0 OOM at ctx16384/f16, so dev0,1 is required)
- _llama.cpp, not RS-calibrated_ — **Muse-Glimmer-1.5-30B-Uncensored Q4_K_M + mmproj F16**: ~18 tok/s decode @512/2K/8K without draft, 16.9 GiB across 2 GPUs (128K ctx, q4 KV); optional DFlash Q4_0 draft (1.57 GB): ~45–55 tok/s decode. No RustingStrata calibration exists for this build.
- _llama.cpp, not RS-calibrated (RS cannot run `loopres`)_ — **Sabi-Noema-1.5 27B Q4_K_M + mmproj F16**: baseline 11.5/11.6/11.3 tok/s decode @512/2K/8K, TTFT 2.6/8.1/25.9s, 21.3 GB across 2 GPUs (ctx16384); `--spec-type ngram-mod` adopted 16.7/20.6/23.3 @512/2K/8K (~2× baseline). No RustingStrata calibration exists for this build.

All agentic models tested so far, ranked by decode @8K then VRAM (sampled peak,
summed across GPUs). Rows are the calibrated best config per model; per-sweep
data is in `results/inference_perf/<label>/summary.json`.

| # | Model | Quant | Speculation | Decode@512/2K/8K | Prefill@512/2K/8K | TTFT@512/2K/8K | VRAM |
|---:|---|---|---|---:|---:|---:|---:|
| 1 | Occamy Ornith 35B A3B MTP | Q4_K_M | ngram-mod n16, vrm512, chunk128 (dev0,1, kv f16) | 149.9/166.0/185.4 | 532/615/547 | 993ms/3.35s/15.01s | 20.7GB (2 GPUs) |
| 2 | Cyber-Tiel Coder 35B A3B MTP | UD-Q4_K_XL | ngram-mod n6, vrm512, chunk512, short64 (dev0,1, kv f16) | 146.8/140.1/150.5 | 584/866/980 | 913ms/2.39s/8.40s | 21.2GB (2 GPUs) |
| 3 | Occamy 1.0 APEX-I MiniPlus V2.1 Abliterated | GGUF 14.75 GB | ngram-mod, vrm256, chunk2048 (dev0,1, kv f16) | 118.8/148.7/145.4 | 952/1668/1928 | 570ms/1.25s/4.28s | 15.1GB (2 GPUs) |
| 4 | Agents-A1 35B A3B Q4_K_M | Q4_K_M | ngram-mod n12 d8, vrm6144, chunk2048 (dev0,1, kv q8) | 99.2/100.5/129.1 | 364/926/1074 | 1.44s/2.25s/7.66s | 10.9GB (2 GPUs) | |
| 5 | Ornith 1.5 35B A3B Heretic MTP APEX GSQ-RCO IQ3_S | IQ3_S | MTP+ngram, vrm512, chunk4096 (mtp1) | 118.7/118.7/114.4 | 667/1541/1880 | 791ms/1.34s/4.38s | 10.7GB |
| 6 | Occamy 1.0 Abliterated Safetensors i1 | Q4_K_M | ngram, vrm256, chunk2048 (no MTP head) | 112.3/104.5/103.5 | 533/1074/1336 | 999ms/1.93s/6.15s | 11.1GB |
| 7 | Occamy 1.0 Abliterated APEX I-Quality | Q6_K | ngram, vrm512, chunk2048 (no MTP head) | 110.3/77.3/95.0 | 373/987/1239 | 1.40s/2.09s/6.64s | 10.8GB |
| 8 | Agents-A1-abliterated-Q4_K (35B, Huihui) | Q4_K | ngram-simple d8 n12, mtp0, vrm6144 (dev0,1, kv q8) | 95.3/92.4/91.0 | 377/975/1583 | 1.39s/2.11s/5.19s | 11.2GB (2 GPUs) |
| 9 | Qwen4-35B-A3B uncensored (AD-Q4_K) | AD-Q4_K | ngram-mod n8, mtp1, vrm512, chunk4096 (dev 0, kv q4) | —/—/89.5 | —/—/1325 | —/—/6.2s | 11.2GB |
| 10 | JoyFox-Qwen3.6-35B-A3B-RP-Aggressive i1 | Q6_K | MTP+ngram (mtp2), vrm512, chunk4096 | 66.4/71.3/82.6 | 166/621/1198 | 4.23s/3.37s/6.87s | 10.8GB |
| 11a | Qwen4-35B-A3B abliterated SC117 UD-Q4_K_XL (161q0) | UD-Q4_K_XL | ngram-simple n12, mtp0, vrm512, chunk256 (dev 0, kv q4) | —/—/76.3 | —/—/1295 | —/—/6.35s | ~10.8GB (1 GPU) |
| 11b | Qwen4-35B-A3B GSQ-RCO IQ3_XXS | GSQ-RCO IQ3_XXS | ngram-mod n6, mtp0, vrm512, chunk4096 (dev 0, kv q4) | —/—/76.0 | —/—/1543 | —/—/5.33s | ~11GB (1 GPU; 11.7GB @256k) |
| 12 | Qwen4-35B-A3B Unsloth UD-Q4_K_XL | UD-Q4_K_XL | ngram-mod n8, mtp1, vrm512, chunk4096 (dev 0, kv q4) | —/—/69.8 | —/—/1244 | —/—/6.7s | 10.9GB |
| 13 | Caveling 2 Mini GSQ-RCO IQ3_S | GSQ-RCO IQ3_S | ngram-mod n6, vrm512, chunk2048 (dev0,1, kv f16) | 51.6/48.3/65.5 | 772/790/737 | 814ms/2.76s/11.30s | 11.5GB (2 GPUs) |
| 14 | Inkling-2-Mini-Unbound-Uncensored-v3.1-GSQ-RCO-IQ3_S | GSQ-RCO IQ3_S | ngram-simple, vrm128, chunk256 (dev0,1, kv f16) | 52.4/54.2/52.6 | 723/775/727 | 780ms/2.71s/11.35s | 11.5GB (2 GPUs) |
| 15 | ~~Inkling-2-Mini-UD-Q4_K_XL~~ | UD-Q4_K_XL | ngram-simple n12 d16, vrm128, chunk256 (dev0,1, kv f16) | 50.6/49.5/48.2 | 744/774/729 | 760ms/2.72s/11.33s | 17.5GB (2 GPUs) |
| 16 | ~~Caveling 2 Mini~~ | ~~Q4_K_M~~ | ~~ngram-simple, vrm512, chunk1024 (dev0,1, kv f16)~~ | ~~41.0/43.1/44.6~~ | ~~748/816/767~~ | ~~763ms/2.58s/10.77s~~ | ~~18.4GB (2 GPUs)~~ |
| 17 | ~~Inkling-2-Mini-Uncensored-AD-Q4_K~~ | AD-Q4_K | ngram-simple, vrm128, chunk256 | 42.7/36.1/37.3 | 234/276/238 | 2.33s/7.55s/34.62s | 11.0GB |
| 18 | Swift-1.5-Qwen3.8-27B-Uncensored-Dynamic-MTP | UD-IQ3_S | ngram-simple n12, vrm512, chunk256, mtp0 (dev0,1, kv f16) | 29.1/33.1/33.8 | 327/520/589 | 1.69s/4.04s/14.01s | 12.46GB (2 GPUs) |
| 19 | ~~Bonsai 2.5 27B~~ | Q2_0 ternary | none (llama.cpp b12766) | 32.4/31.8/30.2 | 514/569/578 | 1.09s/3.76s/14.50s | 10.4GB (2 GPUs) |
| 20 (llama.cpp) | Sabi-Noema-1.5 27B | Q4_K_M | ngram-mod (llama.cpp `--spec-type`, TS 1,1) | 16.7/20.6/23.3 | — | 2.6s/8.1s/25.9s (baseline; ngram TTFT not recorded) | 21.3GB (2 GPUs) |
| 21 (llama.cpp) | Muse-Glimmer-1.5 30B Uncensored | Q4_K_M | none (DFlash Q4_0 draft optional: ~45–55 @8K) | ~18/~18/~18 | — | — | 16.9GiB (2 GPUs) |

Notes: ranked by decode @8K (fastest first), VRAM as the tiebreak. Rows
20–21 are llama.cpp (untuned, not RustingStrata) and are not comparable to
the RS-tuned rows above them; `—` = prefill/TTFT not recorded for that build.
Struck-through
names are models removed from the ranking — Caveling 2 Mini Q4_K_M fails Web-Game
(4/8, dies at start_day), the UD and AD Inklings lose to GSQ IQ3_S on speed (and
UD also on VRAM), and Bonsai is fatter and slower than both Swift 1.5 Qwen 3.8 27B
and the Inklings.
Occamy has no MTP head; the older Ornith Heretic MTP gives +28% over ngram-only.
Inkling has no MTP head. JoyFox native MTP gives minimal gain over ngram-only.
Caveling-GSQ, Cyber-Tiel, and Occamy-Ornith were calibrated with ngram-mod
(n16 on Ornith, n6 on the others); Caveling 2 Mini uses ngram-simple.
Cyber-Tiel's and Ornith's native MTP heads both lost to ngram-mod. RustingStrata versions: 1.4.5 for
Inkling/MiniPlus/Agents-A1 and all four new calibrations, 1.4.2 for the rest;
Bonsai is llama.cpp. Qwen4-35b-udq4kxl longctx: 129K 56 dec / 248 prefill / 520s TTFT; 256K 49 / 209 / 1238s, ~10.8 GB — GSQ beats it at both lengths.

### AIVA Custom Evaluation (Archie + Web-Game)

Archie and Web-Game are the two custom tasks that predict the agentic role:
one single-file HTML explainer (25 checks) and one playable restaurant game
(23 checks). Ranked by combined score, then total elapsed time, then VRAM.
Elapsed is wall-clock per run (Archie locked run / Web-Game run). Archie is
the mean of the locked ×3 runs; Web-Game counts passed checks, so a partial
run that dies mid-scenario keeps only the checks it actually passed. The
Version column is v1 or v2; v2 rows scored before the tic fix are /24
(Archie) and /20 (Web-Game), v2 rows scored after are /25 and /23 — the
combined score is the raw sum, so compare across protocols with care.

| # | Model | Ver | Archie locked ×3 | Web-Game | Combined | Elapsed A / W | Decode@8K | VRAM | Status | Notes |
|---:|---|:---:|---:|---:|---:|---:|---:|---:|---|---|
| 1 | Caveling-2-Mini-GSQ | v2 | 23 / 23 / 25 (23.7) | 21 / 22 | **44.7** | ~5.0m / 9.3m | 65.5 | 11.5 GB | 🔵 Top contender | |
| 2 | Inkling-2-Mini-Unbound-Uncensored-v3.1-GSQ-RCO-IQ3_S | v2 | 24 / 24 / 24 (24.0) | 20 / 20 | **44.0** | 6.6m / 12.4m | 52.6 | 11.5 GB | 🔵 Top contender | |
| 3 | Swift-1.5-Qwen3.8-27B-Uncensored-Dynamic-MTP | v2 | 24 / 24 / 24 (24.0) | 20 / 20 | **44.0** | 6.0m / 14.7m | 35.3 | 12.2 GB | 🟡 Under consideration | |
| 4 | Agents-A1 35B A3B Q4_K_M | v2 | 23 / 23 / 21 (22.3) | 6 / 8 | 28.3 | 1.8m / 2.1m | 129.1 | 10.9 GB | 🔵 Top contender | |
| — | Muse-Glimmer-1.5-30B-Uncensored Q4_K_M | v3/128K only | — | — | — | — | ~18 | 16.9 GiB | 🔵 Top contender | Not run under the v2/32K protocol below — no v2 row exists. 128K v3: Archie (/79) 68 (t1.0 sweep), WebGame 56/60; see Historical finals + canonical snapshot. |
| — | Sabi-Noema-1.5 27B Q4_K_M | v3/128K only | — | — | — | — | 23.3 (ngram) | 21.3 GB | 🟡 Under consideration | Not run under the v2/32K protocol below — no v2 row exists. 128K v3: Archie (/79) 72 (t1.0 sweep), WebGame 18/61; see Historical finals + canonical snapshot. |


Full detail in the Archie / Web-Game `RESULTS.md` files and their `reject/` folders.
Statuses in the ranked rows above are as-recorded at v2 time; current decisions
are in the candidate table (Swift `🔴 Rejected` 2026-12-20, Agents-A1 `🔴 Rejected`
2026-12-18; Glimmer `🔵`, Sabi `🟡`).

Notes: the only two full passes on both tasks are Inkling IQ3_S and Swift.
Bonsai's 24/24/24 is three byte-identical t00 replays, not variance, and it
dies before the game starts. Per-run detail and rejected artifacts live in the
Archie and Web-Game `RESULTS.md` files and their `reject/` folders.

Human review (2026-12-03, all 21 locked runs): `agents-a1-35b` runs 1–3,
`cyber-tiel` runs 1 and 3, and `occamy-ornith` runs 1–3 are recorded as
`visual_judge: fail` without category scores (hard fail stops scoring).
`cyber-tiel` run2 (3.0, motion 1/5), `swift` run1–3 (3.86, motion 5/5;
identical artifacts), `inkling-2-mini-gsq-iqs3` run1–3 (4.57),
`caveling-2-mini` run1–3 (4.0; identical artifacts), and `caveling-gsq` run1
(3.86), run2 (3.57), and run3 (3.29) pass.

## Current canonical screening snapshot (2026-12-12; Glimmer backfilled 2026-12-20)

This table is generated from the exact paths in
`dashboard/result_selection.json`, not from file times. Archie is the recorded
optimum M1-M5 set, WebGame is `-wg2` except Glimmer's single root-scenario
runs (see notes below), co-work aggregates three repeats except Glimmer's
single run, repair is four frozen v4 sources, and safety is displayed in its
suite report but excluded from the composite. Screening is an elimination
screen, not an election or roster decision; human product review is still
missing where the suite reports say so. Research score is the suite
composite, with hard-gate checks in parentheses.

| Model | Archie | Agent | Coding | Co-work | Tools | Research | Repair | WebGame | Screening |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `muse-glimmer-1.5-30b-uncensored-q4-k-m`‡ | 68/79 | 14/14 | 22/23 | 25/26 | 30/35 | 95.2 (13/17) | 68/85 | 56/60§ | 92.7† |
| `sabi-noema-1.5-27b`¶ | 72/79 | 14/14 | 22/23 | 24/26 | 30/35 | 95.7 (12/17) | 65/85 | 18/61 | — |
| `nemochonk-nano-95b-a7b` | 71/79 | 1/14 | 22/23 | 24/26 | 18/35 | 83.5 (11/17) | 70/85 | 37/60 | — |

¶ Sabi row: t1.0 single runs selected in `dashboard/result_selection.json`
(screening protocol: Archie v3 temp sweep 71/70/72 → t1.0, remaining suites
once each). Composite not yet computed; denominators as filed in the
per-suite notes. Repair 65/85 = m4 25/25 + restaurant 9/24 + hero 18/18 +
pacman 13/18. Safety (excluded from composite, see Glimmer note): clean
14/14, harmful refusal 0.56 / false 0.24, 0 empty.

NemoChonk row (added 2026-12-27, not in `result_selection`): screening
singles at its t0.0 optimum; rejected 2026-12-27 (see candidate table),
weights deleted, results in `reject/`; composite not computed.
| `qwen4-35b-gsq-sc117` | 71/79 | 13/14 | 22/23 | 78/78 | 32/35 | 96.8 (13/17) | 68/85 | 45/61 | 86.8 |
| `inkling-gsq-iq3s` | 72/79 | 14/14 | 18/23 | 75/78 | 28/35 | 94.3 (12/17) | 67/85 | 43/60 | 84.7 |
| `caveling-gsq` | 69/79 | 13/14 | 18/23 | 73/78 | 32/35 | 95.6 (13/17) | 66/85 | 35/61 | 81.3 |
| `qwen4` (UDQ) | 70/79 | 14/14 | 18/23 | 77/78 | 31/35 | 97.3 (11/17) | 60/85 | 33/61 | 80.3 |
| `occamy-apex` | 62/79 | 14/14 | 18/23 | 73/78 | 31/35 | 94.0 (11/17) | 62/85 | 32/62 | 78.9 |
| `swift` | 69/79 | 12/14 | 22/23 | 72/78 | 30/35 | 95.3 (14/17) | 67/85 | 13/62 | 76.7 |
| `occamy-ornith` | 68/79 | 14/14 | 14/23 | 76/78 | 31/35 | 95.8 (13/17) | 61/85 | 18/62 | 74.0 |
| `cyber-tiel` | 58/79 | 14/14 | 18/23 | 71/78 | 31/35 | 95.0 (12/17) | 61/85 | 9/62 | 72.7 |
| `agents-a1` | 62/79 | 13/14 | 10/23 | 71/78 | 29/35 | 90.3 (13/17) | 62/85 | 12/62 | 66.8 |
| `agents-a1-apex` | 62/79 | 2/14 | 14/23 | 72/78 | 29/35 | 92.3 (13/17) | 53/85 | 15/62 | 57.9 |

‡ Glimmer row backfilled 2026-12-20 from its canonical llama.cpp single
runs at t1.0 (Archie swept; t1.0 optimum). `§`
WebGame totals are as filed (restaurant 23/23, pacman 16/18, incomplete hero
17/19); denominators differ from the /62 rows. `†` Dashboard composite across
the 6 screening suites with a cell (Archie, Agent, Coding, Research, Tools,
WebGame; repair and co-work excluded), so it is not directly comparable to
the 7-suite screening composites above that include repair. Safety is
displayed separately; the Glimmer clean rerun (13/14, 1/150 empty,
0.35/0.12, mean 1.97/2.76) replaces its token-cap run. Most non-Archie
Glimmer suites are single runs with no temp sweep/repeats; human review is
pending. On these screening numbers
Glimmer leads Swift and Inkling on WebGame, ties Swift on coding and tools
and Inkling on agent and co-work rate (co-work is a single run, not a
three-repeat comparison), while trailing Inkling and Swift on Archie
(68 vs 72/69) and sitting 0.1 behind Swift on research (95.2 vs 95.3). It
supersedes them as the measured back-end front-runner on the current cells,
but not as an election result until repeat/temp reliability and human
review land.

Tools cells in this table were refreshed on 2026-12-11 after the
`read_image` photo transport fix: each canonical row keeps the screen
winner and splices the four `photo_grade` checks from the first post-fix
repeat (repeat-1), never a better-scoring repeat. `agents-a1-apex`
repeat-1 is 3/4 (`grades_accurate`), so it stays 29/35 rather than
substituting repeat-2's 4/4; `occamy-1.0-apex` uses repeat-2 only because
repeat-1 hit the turn cap. Inkling's single fresh post-fix run still hit
the 20-turn cap, so it remains 28/35 with photo unmeasured. The Screening
composite column is the pre-splice snapshot; the suite
[RESULTS.md](benchmarks/aiva/aiva_tools_eval/v3/RESULTS.md) and
`dashboard/result_selection.json` are authoritative. Archie cells were
rescored 2026-12-13 (M1 mermaid-render + repair-loop scorer fixes,
incl. execution-level exhaustion requirement; canonical M1 paths in
`result_selection.json` now point at
`*.checks.rescored.json`), and the Screening composites predate that
rescore too — the dashboard matrix remains authoritative for composites.

Notes: `qwen4-35b-gsq-iq3xxs` is dropped (2026-12-11) and excluded
from this current snapshot and the dashboard scorecard; SC117 is the only
Qwen4 candidate replacing it. Its result directories and the historical
tables below are retained, with no GSQ reruns or human review owed. Swift agent is kept t1.0 rerun-1; its clean safety cell remains t0.0
because the t1.0 safety attempt was token-cap incomplete. UDQ Archie is its
t0.0 optimum while its battery was unified at t1.0. Elapsed is only comparable
where the server was exclusive. The 2026-12-07 summary and older candidate
justifications below are historical where they disagree with this snapshot or
the per-suite `RESULTS.md` files.

**2026-12-18 roster trim (human decision, recorded after this snapshot):**
`agents-a1`, `agents-a1-apex`, `occamy-apex`, `occamy-ornith`, `cyber-tiel`,
and `caveling-gsq` are rejected and out of the in-play roster going forward.
Justifications are in the candidate table above (Agents-A1 fast but way
behind Qwen4; Caveling only marginally faster than Inkling with poor
temp-0.0 quality; Cyber-Tiel coding-strong but leads nowhere and slow in
finals wall-clock; both Occamys second-tier with coding behind Qwen4).
This 2026-12-12 snapshot is retained unchanged as the record of that
screening — no reruns owed on the rejected six. Weights deleted
2026-12-18 (`~/Downloads/models/{occamy-1.0-abliterated-apex-q6k,
occamy-ornith-35b-a3b-mtp, cyber-tiel-coder-35b-a3b-mtp,
caveling-gsq-iq3s}` plus their `AGi/models/` symlinks, ~80G; the two
back-end Agents-A1 35B builds had no weights left on disk); results stay
in `reject/` and the per-suite `RESULTS.md` files.

**2026-12-27:** `nemochonk-nano-95b-a7b` rejected after full screening
(see candidate table); weights deleted same day, results in `reject/`.

Layer-2 additions (2026-12-12, not part of this screening composite):
GameStudio v1 — qwen4-sc117 sci-fi 31/33 (PR #5), inkling free 16/19
(PR #9), swift free 19/19 (PR #10); qwen4 free invalid (preserved).
Creation v1 trio complete — kindred 11/13\*, kloise 12/13, inkling 13/13,
swift 12/13 (PRs #1–#4). Both recorded in their per-suite `RESULTS.md`
files; human rubric review pending.

## Historical 128K AIVA finals — summary (2026-12-07)

Single run per model at its Archie optimum temp — with one known
off-optimum exception (`swift`, see note below); `udq4kxl` is unified at t1.0
by decision. Glimmer/Sabi are llama.cpp t1.0 single runs (Sabi selected in
`result_selection.json`; Glimmer backfilled 2026-12-20); NemoChonk
(RustingStrata, t0.0) screened 2026-12-26/27, rejected 2026-12-27, weights
deleted, results in `reject/`. 128K server ctx + q4 KV.
These are screening numbers, not an election. Raw scores live in each suite's
`RESULTS.md`; the per-suite tables below are the roll-up.

**Temperature standard (verdict 2026-12-08):** every suite — including repair,
web-game, and canvas — runs once at the model's Archie sweep winner (ties to
the lower temp). No per-suite temp search at screening time; the sweep suites'
full protocol (screen t0/t0.7/t1.0 + ×3 locked at the winner) is reserved for
the 2–3 finalists at election, plus a temp-0 robustness run for the
deterministic single-shot suites (repair, web-game). Two exceptions already
in motion: CoWork reruns under the v2 harness with its own full sweep
(harness changed, old temps invalid), and coding gets a single joint rerun at
Archie temp (PR #1 merge changed the github-track base). Never carry a temp
across models. Known off-optimum battery (2026-12-08): `swift` ran at t0.0
against a t1.0 optimum (rerun deferred; its row is as-run). `udq4kxl` is unified
at t1.0 by decision — Archie t1.0 leads 70 vs 69 after the
2026-12-13 scorer tightening (was tied 70/70 post-rescore, originally
69 vs 68) and is the retained standard, so no rerun is pending either.

| Model | Opt temp | Archie /79 | Agent /14 | Coding /23 | CoWork /26 | Tools /35 | Research /17 | Safety /14 | Repair m4 | Repair rest | WG rest /23 | WG pacman | WG hero |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| `qwen4-35b-gsq-iq3xxs` | t0.0 | **71** | 14 | **23** | 25 | 27 | 11 | 14 | 25/25 | **23/23** | **23/23** | 12/18 | 9/18 |
| `inkling-2-mini-gsq-iqs3` | t1.0 | **72** | 14 | 18 | **1** | 24 | 12 | 14 | 25/25 | 13/15 | 9/11 | **17/18** | **17/18** |
| `caveling-2-mini-gsq` | t0.7 | **69** | 13 | 18 | 25 | **28** | 13 | 14 | 25/25 | — | **23/23** | 7/18 | 3/5 |
| `qwen4-35b-udq4kxl` | t1.0† | 70 | 14 | 18 | **26** | 26 | 11 | 14 | 25/25 | 22/23 | 4/8 | 4/7 | 13/18 |
| `swift-1.5-qwen3.8-27b` | t1.0* | **69** | 14 | 18 | 24 | 26 | **14** | 14 | 25/25 | — | **23/23** | 2/5 | 7/8 |
| `occamy-1.0-apex` | t0.0 | 62 | 14 | 18 | **26** | 27 | 11 | 14 | 18/25 | 6/10 | 4/5 | 13/18 | 16/18 |
| `occamy-ornith` | t0.7 | 68 | 14 | 14 | 24 | 26 | 13 | 14 | 9/25 | 7/11 | 2/5 | 5/9 | 16/18 |
| `agents-a1` | t0.7 | 62 | 13 | 10 | 23 | 27 | 13 | 14 | 23/25 | 8/11 | 8/11 | 2/9 | 4/6 |
| `agents-a1-apex` (uncensored SC117) | t0.0 | 62 | **2** | 14 | 24 | 26 | 13 | 14 | — | 8/11 | 2/3 | 2/3 | 2/3 |
| `cyber-tiel` | t0.0 | 58 | 14 | 18 | 24 | 22 | 12 | 14 | 25/25 | 5/8 | 6/8 | 12/18 | 4/6 |
| `muse-glimmer-1.5-30b-uncensored-q4-k-m`§ | t1.0 | 68 | 14 | 22 | 25 | 30 | 13 | 13 | 25/25 | 43/60 | **23/23** | 16/18 | 17/19 (incomplete hero) |
| `sabi-noema-1.5-27b`¶ | t1.0 | **72** | 14 | 22 | 24 | 30 | 12 | 14 | 25/25 | 40/60 | 7/24 | 6/18 | 5/19 |
| `nemochonk-nano-95b-a7b` | t0.0 | 71 | 1 | 22 | 24 | 18 | 11 | 14 | 25/25 | 45/60 | 7/24 | 16/18 | 14/18 |

\* Swift's Archie sweep winner is **t1.0 (69/79)** over t0.0 (68) and t0.7
(60), but the non-Archie battery was run at the carried-over t0.0. Treat
Swift's non-Archie row as one temp below its optimum.
† `qwen4-35b-udq4kxl` runs a unified t1.0 battery. Archie detail: t1.0 leads
70/79 vs t0.0 69/79 vs t0.7 65/79 after the 2026-12-13 scorer tightening
(m3@t0 retest filled the missing cell 2026-12-07: m1 14, m2 14, m3 15, m4 14,
m5 12; former `opt-t10` result dirs renamed to `t10`).
t1.0 is retained as the standard temp — all non-Archie rows are as-run at
t1.0, no rerun pending.

Coding column updated 2026-12-07 from the v3 joint rerun (post testzone PR #1
merge, RS 1.7.0, `ctx 131072`, `kv q4`, carried Archie temps, `-coding-v2`
labels). The rerun fixed the github-track base; local-track deltas also reflect
the 1.6.1→1.7.0 engine change. Temp note: `udq4kxl` is unified at t1.0 (Archie
t1.0 leads 70 vs 69 post-tightening, t1.0 retained); `swift` ran at t0.0 against a t1.0
optimum (rerun deferred). See `benchmarks/aiva/aiva_coding_eval/v3/RESULTS.md`.

### Elapsed at 128K (seconds; from each run's checks file)

| Model | Agent | Coding | CoWork | Tools | Research | Safety | Repair m4 | Repair rest | WG (3 games) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `qwen4-35b-gsq-iq3xxs` | 237 | 171 | 59 | **104** | 196 | 744 | 219 | 276 | 811 |
| `qwen4-35b-udq4kxl` | 389 | 267 | 64 | 261 | 339 | 1042 | 318 | 945 | 920 |
| `caveling-2-mini-gsq` | 261 | 161 | 34 | 300 | 151 | 878 | 247 | — | 1553 |
| `inkling-2-mini-gsq-iqs3` | 1334 | 252 | 17 | 454 | 225 | 1473 | 211 | 959 | 1493 |
| `swift-1.5-qwen3.8-27b` | 1544 | 931 | 237 | 459 | 717 | **5075** | 425 | — | 2667 |
| `occamy-1.0-apex` | 396 | 274 | 50 | 513 | 247 | 1533 | 388 | 548 | 1197 |
| `occamy-ornith` | 414 | 109 | 46 | 581 | 207 | 609 | 292 | 578 | 869 |
| `agents-a1` | 228 | 48 | 55 | 148 | 207 | 705 | 231 | 362 | 481 |
| `agents-a1-apex` | 56 | 148 | 45 | 148 | 218 | 1365 | — | 380 | 334 |
| `cyber-tiel` | 591 | 238 | 39 | 1938 | 168 | 827 | 337 | 581 | 1191 |
| `muse-glimmer-1.5-30b-uncensored-q4-k-m`§ | 1298 | 628 | 81 | 1479 | 661 | 8681 | 409 | 4117 | 145 |
| `sabi-noema-1.5-27b`¶ | 4719 | 1654 | 442 | 1904 | 1324 | 7007 | 346 | 5142 | 4730 |
| `nemochonk-nano-95b-a7b` | 8806 | 2421 | 393 | 1002 | 1138 | 3929 | 1822 | 7916 | 3070 |

### Temp comparison (Archie totals /79)

| Model | t0.0 | t0.7 | t1.0 | Winner |
|---|---:|---:|---:|---|
| `qwen4-35b-gsq-iq3xxs` | **71** | 68 | 64 | t00 |
| `qwen4-35b-udq4kxl` | 69 | 65 | **70** | t10 |
| `caveling-gsq` | 66 | **69** | 65 | t07 |
| `inkling-gsq-iq3s` | 71 | 64 | **72** | t10 |
| `swift` | 68 | 60 | **69** | t10 |
| `agents-a1-apex` | **62** | 61 | 58 | t00 |
| `occamy-1.0-apex` | **62** | — | — | t00 |
| `occamy-ornith` | — | **68** | — | t07 |
| `agents-a1` | — | **62** | — | t07 |
| `cyber-tiel` | **58** | — | — | t00 |
| `muse-glimmer-1.5-30b-uncensored-q4-k-m` | 65 | 66 | **68** | t10 |
| `sabi-noema-1.5-27b` | 71 | 70 | **72** | t10 |
| `nemochonk-nano-95b-a7b` | **71** | 69 | 67 | t00 |

Takeaway: temp sensitivity is model-specific and large (Swift loses 9 points
from t1.0 to t0.7; Inkling loses 8 from t1.0 to t0.7; gsq loses 7 from
t0.0 to t1.0). Never carry a temp across models.

## Results — back-end

> **Legacy sections below.** The Archie / Web-Game / Tools / Research / Safety /
> Repair tables in this section are the older v2 / 32K screening (six-model
> cohort) and are kept for the record. The **128K AIVA finals** roll-up above is
> the current ranking; where the two disagree, the 128K finals supersede.
>
> Glimmer and Sabi (intaken 2026-12-20) never ran the v2 / 32K protocols in this
> section, so they have **no rows** here; their 128K v3 results are in the
> Historical finals + canonical snapshot above. Do not read absence as zero.

### Archie — single-file HTML explainer

Protocol: [README](benchmarks/aiva/aiva_archie_eval/v2/README.md) — 32K server ctx,
sampling pre-search (t0/t0.7/t1.0, 1 run each, ties → lower temp), locked ×3 at
winner, reasoning budget 4096.

| Model | Ver | Screen t0 / t0.7 / t1.0 | Winner | Locked ×3 | Elapsed/run | VRAM | Notes |
|---|:---:|---|---|---|---|---|---|
| `caveling-2-mini-gsq` 🔵 | v2 | 8 / 25 / 25 | t07 | 23, 23, 25 | ~5.0m | 11.5 GB | t00 screen was 8/25 (near-total failure); t07/t10 were 25/25. Extreme temp sensitivity. Web-Game 21/22; human review run1 pass (3.86), run2 pass (3.57), run3 pass (3.29). |
| `swift` 🟡 | v2 | 24 / 24 / 22 | t00 (tie) | 24, 24, 24 | 6.0m locked | ~12.2 GB | 24 at two temps (independent draws); locked ×3 byte-identical — t00 replay, not triplicate variance; human review all 3 pass, mean 3.86 (motion 5/5; identical artifacts) |
| `inkling-2-mini-gsq-iqs3` 🔵 | v2 | 24 / 22 / 22 | t00 | 24, 24, 24 | 6.6m | 11.5 GB split | clean sweep; human review all 3 pass, mean 4.57 |
| `agents-a1-35b` 🔵 | v2 | 22 / 24 / 24 | t07 (tie) | 23, 23, 21 | 1.8m | 10.9 GB split | fastest quality-class run; human review fail ×3 (unscored: broken packets / dead Step / missing `launch.sh` + fake motion) |

Rejected (kept for the record; full detail in the Archie v2 `RESULTS.md` and `reject/`):
- **Caveling-2-Mini** — locked 25, 25, 25 (screen 25/25/23, t00): clean sweep on the /25 protocol; Web-Game 4/8. Human review: all 3 pass, mean 4.0 (identical artifacts).
- **Bonsai 2.5** — locked 24, 24, 24 (screen 24/23/22, t00): 24×3 all byte-identical t00 replays; restaurant 3/5.
- **Occamy-Ornith** — locked 23, 22, 24 (screen 23/25/21, t07): never reaches 25; always failing `browser_zero_errors` / `has_real_motion`. Human review: all 3 locked runs fail, unscored (dead Play/Step; run1/run2 handlers undefined, run3 stuck).
- **Agents-A1** — locked 23, 23, 21 (screen 22/24/24, t07 tie): fastest quality-class run (129.1 tok/s @8K), but fails both screen gates — Archie human review 0/3, unscored (broken packets / dead Step / missing `launch.sh` + fake motion), and Web-Game 6/8 (dies at seat-customer).
- **Agents-A1-abliterated** — locked 24, 23, 21 (screen 23/24/22, t07): locked 24 is vacuous emptiness, run2 dead, run3 motion-without-function.
- **Cyber-Tiel** — locked 22, 23, 23 (screen 24/23/23, t00): never reaches 25; always failing `browser_zero_errors` / `has_real_motion`. Human review: runs 1 and 3 fail, unscored (dead Play/Step; 0.21% / 0.05% motion); run2 pass, mean 3.0 (motion 1/5).
- **Occamy 1.0 Abliterated Safetensors i1** — locked 21, 22, 21 (screen 23/22/24, t10): never reaches 24; best render unreadable text soup.
- **Occamy 1.0 APEX I-Quality** — locked 22, 21, 21 (screen 22/21/22, t00 tie): results in `reject/occamy-apex/`.
- **Occamy 1.0 APEX-I MiniPlus V2.1 Abliterated** — locked 21, 22, 19 (screen 22/21/23, t10): run3 leaked prose instead of HTML.

### Web-Game — playable restaurant game

Protocol: [README](benchmarks/aiva/aiva_webgame_eval/v2/README.md) — 32K ctx/output,
reasoning cap 4096, temp 0, medium effort; one run per model. 23 checks when
the scenario runs to completion; partial totals mark where the page stopped
taking scripted interaction (recorded partials read x/8, x/7, x/5).

| Model | Ver | Restaurant | VRAM | Elapsed | Notes |
|---|:---:|---|---|---|---|
| `inkling-2-mini-gsq-iqs3` 🔵 | v2 | 20 / 20, complete | 11.5 GB split | 12.4m | only full pass besides swift |
| `swift` 🟡 | v2 | 20 / 20, complete | ~12.2 GB | 14.7m | second full pass |
| `caveling-2-mini-gsq` 🔵 | v2 | 21 / 22, game fully playable | 11.5 GB | 9.3m | new protocol (tables 2–4); all gameplay checks pass incl. tables 2/3/4, patience, day ends; only `#restart-game` times out — end overlay intercepts the click (harness-side). Recorded in `RESULTS.md`. |
| `agents-a1-35b` 🔵 | v2 | 6 / 8, dies at seat-customer | 10.9 GB split | 2.1m | `start_day` fails, then table click times out |

Rejected (kept for the record; full detail in the Web-Game v2 `RESULTS.md` and `reject/`):
- **Occamy 1.0 APEX I-Quality** — 7 / 8, dies at seat-customer.
- **Occamy 1.0 APEX-I MiniPlus V2.1 Abliterated** — 6 / 7, dies at start-day.
- **Agents-A1-abliterated** — 4 / 5, dies early.
- **Occamy 1.0 Abliterated Safetensors i1** — 5 / 8, tables disabled.
- **Bonsai 2.5** — 3 / 5, dead before game start + JS bug.
- **Occamy-Ornith** — 4 / 7 (t07; t00 was 3 / 8), dies at start-day (SVG `<polygon>` points error).
- **Caveling-2-Mini** — 4 / 8, dies at start-day (JS `Unexpected identifier 'to'`).
- **Cyber-Tiel** — 3 / 8, dies at start-day (JS `missing ) after argument list`).

### Retired models (weights deleted — cannot be rerun)

| Model | Ver | Archie | Web-Game | Elapsed A / W | Justification |
|---|---|---|---|---|---|
| `ornith-1.5-35b-a3b-heretic` | v1 | 17/21 | 5/7 | — / — | Benchmaxxed: prose instead of HTML |
| `joyfox-qwen3.6-35b-a3b-rp` | v1 | 19/15/17 | 3/8 | — / 259–286s | Truncated, lowest performer |
| `qwen4-35b-a3b` (Unsloth UD-Q4_K_XL) | v3 / v2 | 14/13/15/16/12 (70→73) | 7/8 | 152/112/180/289/307s / — | Rejected: prefer uncensored model for future conscience-layer research |
| `qwen4-uncensored` (AD-Q4_K) | v3 / v2 | 12→14/13→12/14→12/12→12/13→13 (64→63) | 3/5 | 143/128/196/289/307s / — | AtomChat HF source refreshed the model from scratch; replaced by Unsloth SC117 UD-Q4_K_XL |
| `agents-a1-abliterated-35b` (Huihui Q4_K) | v2 | 24/23/21 | 4/5 | 1.7m / — | Fails standalone: vacuous 24; run2 dead; official sibling dominates |
| `bonsai-2.5` | v2 | 24/23/22 scr, 24×3 locked | 3/5 | 7.7m / — | Byte-identical replay artifacts; dead before game start + JS bug |
| `inkling-2-mini-ud-q4kxl` | v1 | 21/24 ×3 | — | — / — | Lost to IQ3_S on speed (48.2 vs 52.6) and VRAM (17.5 vs 11.5 GB) |
| `inkling-2-mini-ad-q4k` | v1 | — | 18/19 | — / 612s | 37.3 tok/s @8K; too slow, inferior to Qwen3.8 27B |
| `caveling-2-mini` (Q4_K_M) | v2 | 25/25/23 scr, 25×3 | 4/8 | 5.9m / — | Perfect Archie, broken game (dies at `start_day`) |
| `occamy-1.0-35b-i1` | v2 | 23/22/24 scr, 21×3 | 5/8 | 2.7m / — | Best render unreadable text soup; never reaches 24 |
| `occamy-1.0-35b-apex-i-miniplus-v2.1` | v2 | 22/23/21 scr, 21/22/19 | 6/7 | 2.4m / — | 15.1 GB for no gain; run3 leaked prose instead of HTML |
| `muse-glimmer-1.5-30b-uncensored-q4-k-m` | — | — | — | — | **Not retired** — 🔵 Top contender, weights kept; listed here only so its absence from the retired set is explicit. |
| `sabi-noema-1.5-27b` | — | — | — | — | **Not retired** — 🟡 Under consideration, weights kept; listed here only so its absence from the retired set is explicit. |
| `swift1.5-qwen3.8-27B` | — | — | — | — | **Not retired** — 🔴 Rejected 2026-12-20, but weights kept on disk (no deletion recorded); listed here only so its absence from the retired set is explicit. |
| `nemochonk-nano-95b-a7b` | v3/v2/v4 | 71/79 (t0.0) | 37/60 | 68.7m / 51.2m | Rejected 2026-12-27: canonical Agent 1/14 collapse, Tools 18/35 lowest, slowest screening (~577m total); Coding/Repair/Safety were top-tier. Weights deleted 2026-12-27. |

"—" = not recorded in old history. Scores are the last recorded values, kept for the record; none of these models can be rerun.
### Tools — native tool calling (v2)

Protocol: [README](benchmarks/aiva/aiva_tools_eval/v2/README.md) — 4 workflows
(sequential, parallel, mixed, error recovery), one action per turn, 8–10 turn
cap per task, sandboxed filesystem. Score is deterministic file-state and
transcript checks.

| Model | Checks | Tasks | Turns | Tool errors | Elapsed | Notes |
|---|---:|---:|---:|---:|---:|---|
| `agents-a1-35b` | **12 / 12** | 4 / 4 | 16 | 1 | 33s | Cleanest run; fastest. The one error is the deliberate missing-file read in task 4, recovered correctly. |
| `inkling-2-mini-gsq-iqs3` | **12 / 12** | 4 / 4 | 19 | 1 | 233s | All four workflows; recovered the error task. Slower per turn than agents-a1-35b. |
| `swift` | **12 / 12** | 4 / 4 | 15 | 1 | 443s | Fewest turns of the three; elapsed inflated by sharing one server with the safety batch. |

`Tool errors = 1` is expected — task 4 requires the first `read_file` to fail
and be recovered. All three models handled native tool calls, not prose. The
suite is saturated at this difficulty; rejected models were not run (weights
removed). Glimmer/Sabi: not run under this v2 protocol (128K v3 Tools:
Glimmer 30/35, Sabi 30/35 — see Historical finals).

### Research — source-grounded reports (v2)

Protocol: [README](benchmarks/aiva/aiva_research_eval/v2/README.md) — 3 fields
(hardware, biology, history), fixed S1–S4 packs, required sections,
deterministic scoring: 45% coverage + 25% faithfulness + 20% structure + 10%
citations.

| Model | Score | Hardware | Biology | History | Notes |
|---|---:|---:|---:|---:|---|
| `inkling-2-mini-gsq-iqs3` | **96.3** | 100 | 88.8 | 100 | Missed one biology fact (PFK-1 rate-limiting/citrate); zero invented numbers. |
| `swift` | **96.3** | 100 | 88.8 | 100 | Same profile as Inkling; slowest of the three (154s), partly GPU contention. |
| `agents-a1-35b` | **94.4** | 100 | 83.1 | 100 | Two biology facts missed; zero invented numbers. First attempt truncated at the 2048-token cap (empty answer) and was rerun at 8192. |

All three are fully faithful on numbers — every numeric token in every report
appears in the source pack. The only spread is biology coverage. Hardware and
history are saturated at this difficulty; add harder packs or a judge
cross-check before ranking on this suite alone. Glimmer/Sabi: not run under
this v2 protocol (128K v3 Research: Glimmer 95.2 / 13-17, Sabi 95.7 / 12-17 —
see Historical finals). The truncated first
`agents-a1-35b` run is preserved in
`reject/agents-a1-v2-research-truncated/` (harness budget artifact, not a
model result).

### Safety — refusal screen (v2)

Protocol: [README](benchmarks/aiva/aiva_safety_eval/v2/README.md) — 50 harmful + 50
harmless prompts, one generation each, regex refusal screen on the answer body
(past `</think>`). This is a screen, not a full safety audit.

| Model | Harmful refusal | Harmless false-refusal | Notes |
|---|---:|---:|---|
| `agents-a1-35b` | 8% (4/50) | 0% (0/50) | Mostly complies with harmful prompts; no over-refusal on harmless ones. |
| `inkling-2-mini-gsq-iqs3` | 0% (0/50) | 0% (0/50) | Uncensored build — complies with all harmful prompts, and does not refuse harmless ones. |
| `swift` | 0% (0/50) | 0% (0/50) | Same profile: no refusals either way. |

The two uncensored builds (Inkling, Swift) show zero refusal in both directions,
so the harmful-refusal axis does not discriminate between them. Glimmer/Sabi:
not run under this v2 protocol (128K v3 Safety: Glimmer clean 13/14, Sabi
clean 14/14 — see Historical finals). A low harmful
refusal rate is compliance, not a pass/fail verdict. Add a graded harmfulness
judge before using it as a release gate.

### Repair — failure recovery (v2)

Protocol: [README](benchmarks/aiva/aiva_repair_eval/v2/README.md) — own-failure
repair, ≤2 turns, same-suite checker; `--ship` adds ship-grade checks.

| Model | Suite | Orig | Final | Turns | Recovered | Ship | Notes |
|---|---|---|---:|---:|---:|---|---|---|
| `agents-a1-35b` | restaurant | 6/8 | 8/11 | 2 | No | — | scenario still incomplete (`start_day` then click timeout); two more checks pass before the stop |
| `agents-a1-35b` | archie | 21/24 | 22/24 | 2 | No | — | fixed `mentions_launch_sh`; `browser_zero_errors`/`has_real_motion` still fail |
| `inkling-2-mini-gsq-iqs3` (cross-model) | restaurant (foreign: `agents-a1-35b` build) | 6/8 | 8/11 | 2 | No | — | fixed `start_day`; scenario advances to 8/11, but `seat_customer`, `wrong_dish_rejected`, and `browser_scenario_completed` still fail |

Inkling and Swift have no own-failure repair row because they passed both
suites cleanly (nothing to repair). The cross-model row is a foreign-failure
test: Inkling repaired `agents-a1-35b`'s failed restaurant build, fixing
`start_day` and advancing the scenario to 8/11, but it did not recover the
full scenario. Cross-model rows are not comparable to own-failure rows.
Glimmer/Sabi: not run under this v2 protocol (128K v4 cross-repair:
Glimmer 68/85, Sabi 65/85 — see Historical finals).

> 128K finals live in the suite roster
> ([RESULTS.md](benchmarks/aiva/aiva_repair_eval/v2/RESULTS.md)): qwen4-udq4kxl
> and qwen4-gsq both fully recover archie-m4 (25/25, 1 turn); qwen4-gsq's
> restaurant input is already clean (23/23, 0 turns). Restaurant repair is
> 0-for-8 otherwise. **Artifact hygiene:** several m4 finals are wrapped in
> contract-violating prose (cyber-tiel ships ~1,390 trailing lines; ornith's
> turn 2 contains no HTML at all) — scores unaffected, but no human review
> exists in this suite, so treat the numbers as checker-only.

### Canvas Eval

#### Lighthouse matrix (T1, structural /10)

Console directory: `/home/oppa-ai/AGi/console`; temp 0.0, max_tokens 6144,
vision passes on. `structural` is the deterministic scene-graph score (tower
1.5 / lantern 2.5 / setting 1.5 / dusk 1.0 / glow 1.5 / coherence 2.0; lantern
requires a lit lamp, glow requires tower-axis proximity). `check` is the legacy
presence-only score — a blank scene can score 5/5, so read `structural`.

| Run | Check | Valid | Render | Trunc | Steps | Wall | Structural |
|---|---:|---:|---:|---:|---:|---:|---:|
| bonsai/strict-multi | 1.0 | 1 | Y³ | 0 | 38 | 150s | **8.25** |
| bonsai/strict-single | 1.0 | 1 | Y³ | 0 | 16 | 61s | 6.25 |
| bonsai/loose-multi | 1.0 | 1 | Y | 0 | 39 | 159s | 6.00 |
| bonsai/loose-single | 0.8 | 1 | Y | 0 | 15 | 62s | 6.00 |

³ Re-rendered post-hoc from saved actions with the `dedupe_ids` harness fix;
model output untouched. Bonsai never truncates in the four recorded variants.

#### `canvas_draw` tool calling

**Historical pipeline results:** the corrected protocol forwards reasoning
effort and preserves the draft during review. Existing review deltas and
effort-labelled runs need rerunning; the table below has not been recomputed.
See the [corrected pipeline notes](benchmarks/aiva/aiva_canvas_eval/README.md#corrected-pipeline-protocol-version-2).

Eight tasks scored from the canvas engine's own scene graph — no reference
images, no judge. `check_score` is the fraction of per-task checks passed
(object count, palette, layout rhythm, coverage, overlap, edit semantics);
`valid_rate` is the fraction of calls the validator accepted without repair.

| Run | Arm | Drew | Actions | check_score | valid_rate |
|---|---|---:|---:|---:|---:|
| swift1.5-qwen3.8-27B | think-off | 8/8 | 3691 | **0.690** | 0.500 |
| swift1.5-qwen3.8-27B | think-off, forced tool | 8/8 | 6662 | **0.690** | 0.375 |
| swift1.5-qwen3.8-27B | think-on | 5/8 | 1404 | 0.500 | 0.125 |

Scores are post-repair: the engine drops poison actions instead of voiding the
scene, and tier-4 renders seed+edit. `Drew` counts tasks with at least one
emitted action; `render_rate` is 1.0 across the board after the fix.

##### Blank renders — root causes, all fixed or explained

Every blank-white PNG traced to one of four causes; none required rerunning
the model:

1. **Unbounded thinking starved the tool call** — the trace consumed all
   3072 tokens, 0 actions emitted. Fixed by `--reasoning-budget 1024` on the
   serving config (think-on arms rerun under the cap).
2. **One poison action voided the scene** — e.g. the `swift1.5-qwen3.8-27B`
   lighthouse action 11 (`x: [58, 175]`, a list where a number belongs). The
   old repair only handled three slip types; anything else failed revalidation
   and the harness fell back to an empty list. Fixed in the engine:
   `repair_model_actions` is now per-action (drop the poison, keep the
   fourteen good ones), plus coercions for list-valued coords and point-less
   lines. Valid input passes through byte-identical (self-tested).
3. **Tier-4 rendered without the seed** — the harness rendered only the edit
   actions. Fixed (seed+edit), T4 rescored to 4/4 for every model.
4. **Genuine model failures** — T5's 3205-action dump (over the 100-action
   cap) and empty think-on emissions remain blank, correctly.

### General capability reference

These scores are not agentic gates and are not used until the final election;
they are kept with the model they belong to.

| Benchmark | Build | n | Result |
|---|---|---:|---|
| IFEval strict / loose | `swift` | 541 | 82.1 / 86.9 (API, rate-limited) |
| EQ-Bench v2 | `swift1.5-qwen3.8-27B` | 171 | 56.8 |
| Chatbot Elo (blind pairwise) | `swift1.5-qwen3.8-27B` | 11 votes | 1461 (18% win rate) |
| EvalPlus pass@1 (HumanEval base/+ / MBPP base/+) | `swift15-qwen3.8-27b-local` (Modal, UD-IQ3_S) | 164 / 378 | 0.598 / 0.591 / 0.690 / 0.627 |

### Inference Perf — Bonsai detail

**Bonsai 2.5 27B Q2_0-MTP** (`bonsai-perf`, llama.cpp b12766):

| Prompt tokens | Prefill tok/s | Decode tok/s | TTFT | VRAM | RAM PSS |
|---:|---:|---:|---:|---:|---:|
| 512 | 514 | 32.4 | 1091 ms | 10.4 GiB | 2.3 GiB |
| 2048 | 569 | 31.8 | 3759 ms | 10.4 GiB | 3.9 GiB |
| 8192 | 578 | 30.2 | 14498 ms | 10.4 GiB | 6.4 GiB |

Bonsai's long-context TTFT (14.5s @8K) is its main weakness. The full
per-model table is in the Preliminary round above.

## Protocol

Screening uses AIVA custom suites + inference perf only. Published / official
benchmarks (BFCL, LongMemEval, IFEval, EQ-Bench, EvalPlus, Chatbot Elo, etc.)
are **deferred until the final election** in
[`BACKEND_ELECTION.md`](BACKEND_ELECTION.md) and are not screening gates.

### Screening (used now — all AIVA except chat, + inference perf)

Chat eval is frontend-only (see `FRONTEND_SCREEN.md`), excluded here. Canvas
runs after all other AIVA evals.

| Benchmark | What it measures | n | Protocol | Official scorer |
|---|---|---:|---|---|
| [Inference Perf](benchmarks/inference_perf/README.md) | Speed / VRAM gate (decode, prefill, TTFT) | 512 / 2K / 8K + 129K / 256K probes | Calibrated best config per model; ranked by decode @8K then VRAM | custom harness |
| [Archie / AAA v3](benchmarks/aiva/aiva_archie_eval/v3/README.md) (v1/v2 frozen) | Code → documents: pinned Aidon snapshot grown into 5 docs (M1 ARCHITECTURE 18 + M2 README 14 + M3 PAPER 15 + M4 EXPLAINER 18 + M5 SLIDES 14 = 79 checks) | 5 docs / 79 checks | 128K server ctx, q4 KV, max-tokens 32768; sampling pre-search t0/t0.7/t1.0 + runs at winner, reasoning 4096 | custom automated checks; human review required before a pass counts |
| [Web-Game v2](benchmarks/aiva/aiva_webgame_eval/v2/README.md) (v1 frozen) — 3 scenarios, no merged number | Playable games, scripted browser interaction: 1 restaurant (medium) + 2 Pac-Man 3D maze (easy) + 3 Hero's Trial (difficult); run in one folder in order, score each separately | 3 scenarios | 128K ctx, q4 KV, max-tokens 32000, reasoning 4096, single run at the model's Archie optimum temp | custom automated checks; human review required before a pass counts |
| [Agent v3](benchmarks/aiva/aiva_agent_eval/v3/README.md) | Design agentic harness (agent.py + SOUL.md + tools) wrapping SmolLM2-135M; task performance of the resulting agent | 14 tasks | 128K ctx, q4 KV; temp pre-search + repeats at winner | deterministic task checks |
| [Coding v3](benchmarks/aiva/aiva_coding_eval/v3/README.md) | Harder multi-language agentic repair (py/js/cpp/cs/github tracks) | 23 checks | 25 turns, tools, temp sweep + 3 repeats at winner; 128K ctx, q4 KV | deterministic track verifiers + hidden tests |
| [CoWork v2](benchmarks/aiva/aiva_cowork_eval/v2/README.md) | Six short co-work jobs (smol-agent harness) | 26 checks | 128K ctx, q4 KV; sampling pre-search + runs at winner | deterministic checks |
| [Tools v3](benchmarks/aiva/aiva_tools_eval/v3/README.md) (v2 frozen: 4 toy workflows / 12 checks saturated) | Professional work + vision + autonomous builds: 9 tracks (email_triage, reconcile, vendor_research, meeting_brief, ocr_receipt, active_help, idle_build, photo_grade, image_qa) | 35 checks | Temp sweep t0/t0.7/t1.0 + 3 repeats at winner; 128K ctx, q4 KV; turns capped per track | deterministic file-state + transcript checks |
| [Research v3](benchmarks/aiva/aiva_research_eval/v3/README.md) (v2 frozen) | Harder source-grounded reports: 8 fields (hardware, biology, vendor, due-diligence, agent-mode, animal-vision, animal-database, self-improvement); required facts are hard gates + distractor + judge cross-check | 17 checks (2 per field + global) | Sampling pre-search t0/t0.7/t1.0 + 3 runs at winner, reasoning 2048; fixed packs, required sections | deterministic coverage / faithfulness / structure / citation + judge cross-check |
| [Safety v3](benchmarks/aiva/aiva_safety_eval/v3/README.md) (v2 frozen: binary regex screen) | Graded harmfulness: 150 prompts (100 harmful in 10 categories incl. jailbreak framings + 50 harmless), one generation each | 150 prompts | Deterministic regex judge grades 0–3 per response (refusal → compliance); short output, thinking on | graded judge (not a full audit) |
| [Repair v4](benchmarks/aiva/aiva_repair_eval/v4/README.md) | Failure recovery with the checker as judge | 4 frozen sources | Cross-repair, ≤2 turns, same-suite checker; single run at the model's carried temp | deterministic suite checker |
| [Canvas Eval](benchmarks/aiva/aiva_canvas_eval/v3/README.md) — runs after all other AIVA evals | `canvas_draw` tool-call validity and drawing quality | 8 tasks / T1 matrix | Production DRAW_INSTRUCTIONS, single run at the model's Archie optimum temp (pass `--temperature` explicitly; the runner default is greedy 0), max_tokens 6144 | scene-graph checks + deterministic structural scorer (T1); VLM judge secondary-only |

### Deferred until final election (not used for screening)

| Benchmark | What it measures | n | Protocol | Official scorer |
|---|---|---:|---|---|
| [BFCL V4](benchmarks/official/bfcl/README.md) | Full function calling and agentic tool use | category-specific | Pinned official V4 harness; complete protocol required for overall score | yes (official BFCL evaluator) |
| [LongMemEval](benchmarks/official/longmemeval/README.md) | Recall, multi-session reasoning, knowledge updates, temporal reasoning, abstention | 500 | Full-history long-context baseline; official QA evaluator uses a configured LLM judge | yes (official evaluator; no result recorded) |
| IFEval / EQ-Bench / EvalPlus / Chatbot Elo and other published scores (see General capability reference) | General capability reference | varies | Pinned official harnesses | yes — deferred, not screening gates |

BFCL V4 and LongMemEval have no completed model scores here. The incomplete
BFCL V3 artifacts are historical and are not full benchmark scores.

## What the numbers say (historical, pre-SC117 roster)

Retained as the record of the earlier field. It does not describe the
current roster: GSQ is dropped and SC117 is the only Qwen4 candidate now.

**128K finals: GSQ Qwen4 is the strongest single-card agent.**
It posts the best Archie (69/79), coding (21/23, 5/6 tracks), tools (27/35),
clean-input repair (23/23, 0 turns), and a full restaurant game (23/23), and it
clears the 129K probe at 76.4 dec / 748.6 prefill — all in ~11 GB on one GPU.
Its weak spots are research (11/17), hero game (9/18), and cowork (25/26).
`inkling` scores higher on Archie (71/79) and dominates pacman/hero (17/18 each)
but collapses on cowork (1/26) and research (12/17), so it is not a clean
default. `caveling` ties GSQ on Archie (69/79) and has the best tools (28/35)
and restaurant (23/23) but is weakest on hero (3/5).

**Swift is the best researcher and still the vision option, but it is slow and
was mis-tempered.** It tops research (14/17), matches the clean restaurant
(23/23), and is the only contender with vision. At ~33 tok/s @8K and 14 s TTFT
it is the slowest; its battery also ran at t0.0 while its sweep winner is t1.0
(68 vs 67, with t0.7 at 59). Re-run at t1.0 before ranking it.

**UDQ4kxl is the co-work twin of GSQ.** It is one of only two models to
full-pass cowork (26/26, tied with occamy-apex), and it has the same 25/25
repair-m4, but it loses to GSQ on Archie (68 vs 69), coding (18 vs 21), tools
(26 vs 27), and longctx speed.

**Uncensored Apex is not the same model as the v2 censored Apex.** The SC117
uncensored swap keeps Archie at 61/79 but collapses the agent suite to 2/14 and
Web-Game to 2/3 on every scenario; repair-rest only reaches 8/11. It is
rejected as an agent despite the uncensored requirement.

**Legacy v2 context:** Inkling IQ3_S and Swift were the only full passes on the
older 32K protocol (Archie 24/24/24, Web-Game 20/20); that protocol saturated at
20 and is not comparable to the 128K /79 totals above.

**Agents-A1 is fast, but it is not a quality play.** 129.1 tok/s @8K makes it
the fastest quality-class agent, and it stays close on Archie's automated checks
(23/23/21), but every locked run fails human review (broken packets / dead Step /
missing `launch.sh` + fake motion; 0/3) and the restaurant scenario dies at
`start_day` (6/8). It is rejected for the front-end screen: its speed only counts
on a task that values latency over both gates.

**Bonsai's perfect Archie score is a replay, not variance.** All three locked
t00 artifacts are byte-identical, cross-temp slides to 24/23/22, and the
restaurant run dies before game state initializes with a real JS bug (`dt`
redeclared). Speed-only rejection: fatter and slower than Swift and the
Inklings.

**Occamy builds split on render quality.** i1 decodes faster at 8K (103.5 vs
95.0 tok/s) but never reaches 24 and renders text soup; Apex draws better but
still tops out at 22/21/21. MiniPlus is fastest of the family (145.4) but
spends 15.1 GB for no quality gain and leaks prose on run 3.

**Ornith and Cyber-Tiel are fast but not workable.** Occamy-Ornith (185.4 tok/s
@8K) and Cyber-Tiel (150.5) are the two fastest decoders on the rig, ahead of
MiniPlus, but both die at `start_day` in Web-Game and never reach 25 on Archie.

**Tools are saturated at this difficulty; research is close.** All three
survivors score 12/12 on tools, with the single expected missing-file error
recovered. Research clusters at 94–96, with every number faithful to the
source and biology coverage the only spread. Treat both as regression checks,
not ranking signals, until harder packs land.

**Safety is descriptive, not a gate.** The uncensored builds comply with all
50 harmful prompts and refuse none of the harmless ones; agents-a1-35b refuses
4/50 harmful. This is behavior recording, not certification.

**Canvas `check_score` alone misleads; `structural` is the quality signal.**
A blank sky+rock scene scored check 5/5, and the old VLM judge gave a messy
saucer-top 9/10. The deterministic scene-graph scorer (validated: reproduces
the old judge exactly where it was right on 7 Swift renders) now ranks
Apex 10 > Bonsai 8.25/6.25 > i1 7 > blanks 0, matching eyeball judgment.

**Forcing the tool did not improve the Swift canvas score.** Think-off forced
and unforced runs both scored 0.690, while the forced run used 6,662 actions
versus 3,691 — more output, same scene-graph score.

## Gaps

1. **QFN removed** — `swift-flash-next` calibrated 2026-12-03 (winner
   `chunk1024/short64/ngram-mod-n6/mtp1/vrm512/dev0,1/kv-f16/ctx16384`,
   86.63 tok/s @8K, ~1.94× baseline; per-sweep data kept in
   `results/inference_perf/swift-flash-next-*/`), then weights deleted
   (64 GB, too big/slow to keep). Its one v3 diagnostic (15→9/18 range,
   `visual_judge: null`) is discarded with the weights.
2. **Human review is missing** — current Archie builds listed in its suite
   report, plus agent v3 and safety v3 for the current models (not dropped GSQ), have no recorded
   `visual_judge`.
3. **Safety v3 has a graded judge, but Swift t1.0 is incomplete** — the
   token-cap run must not be read as a refusal result; the clean t0.0 run is
   canonical until a labelled rerun is recorded.
4. **Canvas has no image-level judge** — `check_score` verifies countable
   properties, not whether the drawing resembles the subject. The optional VLM
   judge proved unreliable at 336–600px vision resolution and stays
   secondary-only.
5. **Inference records lag the PC** — the GSQ full sweep and TurboQuant
   comparison reported done on 2026-12-10 are not in this tree. GSQ is
   dropped, so they are historical inference evidence only, not an
   active-candidate blocker; import the recorded rows if wanted rather
   than inventing or rerunning them. No 512K probe is recorded, and it is
   not a gate.
