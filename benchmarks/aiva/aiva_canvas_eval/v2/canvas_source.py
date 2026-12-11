"""Locate the canvas v2 package for the eval runner and protocol checks.

Search order (first hit wins):

1. ``CANVAS_SRC`` -- a ``src`` directory containing ``canvas/``.
2. ``CANVAS_REPO`` -- a standalone canvas checkout (``src/canvas``) or an
   AGi checkout (``capability/canvas/src/canvas``).
3. ``AGI_REPO`` -- an AGi checkout, as in v1.
4. Any parent of this file that contains ``capability/canvas/src`` (the
   scorecard checkout sitting inside the AGi workspace).

The exact canvas v2 source this eval was built and offline-tested against
is commit ``c66510d288e34768b607313da58ed9435f0e0b54`` (pre-studio, plus
the Moss/file image source). ``canvas_revision()`` records the checkout's
HEAD when it is a git working tree so a live run never silently scores a
different engine under the v2 label; it returns ``None`` for an exported
tree without ``.git``.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

EXPECTED_CANVAS_COMMIT = "c66510d288e34768b607313da58ed9435f0e0b54"


def _src_under(root: Path):
    for candidate in (root / "src", root / "capability" / "canvas" / "src", root):
        if (candidate / "canvas" / "engine.py").is_file():
            return candidate
    return None


def find_canvas_src() -> Path:
    for name in ("CANVAS_SRC", "CANVAS_REPO", "AGI_REPO"):
        configured = os.environ.get(name)
        if configured:
            found = _src_under(Path(configured).expanduser().resolve())
            if found is not None:
                return found
            raise SystemExit(
                f"{name}={configured} does not contain the canvas package "
                "(src/canvas or capability/canvas/src/canvas).")
    for parent in Path(__file__).resolve().parents:
        found = _src_under(parent) if (parent / "capability").is_dir() else None
        if found is not None:
            return found
    raise SystemExit(
        "Could not find the canvas v2 source. Set CANVAS_REPO to a canvas "
        "checkout (expected commit " + EXPECTED_CANVAS_COMMIT + "), "
        "CANVAS_SRC to its src directory, or AGI_REPO to an AGi checkout.")


def install_canvas_src() -> Path:
    src = find_canvas_src()
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    # Optional imaging package beside an AGi canvas checkout: only the
    # Moss image source needs it, and canvas imports it lazily.
    imaging = src.parents[1] / "imaging" / "src" if len(src.parents) > 1 else None
    if imaging is not None and imaging.is_dir() and str(imaging) not in sys.path:
        sys.path.insert(0, str(imaging))
    return src


def canvas_revision(src: Path):
    """HEAD of the checkout containing ``src``, or None without .git."""
    for root in (src, *src.parents):
        if (root / ".git").exists():
            try:
                out = subprocess.run(
                    ["git", "-C", str(root), "rev-parse", "HEAD"],
                    capture_output=True, text=True, timeout=10, check=True)
                return out.stdout.strip() or None
            except Exception:
                return None
    return None
