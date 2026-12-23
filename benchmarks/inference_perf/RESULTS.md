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

> **Status:** the roster below is mostly **RustingStrata 1.6.1** (1.5.2 rows marked).
> `agents-a1-apex` was re-calibrated on **1.8.1** (uncensored SC117 weights,
> 2026-12-08, `agents-a1-apex-unc-*` labels) and its preset updated; the 8K/129K/256K
> long-context cells remain the earlier 1.6.1 q4 runs. A 1.7.0 smoke run of
> qwen4-gsq is in [1.7.0 preview](#170-preview-qwen4-gsq-same-winner-flags); a
> the GSQ full sweep and TurboQuant comparison were reported done on the PC on 2026-12-10, but their rows are not in this repo; GSQ is dropped (2026-12-11, replaced by SC117), so they are historical inference evidence only, not an active-candidate blocker; import the recorded data if wanted rather than rerunning or inventing rows. No 1.8.2 rows are recorded here.
> The old `v2_rs170.sh` / `rebaseline_170.py` / `sweep_170.py` drivers were removed as outdated.

## Single-card roster

Optimum temp is the Archie v3 sweep winner (a task-suite property), not an
inference flag; it is listed here only so the speed row and the eval row can be
matched. `—` means no run exists at that length.

| Model | Quant | Engine | Knobs (winner shape) | 512 | 2K | 8K | 129K | 256K | Peak VRAM | GPUs | Opt temp |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `qwen4-35b-gsq-iq3xxs` | GSQ-RCO IQ3_XXS | 1.6.1 | chunk4096 / ngram-mod n6 / mtp0 / short16 / dev0 / q4 | 1.01 / 520 / 67.8 | 2.80 / 735 / 68.9 | 9.58 / 856 / 73.4 | 172.67 / 749 / 76.4 | 530.82 / 487 / 61.4 | 11.0 GB | 1 | t0.0 |
| `qwen4-35b-udq4kxl` | SC117 UD-Q4_K_XL | 1.6.1 | chunk256 / ngram-simple n12 / mtp0 / short32 / dev0 / q4 | 2.32 / 227 / 67.1 | 2.28 / 910 / 74.7 | 6.35 / 1295 / 76.3 | 624.89 / 207 / 55.5 | 1539.10 / 168 / 50.9 | 10.9 GB | 1 | t1.0³ |
| `inkling-2-mini-gsq-iqs3` | GSQ-RCO IQ3_S | 1.6.1 | chunk256 / ngram-simple n12 / mtp0 / dev0,1 / f16 | 0.74 / 764 / 55.1 | 2.65 / 792 / 54.2 | 11.08 / 745 / 52.7 | 30.19 / 273 / 54.0 | 30.24 / 272 / 52.7 | 11.0 GB | 2 | t0.0 |
| `caveling-2-mini-gsq` | GSQ-RCO IQ3_S | 1.6.1 | chunk2048 / ngram-mod n6 / mtp0 / dev0,1 / f16 | 0.91 / 685 / 46.7 | 3.01 / 722 / 47.0 | 12.76 / 653 / 54.9 | 30.28 / 272 / 55.0 | 30.32 / 272 / 55.1 | 11.0 GB | 2 | t0.7 |
| `swift-1.5-qwen3.8-27b` | UD-IQ3_S MTP | 1.6.1 | chunk256 / ngram-simple n12 / mtp0 / dev0,1 / f16 | 1.69 / 327 / 29.1 | 4.04 / 520 / 33.1 | 14.01 / 589 / 33.8 | 13.87 / 591 / 20.7 | 13.92 / 589 / 20.7 | 15.8 / 18.0 GB | 2 | t1.0¹ |
| `occamy-1.0-apex` | APEX-I | 1.5.2² | chunk4096 / own recipe / dev0 / q4 | 1.13 / 463 / 100.8 | 3.48 / 591 / 95.4 | 12.88 / 637 / 101.5 | 159.73 / 810 / 48.5 | 506.17 / 510 / 31.3 | 11.1 GB | 1 | t0.0 |
| `occamy-ornith` | Ornith | 1.5.2² | chunk4096 / own recipe / dev0 / q4 | 1.01 / 518 / 112.9 | 1.55 / 1330 / 110.5 | 4.35 / 1892 / 105.3 | 144.19 / 897 / 54.0 | 467.54 / 552 / 33.8 | 11.1 GB | 1 | t0.7 |
| `agents-a1` | Q4_K_M | 1.5.2² | chunk4096 / own recipe / dev0 / q4 | 1.10 / 471 / 94.1 | 1.59 / 1288 / 97.4 | 7.76 / 1108 / 84.3 | 152.87 / 846 / 49.7 | 489.65 / 528 / 32.2 | 10.9 GB | 1 | t0.7 |
| `qwen4-35b-gsq-sc117` | GSQ-RCO IQ3_XXS (SC117) | 1.8.1 | chunk2048 / k4v n12 / mtp1 / short16 / dev0 / q4 | 0.74 / 702 / 78.4 | 1.51 / 1357 / 85.7 | 5.36 / 1530 / 84.7 | 145.79 / 887 / 73.5 | 399.06 / 647 / 65.5 | 11.2 GB | 1 | t0.7 |
| `agents-a1-apex` (uncensored SC117) | APEX-I | 1.8.1 | chunk512 / ngram-mod n12 / mtp2 / short32 / vrm256 / dev0 / q4² | 1.20 / 433 / 118.4 | 3.51 / 583 / 116.5 | 13.26 / 618 / 118.9 | 165.79 / 780 / 58.4 | 518.18 / 499 / 32.9 | 11.4 GB | 1 | t0.0 |
| `cyber-tiel` | Cyber-Tiel | 1.5.2² | chunk4096 / own recipe / dev0 / q4 | 1.17 / 442 / 105.7 | 1.67 / 1236 / 108.2 | 4.51 / 1825 / 101.8 | 149.19 / 867 / 52.4 | 473.90 / 545 / 34.1 | 10.8 GB | 1 | t0.0 |
| `sabi-noema-1.5-27b` | Q4_K_M | llama.cpp-b13358⁴ | stock / tensor-split 1,1 / f16 / ctx16384 | 2.57 / 229 / 11.5 | 8.10 / 267 / 11.6 | 25.86 / 325 / 11.3 | — | — | 21.3 GB | 2 | —⁴ |

¹ Swift's Archie sweep winner is **t1.0** (69/79). Later t1.0 agent, coding,
WebGame, and repair runs are recorded; clean safety remains t0.0.

² `agents-a1-apex` shorts re-ran 2026-12-10 at q4/128K ctx on a
single card (dev0, 11.4 GB; the f16 shorts needed a 2-GPU split);
129K/256K long cells remain the earlier f16 runs. `qwen4-gsq-sc117`
full row landed the same day (sweep winner k4v n12/mtp1/c2048,
all 5 lengths 3/3 at q4, single card 11.2 GB).

² 1.5.2 rows were probed before the 1.6.1 recalibration. Their short-context
knobs are not guaranteed to be the 1.6.1 winner; re-run them on 1.7.0 before
treating the deltas as engine effects.

³ `qwen4-35b-udq4kxl` is unified at t1.0: Archie t0.0 edges t1.0 69 vs 68
(after the m3@t0 retest, 2026-12-08; former `opt-t10` dirs renamed to `t10`),
but t1.0 is the retained battery standard — no rerun pending. Speeds are
unaffected (greedy probes).

⁴ `sabi-noema-1.5-27b` (`sabi-noema-1.5-q4km-perf`): untuned stock llama.cpp
short-context intake probe (ctx16384, f16 KV, batch 1024/ubatch 512), not a
tuned winner row — decode 11.5/11.6/11.3 tok/s @512/2K/8K vs Swift's tuned
29.1/33.1/33.8. Opt temp pending: Stage 1 sweep is 6/15 files (see
`BACKEND_SCREEN.md`); 129K/256K probes pending. **2026-12-21 follow-ups**
(ctx131072, q4 KV): long-context baseline probe (`sabi-noema-llama-128k-longctx`)
9.6/8.1/6.6 tok/s decode @32K/64K/120K (TTFT 99/220/444 s, 21.7 GB);
speculative trials — ngram-simple/map-k flat (~11.5), map-k4v aborted @8K,
**ngram-mod 16.7/20.6/23.3 tok/s @512/2K/8K (~2× baseline, adopted)**,
ngram-cache 25.4/20.2/22.7, mod+cache 29.0/17.3/22.5; ubatch-1024 OOMs on
load. RS cannot run Sabi: its `loopres` tensors have no RS support.

⁵ Glimmer llama.cpp (Docker server-cuda, split 1,1, ctx131072, q4 KV):
Q4_K_M short 18.0/18.1/18.0 tok/s @512/2K/8K (`glimmer15-q4-perf`);
long-ctx (`glimmer15-llama-128k-longctx`) 17.7/17.3/16.6 @32K/64K/120K
(TTFT 32/70/139 s, 16.9 GB) — flat within 6% out to 120K. GSQ IQ3_XXS
uncensored (`glimmer-gsq-iq3xxs-perf`/`-longctx`, same Docker/ctx/KV)
22.4/22.1/21.7 short, 21.1/20.5/19.3 long (TTFT 29.5/62.9/126 s) —
~22% faster decode and ~20–45% prefill vs Q4_K_M at every length. RS 1.8.8
muse-glimmer loads but is 5–8 tok/s (CPU-like prefill) — not viable here.

### Notes on individual rows

- `qwen4-gsq` vs `qwen4-udq4kxl`: GSQ wins every single-card metric, including
  long context (76.4 vs 55.5 decode at 129K, 61.4 vs 50.9 at 256K) and TTFT
  (172.7 s vs 624.9 s at 129K). The older `dual11g-*` udq4kxl probes (56.0 / 248
  at 129K) used `--device 0,1 --vram-margin 6144`; they are **not** single-card
  and are superseded by the `q4-*` rows above.
- `agents-a1` 512 / 2K filled 2026-12-08 (`agents-a1-ctx16k-short`, 1.5.2 preset shape, dev0). `agents-a1-apex` 512/2K filled the same day on the 1.8.1 unc-calibrated winner (`agents-a1-apex-ctx16k-short`). The 2-GPU `agents-a1-baseline` rows (~21 GB) are a different placement and are excluded.
- `swift` does not fit one card at ctx 16384 / f16 (dev0 OOM); short rows are split
  5.49 GB GPU0 + 7.11 GB GPU1. A 129K/256K q4 dev0,1 probe (2026-12-08,
  `swift-ctx128k`/`swift-ctx256k`) **succeeded** (20.7 tok/s, 15.8/18.0 GB peak);
  the older `swift-win-q4-256k` failure was a different config.
- `inkling` and `caveling` now have 129K/256K q4 dev0,1 probes (2026-12-08,
  `inkling-gsq-iq3s-ctx128k/256k`, `caveling-gsq-ctx128k/256k`, ~11.0 GB). The
  older 32K *server-context* probe is not a 32K-prompt datapoint and is excluded.

## Coverage gaps

| Gap | Models | Why it matters |
|---|---|---|
| ~~No 129K / 256K~~ | `inkling`, `caveling`, `swift` | **Filled 2026-12-08** (q4, dev0,1). Swift 256K fits on the 2-GPU budget (18.0 GB). |
| ~~No 512 / 2K~~ | `agents-a1`, `agents-a1-apex` | **Filled 2026-12-08** (`*-ctx16k-short`). |
| **No 32K / 64K prompt point** | all | The roster jumps 8K → 129K, so cache/TTFT scaling in between is unmeasured. A 32K and 64K point would show where the curve bends. |
| **No 512K** | all | Stretch only; q2/turbo KV may make it fit. Not a gate. |
| **No warm / multi-turn TTFT** | all | Agentic turns reuse the prior prompt; the cold-only harness does not capture 1.7.0's prefix reuse. |
| **No 1.7.0 roster rows** | all except a gsq short smoke | The engine changed after every row above; only `170gsq-smoke-ctx16k` exists on 1.7.0. |
| **No 129K / 256K** | `sabi-noema-1.5-27b` (exact 129024 prompt) | 32K/64K/120K probes filled 2026-12-21 for both llama candidates (Glimmer 17.7/17.3/16.6, Sabi 9.6/8.1/6.6 decode); exact 129K/256K roster cells still open. |

## 1.7.0 → 1.8.1 notes

Historical note: the image measured for this section was **1.8.1**; label any newer rows with their exact engine version. Perf-relevant changes since 1.6.1 (120 commits 1.7.0→1.8.1):

| Change | Ver | What it moves |
|---|---|---|
| first token before the forward that feeds it | 1.7.0 `c38d0ea` | TTFT |
| CUDA verify up to 17 rows | 1.7.0 | short prefill / 512 TTFT |
| reply state kept for next turn | 1.7.0 | warm multi-turn TTFT |
| 4-row `gemvq` (`STRATA_STEP_ROWS`) | 1.7.0 | decode |
| calibrate keeps only MTP depths its decode backs; chunk-search rules | 1.7.0 | MTP/chunk selection |
| `STRATA_KV_HOST/GROW_MOE/WINDOW/HA_* / MAP_EXPERTS` | 1.7.0 | long-context VRAM placement |
| **`--chunk dynamic`** (+ `STRATA_CHUNK_MIN/MAX`) per-prompt prefill buffer | 1.8.0 (fix `02322fc`) | prefill/VRAM; not in fixed-chunk sweep |
| built-in calibrate CPU thread-count pass + `--pin` | 1.8.x | CPU-offloaded MoE decode |
| TurboQuant fixes (hd64 stride/centroid, 3-bit packing, inkling2 turbo3) | 1.8.1 | turbo KV correctness — evaluate turbo on ≥1.8.1 only |
| tool/stream/message-order fixes | 1.8.x | AIVA tool evals (not perf) |

No flash-attention on/off switch (GPU attention always fused). `--llama-numerics` is f32 parity (slow), not a perf setting.

**Knobs to (re)check on 1.8.1:** `--chunk dynamic`; `--kv`/`--k --v` matrix (`q2`,`turbo4/3/2`, mixed K/V) at 128K/256K (CUDA; turbo needs ≥1.8.1); `mtp` 0/1/2; spec type + `spec-ngram-size-n`/`spec-draft-n-max`; `chunk` 256/2048/4096; `STRATA_KV_HOST=all` for 256K; a CPU thread pass for CPU-offloaded models. `--tail-skip` changes answers (only behind a quality eval); `--parallel` is throughput (disables MTP).

### 1.7.0 preview (qwen4-gsq, same winner flags)

`170gsq-smoke-ctx16k` — 1.7.0, chunk4096 / short16 / ngram-mod n6 / mtp0 / vrm512 / dev0 / kv q4, 3 reps + 1 warmup. Pure engine delta vs 1.6.1 row:

| Prompt | 1.6.1 TTFT / prefill / decode | 1.7.0 TTFT / prefill / decode | VRAM (1.7.0) |
|---:|---|---|---:|
| 512 | 1.01 s / 520 / 67.8 | **0.79 s / 657 / 71.7** | 10.73 GB |
| 2K | 2.80 s / 735 / 68.9 | **1.66 s / 1236 / 63.1** | 10.80 GB |
| 8K | 9.58 s / 856 / 73.4 | **5.77 s / 1421 / 62.8** | 10.88 GB |

TTFT/prefill improve sharply; decode drops at 2K/8K — so knobs need re-sweeping, not just re-running.

### Re-baseline (current)

The 1.7.0 `v2_rs170.sh` / `rebaseline_170.py` / `sweep_170.py` drivers were **removed** (outdated, 1.6.1-shaped). Current 1.8.1 work runs as explicit, resumable scripts (kept in `/tmp/opencode/`, not committed): `calibrate.py` for fixed-knob sweeps, `long_context_test.py` for ctx/KV matrices (now accepts turbo KV types), plus small per-model runners. Record 1.8.1 rows only from reproducible manifests/labels (never overwrite a completed label; no-delete of failed dirs without asking).

## Results that must move a row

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

- SC117 winner short row `sc117-16k-full-k4v-n12` (k4v n12 / mtp1, 1.8.1, 3 reps+1 warmup): 512: 0.69s / 752 / 92.2 (ok 3/fail 0), 2048: 1.5s / 1365 / 92.8 (ok 3/fail 0), 8192: 5.77s / 1421 / 91.9 (ok 3/fail 0).
