# AIVA Canvas Eval — protocol v2

The same 8 core tasks and scene-graph checks as [`../v1/`](../v1/)
(`tasks.py` here is byte-identical, and a test enforces that), run under
the canvas **v2** protocol instead of v1's. The shared tasks are an anchor
for reading the two versions side by side; **v2 scores are labelled v2 and
are not directly comparable with v1**, because the budget, the defaults
and the paint floor all changed.

| | v1 (frozen) | v2 (this directory) | v3 |
|---|---|---|---|
| Geometry | strict × loose, both run | **loose drawing default**; strict only with `--strict-geometry` | studio plans |
| IDs / paint | model IDs in strict; evaluator IDs in loose; warm fallback | engine auto-IDs (`obj-1`, …), unique across passes; theme paint floor | worker attribution |
| Budget | 16/10/8/6 actions | **128 actions/pass, 500/document** (ceilings, not quotas; last budget shrinks) | per-layer passes |
| Background | white assumed | **dark/light themes**, explicit `background`/`pen_color` override | themed studio |
| Raw SVG | — | safe routing through `sanitize_svg`, saved as `.imported.svg` | svg worker layer |
| Images | optional prompt-only kind | **Moss/file image sources** behind `--allow-image` | brush raster |
| Render | Console browser PNG | canvas SVG always; PNG/vision when `cairosvg` is installed | `render_png` |

v3 ([`../v3/`](../v3/)) is untouched: its studio checks stay as they are,
and its workers remain stubbed/interface-only there.

## Canvas source

Built and offline-tested against canvas commit
`c66510d288e34768b607313da58ed9435f0e0b54` (the pre-studio v2 engine plus
the Moss/file image source). Point the runner at that checkout:

```bash
CANVAS_REPO=/path/to/canvas   # standalone checkout, or
CANVAS_SRC=/path/to/canvas/src
AGI_REPO=/path/to/AGi         # capability/canvas/src, as in v1
```

Every report records the checkout's actual revision next to the expected
commit, and the runner warns when they differ, so a newer engine never
scores silently under the v2 label.

## Running it

```bash
CANVAS_REPO=/path/to/canvas python benchmarks/aiva/aiva_canvas_eval/v2/aiva_canvas_eval.py \
    --base-url http://127.0.0.1:8080/v1 \
    --model <router-model-alias> \
    --label <run-label> \
    --temperature <the model's Archie optimum temp>
```

By default that runs loose × single-pass and loose × multi-pass (up to
four `more`-driven passes) for every task. AIVA's backend agentic model
gets `canvas.DRAW_INSTRUCTIONS` verbatim and the v2
`build_draw_schema(128, strict_geometry=False, theme=...)` schema, whose
envelope carries `theme`, `background` and `pen_color`: dark starts black
with a mint pen, light starts white with a warm orange pen, and an
explicit background or pen in the envelope wins over the theme (a white
snow scene in dark theme, a black night in light theme). `--theme`,
`--background` and `--pen-color` pin those from the command line instead.

Useful flags: `--strict-geometry` (strict variant), `--single-pass` /
`--no-single-pass`, `--task T1-lighthouse` (repeatable), `--tier`,
`--allow-image` (offer the Moss/file `image` kind; `--project-dir` bounds
file imports), `--no-vision-passes`, `--judge-base-url`/`--judge-model`,
`--max-tokens` (default 16384 — 128 actions need more room than v1's 16).

Results land in `results/<label>.loose-single.json` /
`.loose-multi.json`, renders in `renders/<label>/<variant>/` as SVG (plus
PNG when `cairosvg` is installed; without it vision review is recorded as
unavailable, not silently text-only). Summaries carry
`eval_version: "v2"`, `comparable_with_v1: false`, the ceilings, theme,
canvas revision and renderer. Per pass the report keeps the effective
style, document action count, over-budget actions dropped, auto-IDs
renamed, image-source records and any SVG import.

A reply that is raw SVG instead of canvas JSON is routed through
`canvas.sanitize_svg` (scripts, handlers, `foreignObject`, images and
external references stripped; internal gradient refs kept) and saved as
`<task>.pass<N>.imported.svg`. It earns no scene-graph credit — the core
tasks score canvas actions — but it is never rendered unsanitized.

With `--allow-image`, `source: "moss"` actions resolve through the imaging
package when it and the MossInfer weights are present, and
`source: "file"` imports a PNG/JPG/WebP from inside `--project-dir`
(magic-byte checked, hash-copied into `assets/`). An unavailable Moss
engine or a bad file is recorded in `image_sources` and the placeholder
stays; nothing is fabricated.

## Offline checks and tests

No model, no GPU, no network, no browser:

```bash
CANVAS_REPO=/path/to/canvas python benchmarks/aiva/aiva_canvas_eval/v2/protocol_checks.py
CANVAS_REPO=/path/to/canvas python -m pytest -q benchmarks/aiva/aiva_canvas_eval/v2/test_v2_protocol.py
```

`protocol_checks.py` is the deterministic v2-only suite (6 checks: loose
auto-IDs/paint, 128/500 ceilings, themes + explicit override, safe SVG
routing/import, file image source, Moss image source). Moss there is an
injected stub plus an unavailable client — a stub pass is never a live
Moss claim. The tests additionally prove the anchor (tasks byte-identical
to v1, 8 tasks / 42 checks), the live runner path with a monkeypatched
endpoint (128-action schema, envelope override applied to the render,
500-action document ceiling across passes, over-budget capping, file
image resolution, unavailable Moss recorded, seeded T4 replayed
unvalidated), and that v1 still reads as the old protocol.

The dashboard discovers this suite automatically (`v2/*_eval.py`); no
registry change was needed.

## Still owed

- [ ] Live-model run of the 8 tasks (loose single + multi) on the home PC, with `cairosvg` for PNGs and vision review
- [ ] Live Moss image-source check on the machine with MossInfer installed (offline here is stub-only)
- [ ] Human visual judge on the live renders
- [ ] Browser/Console replay parity for the v2 SVG renders
