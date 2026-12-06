# AIVA Archie eval — v2 protocol

> **FROZEN 2026-12-03.** v2 is closed and kept as the historical record:
> runner, prompt, rubric, results, and roster are not edited further. Do not
> add runs here, and do not mix v2 scores with v1 or v3 (different task and
> sampling). See [v3](../v3/README.md).

v1 is frozen under `../v1/` (runner, prompt, results, `RESULTS.md`). Do not
mix v1 and v2 scores: different sampling, different context.

## v2 protocol (current)

- **Server ctx 32768** (v1's 16384 overflowed and panicked RustingStrata on
  long generations: `forward.rs: context is limited to 16384 tokens`).
- **Sampling pre-search per model**: one run each at temp {0, 0.7, 1.0}
  (top_p 1.0, top_k 0, min_p 0), reasoning budget 4096. Pick the best score;
  ties go to the lower temp (deterministic > sampled). The winning sampling
  is the model's optimum temp; the Web-Game retest for that model runs at
  it (see the [Web-Game v2 protocol](../../aiva_webgame_eval/v2/README.md)).
- **Locked ×3**: three runs at the winning sampling, temp fixed. Recorded
  score = the three results (no cherry-picking; report all three).
- **Reasoning budget 4096**, `thinking_budget` on RustingStrata.
- Runner honors env overrides (defaults = old v1 behavior):
  `AIVA_ARCHIE_TEMP`, `AIVA_ARCHIE_TOP_P`, `AIVA_ARCHIE_TOP_K`,
  `AIVA_ARCHIE_MIN_P`.
- Fresh `results/<label>/` per run; rejected/failed-model runs go to
  `reject/` (kept forever, never bulk-deleted).

## Human review (required)

The automated checks are presence checks — a 24/24 has been vacuous
emptiness before. A 25/25 without a recorded human review is an unreviewed
score, not a pass. Review the saved screenshot and the generated HTML
against [RUBRIC.md](RUBRIC.md), then fill `visual_judge` in
`<label>.checks.json` (the runner writes it as `null` until a real review
is performed). See the shared
[preliminary screen review](../../AIVA_SCREEN_HUMAN_REVIEW.md) for how
Archie and Web-Game together form the screen.

## Results

Per-model results live in [RESULTS.md](RESULTS.md) — that file is the
single source of truth; do not duplicate its table here. Detailed per-run
tables live in each result folder (`<label>.checks.json`,
`<label>.meta.json`).
