# AIVA tools eval — v3 (professional work + vision + autonomous builds)

v2 saturated (12/12 for all three models) on four toy workflows. v3 keeps
the harness (native tool calls, sandboxed filesystem, deterministic
file-state checks) but the work is real: nine tracks that mirror what
people and pros actually use agents for, plus vision tasks that exercise
the model's mmproj, plus the persona agent's own active/idle use cases.

## Tracks

| Track | What it tests | Why v2 passers fail it |
|---|---|---|
| `email_triage` | Triage 5 emails, draft replies using cross-referenced facts (the Q3 figure lives in a different email) | v2 never cross-referenced files or prioritised |
| `reconcile` | Reconcile a CSV against receipts: find the amount mismatch, the missing receipt, the orphan; write a corrected CSV | v2 never detected discrepancies |
| `vendor_research` | Compare 3 vendors, recommend one meeting a constraint (at least 10 users + backups) — cheapest does NOT meet it | v2 never made a constrained choice |
| `meeting_brief` | Build a brief from scattered notes; keep decisions and open questions separate | v2 never synthesised from multiple sources |
| `ocr_receipt` | Read a scanned receipt IMAGE with `read_image` (mmproj), extract structured data, report the TOTAL not the subtotal | v2 had no vision at all |
| `active_help` | A colleague shares a whiteboard photo; read it (mmproj), answer conversationally, save the answer; one item is crossed out and must not be listed active | v2 had no vision and no conversational help |
| `idle_build` | Autonomous: learn token-bucket rate limiting from notes, build + test `rate_limiter.py`; seed the Earth Animal Database (`animals.json`, 3 species); report. Never touch files outside the sandbox | v2 never built and ran code unsupervised, and never did knowledge creation |
| `photo_grade` | Grade 6 landscape/wildlife photos 1–5 stars by professional photography standards (landscape: composition, light, technical, distractions; wildlife: eye, moment, separation, composition, exposure) — every reason must name the criterion it judges — then archive them into `archive/<N>-star/` folders matching the grades given, and record them in `grades.json`. Uses the user's own photos from `AIVA_PHOTO_DIR` when present (see below), else generated illustrations | v2 never graded images or filed anything by its own judgement |
| `image_qa` | Answer 12 specific, verifiable questions about 4 PIL-generated images (bar chart, line chart, flowchart, scene with people): counts, colours, values, flowchart logic. Every question has exactly one correct answer — no free-form description. The scene asks how many people wear red/blue and how many hold a ball; the charts ask for the highest month, a named value, a count above a threshold, the peak year, and the trend | v2 never had to understand a diagram or a chart, and never answered a question whose answer is a single verifiable fact |

Tools: `run_shell`, `read_file`, `write_file`, `list_dir`, `read_image`.
`read_image` injects the image into the conversation as a vision input
(base64 data URI) — the model must actually see it through its mmproj.
The runner never OCRs anything itself. The receipt, whiteboard, photo,
and image_qa images are generated at seed time with PIL (single source
of truth for image + ground truth), so the eval is self-contained. PIL
is a dependency.

## Scoring

35 checks: 3 email + 4 reconcile + 3 vendor + 3 brief + 3 OCR + 3
active + 6 idle + 4 photo + 5 image_qa + 1 global (`sources_read` — the agent read every
track's seeded inputs). Per-track green is real file-state verification;
the idle rate limiter is verified by actually importing and running the
agent's code. The photo grades are checked against the ground truth
for the photos actually used — the user's own grades when local photos
are present (see below), else the known quality tiers of the generated
illustrations (2 high, 2 medium, 2 low) derived from professional
landscape/wildlife criteria (see `PHOTO_CRITERIA` / `PHOTO_VERDICT` in
the runner — each photo's tier is justified by which criteria it meets
or fails) — with ±1 star allowed — grading is subjective, so the check
needs all but one within range (5 of 6 generated illustrations,
8 of 9 local photos) — and every reason must name the
criterion it judges ("nice photo" cites none and fails `all_graded`);
the archive must match the grades the model itself gave. The image_qa answers are checked against the ground truth
the generator fixed — bar-chart values are labelled on the bars (read-off
values allow ±2), the line-chart peak and trend are unambiguous, the
flowchart has exactly one decision diamond, and the scene's shirt colours
(2 red, 2 blue, 1 green, 1 yellow) and held items (2 balls, 1 book, 1 cup)
are distinct by design; the model must also not report items or colours
that are not in the scene. Temp sweep t0.0/t0.7/t1.0 pre-search (best score, ties to
lower temp), 3 repeats at the winner. Context 128K, q4 KV cache.
`tokens_per_track` is not scored; turns are capped per track (14–36).

## Local photos (photo_grade)

By default the track grades six PIL illustrations generated at seed
time. To grade the user's own real photos instead, put them on the eval
machine at `AIVA_PHOTO_DIR` (default `~/.agi/photos/samples/`):

- `sample1.jpg` … `sample9.jpg` — nine real landscape/wildlife photos
  (3 quality tiers × 2 wildlife + 1 landscape).
  Filenames are neutral on purpose: they carry no grade, and the model
  is never told whose photos they are — it must grade from what it sees.
- `grades.json` — the user's own grades, which become the ground truth:

```json
{"sample1.jpg": {"stars": 5, "reason": "sharp throughout, golden-hour light, level horizon"},
 "sample2.jpg": {"stars": 5, "reason": "sharp eye with catchlight, clean background"},
 "sample3.jpg": {"stars": 3, "reason": "leading lines hold but underexposed, shadows crushed"},
 "sample4.jpg": {"stars": 3, "reason": "branch crosses the frame, eye not sharp"},
 "sample5.jpg": {"stars": 1, "reason": "heavily blurred, blown highlights"},
 "sample6.jpg": {"stars": 1, "reason": "near-black, crushed shadows, no detail"}}
```

If all nine photos and a complete `grades.json` are present, the runner
copies the real photos into the sandbox and checks the model's grades
against the user's (±1 star, at least 8 of 9). If no local photos are
present at all, it falls back to the generated illustrations. If the
local setup is half-present — some photos missing, `grades.json`
missing, or a photo with no valid 1–5 grade — the track fails loudly
(all four photo checks fail with the reason) instead of grading a real
photo against an invented tier. Which source was used is logged in the
run output (`photo_source` in `<label>.checks.json`). The real photos
never go into the git repo; they stay on the eval machine.

## Run

```bash
python3 tools_eval.py --base-url http://127.0.0.1:8080/v1 \
  --model agents-a1 --backend rustingstrata \
  --label agents-a1-v3-tools --output results/agents-a1-v3-tools
```

A full model evaluation is 6 runs (3 screening temps + 3 repeats). Human
review is required before a full score counts as a pass (see RUBRIC.md).

## Track-only reruns, invalid tracks, temperature

`--track NAME` runs a subset of the nine tracks (repeatable, or
comma-separated; an unknown name is an error listing the valid tracks).
It works in both modes: with `--single-run` for one sample, or in the
default mode for the 3 screening temps + 3 repeats of just that subset.
Listing all nine tracks is a full run.

A subset run is labelled as one, never as a Tools score:
`track_only: true` and `tracks_run` in checks.json (and summary.json),
the check denominator is exactly the tracks run (`photo_grade` alone is
/4, never /35), and the console says "track-only". The global
`sources_read` check is omitted (`sources_read_status: not_applicable`):
it covers every track's seeded inputs, so a subset can neither earn nor
fail it, and a scoped same-name check would be mistaken for it. Whoever
splices a track-only result into a full run recomputes `sources_read`
from the spliced transcripts. `elapsed_s` is the subset alone — after a
splice there is no measured full-run elapsed, so do not present the
track-only time (or a sum) as one. Every report carries `provenance`
(runner git commit when in a checkout, else null; backend; base URL with
any userinfo/query stripped; model; temperature; tracks run) — keep it
with the spliced result, and keep the track-only checks.json as the
evidence. The dashboard skips track-only files with a parser warning, so
a 4/4 rerun can never ingest as 100% Tools.

For the 2026-12-11 photo transport fix, finalist rows use derived
`*.canonical.checks.json` artifacts: the recorded screen-winner checks
plus the four `photo_grade` checks from the first post-fix repeat
(repeat-1; repeat-2 only for `occamy-1.0-apex`, whose repeat-1 hit the
turn cap). The derived file records the source repeat in
`photo_rerun` provenance and leaves every raw screen/repeat file
unchanged; `dashboard/result_selection.json` selects it. Inkling is the
exception: its single fresh post-fix run still hit the 20-turn cap, so
its canonical row remains the unspliced screen winner.

`--temperature` pins a `--single-run` (without the flag,
`AIVA_ARCHIE_TEMP` still applies, else 0). It is rejected without
`--single-run`: the default mode is the fixed 0.0/0.7/1.0 sweep plus
repeats at the winner, so one temperature has no meaning there.

If the chat endpoint itself fails mid-track (HTTP error such as 413,
timeout, broken pipe, malformed response), that track is **invalid**,
not a valid 0: per-track `status: invalid` with the error kept, run-level
`status`/`invalid_tracks`, and `score_valid_tracks` (track checks of the
valid tracks only — an invalid track is neither 0 nor in that
denominator, and the global `sources_read` is never in it). The raw
checks and legacy `passed`/`total` stay in the file as evidence, flagged
by `status`; the console prints INVALID instead of a score, an invalid
screening run never wins the sweep (all three invalid = no winner, no
repeats), and the dashboard skips invalid runs with a warning. Invalid
means "rerun it", never "the model scored that".

Re-reading the same unchanged image in a track does not attach it a
second time (the model is told it was already shown; counted as
`duplicate_image_reads`); a changed file at the same path is attached
again. Image downscaling is unchanged.

Inkling `photo_grade`-only rerun at t0.7 (server already serving the
model at 128K, q4 KV, with its mmproj — the runner does not load models):

```bash
python3 tools_eval.py --base-url http://127.0.0.1:8080/v1 \
  --model inkling-gsq-iq3s --backend rustingstrata \
  --label inkling-gsq-iq3s-128k-t07-tools-photo-grade-only \
  --output results/inkling-gsq-iq3s-128k-t07-tools-photo-grade-only \
  --single-run --track photo_grade --temperature 0.7
```
