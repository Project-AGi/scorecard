#!/usr/bin/env python3
"""Deterministic canvas v2 protocol checks: no model, no GPU, no network.

These are the v2-only capabilities the 8 anchor drawing tasks cannot see:
loose auto-IDs/paint, the 128/500 ceilings, dark/light themes with explicit
background/pen override, safe raw-SVG routing/import, and the Moss/file
image sources. Moss is exercised with an injected stub client and an
unavailable client only -- a stub pass is never a live Moss claim; the live
engine check stays owed on the machine that has MossInfer installed.

    CANVAS_REPO=/path/to/canvas python protocol_checks.py

Prints one line per check plus a JSON summary; exit 1 on any failure.
"""
from __future__ import annotations

import base64
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aiva_canvas_eval as E  # noqa: E402
from canvas.image_source import (  # noqa: E402
    ImageSourceError, MossUnavailableError, resolve_image_action)

# 1x1 transparent PNG, deterministic fixture (no binary file in the repo).
PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")

HOSTILE_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" onload="alert(1)">
<script>alert(2)</script>
<foreignObject><body xmlns="http://www.w3.org/1999/xhtml">x</body></foreignObject>
<image href="https://example.invalid/x.png"/>
<defs><linearGradient id="sky"><stop offset="0" stop-color="#223344"/>
<stop offset="1" stop-color="#ddeeff"/></linearGradient></defs>
<rect x="0" y="0" width="100" height="100" fill="url(#sky)" onclick="alert(3)"/>
<circle cx="50" cy="50" r="20" fill="#cc2222"/>
</svg>"""


class _StubMoss:
    """Injected stand-in: proves the resolve path, not the real engine."""

    def available(self):
        return True

    def generate(self, prompt, width, height):
        assert prompt and 256 <= width <= 704 and 256 <= height <= 704
        return PNG_1X1


class _UnavailableMoss:
    def available(self):
        return False


def _check(name, fn):
    try:
        detail = fn()
        return {"check": name, "ok": True, "detail": detail or "ok"}
    except Exception as exc:
        return {"check": name, "ok": False, "detail": f"{type(exc).__name__}: {exc}"}


def run_protocol_checks():
    def loose_auto_ids_and_paint():
        schema = E.build_production_schema(E.ACTION_LIMIT_PER_PASS)
        variants = {v["properties"]["kind"]["enum"][0]: v
                    for v in schema["properties"]["actions"]["items"]["anyOf"]}
        assert "id" not in variants["ellipse"]["required"]
        strict = E.build_production_schema(128, strict_geometry=True)
        sv = {v["properties"]["kind"]["enum"][0]: v
              for v in strict["properties"]["actions"]["items"]["anyOf"]}
        assert "id" in sv["ellipse"]["required"]
        validated = E.engine.validate_actions(
            [{"kind": "ellipse", "x": 10, "y": 10, "width": 80, "height": 60,
              "fill": True},
             {"kind": "rectangle", "x": 120, "y": 10, "width": 40, "height": 40}])
        assert [a["id"] for a in validated] == ["obj-1", "obj-2"], validated
        scene = E.build_scene(validated, E.effective_style("dark"))
        assert all(o.get("fill_color") for o in scene["objects"])
        return "loose id optional, obj-1/obj-2 assigned, theme paint filled"

    def ceilings():
        assert E.ACTION_LIMIT_PER_PASS == 128 and E.DOCUMENT_ACTION_CEILING == 500
        schema = E.build_production_schema(E.ACTION_LIMIT_PER_PASS)
        assert schema["properties"]["actions"]["maxItems"] == 128
        assert [E.remaining_budget(n) for n in (0, 128, 384, 500)] == [128, 128, 116, 0]
        try:
            E.engine.validate_actions(
                [{"kind": "clear"}] * 501)
        except ValueError:
            pass
        else:
            raise AssertionError("501 actions accepted")
        return "128/pass in schema, 500/document, last budget shrinks"

    def themes_and_override():
        dark, light = E.effective_style("dark"), E.effective_style("light")
        assert (dark["background"], dark["pen_color"]) == ("#000000", "#7be0b8")
        assert (light["background"], light["pen_color"]) == ("#ffffff", "#d97862")
        pinned = E.effective_style("dark", background="#ffffff", pen_color="#cc2222")
        text, error = E.render_svg(
            [{"kind": "line", "points": [[10, 10], [200, 200]]}], pinned)
        assert error is None and 'fill="#ffffff"' in text and "#cc2222" in text
        schema = E.build_production_schema(128, theme="light")
        assert {"theme", "background", "pen_color"} <= set(schema["properties"])
        return "dark black/mint, light white/orange, explicit wins in render"

    def svg_routing():
        cleaned = E.route_raw_svg(HOSTILE_SVG)
        for banned in ("script", "onload", "onclick", "foreignObject",
                       "example.invalid", "alert"):
            assert banned not in cleaned, banned
        assert "url(#sky)" in cleaned and "#cc2222" in cleaned
        assert E.route_raw_svg('{"actions": []}') is None
        try:
            E.route_raw_svg("<svg><!DOCTYPE svg></svg>")
        except ValueError:
            pass
        else:
            raise AssertionError("DOCTYPE accepted")
        return "active/external stripped, internal gradient kept, JSON untouched"

    def file_image_source():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pic.png").write_bytes(PNG_1X1)
            resolved = resolve_image_action(
                {"kind": "image", "source": "file", "file": "pic.png",
                 "x": 0, "y": 0, "width": 500, "height": 400}, project_dir=root)
            assert resolved["png_b64"] and resolved["asset"].startswith("assets/")
            assert (root / resolved["asset"]).is_file() and len(resolved["sha256"]) == 64
            for bad in ("../outside.png", "missing.png"):
                try:
                    resolve_image_action(
                        {"kind": "image", "source": "file", "file": bad,
                         "x": 0, "y": 0, "width": 10, "height": 10}, project_dir=root)
                except ImageSourceError:
                    pass
                else:
                    raise AssertionError(f"{bad} accepted")
            (root / "fake.png").write_bytes(b"not an image at all")
            try:
                resolve_image_action(
                    {"kind": "image", "source": "file", "file": "fake.png",
                     "x": 0, "y": 0, "width": 10, "height": 10}, project_dir=root)
            except ImageSourceError:
                pass
            else:
                raise AssertionError("magic-byte check missing")
        return "hash-copied into assets/, escape/missing/fake rejected"

    def moss_image_source_stub():
        schema = E.build_production_schema(128, allow_paints=True)
        variants = {v["properties"]["kind"]["enum"][0]: v
                    for v in schema["properties"]["actions"]["items"]["anyOf"]}
        assert "source" in variants["image"]["required"]
        vector = E.build_production_schema(128)
        kinds = [v["properties"]["kind"]["enum"][0]
                 for v in vector["properties"]["actions"]["items"]["anyOf"]]
        assert "image" not in kinds
        resolved = resolve_image_action(
            {"kind": "image", "source": "moss", "prompt": "a red apple",
             "x": 0, "y": 0, "width": 500, "height": 400}, moss_client=_StubMoss())
        assert resolved["png_b64"] and resolved["source"] == "moss"
        try:
            resolve_image_action(
                {"kind": "image", "source": "moss", "prompt": "a red apple",
                 "x": 0, "y": 0, "width": 500, "height": 400},
                moss_client=_UnavailableMoss())
        except MossUnavailableError:
            pass
        else:
            raise AssertionError("unavailable Moss not reported")
        return "source required when offered; stub resolves, unavailable raises (not live)"

    checks = [
        _check("loose_auto_ids_and_paint", loose_auto_ids_and_paint),
        _check("action_ceilings_128_500", ceilings),
        _check("themes_explicit_override", themes_and_override),
        _check("safe_svg_routing_import", svg_routing),
        _check("file_image_source", file_image_source),
        _check("moss_image_source_stub", moss_image_source_stub),
    ]
    return {"eval_version": E.EVAL_VERSION, "live_model": False,
            "live_moss": False, "canvas_revision": E.CANVAS_REVISION,
            "expected_canvas_commit": E.EXPECTED_CANVAS_COMMIT,
            "checks": checks,
            "passed": sum(1 for c in checks if c["ok"]), "total": len(checks)}


def main():
    report = run_protocol_checks()
    for check in report["checks"]:
        print(f"{'ok  ' if check['ok'] else 'FAIL'} {check['check']}: {check['detail']}")
    print(json.dumps({k: report[k] for k in
                      ("eval_version", "live_model", "live_moss", "passed", "total")}))
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
