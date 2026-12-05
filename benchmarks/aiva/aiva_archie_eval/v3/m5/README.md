# AIVA-AAA-V3 — Milestone 5: Slides for potential customers

The model reads the pinned Aidon snapshot (`../snapshot/`, Aidon commit
`5ecbbdec`, 2026-11-04) and generates ONE single self-contained HTML
file, `SLIDES.html` — a slide deck for potential customers, presenting
Aidon. Same dark theme as M4 (mint, rose, dark green, glowing boxes,
professional). It leads with Aidon's main sell point — it is not a
chatbot, it takes one goal and does the rest — and the tagline "You
give it one goal — it does the rest." Discovery prompt only — snapshot
+ output format, no step-by-step hints, no component list.

## How to run it

From the scorecard repo root on dev:

```sh
python benchmarks/aiva/aiva_archie_eval/v3/m5/slides_eval.py \
  --base-url <openai-compatible /v1> --model <alias> \
  --output benchmarks/aiva/aiva_archie_eval/v3/results/<model>/m5 \
  --label <label>
```

Server ctx 128K with q4 KV cache. The runner pre-searches temp
{0.0, 0.7, 1.0} (best score wins, ties go to the lower temp), then runs
three repeats at the winning temp. Env overrides:
`AIVA_ARCHIE_TEMP`, `AIVA_ARCHIE_TOP_P`, `AIVA_ARCHIE_TOP_K`,
`AIVA_ARCHIE_MIN_P`. See `../README.md` for the full v3 protocol.

## How it is scored

14 automated static + DOM checks (slide count, navigation, counter,
tagline, sell point, pipeline steps, safety slide, how-it-works slide,
closing slide, forbidden terms, dark theme, single file, title,
content) — see `slides_eval.py::static_checks`. No browser, no model.
A full score does not count as a pass until a human review is
recorded: click through the saved `SLIDES.html` in a browser, review
against `rubric.md`, then fill `visual_judge` in
`<label>.checks.json` (the runner writes it as `null` until a real
review is performed).

## Results

Prior scores are archived in [../archive/RESULTS.md](../archive/RESULTS.md) (combined M1–M5 table).
