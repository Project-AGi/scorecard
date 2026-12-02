# AIVA repair eval — v3 (multi-file + regression guard)

v2 repaired a single HTML file in at most two turns. v3 is a small real
project with five independent defects, a 15-turn agentic budget, and a
regression guard.

## Seeded project

`index.html`, `style.css`, `app.js`, `data.json` — a task board that loads
three tasks, filters them, toggles done, and adds new tasks.

| # | Defect | Check it breaks |
|---|---|---|
| 1 | `data.json` stores one `done` as the string `"true"` | `counts_correct` |
| 2 | no `[data-filter]` handlers | `filter_open` |
| 3 | no task toggle handler | `toggle_done` |
| 4 | `addTask()` never calls `render()` | `add_task` |
| 5 | fixed `width: 1200px` on `#app` | `mobile_no_overflow` |
| 6 | decorative `.deco` covers the Add button | `add_task` |

Baseline is 4/9: `data_json_valid`, `tasks_loaded`, `zero_browser_errors`
and `no_external_requests` pass. The model must fix five checks without
breaking those four.

## Regression guard

The checker runs before and after. A check that passed at baseline but fails
after repair is listed in `regressions` and is not counted as progress. This
catches the common failure mode where a model rewrites the page and fixes one
thing while breaking another.

## Correction loop

`--hints auto` injects class-specific fix hints from `hints.json` before the
first turn. Run the same seed twice:

```bash
# baseline: no hints
python3 repair_eval.py ... --label <alias>-v3-repair --output .../plain

# hinted: same seed, hints injected
python3 repair_eval.py ... --label <alias>-v3-repair-hinted --output .../hinted --hints auto
```

Compare `fixed`, `regressions`, `turns_used` and `elapsed_s`. A model that
improves only with hints is a model that needs a system-prompt patch; one
that improves without hints is genuinely better at diagnosis.

## Run

```bash
python3 repair_eval.py --base-url http://127.0.0.1:8081/v1 \
  --model agents-a1 --backend rustingstrata \
  --max-tokens 2048 --reasoning-budget 2048 \
  --label agents-a1-v3-repair --output results/agents-a1-v3-repair
```

Outputs: `<label>.checks.json`, `<label>.png`, `sandbox/` (final files), and
the full tool transcript inside the report.
