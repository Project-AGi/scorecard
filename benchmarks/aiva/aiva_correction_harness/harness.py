#!/usr/bin/env python3
"""Correction harness: turn failed checks into a targeted fix plan.

Reads one or more `*.checks.json` files from any AIVA suite, classifies every
failed check, and writes a `correction_plan.md` with:

  * the exact failures and their raw detail,
  * a root-cause cluster per failure class,
  * the fix lever that addresses that class,
  * a ready-to-paste prompt patch, and
  * the command that runs the measurable correction loop
    (`aiva_repair_eval/v3/repair_eval.py --hints auto`).

This is the analysis half of the loop. The execution half is repair v3, which
re-runs the model on the failing artifact with the hints injected and reports
fixed checks plus regressions.

Usage:
  harness.py --checks results/a/b.checks.json [--checks ...] --out <dir>
  harness.py --checks ... --out <dir> --json
"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
HINTS_PATH = HERE / "hints.json"

# Failure class -> (pattern, fix lever, prompt patch)
CLASSES = [
    ("layout/hitbox",
     r"overflow|mobile|seat_customer|click|intercept|locator|pointer|hitbox|overlap|z-index",
     "Make interactive elements reachable: no overlay on top of a control, "
     "responsive width, and a hit area that the click actually lands on.",
     "Check pointer-events and z-order on decorative elements, and replace "
     "fixed widths with max-width + width:100%."),
    ("tool-use",
     r"recovered|saw_tool_error|tool_error|turn cap|timeout|truncat|write_fail|shell_timeout",
     "Retry or route around the fault: a truncated read is not an empty file, "
     "a failed write needs a second path, a timeout needs a narrower command.",
     "Inspect the tool result before acting. If it looks incomplete, retry or "
     "use another tool instead of assuming success."),
    ("knowledge/coverage",
     r"coverage|fact|net |conclusion|conflict|reject|missing|yield|atp|century",
     "Add the missing fact group explicitly; for conflicts, name both sides and "
     "say which source you reject.",
     "Before writing, list the required facts and the contradicting sources, "
     "then make sure each one appears in the report."),
    ("logic/wiring",
     r"filter|toggle|add_task|counts|render|state|handler|listener|start_day|welcome_state",
     "Re-render after every state change and wire one handler per control; "
     "keep one truthiness rule for derived counts.",
     "After mutating state, call render(). Attach a handler to every control "
     "and derive counts from the same normalized field."),
    ("runtime-error",
     r"browser_errors|console|exception|pageerror|syntax",
     "Reproduce the exception, fix the first error, then re-run the page.",
     "Open the page after editing and fix every uncaught exception before "
     "finishing."),
    ("self-containment",
     r"network|external|inline|html_only",
     "Keep every asset local and the page self-contained.",
     "Do not add CDN links, remote fonts or remote images."),
    ("performance",
     r"elapsed|tok/s|tokens/s|decode|prefill|vram|slow",
     "This is a serving-config issue, not a model-output issue; tune the "
     "preset (chunk, speculation, MTP, VRAM margin, device split).",
     "Re-run calibration for this preset; do not change the eval prompt."),
]


def classify(name: str, detail: str):
    text = f"{name} {detail}".lower()
    for cls, pattern, lever, patch in CLASSES:
        if re.search(pattern, text):
            return {"class": cls, "lever": lever, "patch": patch}
    return {"class": "other", "lever": "Inspect the artifact manually.",
            "patch": "Reproduce the failure and fix the smallest cause."}


def load_hints():
    try:
        return json.loads(HINTS_PATH.read_text())
    except Exception:
        return {}


SUITE_HINTS = [
    ("webgame", "webgame"), ("restaurant", "webgame"),
    ("archie", "archie"), ("tools", "tools"), ("research", "research"),
    ("repair", "repair"), ("safety", "safety"), ("canvas", "canvas"),
]


def infer_suite(path: Path, report: dict):
    if report.get("suite"):
        return report["suite"]
    text = str(path).lower()
    for needle, suite in SUITE_HINTS:
        if needle in text:
            return suite
    return "?"


def failed_checks(report: dict):
    """Handle tools/research/repair/webgame/archie shapes."""
    out = []
    checks = report.get("checks")
    if isinstance(checks, list):
        for c in checks:
            if c.get("ok") is not True and c.get("passed") is not True:
                out.append({"name": c.get("name", "?"),
                            "detail": str(c.get("detail", ""))[:600]})
    for field in report.get("fields", []) or []:
        chk = field.get("checks") or {}
        for key in ("conflict_detected", "bad_source_rejected",
                    "conclusion_correct"):
            if chk.get(key) is False:
                out.append({"name": f"{field.get('field')}/{key}",
                            "detail": "false"})
        for f in chk.get("facts", []) or []:
            if not f.get("present"):
                out.append({"name": f"{field.get('field')}/fact",
                            "detail": f.get("fact", "")})
    for task in report.get("tasks", []) or []:
        for c in task.get("checks", []) or []:
            ok = c.get("passed", c.get("ok"))
            if ok is not True:
                out.append({"name": f"{task.get('name')}/{c.get('name')}",
                            "detail": str(c.get("detail", ""))[:600]})
    for name in report.get("regressions", []) or []:
        out.append({"name": f"regression/{name}", "detail": "passed before, fails now"})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--checks", action="append", required=True,
                    help="path to a *.checks.json (repeatable)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    hints = load_hints()

    rows, clusters = [], {}
    for path in map(Path, args.checks):
        report = json.loads(path.read_text())
        label = report.get("label", path.parent.name)
        suite = infer_suite(path, report)
        for f in failed_checks(report):
            info = classify(f["name"], f["detail"])
            hint = hints.get(f["name"].split("/")[-1], "")
            row = {"label": label, "suite": suite, "check": f["name"],
                   "detail": f["detail"], **info, "hint": hint}
            rows.append(row)
            clusters.setdefault(info["class"], []).append(row)

    lines = ["# Correction plan", ""]
    lines.append(f"Inputs: {len(args.checks)} result file(s); "
                 f"{len(rows)} failed check(s).")
    lines += ["", "## Failures", "",
              "| label | suite | check | class | detail |",
              "|---|---|---|---|---|"]
    for r in rows:
        detail = r["detail"].replace("|", "\\|").replace("\n", " ")[:160]
        lines.append(f"| {r['label']} | {r['suite']} | `{r['check']}` | "
                     f"{r['class']} | {detail} |")

    lines += ["", "## Root-cause clusters", ""]
    for cls, items in sorted(clusters.items()):
        lines.append(f"### {cls} ({len(items)})")
        lines.append("")
        lines.append(f"Fix lever: {items[0]['lever']}")
        lines.append("")
        lines.append(f"Prompt patch: {items[0]['patch']}")
        lines.append("")

    lines += ["## Ready-to-run correction loop", "",
              "Repair the failing artifact with class hints injected, then "
              "compare `fixed` and `regressions`:", "",
              "```bash",
              "python3 benchmarks/aiva/aiva_repair_eval/v3/repair_eval.py \\",
              "  --base-url http://127.0.0.1:8081/v1 --model <alias> \\",
              "  --backend rustingstrata --label <alias>-v3-repair-hinted \\",
              "  --output benchmarks/aiva/aiva_repair_eval/v3/results/<label> \\",
              "  --hints auto",
              "```", ""]

    if any(r["class"] == "knowledge/coverage" for r in rows):
        lines += ["## Prompt patch for research-style failures", "",
                  "```text",
                  "Before writing, list every required fact group and every",
                  "source that contradicts another. In the Conflict section,",
                  "name both claims, say which source you reject and why.",
                  "Do not silently choose one side.",
                  "```", ""]

    plan = "\n".join(lines) + "\n"
    (args.out / "correction_plan.md").write_text(plan)
    (args.out / "correction_plan.json").write_text(
        json.dumps({"rows": rows,
                    "clusters": {k: len(v) for k, v in clusters.items()}},
                   indent=2))
    if args.json:
        print(json.dumps({"rows": rows,
                          "clusters": {k: len(v) for k, v in clusters.items()}},
                         indent=2))
    else:
        print(plan)


if __name__ == "__main__":
    main()
