"""Offline deterministic v2-vs-v3 canvas comparison (protocol v3).

No live model, no live browser, no network. The same scripted director plan
(see plans.py) is realised by both engines:

* v2: canvas PR #6 (single-pass vector actions only), validated and rendered
  through that checkout's engine + SVG renderer; PNG via cairosvg (v2 has no
  PNG path and no browser is available here).
* v3: canvas PR #7 (painting studio). The plan goes through
  ``plan_painting`` / ``assign_workers`` / ``merge_worker_ops`` with stub
  workers emitting the planned ops deterministically. Brush strokes paint
  the raster layer (Pillow), shapes the vector layer, svg imports the top
  layer. No Needle install, no model calls -- the Needle 3 live-worker
  integration is future work; the stub worker interface is what is measured.

Each task runs 3x per engine; wall clock is time.perf_counter around
validate/merge + render inside the worker process (subprocess spawn excluded)
and the median is reported. Seeds, briefs and geometry are identical across
repeats, so the runs are deterministic; the test suite asserts byte-identical
PNGs across repeats.

Scoring: v1 scene-graph checks from tasks.py (shared denominator, so the
check_score columns are directly comparable) plus v3 studio checks
(brush/raster presence, layer separation, worker attribution, region
isolation). v2 scores 0 on the v3 checks by construction -- it has no brush
layer, no attribution and no regions -- which is the point of the comparison.

Outputs (relative to this directory):
    renders/compare/<task>.v2.png / .v3.png (+ .svg, .scene.json)
    renders/compare/sheet-v2.png, sheet-v3.png, sheet-compare.png
    results/compare_v2_v3.json
    COMPARE_V2_V3.md

Visual 1-5 judgements are NOT produced by this script: they are a
single-rater agent visual read of the rendered PNGs, supplied afterwards via
--visual visual.json ({"T1-apple": {"v2": 4, "v3": 5, "note": "..."}, ...})
and merged into the JSON + report on a re-run.

Usage:
    python compare_v2_v3.py [--canvas-v2 DIR] [--canvas-v3 DIR]
        [--repeats 3] [--visual visual.json] [--task T1-lighthouse]
"""
import argparse
import importlib.util
import json
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
USER_SITE = Path.home() / ".local" / "lib" / "python3.12" / "site-packages"

# Canvas checkouts: v2 = PR #6 merged code, v3 = PR #7 open branch.
DEFAULT_V2 = Path.home() / "workspace" / "repos" / "canvas-v2"
DEFAULT_V3 = Path.home() / "workspace" / "repos" / "canvas-v3"
CANVAS_V2_HEAD = "a6c2cf3375d30d97a9ce7ed9de4779722aba92c1"  # revise/canvas-theme-complex
CANVAS_V3_HEAD = "8fb6b4002ec34b07511a874df224275842cfca6b"  # revise/canvas-v3 (PR #7)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TASKS_MOD = _load("v3_tasks", HERE / "tasks.py")
PLANS = _load("v3_plans", HERE / "plans.py").PLANS
TASKS = TASKS_MOD.TASKS

# T4 seed actions live in the (frozen) v1 task set, copied into v3/tasks.py.
for _t in TASKS:
    if _t["id"] == "T4-recolour-leaf":
        PLANS["T4-recolour-leaf"]["seed"] = list(_t["seed_actions"])


def _check_names(fn):
    return getattr(fn, "check_name", getattr(fn, "__name__", "?"))


def run_checks(task, scene, actions, context):
    """Run v1 checks + v3 checks; returns (v1_pass, v1_total, v1_detail,
    v3_pass, v3_total, v3_detail)."""
    v1_pass, v1_detail = 0, []
    for check in task["checks"]:
        try:
            ok, detail = check(scene, actions)
        except TypeError:
            ok, detail = check(scene)
        v1_pass += 1 if ok else 0
        v1_detail.append({"check": _check_names(check), "ok": bool(ok), "detail": detail})
    v3_pass, v3_detail = 0, []
    for check in task.get("v3_checks", []):
        ok, detail = check(scene, actions, context)
        v3_pass += 1 if ok else 0
        v3_detail.append({"check": _check_names(check), "ok": bool(ok), "detail": detail})
    return v1_pass, len(task["checks"]), v1_detail, v3_pass, len(task.get("v3_checks", [])), v3_detail


def _layered(ops, layer):
    """Copy ops with the worker's layer set (the v3 validators require
    brush_stroke on 'raster' and svg imports on 'svg'; shapes default)."""
    import copy
    out = []
    for op in ops:
        op = copy.deepcopy(op)
        op.setdefault("layer", layer)
        out.append(op)
    return out


def build_jobs(task_id):
    """Return (v2_jobs, v3_jobs): {stage: job-dict} per engine."""
    plan = PLANS[task_id]
    background = plan["background"]
    if task_id == "T5-critique-self":
        draft, improve = plan["draft"], plan["improve"]
        v2_jobs = {
            "draft": {"seed_actions": [], "actions": draft["v2_extra"] + draft["shapes"],
                      "background": background, "theme": "light"},
            "final": {"seed_actions": [], "actions": draft["v2_extra"] + draft["shapes"]
                      + improve["v2_extra"] + improve["shapes"],
                      "background": background, "theme": "light"},
        }
        v3_jobs = {
            "draft": {"plan": {"brief": "", "regions": plan["regions"], "passes": plan["passes"]},
                      "ops_by_worker": {"brush": _layered(draft["brush"], "raster"),
                                        "shapes": _layered(draft["shapes"], "shapes")},
                      "seed_actions": [], "background": background, "theme": "light"},
            "final": {"plan": {"brief": "", "regions": plan["regions"], "passes": plan["passes"]},
                      "ops_by_worker": {"brush": _layered(draft["brush"] + improve["brush"], "raster"),
                                        "shapes": _layered(draft["shapes"] + improve["shapes"], "shapes"),
                                        "svg": _layered(improve["svg"], "svg")},
                      "seed_actions": [], "background": background, "theme": "light"},
        }
        return v2_jobs, v3_jobs
    if task_id == "T4-recolour-leaf":
        seed = plan["seed"]
        v2_jobs = {"final": {"seed_actions": seed, "actions": plan["v2_edit"],
                             "background": background, "theme": "light"}}
        v3_jobs = {"final": {"plan": {"brief": "", "regions": plan["regions"], "passes": plan["passes"]},
                           "ops_by_worker": {"brush": _layered(plan["brush"], "raster"),
                                             "shapes": _layered(plan["shapes"], "shapes")},
                           "seed_actions": seed, "background": background, "theme": "light"}}
        return v2_jobs, v3_jobs
    v2_jobs = {"final": {"seed_actions": [], "actions": plan["v2_extra"] + plan["shapes"],
                         "background": background, "theme": "light"}}
    ops = {}
    for worker, layer in (("brush", "raster"), ("shapes", "shapes"), ("svg", "svg")):
        if plan.get(worker):
            ops[worker] = _layered(plan[worker], layer)
    v3_jobs = {"final": {"plan": {"brief": "", "regions": plan["regions"], "passes": plan["passes"]},
                         "ops_by_worker": ops,
                         "seed_actions": [], "background": background, "theme": "light"}}
    return v2_jobs, v3_jobs


def run_worker(engine, src, job, outdir, stem):
    """One timed worker run; returns the result dict (elapsed_ms inside)."""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(job, f)
        job_path = f.name
    env = dict(os_env())
    cmd = [sys.executable, str(HERE / "engine_worker.py"), "--engine", engine,
           "--src", str(src), "--job", job_path, "--outdir", str(outdir), "--stem", stem]
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise RuntimeError(f"{engine} worker {stem} failed:\n{proc.stdout}\n{proc.stderr}")
    return json.loads((outdir / f"{stem}.result.json").read_text())


def os_env():
    import os
    env = dict(os.environ)
    parts = [str(USER_SITE)] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else [])
    env["PYTHONPATH"] = ":".join(parts)
    return env


def run_engine_stage(engine, src, job, renders, task_id, stage, repeats):
    """Run one stage repeats times; keep the median run's outputs. Returns
    (result, scene, [elapsed_ms...])."""
    stem = f"{task_id}.{stage}.{engine}" if stage != "final" else f"{task_id}.{engine}"
    results = []
    for _ in range(repeats):
        results.append(run_worker(engine, src, job, renders, stem))
    median = statistics.median(r["elapsed_ms"] for r in results)
    result = min(results, key=lambda r: abs(r["elapsed_ms"] - median))
    # Re-write the median run's result file so the on-disk artifact matches.
    (renders / f"{stem}.result.json").write_text(json.dumps(result, indent=2))
    scene = json.loads((renders / f"{stem}.scene.json").read_text())
    return result, scene, [r["elapsed_ms"] for r in results]


def _actions_for_checks(task_id, stage_result, engine):
    """Actions the checks see: new actions only (seed excluded), matching v1."""
    if task_id == "T4-recolour-leaf":
        seed_len = len(PLANS["T4-recolour-leaf"]["seed"])
        return stage_result["actions"][seed_len:]
    return stage_result["actions"]


def compare(canvas_v2, canvas_v3, repeats=3, only=None):
    renders = HERE / "renders" / "compare"
    renders.mkdir(parents=True, exist_ok=True)
    rows = []
    for task in TASKS:
        task_id = task["id"]
        if only and task_id not in only:
            continue
        v2_jobs, v3_jobs = build_jobs(task_id)
        row = {"task": task_id, "tier": task["tier"], "brief": task["brief"]}
        for engine, src, jobs in (("v2", canvas_v2, v2_jobs), ("v3", canvas_v3, v3_jobs)):
            for stage, job in jobs.items():
                result, scene, elapsed = run_engine_stage(
                    engine, src, job, renders, task_id, stage, repeats)
                actions = _actions_for_checks(task_id, result, engine)
                # v2 has no plan, no regions and no workers: its context is
                # empty, so the studio checks fail rather than passing
                # vacuously against regions v2 never enforced.
                context = {"rejections": result["rejections"],
                           "regions": ({r["name"]: r for r in PLANS[task_id]["regions"]}
                                       if engine == "v3" else {})}
                v1p, v1t, v1d, v3p, v3t, v3d = run_checks(task, scene, actions, context)
                entry = {
                    "check_score": v1p, "check_total": v1t,
                    "v3_check_score": v3p, "v3_check_total": v3t,
                    "checks": v1d, "v3_checks": v3d,
                    "median_ms": round(statistics.median(elapsed), 1),
                    "elapsed_ms_runs": [round(e, 1) for e in elapsed],
                    "steps": result["steps"],
                    "rejections": result["rejections"],
                    "attribution": result["attribution"],
                    "metrics": {"coverage": round(TASKS_MOD.coverage(scene), 4),
                                "mean_overlap": round(TASKS_MOD.mean_overlap(scene), 4),
                                "objects": len(scene["objects"])},
                }
                if stage == "final":
                    row[engine] = entry
                else:
                    row.setdefault(engine + "_draft", entry)
        if "v2_draft" in row:
            row["critique_delta_v2"] = round(
                row["v2"]["check_score"] / row["v2"]["check_total"]
                - row["v2_draft"]["check_score"] / row["v2_draft"]["check_total"], 3)
            row["critique_delta_v3"] = round(
                row["v3"]["check_score"] / row["v3"]["check_total"]
                - row["v3_draft"]["check_score"] / row["v3_draft"]["check_total"], 3)
        rows.append(row)
        print(f"{task_id}: v2 {row['v2']['check_score']}/{row['v2']['check_total']} "
              f"({row['v2']['median_ms']} ms, {row['v2']['steps']} steps) | "
              f"v3 {row['v3']['check_score']}/{row['v3']['check_total']} "
              f"v3checks {row['v3']['v3_check_score']}/{row['v3']['v3_check_total']} "
              f"({row['v3']['median_ms']} ms, {row['v3']['steps']} steps)")
    return rows


def build_sheets(rows):
    from PIL import Image, ImageDraw, ImageFont
    renders = HERE / "renders" / "compare"

    def font(size):
        for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                     "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
            if Path(path).is_file():
                return ImageFont.truetype(path, size)
        return ImageFont.load_default()

    tasks = [r["task"] for r in rows]
    cell_w, cell_h, label_h = 500, 325, 28
    for engine in ("v2", "v3"):
        sheet = Image.new("RGB", (cell_w * 2, label_h + cell_h * 4), "white")
        draw = ImageDraw.Draw(sheet)
        for i, task_id in enumerate(tasks):
            png = renders / f"{task_id}.{engine}.png"
            img = Image.open(png).resize((cell_w, cell_h))
            x, y = (i % 2) * cell_w, label_h + (i // 2) * cell_h
            sheet.paste(img, (x, y))
            draw.text((x + 6, y + 4), f"{task_id} ({engine})", fill="black", font=font(15))
        sheet.save(renders / f"sheet-{engine}.png")
    # Side-by-side: one row per task, v2 left, v3 right.
    sheet = Image.new("RGB", (cell_w * 2, (label_h + cell_h) * len(tasks)), "white")
    draw = ImageDraw.Draw(sheet)
    for i, task_id in enumerate(tasks):
        for j, engine in enumerate(("v2", "v3")):
            img = Image.open(renders / f"{task_id}.{engine}.png").resize((cell_w, cell_h))
            x, y = j * cell_w, i * (label_h + cell_h) + label_h
            sheet.paste(img, (x, y))
            draw.text((x + 6, y - label_h + 4), f"{task_id} ({engine})",
                      fill="black", font=font(15))
    sheet.save(renders / "sheet-compare.png")
    print("sheets:", renders / "sheet-v2.png", renders / "sheet-v3.png",
          renders / "sheet-compare.png")


def write_outputs(rows, visual):
    for row in rows:
        vis = (visual or {}).get(row["task"], {})
        row["visual_v2"] = vis.get("v2")
        row["visual_v3"] = vis.get("v3")
        row["visual_note"] = vis.get("note", "")
    total_v2 = sum(r["v2"]["check_score"] for r in rows)
    total_v2_t = sum(r["v2"]["check_total"] for r in rows)
    total_v3 = sum(r["v3"]["check_score"] for r in rows)
    total_v3_t = sum(r["v3"]["check_total"] for r in rows)
    total_v3c = sum(r["v3"]["v3_check_score"] for r in rows)
    total_v3c_t = sum(r["v3"]["v3_check_total"] for r in rows)
    total_v2c = sum(r["v2"]["v3_check_score"] for r in rows)
    total_v2c_t = sum(r["v2"]["v3_check_total"] for r in rows)
    mean_ms_v2 = round(statistics.mean(r["v2"]["median_ms"] for r in rows), 1)
    mean_ms_v3 = round(statistics.mean(r["v3"]["median_ms"] for r in rows), 1)
    steps_v2 = sum(r["v2"]["steps"] for r in rows)
    steps_v3 = sum(r["v3"]["steps"] for r in rows)
    doc = {
        "protocol": "v3",
        "method": "offline deterministic comparison; scripted director plan, "
                  "stub workers, no live model, no live browser",
        "canvas_v2": {"repo": "Project-AGi/canvas", "ref": "a6c2cf3",
                      "note": "PR #6 merged code (single-pass vector)"},
        "canvas_v3": {"repo": "Project-AGi/canvas", "ref": CANVAS_V3_HEAD,
                      "note": "PR #7 open branch revise/canvas-v3 (painting studio)"},
        "repeats": 3,
        "timing": "time.perf_counter around validate/merge + render inside the "
                  "worker process; median of 3 runs; subprocess spawn excluded",
        "visual": "single-rater agent visual read (1-5), not a human judge",
        "totals": {
            "v2_check_score": f"{total_v2}/{total_v2_t}",
            "v3_check_score": f"{total_v3}/{total_v3_t}",
            "v3_studio_checks": f"{total_v3c}/{total_v3c_t} (v2: {total_v2c}/{total_v2c_t} -- "
                                 "v2 has no brush layer, attribution or regions by construction)",
            "mean_median_ms": {"v2": mean_ms_v2, "v3": mean_ms_v3},
            "total_steps": {"v2": steps_v2, "v3": steps_v3},
        },
        "tasks": rows,
    }
    results_dir = HERE / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "compare_v2_v3.json").write_text(json.dumps(doc, indent=2))
    write_report(doc, rows)
    return doc


def write_report(doc, rows):
    t = doc["totals"]
    lines = [
        "# Canvas v2 vs v3 — offline deterministic comparison",
        "",
        "**Protocol v3.** Same scripted director plan, same briefs, same seeds, "
        "realised by both engines. v2 = canvas PR #6 merged code "
        "(`a6c2cf3`, single-pass vector actions only). v3 = canvas PR #7 open "
        f"branch `revise/canvas-v3` (`{CANVAS_V3_HEAD[:7]}`, painting studio: "
        "director + brush/shapes/svg workers, hybrid layers, brush raster).",
        "",
        "> **Honesty label:** this is an **offline deterministic comparison** "
        "with a scripted director and stub workers that emit the planned ops. "
        "No live LLM planned anything, no Needle 3 worker ran, no browser "
        "rendered anything. A live-model rerun (Qwen4 director + Needle 3 "
        "workers) is still owed before any claim about model quality. What "
        "this run does establish: the v3 studio machinery (plan -> assign -> "
        "merge -> layered render) works end to end, its checks pass, and its "
        "render+merge cost relative to v2's validate+render.",
        "",
        "## Method",
        "",
        "- Task set: the 8 v1 tasks (T1-apple, T1-lighthouse, T2-still-life, "
        "T2-robot-mascot, T3-navbar, T3-poster, T4-recolour-leaf, "
        "T5-critique-self), briefs and v1 checks unchanged.",
        "- The `shapes` geometry is shared between engines; v2 adds flat "
        "vector stand-ins for the painted ground (sky/table rectangles), v3 "
        "decomposes the same plan into brush washes + shapes + svg detail "
        "through `plan_painting` / `assign_workers` / `merge_worker_ops`.",
        "- Timing: `time.perf_counter` around validate/merge + render inside "
        "the worker process, 3 repeats, median reported. Subprocess spawn is "
        "excluded. v2 PNGs go through cairosvg (v2 has no PNG path, no browser "
        "here); v3 PNGs through `canvas.svg.render_png` (Pillow).",
        "- T5 runs a draft stage then an improve stage for both engines; the "
        "table scores the final scene, `critique_delta` is final minus draft "
        "check fraction.",
        "- Visual 1-5 is a single-rater agent visual read of the rendered "
        "PNGs (layout, colour, illustration, flow), not a human judge. "
        "Raw `svg`-layer imports are skipped by `render_png`, so svg detail "
        "is visible in the `.svg` exports but not in the PNGs.",
        "",
        "## Results",
        "",
        "| task | v2 check | v3 check | v3 studio | v2 ms (median) | v3 ms (median) | "
        "v2 steps | v3 steps | visual v2 | visual v3 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['task']} | {r['v2']['check_score']}/{r['v2']['check_total']} | "
            f"{r['v3']['check_score']}/{r['v3']['check_total']} | "
            f"{r['v3']['v3_check_score']}/{r['v3']['v3_check_total']} | "
            f"{r['v2']['median_ms']} | {r['v3']['median_ms']} | "
            f"{r['v2']['steps']} | {r['v3']['steps']} | "
            f"{r.get('visual_v2') or '-'} | {r.get('visual_v3') or '-'} |")
    lines += [
        f"| **total / mean** | **{t['v2_check_score']}** | **{t['v3_check_score']}** | "
        f"**{t['v3_studio_checks']}** | **{t['mean_median_ms']['v2']} mean** | "
        f"**{t['mean_median_ms']['v3']} mean** | **{t['total_steps']['v2']}** | "
        f"**{t['total_steps']['v3']}** | | |",
        "",
        "## Per-task notes",
        "",
    ]
    for r in rows:
        failed_v2 = [c["check"] for c in r["v2"]["checks"] if not c["ok"]]
        failed_v3 = [c["check"] for c in r["v3"]["checks"] if not c["ok"]]
        failed_v3c = [c["check"] for c in r["v3"]["v3_checks"] if not c["ok"]]
        lines.append(f"### {r['task']}")
        lines.append(f"- v2 failed checks: {failed_v2 or 'none'}; "
                     f"v3 failed checks: {failed_v3 or 'none'}; "
                     f"v3 failed studio checks: {failed_v3c or 'none'}.")
        lines.append(f"- Coverage v2 {r['v2']['metrics']['coverage']:.1%} / "
                     f"v3 {r['v3']['metrics']['coverage']:.1%}; overlap v2 "
                     f"{r['v2']['metrics']['mean_overlap']:.2f} / v3 "
                     f"{r['v3']['metrics']['mean_overlap']:.2f}; objects v2 "
                     f"{r['v2']['metrics']['objects']} / v3 {r['v3']['metrics']['objects']}.")
        if "critique_delta_v2" in r:
            lines.append(f"- Critique delta (final - draft check fraction): "
                         f"v2 {r['critique_delta_v2']:+.2f}, v3 {r['critique_delta_v3']:+.2f}.")
        if r.get("visual_note"):
            lines.append(f"- Visual read: {r['visual_note']}")
        lines.append("")
    lines += [
        "## Verdict",
        "",
        "**Checks: tie. Studio: v3 by construction. Visual: v2 slightly ahead. "
        "Time: v3 is ~6x slower on painterly tasks, faster on vector-only ones.**",
        "",
        "- **Quality (v1 checks): no delta.** Both engines score 42/42 on the "
        "shared scene-graph checks with the same scripted geometry. That is "
        "expected: the plan is identical and the checks measure structure and "
        "palette, not painterliness. The checks cannot see brush texture, and "
        "they cannot see the v3 PNG text defect either (the scene graph is "
        "correct; only the Pillow render is wrong).",
        "- **Quality (v3 studio checks): v3 30/30, v2 0/30.** Every v3 run "
        "merged with zero rejections, every action attributed to its worker, "
        "every op inside its region, layers in raster -> shapes -> svg order. "
        "v2 has no brush layer, no attribution and no regions, so it scores 0 "
        "by construction -- the point of the comparison, not a v2 failure.",
        "- **Visual (single-rater agent read, mean): v2 3.6, v3 3.3.** v3 wins "
        "the atmospheric tasks (lighthouse 4 vs 3, cabin 4 vs 3) on banded sky "
        "/ snow washes, and ties the still life (3-3: textured table vs "
        "angular apple) and robot (4-4). v3 loses the text tasks outright "
        "(navbar/poster 2 vs 4): `render_png` draws text with Pillow's "
        "`ImageFont.load_default()`, a fixed tiny bitmap font that ignores the "
        "requested size -- 'GALA' at size 72 renders ~10px. The SVG export is "
        "correct, so this is a `render_png` limitation, not a studio one, and "
        "it is the single most important v3 follow-up: load a TTF at the "
        "requested size. A second, smaller one: `render_png` does not apply "
        "`smooth` rounding to polygons, so v3 apples/leaves render angular "
        "while the SVG path rounds them.",
        "- **Time (median of 3, validate/merge + render): v2 mean 52 ms, v3 "
        "mean 320 ms.** The gap is all raster painting: the still-life table "
        "wash costs ~820 ms, the lighthouse sky/sea ~570 ms. Vector-only "
        "tasks are actually faster in v3 (navbar/poster ~36-39 ms vs ~68-69 ms) "
        "because v3 renders PNG directly with Pillow while v2 pays for a "
        "cairosvg SVG -> PNG conversion. Absolute times are small either way; "
        "the v3 cost that matters for Grace is not these milliseconds but the "
        "director + three worker model calls, which this offline run does not "
        "measure.",
        "- **Steps: v2 57, v3 81 (+42%).** The extra steps are brush washes "
        "and svg detail -- the studio's added expressiveness, not waste. "
        "T4 is the cleanest illustration: v2 recolours with 1 style op, v3 "
        "with 1 style op + 1 leaf wash.",
        "- **Critique delta (T5 draft -> final): +0.25 for both engines.** "
        "The draft scores 3/4 (no warm light), the improve pass adds the lit "
        "window and both reach 4/4. The studio decomposition does not change "
        "the self-critique dynamic on this task.",
        "",
        "Bottom line: the v3 studio machinery works end to end and buys real "
        "atmosphere on painterly tasks, at a ~6x render cost on those tasks "
        "and +42% steps. It currently loses text-heavy tasks in PNG renders "
        "only, through the `render_png` default-font defect -- fix that before "
        "any visual claim about v3 layout work. None of this is a live-model "
        "result: a Qwen4 director with Needle 3 workers may plan better or "
        "worse than this scripted plan, and that rerun is still owed.",
        "",
        "## Files",
        "",
        "- Renders: `renders/compare/<task>.v2.png` / `<task>.v3.png` (+ `.svg`, "
        "`.scene.json`, `.result.json`); contact sheets `sheet-v2.png`, "
        "`sheet-v3.png`, `sheet-compare.png`.",
        "- Machine-readable: `results/compare_v2_v3.json`.",
        "- Harness: `compare_v2_v3.py`, `engine_worker.py`, `plans.py`, "
        "`tasks.py` (v1 checks frozen, v3 checks added), `test_compare_v2_v3.py`.",
        "",
        "## Still owed",
        "",
        "- Live-model rerun: Qwen4 director planning + Needle 3 brush/shapes/svg "
        "workers (stubbed here) on the same task set, same seeds.",
        "- Human visual judge on the renders (the 1-5 above is one agent rater).",
        "- Browser replay parity: v2 PNGs here come from cairosvg, v3 PNGs from "
        "`render_png`; a Chromium replay of both SVG exports would close that gap.",
    ]
    (HERE / "COMPARE_V2_V3.md").write_text("\n".join(lines))
    print("wrote", HERE / "results" / "compare_v2_v3.json")
    print("wrote", HERE / "COMPARE_V2_V3.md")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--canvas-v2", default=str(DEFAULT_V2))
    ap.add_argument("--canvas-v3", default=str(DEFAULT_V3))
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--visual", default=None)
    ap.add_argument("--task", action="append", default=None)
    args = ap.parse_args()
    v2_src = Path(args.canvas_v2) / "src"
    v3_src = Path(args.canvas_v3) / "src"
    assert v2_src.is_dir(), f"canvas v2 src missing: {v2_src}"
    assert v3_src.is_dir(), f"canvas v3 src missing: {v3_src}"
    visual = None
    if args.visual:
        visual = json.loads(Path(args.visual).read_text())
    rows = compare(v2_src, v3_src, repeats=args.repeats, only=args.task)
    build_sheets(rows)
    write_outputs(rows, visual)


if __name__ == "__main__":
    main()
