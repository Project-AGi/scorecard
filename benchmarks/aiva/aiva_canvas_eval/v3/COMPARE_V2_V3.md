# Canvas v2 vs v3 — offline deterministic comparison

**Protocol v3.** Same scripted director plan, same briefs, same seeds, realised by both engines. v2 = canvas PR #6 merged code (`a6c2cf3`, single-pass vector actions only). v3 = canvas PR #7 open branch `revise/canvas-v3` (`8fb6b40`, painting studio: director + brush/shapes/svg workers, hybrid layers, brush raster).

> **Honesty label:** this is an **offline deterministic comparison** with a scripted director and stub workers that emit the planned ops. No live LLM planned anything, no Needle 3 worker ran, no browser rendered anything. A live-model rerun (Qwen4 director + Needle 3 workers) is still owed before any claim about model quality. What this run does establish: the v3 studio machinery (plan -> assign -> merge -> layered render) works end to end, its checks pass, and its render+merge cost relative to v2's validate+render.

## Method

- Task set: the 8 v1 tasks (T1-apple, T1-lighthouse, T2-still-life, T2-robot-mascot, T3-navbar, T3-poster, T4-recolour-leaf, T5-critique-self), briefs and v1 checks unchanged.
- The `shapes` geometry is shared between engines; v2 adds flat vector stand-ins for the painted ground (sky/table rectangles), v3 decomposes the same plan into brush washes + shapes + svg detail through `plan_painting` / `assign_workers` / `merge_worker_ops`.
- Timing: `time.perf_counter` around validate/merge + render inside the worker process, 3 repeats, median reported. Subprocess spawn is excluded. v2 PNGs go through cairosvg (v2 has no PNG path, no browser here); v3 PNGs through `canvas.svg.render_png` (Pillow).
- T5 runs a draft stage then an improve stage for both engines; the table scores the final scene, `critique_delta` is final minus draft check fraction.
- Visual 1-5 is a single-rater agent visual read of the rendered PNGs (layout, colour, illustration, flow), not a human judge. Raw `svg`-layer imports are skipped by `render_png`, so svg detail is visible in the `.svg` exports but not in the PNGs.

## Results

| task | v2 check | v3 check | v3 studio | v2 ms (median) | v3 ms (median) | v2 steps | v3 steps | visual v2 | visual v3 |
|---|---|---|---|---|---|---|---|---|---|
| T1-apple | 6/6 | 6/6 | 4/4 | 44.1 | 234.8 | 5 | 7 | 4 | 3 |
| T1-lighthouse | 5/5 | 5/5 | 4/4 | 45.9 | 574.3 | 8 | 13 | 3 | 4 |
| T2-still-life | 6/6 | 6/6 | 4/4 | 46.7 | 827.8 | 9 | 18 | 3 | 3 |
| T2-robot-mascot | 5/5 | 5/5 | 4/4 | 47.7 | 306.7 | 11 | 15 | 4 | 4 |
| T3-navbar | 7/7 | 7/7 | 3/3 | 67.7 | 36.6 | 6 | 7 | 4 | 2 |
| T3-poster | 5/5 | 5/5 | 3/3 | 66.7 | 34.6 | 6 | 7 | 4 | 2 |
| T4-recolour-leaf | 4/4 | 4/4 | 4/4 | 44.5 | 143.0 | 1 | 2 | 4 | 4 |
| T5-critique-self | 4/4 | 4/4 | 4/4 | 46.2 | 401.8 | 11 | 12 | 3 | 4 |
| **total / mean** | **42/42** | **42/42** | **30/30 (v2: 0/30 -- v2 has no brush layer, attribution or regions by construction)** | **51.2 mean** | **319.9 mean** | **57** | **81** | | |

## Per-task notes

### T1-apple
- v2 failed checks: none; v3 failed checks: none; v3 failed studio checks: none.
- Coverage v2 9.9% / v3 9.8%; overlap v2 0.01 / v3 0.02; objects v2 5 / v3 7.
- Visual read: v2 apple is smooth/rounded (SVG smooth rounding); v3 apple is angular -- render_png draws polygons straight, no smooth rounding -- and the shadow wash reads as a blurry smear.

### T1-lighthouse
- v2 failed checks: none; v3 failed checks: none; v3 failed studio checks: none.
- Coverage v2 93.8% / v3 19.6%; overlap v2 0.02 / v3 0.01; objects v2 8 / v3 13.
- Visual read: v3 wins on atmosphere: banded dusk washes + amber horizon glow vs v2 flat fills and a stark white horizon band (flat fills cannot tile under the 0.95 coverage cap). v3 headland is a flat trapezoid; v2's is a rounded mound.

### T2-still-life
- v2 failed checks: none; v3 failed checks: none; v3 failed studio checks: none.
- Coverage v2 43.7% / v3 12.9%; overlap v2 0.00 / v3 0.00; objects v2 9 / v3 18.
- Visual read: Tie. v3 table has real wood texture (stacked washes + grain) vs v2 flat brown block; but v3 apple/leaf are angular (no smooth rounding in render_png) and the light wash is a soft smear. Both apples float above their shadows.

### T2-robot-mascot
- v2 failed checks: none; v3 failed checks: none; v3 failed studio checks: none.
- Coverage v2 14.4% / v3 15.8%; overlap v2 0.01 / v3 0.01; objects v2 11 / v3 15.
- Visual read: Near-identical; v3 adds a soft floor shadow under the bench. Robot, bench and cables read the same in both.

### T3-navbar
- v2 failed checks: none; v3 failed checks: none; v3 failed studio checks: none.
- Coverage v2 11.4% / v3 11.5%; overlap v2 0.00 / v3 0.00; objects v2 6 / v3 7.
- Visual read: v3 PNG text is tiny/unreadable: render_png uses Pillow ImageFont.load_default(), ignoring the requested size. The SVG export is correct (font-size 24). v2 (cairosvg) renders text at full size.

### T3-poster
- v2 failed checks: none; v3 failed checks: none; v3 failed studio checks: none.
- Coverage v2 1.7% / v3 2.4%; overlap v2 0.00 / v3 0.00; objects v2 6 / v3 7.
- Visual read: Same render_png text defect: 'GALA' specified at size 72 renders ~10px in the v3 PNG; the SVG export is correct (font-size 72). v2 poster hierarchy reads clearly.

### T4-recolour-leaf
- v2 failed checks: none; v3 failed checks: none; v3 failed studio checks: none.
- Coverage v2 8.5% / v3 8.8%; overlap v2 0.02 / v3 0.04; objects v2 3 / v3 4.
- Visual read: Identical renders; the leaf is brighter green in both. v3 adds a faint wash over the leaf.

### T5-critique-self
- v2 failed checks: none; v3 failed checks: none; v3 failed studio checks: none.
- Coverage v2 39.1% / v3 14.2%; overlap v2 0.00 / v3 0.01; objects v2 11 / v3 12.
- Critique delta (final - draft check fraction): v2 +0.25, v3 +0.25.
- Visual read: v3 is moodier: banded night-sky and snow washes, sharp triangle roof, warm window. v2 is flat navy and SVG smoothing turns its roof into a dome.

## Verdict

**Checks: tie. Studio: v3 by construction. Visual: v2 slightly ahead. Time: v3 is ~6x slower on painterly tasks, faster on vector-only ones.**

- **Quality (v1 checks): no delta.** Both engines score 42/42 on the shared scene-graph checks with the same scripted geometry. That is expected: the plan is identical and the checks measure structure and palette, not painterliness. The checks cannot see brush texture, and they cannot see the v3 PNG text defect either (the scene graph is correct; only the Pillow render is wrong).
- **Quality (v3 studio checks): v3 30/30, v2 0/30.** Every v3 run merged with zero rejections, every action attributed to its worker, every op inside its region, layers in raster -> shapes -> svg order. v2 has no brush layer, no attribution and no regions, so it scores 0 by construction -- the point of the comparison, not a v2 failure.
- **Visual (single-rater agent read, mean): v2 3.6, v3 3.3.** v3 wins the atmospheric tasks (lighthouse 4 vs 3, cabin 4 vs 3) on banded sky / snow washes, and ties the still life (3-3: textured table vs angular apple) and robot (4-4). v3 loses the text tasks outright (navbar/poster 2 vs 4): `render_png` draws text with Pillow's `ImageFont.load_default()`, a fixed tiny bitmap font that ignores the requested size -- 'GALA' at size 72 renders ~10px. The SVG export is correct, so this is a `render_png` limitation, not a studio one, and it is the single most important v3 follow-up: load a TTF at the requested size. A second, smaller one: `render_png` does not apply `smooth` rounding to polygons, so v3 apples/leaves render angular while the SVG path rounds them.
- **Time (median of 3, validate/merge + render): v2 mean 52 ms, v3 mean 320 ms.** The gap is all raster painting: the still-life table wash costs ~820 ms, the lighthouse sky/sea ~570 ms. Vector-only tasks are actually faster in v3 (navbar/poster ~36-39 ms vs ~68-69 ms) because v3 renders PNG directly with Pillow while v2 pays for a cairosvg SVG -> PNG conversion. Absolute times are small either way; the v3 cost that matters for Grace is not these milliseconds but the director + three worker model calls, which this offline run does not measure.
- **Steps: v2 57, v3 81 (+42%).** The extra steps are brush washes and svg detail -- the studio's added expressiveness, not waste. T4 is the cleanest illustration: v2 recolours with 1 style op, v3 with 1 style op + 1 leaf wash.
- **Critique delta (T5 draft -> final): +0.25 for both engines.** The draft scores 3/4 (no warm light), the improve pass adds the lit window and both reach 4/4. The studio decomposition does not change the self-critique dynamic on this task.

Bottom line: the v3 studio machinery works end to end and buys real atmosphere on painterly tasks, at a ~6x render cost on those tasks and +42% steps. It currently loses text-heavy tasks in PNG renders only, through the `render_png` default-font defect -- fix that before any visual claim about v3 layout work. None of this is a live-model result: a Qwen4 director with Needle 3 workers may plan better or worse than this scripted plan, and that rerun is still owed.

## Files

- Renders: `renders/compare/<task>.v2.png` / `<task>.v3.png` (+ `.svg`, `.scene.json`, `.result.json`); contact sheets `sheet-v2.png`, `sheet-v3.png`, `sheet-compare.png`.
- Machine-readable: `results/compare_v2_v3.json`.
- Harness: `compare_v2_v3.py`, `engine_worker.py`, `plans.py`, `tasks.py` (v1 checks frozen, v3 checks added), `test_compare_v2_v3.py`.

## Still owed

- Live-model rerun: Qwen4 director planning + Needle 3 brush/shapes/svg workers (stubbed here) on the same task set, same seeds.
- Human visual judge on the renders (the 1-5 above is one agent rater).
- Browser replay parity: v2 PNGs here come from cairosvg, v3 PNGs from `render_png`; a Chromium replay of both SVG exports would close that gap.