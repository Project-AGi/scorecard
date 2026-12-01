# RustingStrata calibration methodology

How the per-model RustingStrata (RS) launch settings were tuned. The runner and
its metrics are documented in [README.md](README.md); this file covers the
tuning workflow that feeds the RS TOML presets in `AGi/models/rustingstrata/`.

## Scope

One model per TOML preset (RS has no multi-model router). Each preset holds a
single calibrated configuration. Calibration is per-model: a setting that wins
for Inkling (hybrid DeltaNet + ngram-simple) does not necessarily transfer to
a dense model or a MoE.

## Sweep variables

Vary one at a time, holding the others fixed at the current best:

| Variable | What it controls | Observed winners |
|---|---|---|
| `chunk` | Prefill chunk size | 256 (Inkling), 2048 (Occamy), 4096 (Ornith/JoyFox) |
| `short` | Short-prompt chunk size | 32 (all so far) |
| `mtp` | MTP speculative depth | 0 (Inkling/Swift), 1 (Ornith), 2 (JoyFox) |
| `spec_type` | Speculation strategy | `ngram-simple`, `ngram-mod`, `draft-mtp` |
| `n` (ngram) | N-gram order | 6 (Inkling), 12 (Swift `ngram-mod d4`) |
| `thinking_budget` | Reasoning cap (RS) | 2048 (Archie protocol), 4096 (restaurant protocol) |
| `vram_margin` | VRAM headroom (MiB) | 128 (Inkling), 256 (Occamy), 512 (Ornith/JoyFox) |
| `device` | GPU selection | single GPU 0 for 27B-class; multi-GPU only where it measurably helps |
| `ctx` | Context window | 16384 (Archie), 32768 (restaurant) |
| KV cache type | `cache-type-k/v` | default f16; q8 only where tested and beneficial |

## Protocol

- Prompt targets: **512 / 2048 / 8192** user-content tokens
- 2 measured repetitions, 1 warmup per length
- temp 0, max_tokens 256, `cache_prompt=false`, fresh request ID each time
- No system/persona prompt; tokenizer endpoint sizes the input
- Machine otherwise idle; same GPU placement, context, KV type, output length, and
  reasoning config across compared runs

## Winner-picking rule

1. **VRAM fit first** — candidate must fit the target ctx on the available GPUs
   with the configured margin. Reject any that OOM or spill unexpectedly.
2. **Highest decode tok/s at 8K** among survivors.
3. **Verify correctness** on the agentic evals (Archie x3, restaurant sim) — a
   fast config that produces prose instead of HTML or truncates is not a winner.
4. Record the winning values in the model's TOML preset and in `REPORT_CARD.md`.

## Artifacts

Each sweep writes to `diagnostic/scorecard/results/inference_perf/<label>/`:

- `manifest.json` — endpoint, model, generation options, server command lines,
  model files/checksums, machine, pre-run resources
- `requests.jsonl`, `response-*.json`, `resources-*.jsonl` — raw per-request data
- `summary.json`, `summary.csv`, `summary.md` — per-length comparison (warmups and
  failures excluded from speed summaries)

RS also auto-writes its own calibration cache to
`~/.cache/rusting_strata/strata-<model>.json`.

Compare saved runs with:

```bash
./AIVA/scorecard.sh perf compare \
  diagnostic/scorecard/results/inference_perf/<label-a> \
  diagnostic/scorecard/results/inference_perf/<label-b>
```

## Worked example: Inkling 2 Mini

Winning config (see `AGi/models/rustingstrata/inkling-2-mini.toml`):

```
gpu=true, device=0, ctx=16384, chunk=256, short=32, mtp=0,
spec_type="ngram-simple" (n=6), thinking_budget=2048, vram_margin=128,
default f16 KV
```

- Sweep label: `inkling-spec-ngram-simple`
- RS cache: `~/.cache/rusting_strata/strata-Inkling-2-Mini-Uncensored-AD-Q4_K.json`
- Decode: 42.7 / 36.1 / 37.3 tok/s at 512 / 2048 / 8192

## Existing sweeps

| Label | Model |
|---|---|
| `inkling-spec-ngram-simple` | Inkling 2 Mini (winner) |
| `swift-mmproj-spec-winner` | Swift 1.5 Qwen3.8 (UD-IQ3_S) |
| `agents-a1-abl-spec-winner` | Agents-A1 abliterated (35B) |
| `occamy-i1-sweep-vrm256` | Occamy 1.0 i1 |
| `occamy-apex-sweep-baseline` | Occamy 1.0 APEX |
| `bonsai-perf` | Ternary Bonsai 2.5 |
| `ministral-*` | Ministral 3 8B variants |
| `minicpm5-2b-perf`, `neohorse-1-4b-perf` | small models |

Rejected sweeps are retained under `results/inference_perf/reject/`.

## Calibrating a new model

1. Start an RS server with a candidate TOML (copy `inkling-2-mini.toml`, adjust
   `model`/`mmproj`/`addr`).
2. Run the perf sweep across the variables above, one at a time, with a fresh
   label per candidate.
3. Pick the winner by the rule above.
4. Write the winning values into a new TOML preset; add a `REPORT_CARD.md` row
   and (if applicable) an eval run.
5. Keep rejected sweeps in `results/inference_perf/reject/` for trace-back.
