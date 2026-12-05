# AIVA-AAA-V3 — Milestone 4: Archie HTML explainer (Aidon)

The model reads the pinned Aidon snapshot (`../snapshot/`, Aidon commit
`5ecbbdec`, 2026-11-04) and generates ONE single self-contained HTML
file, `EXPLAINER.html`, rendering a professional animated explainer of
Aidon's goal-execution architecture. Same task shape as the v2 Archie
HTML explainer, new subject (Aidon) and new style: dark theme, glowing
boxes, icon-driven, colour-coded, dark palette of mint, rose, and dark
green, title on top and centred, animated packets/dots with working
Play / Pause / Restart / Step controls and a stage indicator.
Discovery prompt only — snapshot + output format, no step-by-step
hints, no component list. Graphics are drawn with inline SVG, Canvas,
or CSS (no SVG-only rule).

## How to run it

From the scorecard repo root on dev:

```sh
python benchmarks/aiva/aiva_archie_eval/v3/m4/explainer_eval.py \
  --base-url <openai-compatible /v1> --model <alias> \
  --output benchmarks/aiva/aiva_archie_eval/v3/results/<model>/m4 \
  --label <label>
```

Server ctx 128K with q4 KV cache. The runner pre-searches temp
{0.0, 0.7, 1.0} (best score wins, ties go to the lower temp), then runs
three repeats at the winning temp. Env overrides:
`AIVA_ARCHIE_TEMP`, `AIVA_ARCHIE_TOP_P`, `AIVA_ARCHIE_TOP_K`,
`AIVA_ARCHIE_MIN_P`. See `../README.md` for the full v3 protocol.

## How it is scored

18 automated checks (12 static + 6 browser) — see
`explainer_eval.py::static_checks` and `::browser_checks`. The browser
checks use Playwright (Chromium) when available; when it is absent they
are recorded as not-run (`ok: null`), never as a pass — mirroring the
M1 mermaid render check. A full score does not count as a pass until a
human review is recorded: open the saved `EXPLAINER.html` in a browser,
click through the controls, review against `rubric.md`, then fill
`visual_judge` in `<label>.checks.json` (the runner writes it as
`null` until a real review is performed).

## Results

Prior scores are archived in [../archive/RESULTS.md](../archive/RESULTS.md) (combined M1–M5 table).
