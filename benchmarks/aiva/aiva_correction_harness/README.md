# AIVA correction harness

Turns failed checks into a targeted fix plan, then hands off to the repair v3
loop.

## Analysis half

```bash
python3 harness.py \
  --checks benchmarks/aiva/aiva_tools_eval/v2/results/agents-a1-v2-tools/agents-a1-v2-tools.checks.json \
  --checks benchmarks/aiva/aiva_research_eval/v2/results/agents-a1-v2-research/agents-a1-v2-research.checks.json \
  --out /tmp/opencode/correction-plan
```

Writes `correction_plan.md` and `correction_plan.json` with:

- every failed check and its raw detail,
- a failure class (`layout/hitbox`, `tool-use`, `knowledge/coverage`,
  `logic/wiring`, `runtime-error`, `self-containment`, `performance`),
- the fix lever for that class,
- a ready-to-paste prompt patch,
- the exact repair-loop command.

## Execution half

`aiva_repair_eval/v3/repair_eval.py --hints auto` is the measurable loop:
same failing seed, hints injected, checker re-run, `fixed` and `regressions`
reported.

## Why two halves

Analysis is cheap and model-free, so you can classify every result in the
repo without touching the GPUs. Execution costs a server and is only run for
the models you are actually considering.
