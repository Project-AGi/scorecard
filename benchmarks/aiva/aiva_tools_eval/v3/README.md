# AIVA tools eval — v3 (professional work + vision + autonomous builds)

v2 saturated (12/12 for all three models) on four toy workflows. v3 keeps
the harness (native tool calls, sandboxed filesystem, deterministic
file-state checks) but the work is real: eight tracks that mirror what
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
| `photo_grade` | Grade 6 landscape/wildlife photos 1–5 stars by professional photography standards (landscape: composition, light, technical, distractions; wildlife: eye, moment, separation, composition, exposure) — every reason must name the criterion it judges — then archive them into `archive/<N>-star/` folders matching the grades given, and record them in `grades.json` | v2 never graded images or filed anything by its own judgement |

Tools: `run_shell`, `read_file`, `write_file`, `list_dir`, `read_image`.
`read_image` injects the image into the conversation as a vision input
(base64 data URI) — the model must actually see it through its mmproj.
The runner never OCRs anything itself. The receipt and whiteboard images
are generated at seed time with PIL (single source of truth for image +
ground truth), so the eval is self-contained. PIL is a dependency.

## Scoring

30 checks: 3 email + 4 reconcile + 3 vendor + 3 brief + 3 OCR + 3
active + 6 idle + 4 photo + 1 global (`sources_read` — the agent read every
track's seeded inputs). Per-track green is real file-state verification;
the idle rate limiter is verified by actually importing and running the
agent's code. The photo grades are checked against known quality tiers
(2 high, 2 medium, 2 low) derived from professional landscape/wildlife
criteria (see `PHOTO_CRITERIA` / `PHOTO_VERDICT` in the runner — each
photo's tier is justified by which criteria it meets or fails), with ±1
star allowed — grading is subjective, so the check needs at least 5 of 6
within range — and every reason must name the criterion it judges
("nice photo" cites none and fails `all_graded`); the archive must match
the grades the model itself gave. Temp sweep t0.0/t0.7/t1.0 pre-search (best score, ties to
lower temp), 3 repeats at the winner. Context 128K, q4 KV cache.
`tokens_per_track` is not scored; turns are capped per track (14–36).

## Run

```bash
python3 tools_eval.py --base-url http://127.0.0.1:8081/v1 \
  --model agents-a1 --backend rustingstrata \
  --label agents-a1-v3-tools --output results/agents-a1-v3-tools
```

A full model evaluation is 6 runs (3 screening temps + 3 repeats). Human
review is required before a full score counts as a pass (see rubric.md).
