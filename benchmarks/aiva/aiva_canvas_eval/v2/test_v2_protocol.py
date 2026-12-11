"""Offline v2 tests: anchor preservation + protocol differences.

No model, no GPU, no network, no browser. Needs the canvas v2 source:
CANVAS_REPO (expected commit c66510d288e34768b607313da58ed9435f0e0b54),
CANVAS_SRC, or AGI_REPO. Without one the whole module skips, the same way
v1's pipeline tests need AGI_REPO.
"""
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

if not any(os.environ.get(name) for name in ("CANVAS_REPO", "CANVAS_SRC", "AGI_REPO")) \
        and not any((p / "capability" / "canvas" / "src").is_dir() for p in HERE.parents):
    pytest.skip("canvas v2 source not configured (CANVAS_REPO/CANVAS_SRC/AGI_REPO)",
                allow_module_level=True)

import aiva_canvas_eval as E  # noqa: E402
import protocol_checks as P  # noqa: E402

V1 = HERE.parent / "v1"
TASK_IDS = ["T1-apple", "T1-lighthouse", "T2-still-life", "T2-robot-mascot",
            "T3-navbar", "T3-poster", "T4-recolour-leaf", "T5-critique-self"]


def _args(**over):
    base = dict(base_url="unused", model="unused", label="offline",
                schema_hint=False, temperature=0, think_off=False,
                force_tool=False, reasoning_effort="medium",
                judge_base_url=None, judge_model=None, out_dir=None,
                strict_geometry=False, single_pass=False, vision_passes=False,
                theme=None, background=None, pen_color=None,
                allow_image=False, project_dir=None)
    base.update(over)
    return SimpleNamespace(**base)


def _meta(**over):
    meta = {"truncated": False, "elapsed_s": 0, "more": False,
            "vision_fallback": False, "theme": None, "background": None,
            "pen_color": None, "svg_import": None, "_imported_svg": None}
    meta.update(over)
    return meta


# ------------------------------------------------------------- anchor ----
def test_tasks_byte_identical_to_v1():
    assert (HERE / "tasks.py").read_bytes() == (V1 / "tasks.py").read_bytes()


def test_eight_core_tasks_and_checks_preserved():
    assert [t["id"] for t in E.T.TASKS] == TASK_IDS
    assert [len(t["checks"]) for t in E.T.TASKS] == [6, 5, 6, 5, 7, 5, 4, 4]
    assert sum(len(t["checks"]) for t in E.T.TASKS) == 42


def test_v1_runner_still_the_old_protocol():
    v1 = (V1 / "aiva_canvas_eval.py").read_text()
    assert "PASS_BUDGETS = (16, 10, 8, 6)" in v1
    assert E.PASS_BUDGETS == (128, 128, 128, 128)
    assert E.ACTION_LIMIT_PER_PASS == 128 and E.DOCUMENT_ACTION_CEILING == 500


def test_v3_studio_untouched_by_v2_imports():
    v3 = HERE.parent / "v3"
    if not v3.is_dir():
        pytest.skip("v3 not in this checkout")
    assert (v3 / "plans.py").is_file() and (v3 / "compare_v2_v3.py").is_file()
    assert "studio" not in (HERE / "aiva_canvas_eval.py").read_text().lower() \
        or "pre-studio" in (HERE / "canvas_source.py").read_text()


# ----------------------------------------------------------- protocol ----
@pytest.mark.parametrize("name", ["loose_auto_ids_and_paint",
                                  "action_ceilings_128_500",
                                  "themes_explicit_override",
                                  "safe_svg_routing_import",
                                  "file_image_source",
                                  "moss_image_source_stub"])
def test_protocol_check(name):
    report = P.run_protocol_checks()
    check = next(c for c in report["checks"] if c["check"] == name)
    assert check["ok"], check["detail"]
    assert report["live_model"] is False and report["live_moss"] is False


def test_schema_is_loose_v2_by_default():
    schema = E.build_production_schema(128)
    assert schema["properties"]["actions"]["maxItems"] == 128
    assert schema["properties"]["theme"]["enum"] == ["dark", "light"]
    variants = {v["properties"]["kind"]["enum"][0]: v
                for v in schema["properties"]["actions"]["items"]["anyOf"]}
    assert "id" not in variants["rectangle"]["required"]
    assert "id" in variants["delete"]["required"]  # edits still name a target
    assert "image" not in variants  # vector-only unless --allow-image


def test_auto_ids_unique_across_passes():
    first = E.engine.validate_actions(
        [{"kind": "ellipse", "x": 0, "y": 0, "width": 10, "height": 10}])
    second = E.engine.validate_actions(
        [{"kind": "ellipse", "x": 20, "y": 0, "width": 10, "height": 10}])
    assert first[0]["id"] == second[0]["id"] == "obj-1"  # per-batch engine IDs
    fixed, renamed = E.uniquify_auto_ids(second, {first[0]["id"]})
    assert renamed == 1 and fixed[0]["id"] == "obj-2"


def test_draw_actions_sends_v2_schema_and_reads_envelope(monkeypatch):
    requests = []

    def request(base_url, body, timeout):
        requests.append(body)
        return {"choices": [{"message": {"content": json.dumps({
            "actions": [{"kind": "ellipse", "x": 1, "y": 1,
                         "width": 20, "height": 20, "fill": True}],
            "theme": "dark", "background": "#ffffff", "pen_color": "#cc2222",
            "more": False, "response": "snow"})}, "finish_reason": "stop"}]}

    monkeypatch.setattr(E, "urllib_request", request)
    actions, meta = E.draw_actions("http://example.invalid", "m", "s", "snow scene")
    schema = requests[0]["response_format"]["json_schema"]["schema"]
    assert schema["properties"]["actions"]["maxItems"] == 128
    assert meta["background"] == "#ffffff" and meta["pen_color"] == "#cc2222"
    assert len(actions) == 1


def test_draw_actions_routes_raw_svg_safely(monkeypatch):
    monkeypatch.setattr(E, "urllib_request", lambda *a: {"choices": [
        {"message": {"content": P.HOSTILE_SVG}, "finish_reason": "stop"}]})
    actions, meta = E.draw_actions("http://example.invalid", "m", "s", "icon")
    assert actions == [] and meta["svg_import"]["ok"] is True
    assert "script" not in meta["_imported_svg"] and meta["truncated"] is False


# ---------------------------------------------------------- live path ----
def test_run_task_loose_override_and_labels(monkeypatch, tmp_path):
    calls = []

    def draw(*args, **kwargs):
        calls.append(kwargs)
        return ([{"kind": "ellipse", "x": 100, "y": 100, "width": 200,
                  "height": 200, "fill": True, "fill_color": "#cc2222"}],
                _meta(background="#ffffff", pen_color="#224466"))

    monkeypatch.setattr(E, "draw_actions", draw)
    task = next(t for t in E.T.TASKS if t["id"] == "T1-apple")
    result = E.run_task(task, _args(single_pass=True, out_dir=str(tmp_path)))
    assert calls[0]["action_limit"] == 128 and calls[0]["strict_geometry"] is False
    assert result["eval_version"] == "v2" and result["rendered"] is True
    assert result["style"]["background"] == "#ffffff"
    assert result["style"]["background_explicit"] is True
    assert result["passes"][0]["actions"][0]["id"] == "obj-1"  # engine auto-ID
    svg_text = (tmp_path / "T1-apple.svg").read_text()
    assert 'fill="#ffffff"' in svg_text
    summary = E.summarize_run(_args(single_pass=True), [result], E.renderer_metadata())
    assert summary["eval_version"] == "v2" and summary["comparable_with_v1"] is False
    assert summary["pass_budgets"] == [128]
    assert summary["document_action_ceiling"] == 500
    assert summary["geometry_mode"] == "loose"


def test_run_task_document_ceiling_500(monkeypatch):
    budgets = []

    def draw(*args, **kwargs):
        budgets.append(kwargs["action_limit"])
        n = kwargs["action_limit"]
        return ([{"kind": "rectangle", "x": (i % 50) * 10, "y": (i // 50) * 10,
                  "width": 5, "height": 5, "fill": True} for i in range(n)],
                _meta(more=True))

    monkeypatch.setattr(E, "draw_actions", draw)
    task = {"id": "offline-cap", "tier": 1, "brief": "Draw a grid",
            "checks": [lambda scene: (True, "ok")]}
    result = E.run_task(task, _args())
    assert budgets == [128, 128, 128, 116]
    assert result["document_actions"] == 500
    ids = [a["id"] for p in result["passes"] for a in p["actions"]]
    assert len(set(ids)) == 500


def test_run_task_over_budget_reply_is_capped_and_recorded(monkeypatch):
    monkeypatch.setattr(E, "draw_actions", lambda *a, **k: (
        [{"kind": "rectangle", "x": i % 900, "y": 0, "width": 5, "height": 5}
         for i in range(200)], _meta()))
    task = {"id": "offline-over", "tier": 1, "brief": "Draw",
            "checks": [lambda scene: (True, "ok")]}
    result = E.run_task(task, _args(single_pass=True))
    assert result["passes"][0]["over_budget_actions"] == 72
    assert result["document_actions"] == 128


def test_run_task_file_image_resolved(monkeypatch, tmp_path):
    (tmp_path / "pic.png").write_bytes(P.PNG_1X1)
    monkeypatch.setattr(E, "draw_actions", lambda *a, **k: (
        [{"kind": "image", "source": "file", "file": "pic.png",
          "x": 0, "y": 0, "width": 500, "height": 400}], _meta()))
    task = {"id": "offline-image", "tier": 1, "brief": "Place the picture",
            "checks": [lambda scene: (len(scene["objects"]) == 1, "one object")]}
    result = E.run_task(task, _args(single_pass=True, allow_image=True,
                                    project_dir=str(tmp_path)))
    assert result["image_sources"][0]["ok"] is True
    assert result["image_sources"][0]["asset"].startswith("assets/")
    assert result["passes"][0]["actions"][0]["png_b64"]


def test_run_task_unavailable_moss_recorded_not_fatal(monkeypatch):
    def unavailable(action, **kwargs):
        raise E.MossUnavailableError("no engine here")

    monkeypatch.setattr(E, "resolve_image_action", unavailable)
    monkeypatch.setattr(E, "draw_actions", lambda *a, **k: (
        [{"kind": "image", "source": "moss", "prompt": "a red apple",
          "x": 0, "y": 0, "width": 500, "height": 400}], _meta()))
    task = {"id": "offline-moss", "tier": 1, "brief": "Paint it",
            "checks": [lambda scene: (True, "ok")]}
    result = E.run_task(task, _args(single_pass=True, allow_image=True))
    assert result["image_sources"][0]["unavailable"] is True
    assert result["rendered"] is True  # dashed placeholder, not a crash


def test_seeded_task_seed_replayed_unvalidated(monkeypatch):
    monkeypatch.setattr(E, "draw_actions", lambda *a, **k: (
        [{"kind": "style", "id": "leaf", "fill_color": "#22cc22"}], _meta()))
    task = next(t for t in E.T.TASKS if t["id"] == "T4-recolour-leaf")
    result = E.run_task(task, _args(single_pass=True))
    assert result["document_actions"] == len(task["seed_actions"]) + 1
    assert result["checks_total"] == 4


