# Restaurant sim eval — v2 protocol

v1 is frozen under `../v1/` (runner, prompt, results, `RESULTS.md`). Do not
mix v1 and v2 scores.

## v2 protocol (current)

- **Server ctx 32768**, max_tokens 32768, reasoning budget 4096, temp 0,
  medium effort (unchanged from v1 — 32K already had 2× headroom).
- Sampling is not varied in v2 restaurant (single greedy run per model).
  If a future revision adds sampling search, it becomes v3, not an edit here.
- Fresh `results/<label>/` per run; incomplete/failed runs go to `reject/`
  (kept forever, never bulk-deleted).

## Human review (required)

The automated checks exercise the DOM contract and selected interactions.
They cannot prove the artwork matches state, every rule is implemented,
or the game looks professional. A 20/20 without a recorded human review
is an unreviewed score, not a pass. Review the screenshots, play the game,
and score it against [rubric.md](rubric.md); report visual/judge scores
separately. `visual_judge` in `<label>.checks.json` stays `null` until a
real review is performed. See the shared
[preliminary screen review](../../aiva_screen_human_review.md) for how
Archie and Web-Game together form the screen.

Partial scores are never ranked against complete ones: a run that dies
mid-scenario keeps only the checks it actually passed, so check
`scenario_complete` in the checks file before quoting a number.

## Results

Per-model results live in [RESULTS.md](RESULTS.md) — that file is the
single source of truth; do not duplicate its table here. Folders:
`results/<model>/` (screening runs + locked runs), rejects in `reject/`.
