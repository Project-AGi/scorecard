# AIVA-AAA-V3 — Milestone 2: README.md

The model reads the pinned Aidon snapshot (`../snapshot/`, Aidon commit
`5ecbbdec`, 2026-11-04) and writes ONE Markdown file, `README.md`,
documenting Aidon for a new user or developer: overview, how it works,
installation/setup, usage, and key features. Discovery prompt only —
snapshot + output format, no step-by-step hints, no component list.

## How to run it

From the scorecard repo root on dev:

```sh
python benchmarks/aiva/aiva_archie_eval/v3/m2/readme_eval.py \
  --base-url <openai-compatible /v1> --model <alias> \
  --output benchmarks/aiva/aiva_archie_eval/v3/results/<model>/m2 \
  --label <label>
```

Server ctx 128K with q4 KV cache. The runner pre-searches temp
{0.0, 0.7, 1.0} (best score wins, ties go to the lower temp), then runs
three repeats at the winning temp. Env overrides:
`AIVA_ARCHIE_TEMP`, `AIVA_ARCHIE_TOP_P`, `AIVA_ARCHIE_TOP_K`,
`AIVA_ARCHIE_MIN_P`. See `../README.md` for the full v3 protocol.

## How it is scored

14 automated static checks (5 required sections, 6 pipeline terms,
forbidden terms, minimum length, markdown structure) — see
`readme_eval.py::static_checks`. No browser, no model. A full score
does not count as a pass until a human review is recorded: review the
saved `README.md` against `rubric.md`, then fill `visual_judge` in
`<label>.checks.json` (the runner writes it as `null` until a real
review is performed).

## Results

Prior scores are archived in [../archive/RESULTS.md](../archive/RESULTS.md) (combined M1–M5 table).
