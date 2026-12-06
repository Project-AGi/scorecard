# RustingStrata calibration methodology

How the per-model RustingStrata (RS) launch settings were tuned. The runner and
its metrics are documented in [README.md](README.md); this file covers the
tuning workflow that feeds the RS TOML presets in `AGi/models/rustingstrata/`.

The per-model winner strings are also recorded in `REPORT_CARD.md`
("Calibrated settings"). This document reconstructs the *process*; where a step
was not explicitly recorded at the time it is marked **(recommended)** rather
than stated as history.

## Scope

One model per TOML preset (RS has no multi-model router). Calibration is
per-model: a setting that wins for Inkling (hybrid DeltaNet + ngram-simple) does
not necessarily transfer to a dense model or a MoE.

## Sweep variables

Sweep in this order, one at a time, holding the others at the current best
(this is the order used for Inkling). RS flags override preset values
("flags given here win"), so a candidate needs no file edit:

| # | Variable | Flag | What it controls | Observed winners |
|---|---|---|---|---|
| 1 | `chunk` | `--chunk` | Prefill chunk size | 256 (Inkling), 2048 (Occamy), 4096 (Ornith/JoyFox) |
| 2 | `short` | `--short` | Prompts below this skip batched prefill | 32 (all so far) |
| 3 | `spec_type` | `--spec-type` | Speculation strategy | `ngram-simple`, `ngram-mod`, `draft-mtp` |
| 4 | `n` (ngram) | `--spec-ngram-size-n` | N-gram lookup key length | 6 (Inkling), 12 (Swift `ngram-mod d4`) |
| 5 | `mtp` | `--mtp` | MTP speculative depth (needs an MTP head) | 0 (Inkling/Swift), 1 (Ornith), 2 (JoyFox) |
| 6 | `vram_margin` | `--vram-margin` | VRAM headroom (MB) | 128 (Inkling), 256 (Occamy), 512 (Ornith/JoyFox/Swift) |
| 7 | `device` | `--device` / `--split` | GPU selection | 0 (Inkling); 0,1 (Occamy/Swift/Agents-A1) |
| 8 | `kv` | `--kv` | KV cache format | f16 default; q8 only where tested and beneficial |
| 9 | `ctx` | `--ctx` | Context window | 16384 (Archie), 32768 (restaurant) |

`thinking_budget` is set per model in the preset (`--thinking-budget`); the eval
protocols use 4096 on RS. It is a generation cap, not a speed knob, so it is not
part of the sweep.

## Eval protocols vs calibration

The eval protocols and the calibration sweep are different contexts. The
**eval** protocols (current) are:

- **Archie x3 (RS)**: ctx 16384, temp 0, reasoning/`thinking_budget` 4096.
  llama.cpp uses `--reasoning-budget 2048`.
- **Restaurant (RS)**: 32K ctx/output allowance, reasoning cap 4096, temp 0,
  medium effort.
- Older Archie runs used a 2048 reasoning cap; don't mix them with the 4096
  runs when comparing.

The per-model `thinking_budget` in a preset (e.g. Inkling = 2048) is the
calibration value, not the eval protocol.

## Protocol for the perf sweep

- Prompt targets: **512 / 2048 / 8192** user-content tokens (all sweeps)
- `max_tokens` 256, temp 0, `cache_prompt=false`, fresh request ID each time
- `warmup_per_length` 1 (one sweep used 0)
- Repeats vary in the archive: **1, 2, or 3** (runner default 3). Most
  comparisons used 2; quick sweeps used 1. Use `--repeats 3` or more for
  stable numbers.
- No system/persona prompt; the tokenizer endpoint sizes the input
- Machine otherwise idle; same GPU placement, ctx, KV type, output length and
  reasoning config across compared runs

Run each candidate from the AGi root (the runner uses an existing server, it
does **not** start/stop/reconfigure one, so restart RS with the candidate TOML
first):

```bash
./AIVA/scorecard.sh perf \
  --base-url http://127.0.0.1:8081/v1 \
  --model <alias from /v1/models> \
  --backend RustingStrata-1.5.2 \
  --model-file /opt/agi/models/<model>.gguf \
  --repeats 3 --warmup 1 \
  --label <new-label>
```

Each label must be new — the runner raises `Output already exists` rather than
overwrite `results/inference_perf/<label>/`. The `--backend` value is a free-form
recorded string (e.g. `RustingStrata-1.4.2`, `llama.cpp-b12766`).

## Worked example: Inkling 2 Mini

Winning config (see `AGi/models/rustingstrata/inkling-2-mini.toml`):

```
gpu=true, device=0, ctx=16384, chunk=256, short=32, mtp=0,
spec_type="ngram-simple" (n=6), thinking_budget=2048, vram_margin=128,
default f16 KV
```

The recorded server command for that sweep (`manifest.json` →
`server_processes_before`, RS 1.4.2):

```
rustingstrata serve \
  --model /opt/agi/models/inkling-2-mini/Inkling-2-Mini-Uncensored-AD-Q4_K.gguf \
  --mmproj /opt/agi/models/inkling-2-mini/mmproj-Inkling-2-Mini-Uncensored-BF16.gguf \
  --gpu --addr 127.0.0.1:8081 --ctx 16384 --thinking-budget 2048 \
  --vram-margin 128 --alias inkling-spec --spec-type ngram-simple
```

- Sweep label: `inkling-spec-ngram-simple`
- Manifest: `repeats=1, warmup=1, targets=[512,2048,8192], max_tokens=256`
- RS cache: `~/.cache/rusting_strata/strata-Inkling-2-Mini-Uncensored-AD-Q4_K.json`
- Decode: 42.7 / 36.1 / 37.3 tok/s at 512 / 2048 / 8192
- Prefill: 234.0 / 275.6 / 237.6 tok/s; TTFT 2.3 s / 7.6 s / 34.6 s

## Calibrating a new model — step by step

Run from the AGi root unless a step says otherwise. Every sweep step uses a
**new label**; the runner refuses to reuse one.

### 1. Stage the weights

Put the GGUF and its mmproj under `/opt/agi/models/<model>/` and symlink the
folder into `AGi/models/` so presets use a stable path:

```bash
mkdir -p /opt/agi/models/<model>
mv ~/Downloads/<model>.gguf ~/Downloads/*mmproj*.gguf /opt/agi/models/<model>/
ln -sfn /opt/agi/models/<model> /home/oppa-ai/AGi/models/<model>

# verify the move, then free the source copies:
sha256sum /opt/agi/models/<model>/*gguf
rm -f ~/Downloads/<model>.gguf ~/Downloads/*mmproj*.gguf
```

Watch free space first: `/opt` lives on the smaller filesystem on this rig
(`df -h /`). If the weights will not fit, stage them under
`~/Downloads/models/<model>` and point the symlink there instead.

Inspect the header before choosing a spec strategy — a separate MTP head means
`--mtp-model`, not built-in `--mtp`:

```bash
dd if=/opt/agi/models/<model>/<model>.gguf bs=1M count=2 2>/dev/null \
  | strings | grep -iE 'general\.(name|architecture)|nextn_predict|nextn\.'
```

### 2. Create the starting preset

Copy the template and change five fields (`inkling-2-mini.toml` is the
reference):

```bash
cp models/rustingstrata/inkling-2-mini.toml models/rustingstrata/<model>.toml
```

Then set `model`, `mmproj`, `alias`, `addr = "127.0.0.1:8081"`, and keep
`device = 0` until step 7 tests a split. Start from `chunk 256 / short 32 /
mtp 0 / spec_type "ngram-simple" / vram_margin 128`.

### 3. Start the server and confirm it loaded

RS holds the GPU, so stop any previous instance first. `--preset` is read, and
any flag given here overrides it:

```bash
/home/oppa-ai/RustingStrata/target/release/rustingstrata serve \
  --preset models/rustingstrata/<model>.toml --addr 127.0.0.1:8081 &

curl -s http://127.0.0.1:8081/v1/models | grep '"id"'   # alias must appear
nvidia-smi --query-gpu=index,memory.used --format=csv    # confirm placement
```

If the alias is missing or the process died, read its stderr before sweeping —
usually a bad `model`/`mmproj` path or an OOM at the chosen `ctx`.

### 4. Take a baseline measurement

```bash
./AIVA/scorecard.sh perf \
  --base-url http://127.0.0.1:8081/v1 \
  --model <alias> \
  --backend RustingStrata-1.5.2 \
  --model-file /opt/agi/models/<model>/<model>.gguf \
  --repeats 3 --warmup 1 \
  --label <model>-baseline
```

Read `diagnostic/scorecard/results/inference_perf/<model>-baseline/SUMMARY.md`.
Record decode tok/s at 512/2048/8192 and peak VRAM — that is the line every
candidate must beat.

### 5. Sweep one knob at a time

Restart the server with exactly one flag changed, take a new label, and move to
the next knob only after the winner is known. Follow the order in the
[Sweep variables](#sweep-variables) table. Example for `chunk`:

```bash
pkill -f 'rustingstrata serve --preset models/rustingstrata/<model>.toml'
/home/oppa-ai/RustingStrata/target/release/rustingstrata serve \
  --preset models/rustingstrata/<model>.toml --chunk 2048 \
  --addr 127.0.0.1:8081 &

./AIVA/scorecard.sh perf --base-url http://127.0.0.1:8081/v1 \
  --model <alias> --backend RustingStrata-1.5.6 \
  --model-file /opt/agi/models/<model>/<model>.gguf \
  --repeats 3 --warmup 1 --label <model>-chunk2048
```

Name labels `<model>-<knob><value>` (`-chunk2048`, `-sp-n12`, `-mtp1`,
`-vrm512`, `-dev01`, `-kvq8`). Never change two knobs in one label, and never
compare labels taken at different `ctx`, `device`, `kv`, or `thinking_budget`.

### 6. Pick the winner (procedure recommended)

The archive records the winning *values*, not the decision procedure; the rule
below reproduces those choices.

1. **VRAM fit first** — the candidate must load at the target `ctx` with the
   configured margin; reject OOM or unexpected spill.
2. **Highest decode tok/s at 8192** among survivors (the longest target is where
   prefill/speculation differences show).
3. **Correctness gate** — the step 7 evals must still pass; a fast config that
   emits prose instead of HTML or truncates is not a winner.

```bash
./AIVA/scorecard.sh perf compare \
  diagnostic/scorecard/results/inference_perf/<model>-baseline \
  diagnostic/scorecard/results/inference_perf/<model>-chunk2048
```

### 7. Gate the winner on the agentic evals

A fast config that emits prose instead of HTML or truncates is not a winner.
Restart RS at the eval protocol first: **Archie x3** = `ctx 16384`,
`thinking_budget 4096`, temp 0; **restaurant** = `ctx 32768`,
`thinking_budget 4096`.

```bash
cd diagnostic/scorecard
for i in 1 2 3; do
  ../../AIVA/.venv/bin/python benchmarks/aiva/aiva_archie_eval/archie_eval.py \
    --base-url http://127.0.0.1:8081/v1 --model <alias> \
    --backend rustingstrata --no-reasoning-effort \
    --output benchmarks/aiva/aiva_archie_eval/results/<model>-archie-run$i \
    --label <model>-archie-run$i
done

../../AIVA/.venv/bin/python benchmarks/aiva/aiva_webgame_eval/restaurant_eval.py \
  --base-url http://127.0.0.1:8081/v1 --model <alias> \
  --backend rustingstrata --max-tokens 32768 --reasoning-budget 4096 \
  --label <model>-restaurant-32k \
  --output benchmarks/aiva/aiva_webgame_eval/results/<model>-restaurant-32k
```

Both runners connect to an existing server; neither starts or stops one.
Compare check counts and failures against the model's previous run, not just the
headline score.

### 8. Persist the result

1. Write the winning values into `models/rustingstrata/<model>.toml` (the file
   used in step 2 now becomes the finished preset).
2. Add the model row and the calibrated-settings line to
   `diagnostic/scorecard/REPORT_CARD.md`.
3. Add the eval results to the per-benchmark `RESULTS.md` roster table.

### 9. Archive what lost

Move losing sweep labels into `results/reject/` and losing eval
runs into each benchmark's `reject/` folder (both siblings of `results/`, never nested). Results are kept forever for
trace-back: never delete a result directory, even for a deleted model.

## Artifacts

Each sweep writes to `diagnostic/scorecard/results/inference_perf/<label>/`:

- `manifest.json` — endpoint, model, generation options, server command lines,
  model files/checksums, machine, pre-run resources
- `requests.jsonl`, `response-*.json`, `resources-*.jsonl` — raw per-request data
- `summary.json`, `summary.csv`, `SUMMARY.md` — per-length comparison (warmups
  and failures excluded from speed summaries)

RS also writes a per-model calibration cache to
`~/.cache/rusting_strata/strata-<model>.json`.

## Existing sweeps

| Label | Model |
|---|---|
| `inkling-spec-ngram-simple` | Inkling 2 Mini (winner) |
| `swift-mmproj-spec-winner`, `swift-mmproj-llamacpp` | Swift 1.5 Qwen3.8 |
| `agents-a1-abl-spec-winner` | Agents-A1 abliterated (35B) |
| `agents-a1-4b-perf`, `agents-a1-4b-mmproj-perf` | Agents-A1 4B |
| `occamy-i1-sweep-vrm256`, `occamy-apex-sweep-baseline` | Occamy 1.0 variants |
| `bonsai-perf` | Ternary Bonsai 2.5 |
| `ministral-*` | Ministral 3 8B variants |
| `minicpm5-2b-perf`, `neohorse-1-4b-perf` | small models |

Rejected sweeps are retained under `results/reject/`.

## 2026-12-05 calibration / eval findings (record)

### Locked/applied active presets (RustingStrata 1.5.2, single-card ~11GB target, 128K ctx / q4 KV default for finals)

| Model | Preset (winner) | 16K prefill/decode/TTFT @VRAM | 129K (q4) | 256K (q4) | Notes |
|---|---|---:|---:|---:|---|
| qwen4-35b-a3b | chunk=4096 short=32 spec=ngram-mod n=8 mtp=1 vrm=512 dev=0 kv=q4 | 70 / 1244 / 6.7s @10862 | 50 / 628 @10798 | 39 / 407 @11054 | censored locked |
| qwen4-35b-a3b-uncensored | chunk=4096 short=32 spec=ngram-mod n=8 mtp=1 vrm=512 dev=0 kv=q4 (T2-hybrid) | 89 / 1325 / 6.2s @11182 | 57 / 651 @11022 | 47 / 418 @11054 | over cross-q4 (61/1270, 49/648, 41.5/441/584.8s); +33s TTFT@256K but dominates decode |
| agents-a1-apex (A, own) | chunk=4096 short=32 spec=ngram-mod n=8 mtp=2 vrm=512 dev=0 kv=f16 | 120.7 / 1523 / ~5.4s @11118 | 57.7 / 749 @11068 | 32.3 / 468 @10844 | Q6 confirmed (218 Q6_K + 131 Q8_0 + 63 IQ4_XS + 1 Q4_K); beats ornithB-on-apex |
| agents-a1 (non-apex) | chunk=4096 short=32 spec=ngram-simple n=12 mtp=0 vrm=512 dev=0 kv=f16 | 106 / 1927 / 4.3s @11400 | 49.7 / 846 @11094 | 32.2 / 528 @11094 | baseline claim 144.77/2270 withdrawn (surviving partial 84.6/538) |
| occamy-ornith (B) | chunk=4096 short=32 spec=ngram-simple n=12 mtp=512 dev=0 kv=f16 | 105.3 / 1892 / 4.3s @11382 | 54 / 897 @11086 | 33.8 / 552 @11310 | |
| occamy-1.0-apex (4096) | chunk=4096 short=32 spec=ngram-simple n=12 mtp=0 vrm=512 dev=0 kv=f16 | 98 / 1797 / 4.6s @11382 | 48.5 / 810 @11054 | 31.3 / 510 @11054 | |
| cyber-tiel (trial) | chunk=4096 short=32 spec=ngram-simple n=12 mtp=0 vrm=512 dev=0 kv=q4 | 101.8 / 1825 / ~4.5s @11080 | 52 / 867 @11086 | 34 / 545 @11094 | un-rejected trial; must prove in Archie/WebGame finals |

Open: KV f16→q4 flip still possible for apex-A/agents-a1/ornith/occamy-apex (qwen4+cyber precedent). Swift 1.5.2 decode collapse accepted (~32 vs ~86 on 1.4.5); full re-sweep only if elected idle finalist.

### Archie v3 128K temp-sweep (2026-12-05, rescored M1–M4)
- qwen4 **t0.0 = 70/79** (14/13/15/16/12) — optimum. t1.0 = 66/79 (M4 drops 16→12) **NO-GO**.
- qwen4-uncensored t0.7 = 63/79 baseline; t1.0 = 63/79 but worse shape (M4 10 vs 12, M5 11 vs 12, M4 403s) **NO-GO** vs t07. t0.0 head-to-head queued (also confounded by quant AD-Q4_K_M vs UD-Q4_K_XL).
- M1–M4 rescored from saved artifacts with fixed extractors (M2 recovered 1/14 → 12–14 everywhere; M4 browser checks rerun). M5 unchanged. No regeneration.

### WebGame v2 harness-fix rescore (PR #50 phase-wait, 2026-12-05)
- Archived 16K rows re-checked from saved HTML (no regeneration): 16/17 identical, 1 recovery (inkling-iqs3 restaurant 20→21/22). Phase-wait bug undercounted, never corrupted artifacts; archived scores stand.
