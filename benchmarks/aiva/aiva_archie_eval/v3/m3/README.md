# AIVA-AAA-V3 — Milestone 3: arXiv-style paper

The model reads the pinned Aidon snapshot (`../snapshot/`, Aidon commit
`5ecbbdec`, 2026-11-04) and writes ONE Markdown file, `PAPER.md`, an
arXiv-style paper about Aidon: title, abstract, introduction, related
work, method/architecture, evaluation, limitations, conclusion, and
references. Discovery prompt only — snapshot + output format, no
step-by-step hints, no component list. No invented benchmark numbers,
no invented citations.

## How to run it

From the scorecard repo root on dev:

```sh
python benchmarks/aiva/aiva_archie_eval/v3/m3/paper_eval.py \
  --base-url <openai-compatible /v1> --model <alias> \
  --output benchmarks/aiva/aiva_archie_eval/v3/results/<model>/m3 \
  --label <label>
```

Server ctx 128K with q4 KV cache. The runner pre-searches temp
{0.0, 0.7, 1.0} (best score wins, ties go to the lower temp), then runs
three repeats at the winning temp. Env overrides:
`AIVA_ARCHIE_TEMP`, `AIVA_ARCHIE_TOP_P`, `AIVA_ARCHIE_TOP_K`,
`AIVA_ARCHIE_MIN_P`. See `../README.md` for the full v3 protocol.

## How it is scored

15 automated static checks (title, 8 required sections, abstract
quality, pipeline-in-method order, honest evaluation, no invented
numbers, no fake citations, forbidden terms) — see
`paper_eval.py::static_checks`. No browser, no model. A full score
does not count as a pass until a human review is recorded: review the
saved `PAPER.md` against `rubric.md`, then fill `visual_judge` in
`<label>.checks.json` (the runner writes it as `null` until a real
review is performed).

## Results

Prior scores are archived in [../archive/RESULTS.md](../archive/RESULTS.md) (combined M1–M5 table).
