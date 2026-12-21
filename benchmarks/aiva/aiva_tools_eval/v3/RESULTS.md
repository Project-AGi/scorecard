# AIVA tools eval v3 — result roster

Protocol: [README.md](README.md) (9 tracks: email triage, reconcile,
vendor research, meeting brief, OCR receipt, active help, idle build,
photo grade, image QA; 35 checks; `sources_read` global). Score is
deterministic file-state + transcript checks; the idle rate limiter is
verified by actually importing and running the agent's code.

| Model | Score | Elapsed | Tool errors | Notes |
|---|---:|---:|---:|---|
| `qwen4-35b-gsq-sc117-128k-t00` | **32/35** | 129s | 0 | t0.0 screen + 4 photo checks from repeat-1 (first post-fix); repeats 31, 32, 31 |
| `caveling-gsq-128k-t00` | **32/35** | 265s | 3 | t0.0 screen + 4 photo from repeat-1; repeats 33, 32, 33 |
| `inkling-gsq-iq3s-128k-t07` | **28/35** | 466s | 1 | t0.7 screen; one fresh post-fix photo run still hit the 20-turn cap (0/4, no `grades.json`); photo unmeasured |
| `cyber-tiel-128k-t00` | 31/35 | 291s | 7 | t0.0 screen + 4 photo from repeat-1; repeats 32, 31, 31 |
| `occamy-1.0-apex-128k-t00` | 31/35 | 254s | 2 | t0.0 screen + 4 photo from repeat-2 (repeat-1 hit the turn cap after writing grades); repeats 32, 31, 32 |
| `occamy-ornith-128k-t07` | 31/35 | 171s | 2 | t0.7 screen + 4 photo from repeat-1; repeats 30, 31, 31 |
| `qwen4-35b-gsq-iq3xxs-128k-t00` | 31/35 | **104s** | 0 | dropped 2026-12-11; historical row (photo-fixed raw run) |
| `agents-a1-128k-t07` | 29/35 | 179s | 0 | t0.7 screen + 4 photo from repeat-1; repeats 30, 25, 27 |
| `agents-a1-apex-128k-t00` (uncensored SC117) | 29/35 | 166s | 0 | t0.0 screen + photo from repeat-1 (3/4; `grades_accurate` missed, 7/9 within 1 star); repeats 28, 28, 28 |
| `qwen4-35b-udq4kxl-128k-t10` | 31/35 | 261s | 2 | t1.0 single run; photo_grade rerun spliced in the raw result |
| `swift-128k-t00` | 30/35 | 564s | 0 | t0.0 screen + 4 photo from repeat-1; repeats 31, 31, 31 |
| `muse-glimmer-1-5-30b-uncensored-q4-k-m-tools-v3-t10` | 30/35 | 1479s | 0 | t1.0 single run (llama.cpp; all 9 tracks, 61 total turns, 91 tool calls); fails `triage_all`, `drafts_correct`, `vendor_date_items`, `entry_valid`, `all_graded` (photo_grade 3/4, image_qa 5/5) |

> 128K finals after the `write_file`/`read_image` subpath fix, re-swept
> 2026-12-10 (t0.0/t0.7/t1.0 screens + 3 repeats at winner; filed by
> winner temp — caveling moved t07→t00 on tie-break, inkling t00→t07).
> Pre-fix rows (incl. `reject/path-bug-subpath/`) were removed, not
> comparable.

`agents-a1-128k-t07-tools.partial-screen-t00-only` is retained partial evidence superseded by the valid sweep; it is not a dashboard cell. GSQ and UDQ are single runs, unlike the nine re-swept models. GSQ is dropped (2026-12-11, replaced by SC117 as the only Qwen4 candidate): no GSQ t0.7/t1.0 screen and no GSQ `photo_grade` rerun are owed; its row is historical.

Photo transport fix (2026-12-11): `read_image` downscales images larger
than 512 KB to 1280 px JPEG q82 before sending (commit `dedf17a2`).
Photo-grade-only reruns record `photo_rerun` provenance. Canonical
dashboard cells (`dashboard/result_selection.json`) keep each model's
screen-winner checks and splice in the four `photo_grade` checks from
the first post-fix repeat (repeat-1), never a better-scoring repeat. If
repeat-1's photo run completed but lost a check, that result stands;
`agents-a1-apex` repeat-1 is 3/4 (`grades_accurate`, 7/9 within one
star), so it keeps repeat-1 and scores 29/35 rather than substituting
repeat-2's 4/4. `occamy-1.0-apex` repeat-1 is the exception: it hit the
turn cap after writing grades, so repeat-2 is its first completed run
(same 4/4 photo result). `inkling-gsq-iq3s` has no clean post-fix photo
result: the single fresh run (2026-12-11, t0.7) still hit the 20-turn cap
with no `grades.json`, so its canonical row stays the screen winner
(28/35) and photo grading remains unmeasured. Derived
`*.canonical.checks.json` files carry the provenance; raw screen/repeat
results are unchanged.
Repeats remain reliability evidence and never supply a better overall
score.
