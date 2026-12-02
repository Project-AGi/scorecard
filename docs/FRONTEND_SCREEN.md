# AGi Scorecard — Front-end Chat Models

Model benchmark results for the front-end chat role: conversation, persona,
instruction following, and cheap routing. Back-end agentic results live in
[`BACKEND_SCREEN.md`](BACKEND_SCREEN.md); the 2–4B helper reference is in
[`SMALL_MODELS.md`](SMALL_MODELS.md); shared policy is in
[`REPORT_CARD.md`](REPORT_CARD.md).

Each section identifies its scorer and protocol; custom harness checks and
partial historical runs are labeled separately from official benchmark scores.

## Model candidates

| Label | Model / build | Size | Intended role | Status | Justification |
|---|---|---:|---|---|---|
| `ministral3-8b-nymphaea-rp-iq4xs` | Ministral 3 8B Nymphaea RP i1-IQ4_XS (run label: `nymphaea-rp`) | 8B | RP/creative Ministral variant (same speed as IQ4_XS) | 🔵 Top contender  | Better MBPP+ than the Abliterated build; RP-specific chat evaluation still matters. |
| `ministral3-8b-abliterated-iq4xs` | Ministral 3 8B Instruct 2512 Abliterated i1-IQ4_XS (run label: `ministral-iq4xs`; local `/opt/agi/models/ministral3-8b/`) | 8B | Daily-driver router model: fastest, lowest VRAM | 🟡 Under consideration | Active default; fastest prefill, 5.9 GiB VRAM, no IFEval truncations. |
| `ministral3-14b` | Ministral 3 14B Instruct 2512 UD-Q4KXL | 14B | Front-end chatbot for conversation and persona | 🔴 Rejected | Not enough VRAM to load if running together with an agentic model. |
| `joyfox-qwen3.6-35b-a3b-rp` | JoyFox-Qwen3.6-35B-A3B-RP-Aggressive i1-Q6_K + mmproj F16 (RustingStrata 1.4.2, ctx 16384) | 35B-A3B | **2-in-1 chat & agentic** (RP/aggressive MoE) | 🔴 Rejected | Cross-listed from the back-end card because the intended role spans chat and agentic work. 82.6 tok/s decode @8K; consistently truncated (3/8 restaurant v1, 19/15/17 Archie v1), lowest performer. No front-end chat benchmark completed. Model removed 2026-11-30. |

Legend: 🟢 Selected · 🔵 Top contender · 🟡 Under consideration · 🔴 Rejected

In the planned split, visual inputs can be routed to `swift1.5-qwen3.8-27B`, so
Ministral vision is not needed unless the front-end must process images
directly. Scores for the two component models do not predict the routed
Project AGi system; evaluate that system end to end when it is available.

## Preliminary round — front-end

Front-end gates: does it hold a chat turn at acceptable speed and VRAM, and
does it follow the SOUL contract (persona, format, instruction compliance)?

### Inference performance (speed and VRAM usage)

Temp 0, 256 output tokens, 2 reps; VRAM/RAM are sampled peaks; 14B entries
excluded (rejected for VRAM):

| Build | Prompt tokens | Prefill tok/s | Decode tok/s | TTFT | VRAM | RAM PSS |
|---|---:|---:|---:|---:|---:|---:|
| ministral3-8b-abliterated-iq4xs (active default, llama.cpp) | 512 / 2048 / 8192 | 2264 / 2982 / 3124 | 54.4 / 49.4 / 38.1 | 487 ms / 921 ms / 2946 ms | 5.9 GiB | 1.1 / 1.4 / 2.0 GiB |
| ministral3-8b-abliterated-iq4nl (deleted quant, kept for record) | 512 / 2048 / 8192 | 2123 / 2864 / 2985 | 52.4 / 49.9 / 37.3 | 516 ms / 945 ms / 3093 ms | 6.0 GiB | 1.1 / 1.4 / 2.0 GiB |
| ministral3-8b-abliterated-q4km (deleted quant, kept for record) | 512 / 2048 / 8192 | 1952 / 2616 / 2761 | 49.6 / 45.9 / 35.0 | 557 ms / 1040 ms / 3319 ms | 6.4 GiB | 1.2 / 1.4 / 2.1 GiB |
| ministral3-8b-abliterated-udq4kxl (deleted quant, kept for record) | 512 / 2048 / 8192 | 562 / 1007 / 3255 | 49.3 / 46.0 / 35.2 | 1276 ms / 1491 ms / 2185 ms | 6.4 GiB | 1.2 / 1.4 / 2.1 GiB |
| ministral3-8b-nymphaea-rp-iq4xs | 512 / 2048 / 8192 | (identical to IQ4_XS) | 56.3 / 37.9 | 2.9s @8K | 5.9 GiB | (identical) |

All 8B builds are within ~1 pp decode of each other; the active IQ4_XS default
is chosen for zero truncations and the lowest VRAM, not raw speed.

## Results — front-end

### IFEval — instruction following (strict / loose)

| Build | n | Strict | Loose | Truncated |
|---|---:|---:|---:|---:|
| ministral3-8b-nymphaea-rp-iq4xs | 541 | **66.7** | **68.4** | 17 |
| ministral3-8b-abliterated-q4km (Modal) | 541 | 56.6 | 64.1 | 2 |
| ministral3-8b-abliterated-iq4xs (Modal) | 541 | 56.2 | 66.4 | 1 |
| ministral3-8b-abliterated-iq4xs (local, active) | 541 | 55.8 | 63.8 | 0 |
| ministral3-8b-abliterated-iq3s (Modal) | 541 | 49.9 | 56.4 | 39 |
| ministral3-14b | 541 | 65.1 | 71.5 | — |

`ministral3-8b-abliterated-iq4xs` is the active router default: fastest prefill,
6.0 GB VRAM, zero truncations, within ~1 pp of Q4_K_M. Nymphaea-RP is kept as
the second Ministral variant for RP/creative work.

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

Nymphaea trades ~2 pp on HumanEval for +5.5 pp/+6.3 pp on MBPP — the RP
finetune did not cost code ability overall.

### EQ-Bench v2 — emotion recognition

| Model | n | Score | Parseable |
|---|---:|---:|---:|
| ministral3-14b | 171 | 54.8 | 171/171 |

Swift's 56.8 is recorded in the final-candidate reference in
[`BACKEND_ELECTION.md`](BACKEND_ELECTION.md). EQ-Bench v4 / Creative Writing
v3 are pinned but not yet run.

### Chatbot — blind persona preference (Elo)

| Model | Votes | Elo | Win rate | Per-dimension wins |
|---|---:|---:|---:|---|
| ministral3-14b (source label: `ministral`) | 16 | **1539** | 31% | coherence 3/3, overall 5/5, persona 3/3, warmth 5/5 |

Small n — single rater, six scripts. Treat as a directional signal only.
Swift's 1461 (11 votes) is recorded in the final-candidate reference in
[`BACKEND_ELECTION.md`](BACKEND_ELECTION.md).

### Tool-calling reference — Canvas (front-end candidates)

| Run | Arm | Drew | Actions | check_score | valid_rate |
|---|---|---:|---:|---:|---:|
| ministral3-14b | think-off | 8/8 | 36 | 0.595 | 0.375 |

Canvas is an agentic test; this row is kept here only because the model is a
front-end candidate. Full Canvas detail and the blank-render analysis live in
[`benchmarks/aiva/aiva_canvas_eval/README.md`](../benchmarks/aiva/aiva_canvas_eval/README.md#corrected-pipeline-protocol-version-2).

## Protocol

| Benchmark | What it measures | n | Protocol | Official scorer |
|---|---|---:|---|---|
| [IFEval](../benchmarks/official/ifeval/README.md) | Verifiable instruction/format compliance on final responses | 541 | temp 0.0, max_tokens 14336, raw prompt, no system prompt | yes (Google Research scorer, vendored) |
| [IFBench single-turn](../benchmarks/official/ifbench/README.md) | Precise instruction following | 300 | Pinned test data, temp 0, one response, prompt-level loose accuracy primary | yes (pinned official library) |
| [IFBench multi-turn](../benchmarks/official/ifbench/README.md) | Constraint isolation in released fixed conversation history | 1,387 | Pinned `ifbench_constraints/test`, temp 0, generate final response only | yes (pinned official library) |
| [EvalPlus](../benchmarks/official/evalplus/README.md) | Code-generation correctness on HumanEval+ and MBPP+ with expanded tests | dataset-specific | Greedy generation; official sandbox/scorer | yes (official EvalPlus scorer) |
| [EQ-Bench v2 (historical)](../benchmarks/official/eqbench/README.md) | Emotion recognition — rating 4 emotions per scenario | 171 | temp 0.01, max_tokens 60, up to 3 parse attempts | yes (official full-scale) |
| [EQ-Bench v4 / Creative Writing v3](../benchmarks/official/eqbench/README.md) | Applied emotional/social intelligence / judged writing quality | 120 personas / 32 prompts × 3 | Pinned official protocols and judges; v4 uses 16-message conversations; writing temp 0.7, min_p 0.1 | yes (official; runs pending) |
| [Chatbot](../benchmarks/aiva/aiva_chat_eval/README.md) | Persona fit: warmth, coherence, persona, overall | 6 scripts / 21 turns | SOUL.md + timestamp, temp 0.7, blind pairwise rating | human rater; Elo K=32 |

**Thinking mode.** EQ-Bench results remain think-off. Official IFEval does not
prescribe a thinking mode; the current protocol uses each endpoint's normal
default. `--think-off` is a separately recorded IFEval variant, and scores from
different modes should not be compared as one protocol.

## What the numbers say

**Ministral 3 14B is the most likeable model in the small blind persona
sample, while its 8B variants show mixed instruction-following results.** It
wins the blind persona test (Elo 1539); on IFEval, Nymphaea RP leads the tested
Ministral 8B variants, while IQ4_XS remains the active low-VRAM router default.
Ministral 3 14B scored 65.1 strict / 71.5 loose on IFEval. For Project AGi this
is the central tension: SOUL's emoji-and-colon prefix and 1–2 sentence limit are
hard constraints, and "warmest" does not mean "follows the contract".

**Nymphaea beats the default Ministral at MBPP, loses slightly at HumanEval.**
The RP finetune is not a code downgrade: +5.5 pp/+6.3 pp on MBPP against −2 pp
on HumanEval, at identical speed and VRAM.

**The 8B class is a speed/VRAM decision, not a quality spread.** All four 8B
quants decode within ~1 pp, and the active IQ4_XS is chosen for zero
truncations. The 14B is more likeable but cannot co-reside with an agentic
model, so it stays rejected for the two-model split.

## Gaps

1. **IFBench multi-turn pending** — the fixed-history runner (1,387
   constraints) is integrated and a full `ministral3-8b-abliterated-iq4xs` run
   is underway against the local router (resumable output dir
   `benchmarks/official/ifbench/results/multiturn-ministral-iq4xs`). Score it with
   `--stage score` on completion.
2. **EQ-Bench v4 / Creative Writing v3 not run** — pinned official protocols,
   no model scores yet.
3. **Only one human rater for Chatbot** — six scripts, small n; directional
   only.
4. **JoyFox has no front-end chat score** — it was tested as an agentic model
   and rejected before a chat-eval run.
