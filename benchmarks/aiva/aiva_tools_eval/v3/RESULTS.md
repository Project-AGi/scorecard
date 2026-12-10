# AIVA tools eval v3 — result roster

Protocol: [README.md](README.md) (9 tracks: email triage, reconcile,
vendor research, meeting brief, OCR receipt, active help, idle build,
photo grade, image QA; 35 checks; `sources_read` global). Score is
deterministic file-state + transcript checks; the idle rate limiter is
verified by actually importing and running the agent's code.

| Model | Score | Elapsed | Tool errors | Notes |
|---|---:|---:|---:|---|
| `qwen4-35b-gsq-sc117-128k-t00` | **28/35** | 129s | 0 | t0.0 screen best, ties field best; repeats 26, 27, 26 |
| `caveling-gsq-128k-t07` | **28/35** | 300s | 0 | t0.7; best of the field |
| `occamy-1.0-apex-128k-t00` | 27/35 | 161s | 2 | t0.0 |
| `qwen4-35b-gsq-iq3xxs-128k-t00` | 27/35 | **104s** | 0 | t0.0; fastest clean run |
| `agents-a1-128k-t07` | 27/35 | 148s | 0 | t0.7 |
| `agents-a1-apex-128k-t00` (uncensored SC117) | 26/35 | 148s | 0 | t0.0 |
| `occamy-ornith-128k-t07` | 26/35 | 159s | 2 | t0.7 |
| `qwen4-35b-udq4kxl-128k-t10` | 26/35 | 261s | 2 | t1.0 (unified battery temp) |
| `swift-128k-t00` | 26/35 | 459s | 0 | t0.0 run (optimum t1.0; rerun deferred) |
| `inkling-gsq-iq3s-128k-t00` | 24/35 | 454s | 1 | t0.0 |
| `cyber-tiel-128k-t00` | 22/35 | **1938s** | 1 | 4–13× slower than the field |

> 128K finals after the `write_file`/`read_image` subpath fix; all rows above
> are the regenerated runs. The older `reject/path-bug-subpath/` runs are kept
> for the record and are not comparable.
