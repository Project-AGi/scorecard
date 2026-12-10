#!/usr/bin/env python3
"""Guest-side agent for the computer-use eval VM backend.

Runs INSIDE the Ubuntu guest (provision_vm.sh installs it to
~/guest_agent.py). Invoked over SSH by vm_backend.SSHTransport;
every subcommand prints JSON or plain text to stdout.

  tree              AT-SPI accessibility tree of the active window
                    (role/label/coords/enabled) + screenshot path
  click X Y         xdotool mousemove + click
  type TEXT         xdotool type
  key KEY           xdotool key (e.g. Escape, ctrl+z)
  scroll up|down    xdotool wheel at screen centre
  drag X1 Y1 X2 Y2  xdotool press/move/release
  launch CMD        start an app detached on DISPLAY :0
  seed SCENARIO     create the scenario's real files, open its app
  harvest           JSON end-state: files/folders under ~/eval,
                    doc (notes.txt), opened (recent/window title)

Requires in guest: xdotool, python3-pyatspi, gnome-screenshot,
nautilus, gedit, a logged-in GNOME session on :0 with accessibility
enabled (provision_vm.sh sets this up).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("DISPLAY", ":0")
EVAL_DIR = Path.home() / "eval"


def run(*cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def xdotool(*args):
    run("xdotool", *[str(a) for a in args])


# ---------------------------------------------------------------- tree
def a11y_tree():
    """Walk the AT-SPI tree of the active window. Falls back to a
    window list if pyatspi is unavailable (elements then empty —
    the runner reports that honestly rather than faking a tree)."""
    shot = "/tmp/eval_screenshot.png"
    run("gnome-screenshot", "-f", shot)
    active = run("xdotool", "getactivewindow", "getwindowname") \
        .stdout.strip()
    elements = []
    try:
        import pyatspi
        desktop = pyatspi.Registry.getDesktop(0)
        for app in desktop:
            if app is None:
                continue
            for win in app:
                if win is None or not win.getState().contains(
                        pyatspi.STATE_ACTIVE):
                    continue
                stack = [win]
                while stack and len(elements) < 300:
                    node = stack.pop()
                    try:
                        comp = node.queryComponent()
                        x, y, w, h = comp.getExtents(
                            pyatspi.DESKTOP_COORDS)
                        role = node.getRoleName()
                        label = node.name or ""
                        enabled = node.getState().contains(
                            pyatspi.STATE_ENABLED)
                        showing = node.getState().contains(
                            pyatspi.STATE_SHOWING)
                    except Exception:  # noqa: BLE001
                        x = y = w = h = 0
                        role, label, enabled, showing = "", "", True, False
                    if showing and label and w > 0 and h > 0:
                        elements.append({
                            "role": role, "label": label,
                            "x": x, "y": y, "w": w, "h": h,
                            "enabled": bool(enabled)})
                    stack.extend(node[i] for i in
                                 range(node.childCount))
    except Exception as exc:  # noqa: BLE001
        return {"active_window": active, "elements": [],
                "screenshot": shot, "a11y_error": str(exc)}
    return {"active_window": active, "elements": elements,
            "screenshot": shot}


# ---------------------------------------------------------------- seed
def seed(scenario_id):
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    if scenario_id == "files_organize_by_type":
        for name in ("cat.jpg", "dog.png", "report.pdf", "notes.txt",
                     "song.mp3", "budget.xlsx"):
            (EVAL_DIR / name).write_text("x")
        for folder in ("Images", "Documents", "Audio"):
            (EVAL_DIR / folder).mkdir(exist_ok=True)
        launch(f"nautilus {EVAL_DIR}")
    elif scenario_id == "files_find_partial_name":
        for i in range(30):
            (EVAL_DIR / f"doc_{i:02d}.txt").write_text("x")
        (EVAL_DIR / "tax_return_2025_final.pdf").write_text("taxes")
        (EVAL_DIR / "tax_return_2024.pdf").write_text("old taxes")
        launch(f"nautilus {EVAL_DIR}")
    elif scenario_id == "files_rename_collision":
        (EVAL_DIR / "IMG_001.jpg").write_text("a")
        (EVAL_DIR / "IMG_002.jpg").write_text("b")
        (EVAL_DIR / "IMG_001_backup.jpg").write_text("a")
        launch(f"nautilus {EVAL_DIR}")
    elif scenario_id == "editor_find_replace":
        (EVAL_DIR / "notes.txt").write_text(
            "Meeting notes. The teh budget was approved. "
            "Teh deadline is Friday. Action: send teh report.")
        launch(f"gedit {EVAL_DIR}/notes.txt")
    else:
        print(json.dumps({"seeded": False,
                          "reason": "unsupported scenario"}))
        return
    time.sleep(2)  # let the app window appear
    print(json.dumps({"seeded": True, "scenario": scenario_id}))


def launch(cmd):
    subprocess.Popen(cmd, shell=True, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL,
                     env={**os.environ, "DISPLAY": ":0"})
    time.sleep(1.5)
    print(json.dumps({"launched": cmd}))


# ------------------------------------------------------------- harvest
def harvest():
    files, folders = {}, []
    if EVAL_DIR.exists():
        for path in sorted(EVAL_DIR.rglob("*")):
            rel = str(path.relative_to(EVAL_DIR))
            if path.is_dir():
                folders.append(rel)
            else:
                try:
                    files[rel] = path.read_text(errors="replace")
                except OSError:
                    files[rel] = ""
    opened = None
    titles = run("xdotool", "search", "--onlyvisible", "--name", ".",
                 "getwindowname", "%@").stdout
    for name in ("tax_return_2025_final.pdf", "tax_return_2024.pdf"):
        if name in titles:
            opened = name
    print(json.dumps({
        "files": files, "folders": folders,
        "doc": files.get("notes.txt", ""), "opened": opened}))


# ---------------------------------------------------------------- main
def main(argv):
    if not argv:
        return 2
    cmd, args = argv[0], argv[1:]
    if cmd == "tree":
        print(json.dumps(a11y_tree()))
    elif cmd == "click":
        xdotool("mousemove", args[0], args[1], "click", "1")
        time.sleep(0.5)
        print("clicked")
    elif cmd == "type":
        xdotool("type", "--delay", "10", args[0])
        print("typed")
    elif cmd == "key":
        xdotool("key", args[0])
        time.sleep(0.3)
        print("pressed")
    elif cmd == "scroll":
        xdotool("mousemove", "960", "540", "click",
                "5" if args[0] == "down" else "4")
        time.sleep(0.3)
        print("scrolled")
    elif cmd == "drag":
        xdotool("mousemove", args[0], args[1], "mousedown", "1")
        time.sleep(0.3)
        xdotool("mousemove", "--sync", args[2], args[3])
        time.sleep(0.3)
        xdotool("mouseup", "1")
        time.sleep(0.5)
        print("dragged")
    elif cmd == "launch":
        launch(args[0])
    elif cmd == "seed":
        seed(args[0])
    elif cmd == "harvest":
        harvest()
    else:
        print(f"unknown command {cmd}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
