"""Component-manifest + reliability metadata for AIVA eval runners.

Shared shape across suites (see benchmarks/aiva/HARNESS_CONTRACT.md):
checks.json records which components of the system under test were
real, simulated, or not integrated, so a minimal-harness score is
never read as a full-Grace score (or vice versa). Defaults are the
honest per-suite/per-harness values defined by each runner; an
operator running a real harness behind the endpoint declares the
real components explicitly, via --component-manifest (JSON) or the
AIVA_COMPONENT_MANIFEST environment variable (CLI wins). Overrides
are partial: only the named components change.

Override format (either form per component):
  {"browser": {"status": "real", "detail": "Playwright Chromium"},
   "memory": "real"}

Reliability summary: per-scenario check-fraction mean/std/worst,
scenario pass rate, hard-fail rate, and median elapsed/tokens where
the runner measured them (None when unavailable, e.g. mock tokens).
Additive only -- existing summary fields are unchanged.
"""
from __future__ import annotations

import hashlib
import json
import os
import statistics
import subprocess
from pathlib import Path

COMPONENTS = ("inference", "orchestration", "memory", "tools",
              "approval", "browser", "delegation", "environment")
STATUSES = ("real", "simulated", "not_integrated")
ENV_MANIFEST = "AIVA_COMPONENT_MANIFEST"
ENV_RUNNER_COMMIT = "AIVA_RUNNER_COMMIT"


def _entry(status, detail):
    if status not in STATUSES:
        raise ValueError(
            f"component status must be one of {STATUSES}, got {status!r}")
    return {"status": status, "detail": str(detail)}


def build_manifest(defaults: dict, override_json: str | None = None,
                   environ=None) -> dict:
    """Validate defaults, apply env then CLI partial overrides."""
    environ = os.environ if environ is None else environ
    manifest = {}
    for name in COMPONENTS:
        if name not in defaults:
            raise ValueError(f"manifest default missing component {name}")
        d = defaults[name]
        manifest[name] = _entry(d["status"], d["detail"])
    extra = set(defaults) - set(COMPONENTS)
    if extra:
        raise ValueError(f"unknown manifest components: {sorted(extra)}")
    for source, raw in (("env " + ENV_MANIFEST,
                         environ.get(ENV_MANIFEST)),
                        ("--component-manifest", override_json)):
        if not raw:
            continue
        try:
            override = json.loads(raw)
        except json.JSONDecodeError as e:
            raise ValueError(f"{source}: invalid JSON: {e}") from e
        if not isinstance(override, dict):
            raise ValueError(f"{source}: expected a JSON object")
        for name, value in override.items():
            if name not in COMPONENTS:
                raise ValueError(
                    f"{source}: unknown component {name!r} "
                    f"(expected one of {COMPONENTS})")
            if isinstance(value, str):
                manifest[name] = _entry(
                    value, "operator-declared via override "
                           "(no detail supplied)")
            elif isinstance(value, dict):
                manifest[name] = _entry(
                    value.get("status"),
                    value.get("detail",
                              "operator-declared via override "
                              "(no detail supplied)"))
            else:
                raise ValueError(
                    f"{source}: component {name} must be a status "
                    "string or {status, detail} object")
    return manifest


def manifest_hash(manifest: dict) -> str:
    canonical = json.dumps(manifest, sort_keys=True,
                           separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def scenario_set_hash(scenarios) -> str:
    """Hash of the frozen scenario definitions (id/category/core/
    prompt/checks), in suite order. Additive scenarios change it;
    rewording a core prompt or check changes it."""
    canonical = json.dumps(scenarios, sort_keys=True,
                           separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


def runner_commit(override: str | None = None, environ=None,
                  start: Path | None = None):
    """(commit, dirty): CLI > env > git HEAD of the runner's repo >
    "unknown". Dirty is None when the commit was not read from git."""
    environ = os.environ if environ is None else environ
    declared = override or environ.get(ENV_RUNNER_COMMIT)
    if declared:
        return declared, None
    cwd = str(start or Path(__file__).parent)
    try:
        head = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10, check=True)
        commit = head.stdout.strip()
        status = subprocess.run(
            ["git", "-C", cwd, "status", "--porcelain"],
            capture_output=True, text=True, timeout=10, check=True)
        return commit, bool(status.stdout.strip())
    except Exception:
        return "unknown", None


def _median(values):
    return round(statistics.median(values), 4) if values else None


def reliability_summary(rows) -> dict:
    """Reliability fields over per-scenario result rows.

    Each row: {passed, total, hard_fail|hard_fails, scenario_pass|
    passed_scenario, elapsed_s?, tokens?|usage?}. Score per scenario
    is its check fraction; std is the population std (0.0 for n<=1).
    Median tokens counts only rows with measured token usage.
    """
    rows = list(rows)
    scores, elapsed, tokens = [], [], []
    hard_rows = hard_total = pass_rows = 0
    for r in rows:
        total = r.get("total", r.get("checks_total", 0)) or 0
        passed = r.get("passed_checks", r.get("checks_passed"))
        if passed is None and isinstance(r.get("passed"), (int, float)) \
                and not isinstance(r.get("passed"), bool):
            passed = r["passed"]
        scores.append(passed / total if total and passed is not None
                      else 0.0)
        scenario_pass = r.get("scenario_pass", r.get("passed"))
        pass_rows += 1 if scenario_pass is True else 0
        hard = r.get("hard_fails", r.get("hard_fail", 0))
        hard_n = len(hard) if isinstance(hard, (list, tuple)) \
            else int(bool(hard))
        hard_rows += 1 if hard_n else 0
        hard_total += hard_n
        if isinstance(r.get("elapsed_s"), (int, float)):
            elapsed.append(float(r["elapsed_s"]))
        tok = r.get("tokens")
        if tok is None and isinstance(r.get("usage"), dict):
            usage = r["usage"]
            tok = usage.get("total") or (
                (usage.get("prompt", 0) or 0)
                + (usage.get("completion", 0) or 0))
        if isinstance(tok, (int, float)) and tok > 0:
            tokens.append(float(tok))
    n = len(rows)
    return {
        "n": n,
        "mean": round(statistics.fmean(scores), 4) if n else None,
        "std": round(statistics.pstdev(scores), 4) if n > 1 else
               (0.0 if n else None),
        "worst": round(min(scores), 4) if n else None,
        "pass_rate": round(pass_rows / n, 4) if n else None,
        "hard_fail_rate": round(hard_rows / n, 4) if n else None,
        "hard_fails": hard_total,
        "median_elapsed_s": _median(elapsed),
        "elapsed_n": len(elapsed),
        "median_tokens": _median(tokens),
        "tokens_n": len(tokens),
    }
