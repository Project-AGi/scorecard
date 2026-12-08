# Inference performance — results

Single-card (~11 GB usable) back-end roster. Every speed cell is
**TTFT / prefill / decode**: seconds to first token, server prefill tok/s,
server decode tok/s. Long-context cells are a 129024-token prompt in a
131072 context, or a 258048-token prompt in a 262144 context.

Measured with [`inference_perf.py`](inference_perf.py) (512 / 2K / 8K prompt
tokens, 256 output, greedy, 1 warmup + 3 measured reps) and
[`long_context_test.py`](long_context_test.py) (128K + q4 KV unless noted).
See [README.md](README.md) for the metric definitions and
[CALIBRATION.md](CALIBRATION.md) for the knob sweep that produced each row's
settings.

> **Status:** the roster below is **RustingStrata 1.6.1**. A 1.7.0 smoke run of
> qwen4-gsq is in [1.7.0 preview](#170-preview-qwen4-gsq-same-winner-flags); the
> full 1.7.0 refresh is scripted (`v2_rs170.sh`) and pending. Rows still on
> 1.5.2 are marked; they predate the 1.6.1 recalibration and are not directly
> comparable.

## Single-card roster

Optimum temp is the Archie v3 sweep winner (a task-suite property), not an
inference flag; it is listed here only so the speed row and the eval row can be
matched. `—` means no run exists at that length.

| Model | Quant | Engine | Knobs (winner shape) | 512 | 2K | 8K | 129K | 256K | Peak VRAM | GPUs | Opt temp |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `qwen4-35b-gsq-iq3xxs` | GSQ-RCO IQ3_XXS | 1.6.1 | chunk4096 / ngram-mod n6 / mtp0 / short16 / dev0 / q4 | 1.01 / 520 / 67.8 | 2.80 / 735 / 68.9 | 9.58 / 856 / 73.4 | 172.67 / 749 / 76.4 | 530.82 / 487 / 61.4 | 11.0 GB | 1 | t0.0 |
| `qwen4-35b-udq4kxl` | SC117 UD-Q4_K_XL | 1.6.1 | chunk256 / ngram-simple n12 / mtp0 / short32 / dev0 / q4 | 2.32 / 227 / 67.1 | 2.28 / 910 / 74.7 | 6.35 / 1295 / 76.3 | 624.89 / 207 / 55.5 | 1539.10 / 168 / 50.9 | 10.9 GB | 1 | t0.0³ |
| `inkling-2-mini-gsq-iqs3` | GSQ-RCO IQ3_S | 1.6.1 | chunk256 / ngram-simple n12 / mtp0 / dev0,1 / f16 | 0.74 / 764 / 55.1 | 2.65 / 792 / 54.2 | 11.08 / 745 / 52.7 | — | — | 11.5 GB | 1–2 | t0.0 |
| `caveling-2-mini-gsq` | GSQ-RCO IQ3_S | 1.6.1 | chunk2048 / ngram-mod n6 / mtp0 / dev0,1 / f16 | 0.91 / 685 / 46.7 | 3.01 / 722 / 47.0 | 12.76 / 653 / 54.9 | — | — | 11.5 GB | 1–2 | t0.7 |
| `swift-1.5-qwen3.8-27b` | UD-IQ3_S MTP | 1.6.1 | chunk256 / ngram-simple n12 / mtp0 / dev0,1 / f16 | 1.69 / 327 / 29.1 | 4.04 / 520 / 33.1 | 14.01 / 589 / 33.8 | — | — | 12.2 GB | 2 | t1.0¹ |
| `occamy-1.0-apex` | APEX-I | 1.5.2² | chunk4096 / own recipe / dev0 / q4 | 1.13 / 463 / 100.8 | 3.48 / 591 / 95.4 | 12.88 / 637 / 101.5 | 159.73 / 810 / 48.5 | 506.17 / 510 / 31.3 | 11.1 GB | 1 | t0.0 |
| `occamy-ornith` | Ornith | 1.5.2² | chunk4096 / own recipe / dev0 / q4 | 1.01 / 518 / 112.9 | 1.55 / 1330 / 110.5 | 4.35 / 1892 / 105.3 | 144.19 / 897 / 54.0 | 467.54 / 552 / 33.8 | 11.1 GB | 1 | t0.7 |
| `agents-a1` | Q4_K_M | 1.5.2² | chunk4096 / own recipe / dev0 / q4 | — | — | 7.76 / 1108 / 84.3 | 152.87 / 846 / 49.7 | 489.65 / 528 / 32.2 | 10.9 GB | 1 | t0.7 |
| `agents-a1-apex` (uncensored SC117) | APEX-I | 1.6.1 | chunk4096 / ngram-mod n8 / mtp2 / dev0 / q4 | — | — | 5.00 / 1647 / 121.5 | 165.79 / 780 / 58.4 | 518.18 / 499 / 32.9 | 11.2 GB | 1 | t0.0 |
| `cyber-tiel` | Cyber-Tiel | 1.5.2² | chunk4096 / own recipe / dev0 / q4 | 1.17 / 442 / 105.7 | 1.67 / 1236 / 108.2 | 4.51 / 1825 / 101.8 | 149.19 / 867 / 52.4 | 473.90 / 545 / 34.1 | 10.8 GB | 1 | t0.0 |

¹ Swift's Archie sweep winner is **t1.0** (68/79) over t0.0 (67) and t0.7 (59);
the non-Archie battery was run at t0.0, so the row is one temp below optimum.

² 1.5.2 rows were probed before the 1.6.1 recalibration. Their short-context
knobs are not guaranteed to be the 1.6.1 winner; re-run them on 1.7.0 before
treating the deltas as engine effects.

³ `qwen4-35b-udq4kxl`'s Archie sweep winner is now **t0.0 (69/79)** over t1.0
(68) and t0.7 (64) after the m3@t0 retest (2026-12-08); former `opt-t10` result
dirs renamed to `t10`. The non-Archie eval battery ran at the previously-carried
t1.0 (rerun deferred). Speeds are unaffected (greedy probes), but match this row
to a future t0.0 eval rerun, not the as-run t1.0 rows.

### Notes on individual rows

- `qwen4-gsq` vs `qwen4-udq4kxl`: GSQ wins every single-card metric, including
  long context (76.4 vs 55.5 decode at 129K, 61.4 vs 50.9 at 256K) and TTFT
  (172.7 s vs 624.9 s at 129K). The older `dual11g-*` udq4kxl probes (56.0 / 248
  at 129K) used `--device 0,1 --vram-margin 6144`; they are **not** single-card
  and are superseded by the `q4-*` rows above.
- `agents-a1` and `agents-a1-apex` have no single-card 512 / 2K run; their
  11 GB class was only measured at 8K. The 2-GPU `agents-a1-baseline` rows
  (~21 GB) are a different placement and are excluded.
- `swift` does not fit one card at ctx 16384 / f16 (dev0 OOM); 12.46 GB is split
  5.49 GB GPU0 + 7.11 GB GPU1. Its 256K probe (`swift-win-q4-256k`) failed 0/2
  with no metrics.
- `inkling` and `caveling` have only a 32K *server-context* probe; that is not a
  32K-prompt long-context datapoint and is excluded from this table.

## Coverage gaps

| Gap | Models | Why it matters |
|---|---|---|
| **No 129K / 256K** | `inkling`, `caveling`, `swift` | The 129K probe is the capability gate; these three have never been measured at it. |
| **No 512 / 2K** | `agents-a1`, `agents-a1-apex` | Short-prompt TTFT is a selection priority; only 8K exists. |
| **No 32K / 64K prompt point** | all | The roster jumps 8K → 129K, so cache/TTFT scaling in between is unmeasured. A 32K and 64K point would show where the curve bends. |
| **No 512K** | all | Stretch only; q2/turbo KV may make it fit. Not a gate. |
| **No warm / multi-turn TTFT** | all | Agentic turns reuse the prior prompt; the cold-only harness does not capture 1.7.0's prefix reuse. |
| **No 1.7.0 roster rows** | all except a gsq short smoke | The engine changed after every row above; only `170gsq-smoke-ctx16k` exists on 1.7.0. |

## 1.7.0 re-baseline

The installed image is `rustingstrata:latest` = **1.7.0**. The only new CLI flag
is `--max-body` (HTTP request limit, irrelevant to speed). The perf-relevant
changes are internal:

| Change | Commit | What it should move |
|---|---|---|
| first token is sent before the forward that feeds it | `c38d0ea` | TTFT (the selection priority) |
| CUDA verify takes up to 17 rows | `74ddb21` | short-prompt prefill / 512 TTFT |
| reply state is kept for the next turn | `529a907`, `1a3829c` | warm multi-turn TTFT |
| 4-row `gemvq` (`STRATA_STEP_ROWS`) | `7213855`, `ef7877d` | decode |
| calibrate keeps only MTP depths its decode backs; chunk-search rules | `f18c1e3`, `8f63ed2`, `830e8d0` | MTP / chunk winner selection |
| new env: `STRATA_KV_HOST`, `STRATA_KV_GROW_MOE`, `STRATA_KV_WINDOW`, `STRATA_HA_*`, `STRATA_MAP_EXPERTS` | 1.7.0 | long-context VRAM placement |

There is **no flash-attention on/off switch**. GPU attention always uses the
fused kernels. `--llama-numerics` switches prefill attention to f32 for
llama.cpp parity and is much slower; it is not a perf setting.
`STRATA_ATT_GQA_MIN` only selects the long-context decode kernel threshold and
is a driver-workaround knob, not a general toggle.

### Knobs worth a 1.7.0 check

These already existed in 1.6.1 but were chosen before the engine changed:

1. **`--kv` / `--k --v`** — `q2` and `turbo4/3/2` (CUDA) shrink KV to ~19–28% of
   f16. The 256K rows above use q4; re-test 129K/256K with `q2` and `turbo4`.
   Also worth one mixed run (`--k q8 --v q4`) since only V usually needs the
   precision; mode C exposes it as `--kv-variants mixk8`.
2. **`--mtp 0/1/2`** — 1.6.1 rejected MTP on most 35B winners (offload spill),
   but 1.7.0 changed verify width and calibration. Re-check at 8K and 129K.
3. **`--spec-type` / n-gram** — `none`, `suffix`, `ngram-simple`,
   `ngram-mod`, `ngram-cache`; `--spec-ngram-size-n 6/8/12` and
   `--spec-draft-n-max 8/16`. Agentic prompts repeat scaffolds, so
   `ngram-cache` / `--lookup-cache-static` could help warm turns.
4. **`--chunk 256/2048/4096`** — chunk trades prefill speed against VRAM; the
   1.7.0 calibrate changed when a non-default chunk is searched.
5. **`--short 16/32/64`** — only affects prompts below the threshold, and the
   perf protocol's smallest prompt is 512 tokens, so this stage is **off by
   default** in mode B (`--stages short` runs it for a custom target set).
6. **`STRATA_KV_HOST=all`** — CUDA only; moves KV to host RAM and frees VRAM for
   experts. Sparse-attention models (Qwen4) gain; dense-attention models lose
   at long context. Worth one 256K run per family.
7. **`--preserve-thinking` / `--cache-ram` / `--prompt-cache`** — multi-turn
   warm TTFT, not cold throughput.

`--tail-skip` changes the answers, so only test it behind a quality eval.
`--parallel` is throughput, not single-stream latency, and turns MTP off.

### 1.7.0 preview (qwen4-gsq, same winner flags)

`170gsq-smoke-ctx16k` — 1.7.0, chunk4096 / short16 / ngram-mod n6 / mtp0 /
vrm512 / dev0 / kv q4, 3 reps + 1 warmup. Same flags as the 1.6.1 row, so this
is a pure engine delta.

| Prompt | 1.6.1 TTFT / prefill / decode | 1.7.0 TTFT / prefill / decode | VRAM (1.7.0) |
|---:|---|---|---:|
| 512 | 1.01 s / 520 / 67.8 | **0.79 s / 657 / 71.7** | 10.73 GB |
| 2K | 2.80 s / 735 / 68.9 | **1.66 s / 1236 / 63.1** | 10.80 GB |
| 8K | 9.58 s / 856 / 73.4 | **5.77 s / 1421 / 62.8** | 10.88 GB |

TTFT and prefill improve sharply; decode drops at 2K/8K. That is why the batch
re-sweeps knobs instead of only re-running them: the 1.6.1 winners were chosen
when prefill was slower.

### Re-baseline script

`diagnostic/scorecard/v2_rs170.sh` drives the batch. It preflights the port,
GPU state and image version, then runs `rebaseline_170.py`; every label is
skipped if its `summary.json` already exists, so a stopped batch resumes.

```bash
cd /home/oppa-ai/AGi/diagnostic/scorecard
./v2_rs170.sh smoke              # ~2 min toolchain check
./v2_rs170.sh all                # A then B (recommended batch)
./v2_rs170.sh a --only gsq,udq    # subset
./v2_rs170.sh c                  # 256K KV variants, opt-in
```

| Mode | Work | Labels |
|---|---|---|
| `a` | all 10 at the winner shape: 16K ctx (512/2K/8K), 128K gate, 256K stretch | `170<key>-ctx16k`, `-ctx128k`, `-ctx256k` |
| `b` | TTFT-first greedy re-sweep of `gsq`, `udq`, `ink`, `cav` + 128K confirm | `170<key>-<knob><value>`, `170<key>-final-ctx128k`, `170<key>-sweep.json` |
| `c` | 256K `q2` / `turbo4` / `STRATA_KV_HOST=all` on `gsq` and `a1x` | `170<key>-kv<variant>-ctx256k` |

Label convention: `-ctx128k` is `--ctx 131072` with a **129024-token prompt**;
`-ctx256k` is `--ctx 262144` with a **258048-token prompt** (the runner names
labels by context window). Mode B's score is
`sqrt((base_ttft/cand_ttft) · (cand_prefill/base_prefill))` averaged over
512/2K/8K; a candidate must beat the incumbent by >2% to replace it. Decode is
reported but does not decide the winner.

After a batch, `benchmarks/inference_perf/summarize_170.py` prints the refreshed
Markdown table from the `170*` labels (knobs come from `<prefix>-sweep.json`
when mode B has run).

The 128K gate uses `--kv q4` for every model. The 16K shape uses the model's
1.6.1 short-run KV: `f16` for `ink`/`cav`/`swi` and `q4` for the other seven.
For `oap`/`orn`/`a1` the 1.5.2 short rows were `f16`, so their 1.7.0 short row
changes shape as well as engine; the q4 shape matches their 129K/256K rows and
the single-card target. Mode `b` re-sweeps at the 16K KV.

### Proposed run order

| Phase | Work | Cost | Script |
|---|---|---|---|
| A | 1.7.0 **confirm** at each 1.6.1 winner shape: 512 / 2K / 8K / 129K / 256K, all 10 models | ~5–7 h | `./v2_rs170.sh a` |
| B | targeted 1.7.0 re-sweep on the top four (`gsq`, `udq4kxl`, `caveling`, `inkling`): mtp 0/1/2, spec type, n, draft-n, chunk (`--short` is off: every measured prompt is above its threshold) | ~1.5–2 h | `./v2_rs170.sh b` |
| C | 256K KV variants on the single-card leaders: q2 / turbo4 / host-KV (mixed K-V via `--kv-variants mixk8`) | ~1–2 h | `./v2_rs170.sh c` |
| D | 32K / 64K prompt points + one warm two-turn TTFT run for the finalists | ~1–2 h | not scripted (needs a warm-turn harness) |
| E | rewrite this file with the 1.7.0 winners; carry the Archie opt temp unchanged unless an eval rerun is done | minutes | manual |

### Results that must move a row

Record a 1.7.0 row only if the label and knobs are reproducible from the
manifest, the 129K probe passes (or the failure is recorded with no metrics),
and VRAM is from `vram_mib_peak`. Do not overwrite a completed label; append a
new one with a `170` prefix (`170gsq-ctx16k`, `170gsq-chunk2048`, ...). A label
with `failed > 0` is not a result: leave the directory in place and note the
failure, do not delete it without asking.

## Legacy / non-roster results

`results/inference_perf/` also holds the per-knob sweep labels (`161q0-*`,
`161cav-*`, `161ink-*`, `161swi-*`, `*-chunk*`, `*-spec-*`, `*-vrm*`, `*-mtp*`)
and the small/front-end models (`ministral-*`, `agents-a1-4b-*`,
`minicpm5-2b-*`, `neohorse-1-4b-*`). Those are calibration evidence, not roster
rows, and are not reproduced here. Use `perf compare` to diff any two labels.
