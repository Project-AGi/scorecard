# AGi Scorecard — Reference: 2–4B Helper Models

Reference data only. These models are not front-end or back-end candidates;
they are kept for comparison as cheap helpers or robot-side models. Role cards:
[`FRONTEND_SCREEN.md`](FRONTEND_SCREEN.md) · [`BACKEND_SCREEN.md`](BACKEND_SCREEN.md) ·
[`REPORT_CARD.md`](REPORT_CARD.md).

Protocols match the corresponding suites in the role cards. Small-model
numbers are not ranked against the 8B+ candidates.

## Inference perf (llama.cpp b12826, temp 0, 256 output tokens, 3 reps)

Ctx 16384; single GPU for the 4B models. Full JSON in
`results/inference_perf/<label>/summary.json`.

| Model | Build | Prompt tokens | Prefill tok/s | Decode tok/s | TTFT | VRAM | RAM PSS |
|---|---|---:|---:|---:|---:|---:|---:|
| minicpm5-2b | MiniCPM5-2B Q8_0 (2.5 GB) | 512 / 2048 / 8192 | 6,247 / 9,028 / 8,183 | 111.1 / 106.6 / 96.6 | 102.7 / 269.7 / 1,147.1 ms | 3.5 GB | 1.0 / 1.3 / 2.5 GB |
| neohorse-1-4b | NeoHorse 4B Q4_K_M (2.6 GB) | 512 / 2048 / 8192 | 2,264 / 3,685 / 4,713 | 88.4 / 87.2 / 82.1 | 262.9 / 607.4 / 1,935.1 ms | 3.9 GB | 1.9 / 2.7 / 4.2 GB |
| agents-a1-4b | Agents A1 4B Q4_K_M (2.6 GB) | 512 / 2048 / 8192 | 2,325 / 3,493 / 4,660 | 88.8 / 88.2 / 82.9 | 361.9 / 710.2 / 1,947.0 ms | 3.9 GB | 2.0 / 3.1 / 4.8 GB |
| agents-a1-4b + mmproj | Agents A1 4B Q4_K_M + mmproj (3.2 GB) | 512 / 2048 / 8192 | 2,337 / 3,503 / 4,594 | 88.8 / 88.4 / 81.2 | 359.4 / 707.6 / 1,968.7 ms | 4.8 GB | 2.1 / 3.2 / 4.9 GB |

minicpm5-2b is ~2.7× faster to decode and prefill than the 4B models and uses
the least VRAM/RAM despite Q8_0. neohorse and agents-a1 are within ~3% of each
other. Adding the Agents A1 mmproj costs ~0.9 GB VRAM with no measurable speed
change (text throughput unaffected).

## IFEval — instruction following (strict / loose)

| Model | n | Strict | Loose | Time |
|---|---:|---:|---:|---:|
| minicpm5-2b | 541 | 85.6 | 87.2 | 82 min |
| neohorse-1-4b | 541 | 79.1 | 83.0 | 113 min |
| agents-a1-4b | 541 | 76.3 | 81.2 | 117 min |

## Historical BFCL V3 responses — incomplete samples

The V3 runner has been removed. These retained response files cover different
fractions of the old 1,240-task local run and are **not official full BFCL
scores**. They are kept temporarily until a complete V4 evaluation is run.

| Model | Correct responses | Coverage | Accuracy on saved subset |
|---|---:|---:|---:|
| minicpm5-2b | 826/1,071 | 86% | 77.1% |
| neohorse-1-4b | 602/745 | 60% | 80.8% |
| agents-a1-4b | 278/423 | 34% | 65.7% |

Coverage and category mix differ, so these subset rates should not be ranked
against one another or compared with BFCL V4 leaderboard scores.

## EQ-Bench v2 — emotion recognition

| Model | n | Score | Parseable |
|---|---:|---:|---:|
| neohorse-1-4b | 171 | **57.0** | 171/171 |
| agents-a1-4b | 171 | 56.7 | 171/171 |
| minicpm5-2b | 171 | 40.4 | 171/171 |

## Canvas Eval — `canvas_draw` tool calling

| Run | Arm | Drew | Actions | check_score | valid_rate |
|---|---|---:|---:|---:|---:|
| neohorse-1-4b | think-off | 8/8 | 73 | 0.595 | 0.750 |
| minicpm5-2b | think-on, budget-capped | 8/8 | 49 | 0.595 | 0.250 |
| agents-a1-4b | think-on, budget-capped | 8/8 | 27 | 0.595 | 0.375 |
| neohorse-1-4b | think-on, budget-capped | 8/8 | 45 | 0.571 | 0.625 |
| agents-a1-4b | think-off | 8/8 | 18 | 0.405 | **1.000** |
| minicpm5-2b | think-off | 8/8 | 22 | 0.310 | 0.375 |

Scores are post-repair (the engine drops poison actions instead of voiding the
scene, and tier-4 renders seed+edit). See the blank-render analysis in
[`benchmarks/aiva/aiva_canvas_eval/README.md`](../benchmarks/aiva/aiva_canvas_eval/README.md#corrected-pipeline-protocol-version-2).

## Notes

- These are reference points, not candidates. The 2B/4B class is ~2–3× slower
  than the 8B front-end default on prefill and uses a fraction of the VRAM.
- Historical and incomplete results are labeled as such; do not rank them
  against full official runs.
