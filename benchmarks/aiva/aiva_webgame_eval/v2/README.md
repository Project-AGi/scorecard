# Web-Game eval — v2 (restaurant + Pac-Man + Hero's Trial)

v1 is frozen under `../v1/` (runner, prompt, results, `RESULTS.md`). Do not
mix v1 and v2 scores.

Web-Game v2 is a three-scenario screen. Each scenario has its own runner,
prompt, rubric, and results roster; they share the sampling/context rules and
the `visual_judge` format. **Run them in one folder in the order below and
score each separately — there is no merged number** (one combined score would
hide which board failed).

Each runner saves its generation metrics as `generation_rest.json`,
`generation_pacman.json`, or `generation_hero.json` in the shared run
folder, so scenarios do not overwrite each other. Plain
`generation.json` is also written and holds the last scenario's copy,
for readers that expect the plain name.

Shared sampling/context (default for every v2 run): **128K server ctx
with q4 KV cache** (`--ctx 131072 --kv q4`), `--max-tokens 32000`,
reasoning budget 4096, single run at the model's Archie optimum
temp. (Runs recorded at 16K/32K server ctx do not carry over — re-baseline
at the 128K default (call made 2026-12-06). Do not compare pre-128K rows
against 128K rows.)

| # | Scenario | Tier | Runner | Rubric | Results |
|---|---|---|---|---|---|
| 1 | Restaurant sim | Medium | [`restaurant/restaurant_eval.py`](restaurant/restaurant_eval.py) | [`restaurant/RUBRIC.md`](restaurant/RUBRIC.md) | [`archive/RESTAURANT_RESULTS.md`](archive/RESTAURANT_RESULTS.md) |
| 2 | Pac-Man 3D maze | Easy | [`pacman/pacman_eval.py`](pacman/pacman_eval.py) | [`pacman/RUBRIC.md`](pacman/RUBRIC.md) | [`archive/PACMAN_RESULTS.md`](archive/PACMAN_RESULTS.md) |
| 3 | Hero's Trial | Difficult | [`hero/hero_eval.py`](hero/hero_eval.py) | [`hero/RUBRIC.md`](hero/RUBRIC.md) | [`archive/HERO_RESULTS.md`](archive/HERO_RESULTS.md) |

## Human review (required)

The automated checks exercise the DOM contract and selected interactions.
They cannot prove the artwork matches state, every rule is implemented,
or the game looks professional. A 23/23 without a recorded human review
is an unreviewed score, not a pass. Review the screenshots, play the game,
and score it against the scenario's rubric
([restaurant](restaurant/RUBRIC.md), [pacman](pacman/RUBRIC.md),
[hero](hero/RUBRIC.md)); report visual/judge scores
separately. `visual_judge` in `<label>.checks.json` stays `null` until a
real review is performed. See the shared
[preliminary screen review](../../AIVA_SCREEN_HUMAN_REVIEW.md) for how
Archie and Web-Game together form the screen.

Partial scores are never ranked against complete ones.

When a scenario aborts mid-run, the checks it never reached are
backfilled as failed `skipped:` entries (detail
`skipped: scenario aborted before this check (...)`), so the denominator
stays constant across models (restaurant: 24 total = 2 static + 19
middle + terminal + 2 tail; pacman/hero: 19 total = 2 static + 14
middle + terminal + 2 tail). Check `scenario_complete` in the checks
file before quoting a number.

If the browser itself never launched (broken environment), the runner
prints `ABORT: browser unavailable, no score banked: ...`, exits with
code 2, and writes no checks file — nothing is banked until a rerun in
a healthy environment.

## Results

Prior scores are archived in [../archive/RESULTS.md](../archive/RESULTS.md)
with run artifacts in `../archive/results/` — kept for reference until the
deletion call. Rosters will be rebuilt beside their runners on rerun
(`restaurant/RESULTS.md`, `pacman/RESULTS.md`, `hero/RESULTS.md`). Folders:
`results/<model>/`, rejects in `reject/`.
