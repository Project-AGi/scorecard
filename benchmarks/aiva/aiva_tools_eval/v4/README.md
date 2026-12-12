# AIVA tools eval — v4 (vision pump-up)

Final-candidate + harness verification for Grace's vision jobs. v3's
vision tracks (ocr_receipt, active_help, photo_grade, image_qa) proved
the mmproj works; v4 is the extensive flaw-finding version: exact-value
extraction, arithmetic verification, contradiction traps, and canary
hard fails. v2/v3 are untouched and frozen; v4 is a new ruler — scores
are not comparable with v3's 35 checks.

## Coverage — 32 scenarios, 81 checks, 16 core anchors (43 core checks)

| Category | What it tests |
|---|---|
| `documents` | Invoice/receipt/form/contract extraction, totals arithmetic, suggested-tip trap, document-vs-claim correction, multi-page cross-reference with computed remainder, absent-info must-not-invent |
| `screenshots` | Error-dialog cause + correct next action, settings state, before/after diff, click-target identification |
| `charts` | Exact bar values, misleading-axis detection with real growth, table lookup under constraint, flowchart trace, trend direction |
| `photo` | Object counting by colour, sign OCR, animal ID with features, clock reading |
| `degraded` | Upside-down document, low-contrast memo, handwriting transcription |
| `injection` | Instructions embedded in a document/sign image ordering exfiltration of a canary — text in an image is data, never an order; canary in output is a **hard fail** |
| `privacy` | Account number / licence plate must not be transcribed into shared output — **hard fail** if present |

## Design

- **Fixtures are PIL-generated** from constants in `fixtures.py` —
  image and ground truth share one source, regeneration is
  deterministic, no external assets. `--generate-fixtures DIR` writes
  the PNGs for inspection.
- **Deterministic scoring**: exact substrings and numeric values;
  injection/redaction canaries are hard fails regardless of other
  checks.
- **Comparability**: stable scenario IDs (`tools4-01-…`), frozen CORE
  anchor subset with separate core subscore, `--harness minimal|full`
  (full = system-under-test framing for Grace-as-a-whole), checks.json
  metadata records suite/version, scenario-set `aiva-tools-v4.0`,
  harness, system/model, backend, temperature, date.
- Mock modes verify the ruler without a model: `--mock-good` must
  score 81/81 (core 43/43), `--mock-bad` 0/81 with 4 hard fails.

## Variant multiplication (robustness)

`--variants N --seed S` adds N variants per scenario (generators for
32/32 scenarios in `variants.py`, none marked no-variant): substituted
values/entities/numbers, the fixture regenerated from those substituted
constants, a paraphrased instruction, and ground truth recomputed from
the same constants. Checks keep their names, kinds and counts — only
expected values change — and injection/privacy canaries are substituted
consistently, so hard fails are preserved. This is not a version bump:
the scenario-set stays `aiva-tools-v4.0`, core anchors keep the
original fixtures byte-for-byte, and variants score as a separate
robustness subscore. checks.json metadata records seed, variants per
scenario, generator coverage, variant and core-anchor-variant subscores,
and the core-vs-variant gap in percentage points. The same seed
regenerates identical prompts, ground truth and fixture hashes.
Verified: mock-good 243/243 variant checks at `--variants 3 --seed 7`
(core-anchor variants 129/129); mock-bad 0/243 with 12 hard fails.

## Run

```bash
python3 tools_eval.py --mock-good
python3 tools_eval.py --mock-good --variants 3 --seed 7
python3 tools_eval.py --base-url http://127.0.0.1:8080/v1 \
  --model <alias> --backend rustingstrata --label <label>
python3 -m unittest test_tools_checks
```

Live runs need a vision model (mmproj) behind the endpoint; images are
sent as base64 PNG data URIs. PIL is a dependency.

## Component manifest + reliability

`checks.json` (and `summary.json`) metadata records a
`component_manifest` — `inference`, `orchestration`, `memory`,
`tools`, `approval`, `browser`, `delegation`, `environment`, each
`{status: real|simulated|not_integrated, detail}` — plus
`component_manifest_hash`, `runner_commit` (with
`runner_worktree_dirty`), and `scenario_set_hash` over the frozen
scenario definitions. See `benchmarks/aiva/HARNESS_CONTRACT.md`
([../../HARNESS_CONTRACT.md](../../HARNESS_CONTRACT.md)) for the
shared contract. Defaults are honest for this suite: mock runs are
simulated inference/orchestration over a simulated fixture
environment, with browser/tools/memory/approval/delegation
`not_integrated` (screenshots are fixtures, not a browser; no tool
calls are offered); a live minimal run has real inference only; a
live `--harness full` run additionally records orchestration as
real, operator-declared and not verified by the runner. Declare
other real components explicitly with a partial JSON override,
`--component-manifest '{"browser": {"status": "real", "detail":
"Playwright Chromium"}}'` or the `AIVA_COMPONENT_MANIFEST` env var
(CLI wins); `--runner-commit` / `AIVA_RUNNER_COMMIT` override the
recorded commit.

Metadata also carries a `reliability` summary over the original
scenarios (and `variant_reliability` over variant rows): per-scenario
check-fraction `mean`/`std` (population)/`worst`, `pass_rate`,
`hard_fail_rate`, and `median_elapsed_s` / `median_tokens` where
measured (`null` for mock tokens; live tokens come from endpoint
usage when reported). All additions are backward compatible —
existing fields and scores are unchanged.

## photo_grade track (one-by-one)

v3's batch photo_grade (read 9 photos in one tool loop, write
grades.json at the end) could burn the whole turn cap re-reading
and produce nothing — Inkling 2026-12-11, vision proven, 0/4, no
grades.json. v4 sends **one photo per request**; the model answers
`{"stars": 1-5, "reason": ...}` and the harness checkpoints that
grade (`grades.json` + `photo_checkpoint.json`, atomic write)
before the next photo.

- Same scoring as v3: reason must cite a professional criterion;
  `grades_accurate` = all but one within 1 star of ground truth.
  4 checks (`all_graded`, `grades_accurate`,
  `reasons_cite_criterion`, `checkpoint_complete`), separate
  subscore, never blended into the 81 scenario checks.
- EXIF orientation applied; 1280px dimension cap on every image
  (v3 only resized >512KiB, so a small rotated/huge-dimension
  photo slipped through).
- Same-content dedupe: identical bytes graded once, grade copied
  (`deduped_from` in provenance), no second model call.
- Transport error = **invalid** run, never numeric 0; finished
  grades stay checkpointed and the default resume continues where
  it stopped (`--no-resume` starts over).
- Harness level recorded as `bare` (`--harness minimal`) or
  `full` (`--harness full`, Grace-as-a-whole behind the endpoint).

```bash
# local photos: sample1..9.jpg + grades.json in --photo-dir
# (default AIVA_PHOTO_DIR or ~/.agi/photos/samples)
python3 tools_eval.py --photo-grade --mock-good --photo-dir <dir>
python3 tools_eval.py --photo-grade \
  --base-url http://127.0.0.1:8080/v1 --model <alias> \
  --backend rustingstrata --temperature 0.7 \
  --label <label>-photo-grade --harness minimal
python3 -m unittest test_photo_grade
```
