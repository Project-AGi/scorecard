# AIVA Canvas Eval — protocol v3

Protocol v3 evaluates the canvas **painting studio** (canvas PR #7,
`revise/canvas-v3`): a director plans the painting, three workers
(brush / shapes / svg) paint one layer each inside assigned regions, and
the harness merges in layer order. v1 (`../v1/`) is frozen: same 8 tasks,
same briefs, same v1 scene-graph checks. v3 adds studio checks on top
(brush/raster presence, layer separation, worker attribution, region
isolation) and a deterministic offline v2-vs-v3 comparison.

## What lives here

| File | What it is |
|---|---|
| `tasks.py` | v1 tasks + checks, byte-identical to `../v1/tasks.py` apart from the two delimited v3 additions (studio checks, per-task `v3_checks`); `test_compare_v2_v3.py::test_v1_tasks_frozen` enforces that |
| `plans.py` | Scripted director plans for all 8 tasks: shared `shapes` geometry, per-worker brush/svg ops, per-task regions/passes, `v2_extra` flat vector stand-ins for the painted ground |
| `compare_v2_v3.py` | Offline comparison orchestrator: runs both engines 3x, scores, writes renders + `results/compare_v2_v3.json` + `COMPARE_V2_V3.md` |
| `engine_worker.py` | One engine version per subprocess (v2 and v3 both ship a `canvas` package); times validate/merge + render, writes PNG/SVG/scene |
| `test_compare_v2_v3.py` | 21 offline tests, no model, no browser (`pytest`) |
| `visual.json` | Single-rater agent visual 1-5 per task (not a human judge) |
| `COMPARE_V2_V3.md` | Comparison report (table + verdict) |
| `results/compare_v2_v3.json` | Machine-readable comparison |
| `renders/compare/` | Per-task PNG/SVG/scene per engine + contact sheets |
| `aiva_canvas_eval.py`, `browser_render.py`, `contact_sheet.py`, `draw_apple_car.py`, `judge_round.py`, `rescore.py`, `test_canvas_pipeline.py` | Carried over from v1 unchanged; the live-model runner is not yet adapted to the studio (no director/worker calls) -- see "Still owed" |

## Running the offline comparison

No live model, no live browser, no network. The comparison needs the two
canvas checkouts side by side (defaults assume
`~/workspace/repos/canvas-v2` at `a6c2cf3` = PR #6 merged code, and
`~/workspace/repos/canvas-v3` at `8fb6b40` = PR #7 head):

```bash
python compare_v2_v3.py [--canvas-v2 DIR] [--canvas-v3 DIR]
    [--repeats 3] [--visual visual.json] [--task T1-lighthouse]
python -m pytest -q test_compare_v2_v3.py
```

The same scripted director plan is realised by both engines. v2 gets
single-pass vector actions only (flat sky/table rectangles stand in for the
painted ground). v3 goes through `plan_painting` / `assign_workers` /
`merge_worker_ops` with stub workers emitting the planned ops
deterministically -- no Needle install, no model calls. Wall clock is
`time.perf_counter` around validate/merge + render inside the worker
process, median of 3 runs; subprocess spawn is excluded. v2 PNGs go through
cairosvg (v2 has no PNG path and no browser here); v3 PNGs through
`canvas.svg.render_png` (Pillow).

## Tasks

Same set as v1:

| Tier | What it probes | Example brief |
|---|---|---|
| 1 | single subject, real silhouette | "a single red apple with a stem and one leaf" |
| 2 | multi-object composition and light | "a still life: apple and cup on a wooden table" |
| 3 | layout, rhythm, hierarchy | "a nav bar with a logo and four evenly spaced items" |
| 4 | edit existing work, not repaint it | "make the leaf a brighter green" (seeded canvas) |
| 5 | draft, look at the render, improve it | scored on the delta between passes |

## Metrics

v1 metrics, unchanged (`check_score`, `tasks_fully_satisfied`,
`coverage`, `mean_overlap`, `shared_baseline`, `even_spacing_run`,
`steps`, `critique_delta`), plus:

| Metric | Source |
|---|---|
| `v3_check_score` | fraction of v3 studio checks passed (brush present, layer separation, worker attribution, region isolation) |
| `median_ms` | median validate/merge + render wall clock over 3 repeats |
| `visual_v2` / `visual_v3` | single-rater agent visual read, 1-5 (layout, colour, illustration, flow) -- not a human judge |

Per-task checks live in `tasks.py` and run against the scene graph.
v3 checks take an optional context dict
`{"rejections": [...], "regions": {...}}` from `merge_worker_ops`.
A v2 run has no brush layer, no attribution and no regions, so it scores
0 on the studio checks by construction.

## Results (offline deterministic comparison, 2026-12-10)

See [`COMPARE_V2_V3.md`](COMPARE_V2_V3.md). Headline: v1 checks tie 42/42;
studio checks v3 30/30 vs v2 0/30; visual mean v2 3.6 vs v3 3.3 (v3 wins
atmospheric tasks, loses text tasks in PNG renders); mean render+merge
v2 52 ms vs v3 320 ms; steps 57 vs 81. The visual gap is dominated by one
`render_png` limitation: it draws text with Pillow's
`ImageFont.load_default()`, ignoring the requested size, so v3 PNG text is
tiny while the SVG export is correct.

## Notes

- The renderer is each engine's own: v2 `canvas.svg.render` + cairosvg,
  v3 `canvas.svg.render_png` + `render`. Scene graphs come from replaying
  the validated/merged actions through each engine's `Renderer`, the same
  replay semantics as the browser Canvas page.
- The T4 seed is verbatim from v1, including its 6-point leaf curve,
  which is not a valid 4/7/10... cubic under strict validation. Like v1's
  `build_scene`, the harness replays seed actions without validating them;
  only new actions are validated/merged.
- Brush strokes have (near-)zero-height bounding boxes when painted as
  horizontal washes, so `coverage()` undercounts the painted ground. The
  v1 coverage caps still bind the vector shapes.
- Raw `svg`-layer imports are skipped by `render_png` (no SVG rasterizer),
  so svg detail is visible in the `.svg` exports but not in the PNGs.
  Visual scores are judged from the PNGs.

## Still owed

- Live-model rerun: Qwen4 director planning + Needle 3 brush/shapes/svg
  workers (stubbed here) on the same task set, same seeds.
- Human visual judge on the renders.
- Browser replay parity: v2 PNGs here come from cairosvg, v3 PNGs from
  `render_png`; a Chromium replay of both SVG exports would close that gap.
- Adapt `aiva_canvas_eval.py` (live-model runner) to the studio: director
  plan + worker tool schemas + merge, with the Needle 3 worker interface.
- `render_png` follow-ups in canvas PR #7: TTF text at the requested size
  (currently `ImageFont.load_default()`), `smooth` rounding for polygons
  in the Pillow path.
