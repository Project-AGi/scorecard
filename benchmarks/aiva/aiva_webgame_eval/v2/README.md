# Web-Game eval — v2 (restaurant + Pac-Man + Hero's Trial)

v1 is frozen under `../v1/` (runner, prompt, results, `RESULTS.md`). Do not
mix v1 and v2 scores.

Web-Game v2 is a three-scenario screen. Each scenario has its own runner,
prompt, rubric, and results roster; they share the sampling/context rules and
the `visual_judge` format. **Run them in one folder in the order below and
score each separately — there is no merged number** (one combined score would
hide which board failed).

Shared sampling/context (default for every v2 run): **128K server ctx
with q4 KV cache** (`--ctx 131072 --kv q4`), `--max-tokens 32000`,
reasoning budget 4096, one greedy run at the model's Archie optimum
temp. (Runs recorded before 2026-12-05 used 16K server ctx; a rerun at
the 128K default is queued — do not compare 16K rows against 128K
rows until the keep/discard call is made.)

| # | Scenario | Tier | Runner | Rubric | Results |
|---|---|---|---|---|---|
| 1 | Restaurant sim | Medium | [`restaurant/restaurant_eval.py`](restaurant/restaurant_eval.py) | [`restaurant/rubric.md`](restaurant/rubric.md) | [`archive/restaurant_RESULTS.md`](archive/restaurant_RESULTS.md) |
| 2 | Pac-Man 3D maze | Easy | [`pacman/pacman_eval.py`](pacman/pacman_eval.py) | [`pacman/rubric.md`](pacman/rubric.md) | [`archive/pacman_RESULTS.md`](archive/pacman_RESULTS.md) |
| 3 | Hero's Trial | Difficult | [`hero/hero_eval.py`](hero/hero_eval.py) | [`hero/rubric.md`](hero/rubric.md) | [`archive/hero_RESULTS.md`](archive/hero_RESULTS.md) |

## Human review (required)

The automated checks exercise the DOM contract and selected interactions.
They cannot prove the artwork matches state, every rule is implemented,
or the game looks professional. A 23/23 without a recorded human review
is an unreviewed score, not a pass. Review the screenshots, play the game,
and score it against the scenario's rubric
([restaurant](restaurant/rubric.md), [pacman](pacman/rubric.md),
[hero](hero/rubric.md)); report visual/judge scores
separately. `visual_judge` in `<label>.checks.json` stays `null` until a
real review is performed. See the shared
[preliminary screen review](../../aiva_screen_human_review.md) for how
Archie and Web-Game together form the screen.

Partial scores are never ranked against complete ones: a run that dies
mid-scenario keeps only the checks it actually passed, so check
`scenario_complete` in the checks file before quoting a number.

## Results

Prior scores are archived in [../archive/RESULTS.md](../archive/RESULTS.md)
with run artifacts in `../archive/results/` — kept for reference until the
deletion call. Rosters will be rebuilt beside their runners on rerun
(`restaurant/RESULTS.md`, `pacman/RESULTS.md`, `hero/RESULTS.md`). Folders:
`results/<model>/`, rejects in `reject/`.
