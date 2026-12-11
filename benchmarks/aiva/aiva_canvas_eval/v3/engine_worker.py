"""Run one engine version in a subprocess and render one scene.

Both canvas v2 (PR #6) and v3 (PR #7) ship a top-level ``canvas`` package,
so they cannot be imported in the same process. This worker takes exactly
one engine on ``sys.path`` and one job, and writes PNG + SVG + scene JSON.

Job JSON (``--job``):
    v2: {"seed_actions": [...], "actions": [...], "background": "#ffffff", "theme": "light"}
    v3: {"plan": {"brief": str, "regions": [...], "passes": [...]},
         "ops_by_worker": {"brush": [...], "shapes": [...], "svg": [...]},
         "seed_actions": [...], "background": "#ffffff", "theme": "light"}

Seed actions are pre-existing scene state (the T4 seed comes verbatim from
v1/tasks.py, whose leaf curve has 6 points -- valid geometry for the
replayer, but not a 4/7/10... cubic under strict validate). Like v1's
build_scene, they are replayed, never validated; only new actions go through
validate_actions (v2) or merge_worker_ops (v3).

Output (``--out`` dir, ``--stem`` prefix):
    <stem>.png          rendered PNG (1000x650)
    <stem>.svg          rendered SVG (same composite; svg-layer imports appear
                        here even though render_png skips them)
    <stem>.scene.json   {"objects": [...]} replayed scene graph (check input)
    <stem>.result.json  {"engine", "elapsed_ms", "steps", "actions": [...],
                        "rejections": [...], "attribution": {...}}
                        elapsed_ms is time.perf_counter around validate /
                        merge + render only (process import excluded).

Timing note: the orchestrator runs this worker 3x per task per engine and
reports the median elapsed_ms, so subprocess spawn cost never enters the
measurement.
"""
import argparse
import json
import sys
import time
from pathlib import Path


def _scene(objects):
    return {"objects": objects}


def run_v2(job, outdir, stem):
    from canvas.engine import validate_actions
    from canvas.svg import Renderer, render
    import cairosvg

    actions = job["actions"]
    seed = job.get("seed_actions") or []
    theme = job.get("theme", "light")
    background = job.get("background", "#ffffff")
    t0 = time.perf_counter()
    validated = validate_actions(actions)
    full = list(seed) + list(validated)
    renderer = Renderer(background=background, theme=theme)
    for action in full:
        renderer.apply(action)
    scene = _scene(renderer.objects)
    svg_text = render(full, validate=False, ensure_paint=True,
                      theme=theme, background=background)
    png = cairosvg.svg2png(bytestring=svg_text.encode(),
                            output_width=1000, output_height=650)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    (outdir / f"{stem}.png").write_bytes(png)
    (outdir / f"{stem}.svg").write_text(svg_text)
    (outdir / f"{stem}.scene.json").write_text(json.dumps(scene, indent=2))
    return {"engine": "v2", "elapsed_ms": elapsed_ms, "steps": len(validated),
            "actions": full, "rejections": [], "attribution": {}}


def run_v3(job, outdir, stem):
    from canvas.studio import Plan, assign_workers, merge_worker_ops
    from canvas.svg import Renderer, render, render_png

    plan = Plan.from_dict(job["plan"])
    assign_workers(plan)  # director tasking; raises on a malformed plan
    ops_by_worker = job["ops_by_worker"]
    seed = job.get("seed_actions") or []
    theme = job.get("theme", "light")
    background = job.get("background", "#ffffff")
    region_map = {r.name: r for r in plan.regions}
    t0 = time.perf_counter()
    merged, rejections, attribution = merge_worker_ops(
        ops_by_worker, region_map=region_map)
    full = list(seed) + list(merged)
    # validate=False: merge already validated every new op; the seed is
    # trusted pre-existing state (see module docstring).
    png = render_png(full, validate=False, theme=theme, background=background)
    svg_text = render(full, validate=False, theme=theme, background=background)
    renderer = Renderer(background=background, theme=theme)
    for action in full:
        renderer.apply(action)
    scene = _scene(renderer.objects)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    (outdir / f"{stem}.png").write_bytes(png)
    (outdir / f"{stem}.svg").write_text(svg_text)
    (outdir / f"{stem}.scene.json").write_text(json.dumps(scene, indent=2))
    return {"engine": "v3", "elapsed_ms": elapsed_ms, "steps": len(merged),
            "actions": full, "rejections": rejections, "attribution": attribution}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True, choices=["v2", "v3"])
    ap.add_argument("--src", required=True, help="canvas checkout src dir")
    ap.add_argument("--job", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--stem", required=True)
    args = ap.parse_args()
    sys.path.insert(0, args.src)
    job = json.loads(Path(args.job).read_text())
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    result = run_v2(job, outdir, args.stem) if args.engine == "v2" else run_v3(job, outdir, args.stem)
    (outdir / f"{args.stem}.result.json").write_text(json.dumps(result, indent=2))
    print(json.dumps({"engine": result["engine"], "elapsed_ms": result["elapsed_ms"],
                      "steps": result["steps"],
                      "rejections": len(result["rejections"])}))


if __name__ == "__main__":
    main()
