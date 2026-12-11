# AIVA tools eval v3 — result roster

Protocol: [README.md](README.md) (9 tracks: email triage, reconcile,
vendor research, meeting brief, OCR receipt, active help, idle build,
photo grade, image QA; 35 checks; `sources_read` global). Score is
deterministic file-state + transcript checks; the idle rate limiter is
verified by actually importing and running the agent's code.

| Model | Score | Elapsed | Tool errors | Notes |
|---|---:|---:|---:|---|
| `qwen4-35b-gsq-sc117-128k-t00` | **28/35** | 129s | 0 | t0.0 screen best; repeats 26, 27, 26 |
| `caveling-gsq-128k-t00` | **28/35** | 265s | 3 | t0.0 wins 28/28 tie-break over t0.7; repeats 28, 27, 28 |
| `inkling-gsq-iq3s-128k-t07` | **28/35** | 466s | 1 | t0.7 (pre-fix t0.0 was 24; current t0.0 screen 27); repeats 28, 28, 28 |
| `cyber-tiel-128k-t00` | 27/35 | 291s | 7 | t0.0 (was 22); repeat-1 hit 28; 7× faster than the 1938s pre-fix run |
| `occamy-1.0-apex-128k-t00` | 27/35 | 254s | 2 | t0.0 wins 27/27/27 three-way tie; repeats 27, 26, 27 |
| `occamy-ornith-128k-t07` | 27/35 | 171s | 2 | t0.7 (was 26); repeats 25, 26, 26 |
| `qwen4-35b-gsq-iq3xxs-128k-t00` | 27/35 | **104s** | 0 | t0.0; fastest clean run |
| `agents-a1-128k-t07` | 25/35 | 179s | 0 | t0.7 screen winner (screens 24/25/19); repeats 26, 21, 23 (fresh server each, 0/0/1 tool errors) |
| `agents-a1-apex-128k-t00` (uncensored SC117) | 26/35 | 166s | 0 | t0.0; repeats 25, 24, 24 |
| `qwen4-35b-udq4kxl-128k-t10` | 26/35 | 261s | 2 | t1.0 (unified battery temp) |
| `swift-128k-t00` | 26/35 | 564s | 0 | t0.0 confirmed by 12-10 sweep (26/22/24; repeats 26, 26, 26); t1.0 screen only 24 |

> 128K finals after the `write_file`/`read_image` subpath fix, re-swept
> 2026-12-10 (t0.0/t0.7/t1.0 screens + 3 repeats at winner; filed by
> winner temp — caveling moved t07→t00 on tie-break, inkling t00→t07).
> Pre-fix rows (incl. `reject/path-bug-subpath/`) were removed, not
> comparable.

`agents-a1-128k-t07-tools.partial-screen-t00-only` is retained partial evidence superseded by the valid sweep; it is not a dashboard cell. GSQ and UDQ are single runs, unlike the nine re-swept models. GSQ is dropped (2026-12-11, replaced by SC117 as the only Qwen4 candidate): no GSQ t0.7/t1.0 screen and no GSQ `photo_grade` rerun are owed; its row is historical.

Transport caveat (2026-12-11): every run on disk failed `photo_grade`
transport (HTTP 413 or a broken/reset connection) and lost its four photo
checks, so the effective ceiling was 31/35 and photo grading is unmeasured.
Fix payload size before any finalist rerun. Canonical rows are the recorded
screen winners; repeats remain reliability evidence and are often lower.
