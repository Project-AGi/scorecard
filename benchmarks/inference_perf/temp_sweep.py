#!/usr/bin/env python3
"""Temperature sweep for Archie v3 (M1-M5) — one model, three temps.

Runs every Archie v3 milestone once at each temperature (default 0.0,
0.7, 1.0), sums the M1-M5 pass counts per temp, and picks the winner
(highest total; ties prefer the lower temperature — the same rule the
M1 runner uses internally). This is the sweep
that produces the "opt-t00" / "opt-t07" labels in the finals: Web-Game
then retests at the winner temp.

M1's runner already sweeps temps internally, so each milestone is run
here with --single-run at a fixed temp (via AIVA_ARCHIE_TEMP) to avoid
a nested sweep. The server is started once with the calibrate winner
flags (default 128K ctx + q4 KV, the finals protocol) and left up for
the whole sweep.

Results land under the Archie v3 results dir:
  benchmarks/aiva/aiva_archie_eval/v3/results/<label>-tempsweep/
    <label>-t<temp>-m<n>/<label>-t<temp>-m<n>.checks.json  (per run)
    summary.json  (per-temp totals + winner_temperature)
Finished runs are never overwritten (skip on re-run, so resume is just
re-invoking).

Examples:
  temp_sweep.py --preset /home/oppa-ai/AGi/models/rustingstrata/agents-a1-apex.toml
  temp_sweep.py --preset /home/oppa-ai/AGi/models/rustingstrata/qwen4-35b-gsq-iq3xxs.toml \\
      --chunk 4096 --spec-type ngram-mod --spec-ngram-size-n 6 --mtp 0 \\
      --kv q4 --device 0
  temp_sweep.py --preset /home/oppa-ai/AGi/models/rustingstrata/cyber-tiel.toml --dry-run
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

# Reuse calibrate.py's server machinery. It lives in
# benchmarks/inference_perf/ next to this file; its
# `if __name__ == "__main__"` guard makes the import safe.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import calibrate  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
ARCHIE_V3 = REPO_ROOT / "benchmarks" / "aiva" / "aiva_archie_eval" / "v3"
MILESTONES = [
    ("m1", "archie_eval.py"),
    ("m2", "readme_eval.py"),
    ("m3", "paper_eval.py"),
    ("m4", "explainer_eval.py"),
    ("m5", "slides_eval.py"),
]
DEFAULT_TEMPS = [0.0, 0.7, 1.0]
PY = calibrate.PY


def temp_str(temp: float) -> str:
    return str(temp).replace(".", "")


def run_milestone(milestone: str, runner: Path, base_url: str, model: str,
                  label: str, out_root: Path, backend: str, budget: int,
                  temp: float) -> dict | None:
    """Run one milestone once at a fixed temp; return its checks report.

    The milestone runners write to ``--output <dir>/<label>/`` themselves, so
    pass the sweep root as ``--output`` and look for the checks file one
    level down. (Passing ``out_root / label`` would nest the label twice and
    the completion check would never match.)
    """
    run_dir = out_root / label
    checks_path = run_dir / f"{label}.checks.json"
    if checks_path.exists():
        calibrate.log(f"SKIP {label} (complete)")
        return json.loads(checks_path.read_text())
    run_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["AIVA_ARCHIE_TEMP"] = str(temp)
    env["AIVA_ARCHIE_TOP_P"] = "1.0"
    env["AIVA_ARCHIE_TOP_K"] = "0"
    env["AIVA_ARCHIE_MIN_P"] = "0"
    cmd = [PY, str(runner), "--base-url", base_url, "--model", model,
           "--backend", backend, "--reasoning-budget", str(budget),
           "--label", label, "--output", str(out_root), "--single-run"]
    calibrate.log(f"run {label} ({milestone} temp={temp})")
    rc = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if checks_path.exists():
        # Milestone runners exit non-zero when any check fails (their
        # diagnostic convention); the checks file is the real result.
        return json.loads(checks_path.read_text())
    calibrate.log(f"  {label} rc={rc.returncode} (see {run_dir})")
    (run_dir / "stderr.log").write_text(rc.stderr[-4000:])
    (run_dir / "stdout.log").write_text(rc.stdout[-4000:])
    calibrate.log(f"  {label}: no checks.json produced")
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--preset", required=True,
                    help="RustingStrata preset TOML for the model")
    ap.add_argument("--label-prefix", default=None,
                    help="default: alias from the preset")
    ap.add_argument("--backend", default="rustingstrata",
                    choices=["rustingstrata", "llamacpp"])
    ap.add_argument("--temps", type=float, nargs="+", default=DEFAULT_TEMPS,
                    help="temperatures to screen (default: 0.0 0.7 1.0)")
    ap.add_argument("--budget", type=int, default=4096,
                    help="reasoning budget per run (default: 4096)")
    ap.add_argument("--archie-dir", type=Path, default=ARCHIE_V3,
                    help="Archie v3 dir (default: benchmarks/aiva/aiva_archie_eval/v3)")
    ap.add_argument("--output", type=Path, default=None,
                    help="results dir (default: <archie-dir>/results/<label>-tempsweep)")
    # Server flags: finals protocol defaults (128K ctx + q4 KV).
    ap.add_argument("--chunk", type=int, default=256)
    ap.add_argument("--short", type=int, default=32)
    ap.add_argument("--spec-type", default="ngram-simple")
    ap.add_argument("--spec-ngram-size-n", type=int, default=12)
    ap.add_argument("--mtp", type=int, default=0)
    ap.add_argument("--vram-margin", type=int, default=512)
    ap.add_argument("--device", default="0,1")
    ap.add_argument("--kv", default="q4", choices=["f16", "q8", "q4"])
    ap.add_argument("--ctx", type=int, default=131072)
    ap.add_argument("--draft-model", default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    # Resolve to an absolute path: calibrate.server_cmd only rewrites the
    # preset into its container path when it is an absolute host path.
    args.preset = str(Path(args.preset).resolve())

    calibrate.SCRIPTS.mkdir(parents=True, exist_ok=True)
    model_alias = calibrate.alias_from_preset(args.preset)
    label_prefix = args.label_prefix or model_alias
    out_root = args.output or (
        args.archie_dir / "results" / f"{label_prefix}-tempsweep")
    out_root.mkdir(parents=True, exist_ok=True)
    base_flags = {
        "chunk": args.chunk, "short": args.short,
        "spec_type": args.spec_type,
        "spec_ngram_size_n": args.spec_ngram_size_n,
        "mtp": args.mtp, "vram_margin": args.vram_margin,
        "device": args.device, "kv": args.kv, "ctx": args.ctx,
        "draft_model": args.draft_model,
    }

    if args.dry_run:
        print(f"model={model_alias} label_prefix={label_prefix} "
              f"preset={args.preset}")
        print(f"server flags: {base_flags}")
        print(f"temps: {args.temps} budget={args.budget} "
              f"output={out_root}")
        for temp in args.temps:
            for n, _ in MILESTONES:
                print(f"  would run {label_prefix}-t{temp_str(temp)}-{n}")
        print("dry run: no servers started, nothing measured.")
        return

    calibrate.log(f"=== temp_sweep {label_prefix} started "
                  f"temps={args.temps} budget={args.budget} ===")
    flags = calibrate.build_flags(base_flags)
    proc = calibrate.start_server(args.preset, model_alias, flags)
    if proc is None:
        calibrate.log("server failed to load; aborting")
        calibrate.kill_server()
        return

    per_temp: dict[float, dict] = {}
    try:
        for temp in args.temps:
            total_passed = 0
            total_checks = 0
            detail = {}
            for n, runner_name in MILESTONES:
                runner = args.archie_dir / n / runner_name
                label = f"{label_prefix}-t{temp_str(temp)}-{n}"
                report = run_milestone(
                    n, runner, calibrate.BASE, model_alias, label,
                    out_root, args.backend, args.budget, temp)
                if report is None:
                    detail[n] = None
                    continue
                detail[n] = {"passed": report.get("passed"),
                             "total": report.get("total")}
                total_passed += report.get("passed") or 0
                total_checks += report.get("total") or 0
            per_temp[temp] = {"passed": total_passed,
                             "total": total_checks, "detail": detail}
            calibrate.log(f"temp={temp}: {total_passed}/{total_checks} "
                          f"detail={ {k: (v or {}).get('passed') for k, v in detail.items()} }")
    finally:
        calibrate.kill_server()

    # Winner: highest total passed; ties prefer the lower temperature.
    scored = [(t, v["passed"]) for t, v in per_temp.items()
              if v["passed"] is not None]
    winner = sorted(scored, key=lambda x: (-x[1], x[0]))[0][0] if scored else None
    summary = {
        "eval": "AIVA-AAA-V3",
        "model": model_alias,
        "screening": [{"temperature": t, "passed": v["passed"],
                       "total": v["total"], "detail": v["detail"]}
                      for t, v in sorted(per_temp.items())],
        "winner_temperature": winner,
    }
    (out_root / "summary.json").write_text(json.dumps(summary, indent=2))
    calibrate.log(f"=== temp_sweep {label_prefix} finished: "
                  f"winner temp={winner} "
                  f"scores={ {t: v['passed'] for t, v in sorted(per_temp.items())} } ===")
    print(f"winner_temperature={winner}")
    print(f"summary: {out_root / 'summary.json'}")


if __name__ == "__main__":
    main()
