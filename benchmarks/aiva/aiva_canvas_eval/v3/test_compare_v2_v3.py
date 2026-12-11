"""Offline checks for the v3 compare harness; no model, no browser.

Covers: every scripted plan validates under its engine, merge_worker_ops
rejects an out-of-region op (the region-isolation check is not vacuous),
v3 studio checks pass on v3 scenes and fail on v2 scenes by construction,
renders are byte-deterministic across repeats, and the T5 draft scores below
its final scene.
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
V2_SRC = Path.home() / "workspace" / "repos" / "canvas-v2" / "src"
V3_SRC = Path.home() / "workspace" / "repos" / "canvas-v3" / "src"
USER_SITE = str(Path.home() / ".local" / "lib" / "python3.12" / "site-packages")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TASKS_MOD = _load("v3_tasks_test", HERE / "tasks.py")
PLANS_MOD = _load("v3_plans_test", HERE / "plans.py")
COMPARE = _load("v3_compare_test", HERE / "compare_v2_v3.py")
TASKS = {t["id"]: t for t in TASKS_MOD.TASKS}
for _t in TASKS_MOD.TASKS:
    if _t["id"] == "T4-recolour-leaf":
        PLANS_MOD.PLANS["T4-recolour-leaf"]["seed"] = list(_t["seed_actions"])


def _env():
    import os
    env = dict(os.environ)
    env["PYTHONPATH"] = USER_SITE
    return env


def _worker(engine, src, job, tmp, stem):
    job_path = tmp / f"{stem}.job.json"
    job_path.write_text(json.dumps(job))
    proc = subprocess.run(
        [sys.executable, str(HERE / "engine_worker.py"), "--engine", engine,
         "--src", str(src), "--job", str(job_path), "--outdir", str(tmp), "--stem", stem],
        capture_output=True, text=True, env=_env())
    assert proc.returncode == 0, f"{engine} {stem} failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads((tmp / f"{stem}.result.json").read_text()), \
        json.loads((tmp / f"{stem}.scene.json").read_text())


@pytest.mark.parametrize("task_id", sorted(PLANS_MOD.PLANS))
def test_v2_plan_validates_and_renders(task_id, tmp_path):
    v2_jobs, _ = COMPARE.build_jobs(task_id)
    result, scene = _worker("v2", V2_SRC, v2_jobs["final"], tmp_path, f"{task_id}.v2")
    assert result["steps"] == len(v2_jobs["final"]["actions"])
    assert (tmp_path / f"{task_id}.v2.png").stat().st_size > 1000
    assert scene["objects"], "empty scene"


@pytest.mark.parametrize("task_id", sorted(PLANS_MOD.PLANS))
def test_v3_plan_merges_without_rejections(task_id, tmp_path):
    _, v3_jobs = COMPARE.build_jobs(task_id)
    result, scene = _worker("v3", V3_SRC, v3_jobs["final"], tmp_path, f"{task_id}.v3")
    assert result["rejections"] == [], f"unexpected rejections: {result['rejections']}"
    assert result["attribution"], "no worker attribution"
    assert (tmp_path / f"{task_id}.v3.png").stat().st_size > 1000
    assert (tmp_path / f"{task_id}.v3.svg").stat().st_size > 1000


def test_merge_rejects_op_outside_region():
    sys.path.insert(0, str(V3_SRC))
    from canvas.studio import Region, merge_worker_ops
    regions = {"subject": Region(name="subject", layer="shapes", worker="shapes",
                                 bounds=[150, 80, 700, 490], palette=[],
                                 description="test")}
    ops = {"shapes": [{"kind": "rectangle", "id": "escapee", "x": 900, "y": 600,
                       "width": 50, "height": 30, "fill": True, "fill_color": "#c0392b"}]}
    merged, rejections, _ = merge_worker_ops(ops, region_map=regions)
    assert merged == []
    assert len(rejections) == 1 and rejections[0]["reason"] == "outside_region"


def test_v3_studio_checks_pass_on_v3_and_fail_on_v2(tmp_path):
    task = TASKS["T1-lighthouse"]
    _, v3_jobs = COMPARE.build_jobs("T1-lighthouse")
    result, scene = _worker("v3", V3_SRC, v3_jobs["final"], tmp_path, "lh.v3")
    ctx = {"rejections": result["rejections"],
           "regions": {r["name"]: r for r in PLANS_MOD.PLANS["T1-lighthouse"]["regions"]}}
    for check in task["v3_checks"]:
        ok, detail = check(scene, result["actions"], ctx)
        assert ok, f"v3 check {check.check_name} failed on v3 scene: {detail}"
    v2_jobs, _ = COMPARE.build_jobs("T1-lighthouse")
    v2_result, v2_scene = _worker("v2", V2_SRC, v2_jobs["final"], tmp_path, "lh.v2")
    v2_ctx = {"rejections": [], "regions": {}}
    failed = [c for c in task["v3_checks"]
              if not c(v2_scene, v2_result["actions"], v2_ctx)[0]]
    assert len(failed) == len(task["v3_checks"]), (
        "every v3 studio check must fail on a v2 scene (no brush/attribution/regions); "
        f"passed: {[c.check_name for c in task['v3_checks'] if c not in failed]!r}")


def test_renders_deterministic_across_repeats(tmp_path):
    _, v3_jobs = COMPARE.build_jobs("T1-apple")
    hashes = []
    for i in range(2):
        _worker("v3", V3_SRC, v3_jobs["final"], tmp_path, f"apple.v3.{i}")
        hashes.append(hashlib.sha256((tmp_path / f"apple.v3.{i}.png").read_bytes()).hexdigest())
    assert hashes[0] == hashes[1], "v3 PNG not deterministic"


def test_t5_draft_scores_below_final(tmp_path):
    task = TASKS["T5-critique-self"]
    v2_jobs, v3_jobs = COMPARE.build_jobs("T5-critique-self")
    _, draft_scene = _worker("v3", V3_SRC, v3_jobs["draft"], tmp_path, "t5.draft")
    final_result, final_scene = _worker("v3", V3_SRC, v3_jobs["final"], tmp_path, "t5.final")
    draft_ok = sum(1 for c in task["checks"] if _run(c, draft_scene))
    final_ok = sum(1 for c in task["checks"] if _run(c, final_scene))
    assert final_ok > draft_ok, f"draft {draft_ok} should score below final {final_ok}"
    assert final_ok == len(task["checks"])


def _run(check, scene):
    try:
        return check(scene, [])[0]
    except TypeError:
        return check(scene)[0]


def test_v1_tasks_frozen():
    """v3/tasks.py keeps the v1 content byte-identical apart from the two
    clearly delimited v3 additions (studio checks block + per-task extensions)."""
    v1 = (HERE.parent / "v1" / "tasks.py").read_text()
    v3 = (HERE / "tasks.py").read_text()
    marker = "# ------------------------------------------------------- v3 studio checks ---"
    tasks_marker = "# ------------------------------------------------------------------ tasks ---"
    ext_marker = "# ------------------------------------------------- v3 per-task extensions ---"
    assert marker in v3 and tasks_marker in v3 and ext_marker in v3
    head, rest = v3.split(marker, 1)
    _, tail = rest.split(tasks_marker, 1)
    tail, _ = tail.split(ext_marker, 1)
    rebuilt = head + tasks_marker + tail
    assert rebuilt.strip() == v1.strip(), "v1 content changed inside v3/tasks.py"
