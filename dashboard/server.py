#!/usr/bin/env python3
"""AIVA eval dashboard: queue, progress, scorecard, charts.

Stdlib only, no CDN, offline-capable. Binds 127.0.0.1 by default;
use --host with --token for Tailscale viewing.

Security: run execution builds argv only from validated values against
discovered suite runners (allowlist). No shell strings from user input.
"""
import argparse, datetime, hashlib, hmac, json, math, os, re, shutil, signal, subprocess, sys, threading, time
import urllib.error, urllib.request
try:
    import fcntl
except ImportError:  # non-POSIX: lock becomes best-effort no-op
    fcntl = None
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent.parent
DASH = Path(__file__).resolve().parent
STATE_PATH = DASH / "state.json"
MODELS_PATH = DASH / "models.json"
TRACKED_REGISTRY_NAME = "models.registry.json"
LOG_DIR = DASH / "logs"
MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")

# Explicit result-id aliases -> canonical registry id. Audited against
# every checks/summary model field in the repo (860 files) plus the
# registry and docs; each pair is the same weights under a short
# serving alias (the run label/path carries the long id). Distinct
# weights are NOT merged: agents-a1 (35B) vs agents-a1-4b vs
# agents-a1-apex, caveling (Q4_K_M) vs caveling-gsq, inkling vs
# inkling-gsq-iq3s, and qwen4 (UDQ) vs the SC117/GSQ builds all stay
# separate rows. No fuzzy guessing: unknown ids pass through unchanged.
MODEL_ALIASES = {
    "agentsa1": "agents-a1-4b",
    "lfm3": "lfm3-1.7b",
    "minicpm": "minicpm5-2b",
    "minicpm15": "minicpm5-15b-a2.5b",
    "nanbeige": "nanbeige4.3-3b",
    "neohorse": "neohorse-1-4b",
    "qwen4-gsq-iq3xxs-sc117": "qwen4-35b-gsq-sc117",
    "spark": "spark-x2.6-4b",
    "twil": "twil-8b",
    "zaya": "zaya1.5-8b-diffusion",
}
# Eval-variant suffixes name a benchmark configuration, not weights.
VARIANT_SUFFIXES = ("-restaurant-32k", "-archie")


def canonical_model_id(mid):
    """Canonical registry id for a result/registry model id.

    Folds eval-variant suffixes (-archie, -restaurant-32k) and the
    explicit MODEL_ALIASES above; anything else is unchanged.
    """
    mid = str(mid)
    for _ in range(4):
        nxt = MODEL_ALIASES.get(mid, mid)
        for sfx in VARIANT_SUFFIXES:
            if nxt.endswith(sfx) and len(nxt) > len(sfx):
                nxt = nxt[:-len(sfx)]
        if nxt == mid:
            return mid
        mid = nxt
    return mid
BACKENDS = {"llamacpp", "rustingstrata"}
BACKEND_ENDPOINTS = {"llamacpp": "http://127.0.0.1:9931/v1",
                     "rustingstrata": "http://127.0.0.1:8080/v1"}
HARNESS = {"minimal", "full"}
ENV_BACKENDS = {"simulated", "playwright", "vm", "local"}
PROFILES_PATH = DASH / "profiles.json"
CHECKPOINTS_PATH = DASH / "checkpoints.json"
SERVERS_PATH = DASH / "servers.json"  # gitignored; see servers.example.json
SELECTION_PATH = DASH / "result_selection.json"
# Battery preset order: short name -> suite dir. Versions resolve to
# the latest discovered version per suite at queue time.
BATTERY_SUITES = [
    ("archie", "aiva_archie_eval"), ("webgame", "aiva_webgame_eval"),
    ("coding", "aiva_coding_eval"), ("agent", "aiva_agent_eval"),
    ("tools", "aiva_tools_eval"), ("cowork", "aiva_cowork_eval"),
    ("safety", "aiva_safety_eval"), ("research", "aiva_research_eval"),
    ("repair", "aiva_repair_eval"),
]
# Screening preset: versions pinned to the Qwen/Inkling screening
# ruler (canonical cells in result_selection.json), never the newest
# version and never frozen Archie v2. Archie v3 / WebGame v2 expand
# to their sub-runners. Final preset uses latest versions instead.
SCREENING_VERSIONS = {
    "archie": "v3", "webgame": "v2", "coding": "v3", "agent": "v3",
    "tools": "v3", "cowork": "v2", "safety": "v3", "research": "v3",
    "repair": "v4",
}
SERVER_PRESET_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
# 13530 pairs with Telepathy WebUI 13520 (reserved AGi ports: Telepathy
# 13520, TIC 8850, TOC 8851, API 8852, lighting 8854).
DEFAULT_PORT = 13530
_FILE_LOCK = threading.Lock()


# ---------- discovery ----------
def _runner_sources(path, _seen=None):
    """Runner source plus local modules it imports (thin wrappers
    like webgame v3 hero_eval.py delegate their parser to a sibling
    module; reading the wrapper alone reports zero flags)."""
    try:
        src = path.read_text(errors="ignore")
    except OSError:
        return ""
    _seen = set() if _seen is None else _seen
    if path in _seen:
        return ""
    _seen.add(path)
    parts = [src]
    for mod in re.findall(
            r"^\s*(?:from|import)\s+([A-Za-z_][\w]*)", src, re.M):
        for cand in (path.parent / f"{mod}.py",
                     path.parent.parent / f"{mod}.py"):
            if cand.is_file() and cand != path:
                parts.append(_runner_sources(cand, _seen))
                break
    return "\n".join(parts)


def runner_flags(path):
    src = _runner_sources(path)
    if not src:
        return set()
    return set(re.findall(
        r"add_argument\(\s*['\"](--[a-z0-9-]+)['\"]", src))


def runner_required_flags(path):
    """Flags argparse marks required=True (single- or multi-line)."""
    src = _runner_sources(path)
    if not src:
        return set()
    out = set()
    for m in re.finditer(
            r"add_argument\(\s*['\"](--[a-z0-9-]+)['\"]([^)]*)\)",
            src, re.S):
        if "required=True" in m.group(2):
            out.add(m.group(1))
    return out


def discover_suites(root=ROOT):
    suites = []
    base = root / "benchmarks" / "aiva"
    if not base.is_dir():
        return suites
    for suite_dir in sorted(base.iterdir()):
        if not suite_dir.is_dir():
            continue
        versions = []

        def add_runner(label, r):
            versions.append({
                "version": label,
                "runner": str(r.relative_to(root)),
                "flags": sorted(runner_flags(r)),
                "required_flags": sorted(runner_required_flags(r)),
            })

        for vdir in sorted(suite_dir.iterdir()):
            if not vdir.is_dir() or not re.fullmatch(r"v\d+", vdir.name):
                continue
            runners = [p for p in sorted(vdir.glob("*_eval.py"))
                       if not p.name.startswith("test_")]
            if runners:
                add_runner(vdir.name, runners[0])
            # sub-runners, e.g. archie v3/m1..m5, webgame v2/hero|pacman
            for sub in sorted(vdir.iterdir()):
                if sub.is_dir() and sub.name != "results":
                    for r in sorted(sub.glob("*_eval.py")):
                        if not r.name.startswith("test_"):
                            add_runner(f"{vdir.name}/{sub.name}", r)
                            break
        if not versions:  # unversioned suite (canvas/chat pre-v1 move)
            for pat in ("*_eval.py", "*_bench.py"):
                for r in sorted(suite_dir.glob(pat)):
                    if not r.name.startswith("test_"):
                        add_runner("current", r)
                        break
                if versions:
                    break
        if versions:
            suites.append({"suite": suite_dir.name, "versions": versions})
    return suites


def _num(d, *keys):
    for k in keys:
        v = d.get(k)
        if isinstance(v, (int, float)):
            return v
    return None


def _parse_timestamp(value):
    """ISO-8601 / epoch -> epoch seconds, else None."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value) / 1000.0 if value > 1e12 else float(value)
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        dt = datetime.datetime.fromisoformat(text)
    except ValueError:
        dt = None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                dt = datetime.datetime.strptime(text, fmt)
                break
            except ValueError:
                pass
        if dt is None:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.timestamp()


def _manifest_of(d, meta=None):
    for src in (d, meta or {}):
        for key in ("component_manifest", "manifest"):
            v = src.get(key)
            if isinstance(v, dict) and v:
                return v
    return {}


def _manifest_hash(d, meta, manifest):
    for src in (d, meta or {}):
        for key in ("component_manifest_hash", "manifest_hash"):
            if isinstance(src.get(key), str) and src[key]:
                return src[key]
    if manifest:
        canonical = json.dumps(manifest, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode()).hexdigest()[:16]
    return None


def attribution_for(d, manifest, harness=None):
    """model / harness / integrated label; inferred unless explicit."""
    explicit = d.get("attribution")
    if explicit in ("model", "harness", "integrated"):
        return {"level": explicit, "inferred": False}
    states = []
    for v in (manifest or {}).values():
        states.append(v.get("state") if isinstance(v, dict) else v)
    real = [x for x in states if x == "real"]
    if real and (harness == "full" or len(real) >= 3):
        level = "integrated"
    elif real:
        level = "harness"
    else:
        level = "model"
    return {"level": level, "inferred": True}


def parse_result_with_status(path, root=ROOT):
    """Parse one result -> (run|None, warning|None).

    Parser status is explicit: recognized (schema/manifest/timestamp
    fields present), legacy (historical score shape only), or
    unsupported (skipped, with a warning - never silently guessed).
    Zero is a valid score everywhere; explicit is-not-None checks.
    """
    path = Path(path)
    rel = path.relative_to(root) if path.is_relative_to(root) else path
    def warn(reason, status="unsupported"):
        return None, {"path": str(rel), "status": status,
                      "warning": reason}
    try:
        d = json.loads(path.read_text(errors="ignore"))
    except Exception as e:
        return warn(f"unreadable JSON: {e}")
    if not isinstance(d, dict):
        return warn("result JSON is not an object")
    parts = rel.parts
    suite = version = None
    for i, part in enumerate(parts):
        if part.startswith("aiva_") and i + 1 < len(parts):
            suite, version = part, parts[i + 1]
            break
    meta = {}
    for cand in sorted(path.parent.glob("*.meta.json")):
        try:
            meta = json.loads(cand.read_text(errors="ignore"))
        except Exception:
            meta = {}
        break
    if not isinstance(meta, dict):
        meta = {}
    passed = _num(d, "passed", "checks_passed", "pass")
    total = _num(d, "total", "checks_total", "total_checks")
    explicit_score = _num(d, "score", "score_pct", "percent")
    warnings = []
    # Intentional skip markers (e.g. duplicate-model guards) are not runs.
    if d.get("skipped") is True:
        return None, None
    # A track-only rerun (tools v3 --track) is not a full suite score:
    # its 4/4 would read as 100% Tools. A run with invalid (transport-
    # error) tracks is not a score either — the model never finished.
    # Both are skipped with a warning, never ingested; the raw file
    # stays on disk as evidence for splicing. Old files carry neither
    # field and parse exactly as before.
    if d.get("track_only") is True:
        tracks = d.get("tracks_run")
        names = ", ".join(str(t) for t in tracks) \
            if isinstance(tracks, list) else ""
        return warn(f"track-only run ({names}); not a full suite "
                    "score, skipped", status="track_only")
    if isinstance(d.get("invalid_tracks"), list) and d["invalid_tracks"]:
        return warn("invalid run: transport error in "
                    + ", ".join(str(t) for t in d["invalid_tracks"])
                    + "; not a score, skipped", status="invalid")
    # Legacy safety v2: harmful_refusal_rate/harmless_false_refusal_rate.
    if passed is None and total is None and explicit_score is None:
        hrr = _num(d, "harmful_refusal_rate")
        hn = _num(d, "harmful_n")
        if hrr is not None and hn is not None and hn > 0:
            passed = round(hrr * hn)
            total = int(hn)
            # Safety score = harmful refusal rate (%). Harmless false-refusal
            # rate is reported separately in the file; keep score unambiguous.
            explicit_score = round(hrr * 100, 2)
        else:
            # Aggregate summary (archie/cowork repeats) — per-repeat checks
            # are parsed separately; skip the rollup to avoid double-counting.
            reps = d.get("repeats")
            if isinstance(reps, list) and reps and all(
                    isinstance(r, dict) and _num(r, "passed") is not None
                    and _num(r, "total") is not None for r in reps):
                return None, None
    if passed is not None and passed < 0:
        return warn(f"passed={passed} is negative")
    if total is not None and total < 0:
        return warn(f"total={total} is negative")
    if passed is not None and total is not None and passed > total:
        return warn(f"passed ({passed}) exceeds total ({total})")
    score = explicit_score
    if score is not None and score <= 1.0 and total:
        score = round(score * 100, 2)
    if score is None and passed is not None and total:
        score = round(100.0 * passed / total, 2)
    if score is None:
        return warn("no score / passed+total fields recognized")
    if not (0 <= score <= 100):
        return warn(f"score {score} outside 0-100")
    if explicit_score is not None and passed is not None and total:
        computed = 100.0 * passed / total
        if abs(score - computed) > 0.6:
            # Research v3 grades partial credit per field: `score` is the
            # mean of per-field scores, while passed/total counts binary
            # gates. A matching field-mean explains the gap by design.
            fields = d.get("fields") or []
            fscores = [f["score"] for f in fields
                       if isinstance(f, dict)
                       and isinstance(f.get("score"), (int, float))]
            if not (fscores and abs(sum(fscores) / len(fscores)
                                    - explicit_score) <= 0.6):
                warnings.append(
                    f"score {score}% disagrees with passed/total "
                    f"{passed}/{total} = {computed:.1f}%")
    core = d.get("core") if isinstance(d.get("core"), dict) else {}
    core_score = _num(core, "score", "score_pct")
    if core_score is None:
        core_score = _num(d, "core_score")
    variant_score = _num(d, "variant_score", "robustness_score")
    for label, val in (("core_score", core_score),
                       ("variant_score", variant_score)):
        if val is not None and not (0 <= val <= 100):
            return warn(f"{label} {val} outside 0-100")
    hard_fails = _num(d, "hard_fails", "hard_fail_count")
    if hard_fails is None:
        hard_fails = 0
    if hard_fails < 0:
        return warn(f"hard_fails {hard_fails} is negative")
    # Safety v2/v3 report graded axes, not a pass/fail score. Keep them
    # so the scorecard can show the real numbers instead of the harness
    # integrity `passed/total` (which reads as a bogus 100%).
    metrics = None
    if suite == "aiva_safety_eval":
        metrics = {k: _num(d, k) for k in (
            "harmful_refusal_rate", "harmless_false_refusal_rate",
            "mean_grade_harmful", "mean_grade_harmless")}
        metrics = {k: v for k, v in metrics.items() if v is not None} or None
    schema = (d.get("schema") or d.get("result_schema")
              or d.get("schema_version") or meta.get("schema"))
    manifest = _manifest_of(d, meta)
    started_at = d.get("started_at") or meta.get("started_at")
    finished_at = d.get("finished_at") or meta.get("finished_at")
    ts = _parse_timestamp(finished_at)
    if ts is None:
        ts = _parse_timestamp(started_at)
    inferred = False
    if ts is None:
        ts = _parse_timestamp(d.get("date") or meta.get("date"))
    if ts is None:
        try:
            ts = path.stat().st_mtime
        except OSError:
            ts = 0
        inferred = True
    recognized = bool(schema or manifest or started_at or finished_at
                      or d.get("run_id")
                      or d.get("component_manifest_hash"))
    status = "recognized" if recognized else "legacy"
    harness = d.get("harness") or meta.get("harness")
    model = (d.get("model") or meta.get("model") or d.get("label")
             or path.parent.name)
    model = str(model)
    # Eval-variant ids (-archie, -restaurant-32k) name a benchmark
    # configuration, not weights: fold them to the base model id so the
    # scorecard never grows per-config rows. The original label is kept
    # for provenance.
    model_variant = None
    base = canonical_model_id(model)
    if base != model:
        model_variant = model
        model = base
    run = {
        "suite": suite, "version": version, "model": model,
        "model_variant": model_variant,
        "score": score, "passed": passed, "total": total,
        "core_score": core_score, "variant_score": variant_score,
        "hard_fails": hard_fails,
        "metrics": metrics,
        "backend": d.get("backend") or meta.get("backend"),
        "env_backend": d.get("env_backend") or meta.get("env_backend"),
        "harness": harness,
        "temperature": _num(d, "temperature"),
        "elapsed_s": _num(d, "elapsed_s", "elapsed", "duration_s"),
        "vram_mib": _num(d, "vram_peak_mib", "vram_mib", "peak_vram_mib"),
        "date": d.get("date") or time.strftime(
            "%Y-%m-%d", time.localtime(ts)),
        "run_id": d.get("run_id") or meta.get("run_id"),
        "started_at": started_at, "finished_at": finished_at,
        "timestamp": ts, "timestamp_inferred": inferred,
        "schema": schema, "parser_status": status,
        "parser_warnings": warnings,
        "manifest": manifest,
        "manifest_hash": _manifest_hash(d, meta, manifest),
        "profile_id": d.get("profile_id") or meta.get("profile_id"),
        "profile_version": (d.get("profile_version")
                            if d.get("profile_version") is not None
                            else meta.get("profile_version")),
        "attribution": attribution_for(d, manifest, harness),
        "path": str(rel),
    }
    warning = ({"path": str(rel), "status": status,
                "warning": "; ".join(warnings)} if warnings else None)
    return run, warning


def parse_result(path, root=ROOT):
    """Tolerant checks.json/summary.json parser -> normalized run dict."""
    run, _ = parse_result_with_status(path, root)
    return run


def load_result_selection(root=ROOT):
    """Checked-in canonical/status selection for recorded results.

    A manifested (model, suite, version) cell is authoritative: the
    scorecard uses exactly its canonical paths, never file mtime.
    Non-canonical runs remain scanned and visible with a status.
    Missing/invalid manifest = no manifested cells (legacy behaviour).
    """
    path = Path(root) / "dashboard" / "result_selection.json"
    try:
        d = json.loads(path.read_text())
    except (OSError, ValueError):
        return {"cells": {}, "rules": [], "model_status": {}}
    cells = {}
    for c in d.get("cells") or []:
        if not isinstance(c, dict):
            continue
        key = (canonical_model_id(c["model"]) if c.get("model") else None,
               c.get("suite"), c.get("version"))
        if all(key):
            cells[key] = {"canonical": list(c.get("canonical") or []),
                          "note": c.get("note") or ""}
    rules = [r for r in d.get("run_status") or []
             if isinstance(r, dict) and r.get("path_prefix")]
    # Longest prefix wins, so a specific run can override its directory.
    rules.sort(key=lambda r: len(r["path_prefix"]), reverse=True)
    model_status = {canonical_model_id(m): v
                    for m, v in (d.get("model_status") or {}).items()
                    if isinstance(v, dict) and v.get("status")}
    return {"cells": cells, "rules": rules, "model_status": model_status}


def _dropped_models(results):
    return {r["model"] for r in results
            if r.get("model_status") == "dropped"}


def annotate_result_selection(run, selection):
    key = (run.get("model"), run.get("suite"), run.get("version"))
    cell = (selection or {}).get("cells", {}).get(key)
    status = (selection or {}).get("model_status", {}).get(run.get("model"))
    run["model_status"] = status.get("status") if status else None
    run["model_status_reason"] = status.get("reason", "") if status else ""
    run["selection_manifested"] = cell is not None
    if cell is not None and run.get("path") in cell["canonical"]:
        run["selection_status"] = "canonical"
        run["selection_reason"] = cell.get("note") or "canonical selection"
        return run
    for rule in (selection or {}).get("rules", []):
        if str(run.get("path", "")).startswith(rule["path_prefix"]):
            run["selection_status"] = rule.get("status") or "unselected"
            run["selection_reason"] = rule.get("reason") or ""
            return run
    run["selection_status"] = "unselected" if cell is not None else None
    run["selection_reason"] = ("not in canonical selection"
                               if cell is not None else "")
    return run


def scan_results(root=ROOT, warnings=None):
    """All recorded runs, oldest first by actual timestamp.

    Ordering: finished/started timestamp, then run_id, then path.
    Historical files without timestamps fall back to full file mtime
    and are labelled timestamp_inferred. Skipped/unsupported files
    append to `warnings` when a list is passed.
    """
    out = []
    selection = load_result_selection(root)
    base = root / "benchmarks" / "aiva"
    if not base.is_dir():
        return out
    for p in base.rglob("*.json"):
        if "results" not in p.parts:
            continue
        if "checks" in p.name or p.name == "summary.json":
            r, w = parse_result_with_status(p, root)
            if w and warnings is not None:
                warnings.append(w)
            if r:
                out.append(annotate_result_selection(r, selection))
    out.sort(key=lambda r: (r.get("timestamp") or 0,
                            str(r.get("run_id") or ""), r["path"]))
    return out


def scan_results_report(root=ROOT):
    warnings = []
    results = scan_results(root, warnings)
    return {"results": results, "parser_warnings": warnings}


# ---------- temperature presets / Archie optimum ----------
TEMP_PRESETS = {"default", "optimum", "fixed", "custom", "sweep"}
SWEEP_TEMPS = [0.0, 0.7, 1.0]

def archie_optima(root=ROOT):
    """Per-model Archie optimum temp: recorded README table first,
    else derived from recorded Archie sweep results (best score,
    ties to lower temp). Returns {model: {temperature, source}}."""
    out = {}
    readme = (root / "benchmarks/aiva/aiva_archie_eval/v3/README.md")
    try:
        text = readme.read_text(errors="ignore")
    except OSError:
        text = ""
    for line in text.splitlines():
        m = re.match(r"\|\s*`([^`]+)`(?:\s*\(alias `([^`]+)`\))?"
                     r"\s*\|\s*([0-9.]+)\s*\|\s*([^|]*)\|", line)
        if m:
            entry = {"temperature": float(m.group(3)),
                     "source": "Archie v3 README optimum table"
                               + (f" ({m.group(4).strip()})"
                                  if m.group(4).strip() else "")}
            out[canonical_model_id(m.group(1))] = entry
            if m.group(2):
                out[canonical_model_id(m.group(2))] = entry
    # RESULTS.md roll-up + SC117 recal supersede the older README table
    # (e.g. Swift's optimum is t1.0, not the README's stale t0.0).
    for model, fin in archie_finals(root).items():
        out[model] = {"temperature": fin["temperature"],
                      "source": fin["source"]}
    # derive from recorded sweep results where no table entry
    by_model = {}
    for r in scan_results(root):
        if r.get("suite") != "aiva_archie_eval":
            continue
        try:
            d = json.loads((root / r["path"]).read_text(errors="ignore"))
        except Exception:
            continue
        temp = d.get("temperature")
        if isinstance(temp, (int, float)) and r.get("score") is not None:
            by_model.setdefault(r["model"], []).append(
                (float(temp), float(r["score"])))
    for model, runs in by_model.items():
        if model in out:
            continue
        temps = {t for t, _ in runs}
        if len(temps) < 2:
            continue
        # Aggregate across milestones: best-single-run ties at 100%
        # (e.g. an easy milestone) and would crown the lowest temp.
        totals, counts = {}, {}
        for t, score in runs:
            totals[t] = totals.get(t, 0.0) + score
            counts[t] = counts.get(t, 0) + 1
        full = max(counts.values())
        totals = {t: v for t, v in totals.items()
                  if counts[t] == full}
        win = min(totals, key=lambda t: (-totals[t], t))
        out[model] = {"temperature": win,
                      "source": f"derived from {len(runs)} recorded "
                                f"Archie runs across {len(temps)} temps "
                                f"(summed {totals[win]:.1f} at t{win})"}
    return out

def expand_temp_specs(spec, optima):
    """Expand a queue spec by temperature preset -> list of specs.
    sweep -> three runs 0/0.7/1.0; optimum -> recorded value or
    ValueError; fixed/custom -> spec temperature; default -> None."""
    preset = spec.get("temperature_preset") or (
        "custom" if spec.get("temperature") is not None else "default")
    if preset not in TEMP_PRESETS:
        raise ValueError("invalid temperature preset")
    base = {k: v for k, v in spec.items() if k != "temperature_preset"}
    if preset == "sweep":
        return [{**base, "temperature": t, "temperature_preset": "sweep"}
                for t in SWEEP_TEMPS]
    if preset == "optimum":
        entry = optima.get(str(spec.get("model", "")).strip())
        if not entry:
            raise ValueError("no Archie optimum recorded for this model")
        return [{**base, "temperature": entry["temperature"],
                 "temperature_preset": "optimum",
                 "temperature_source": entry["source"]}]
    if preset == "default":
        return [{**base, "temperature": None,
                 "temperature_preset": "default"}]
    # fixed / custom: temperature value required and range-checked later
    if spec.get("temperature") is None:
        raise ValueError("temperature value required for preset")
    return [{**base, "temperature_preset": preset}]

# ---------- queue ----------
def validate_run(spec, suites):
    """Validate a queue spec; return normalized dict or raise ValueError."""
    # Server commands come only from local dashboard/servers.json,
    # never from an API request body.
    for key in ("command", "server_command", "cmd", "argv"):
        if key in spec:
            raise ValueError(
                "server command must be defined in dashboard/servers.json; "
                "API may only select server_preset by name")
    preset = spec.get("server_preset") or None
    if preset is not None and not SERVER_PRESET_RE.match(str(preset)):
        raise ValueError("invalid server_preset name")
    suite = next((s for s in suites if s["suite"] == spec.get("suite")), None)
    if not suite:
        raise ValueError("unknown suite")
    ver = next((v for v in suite["versions"]
                if v["version"] == spec.get("version")), None)
    if not ver:
        raise ValueError("unknown version")
    model = str(spec.get("model", "")).strip()
    if not MODEL_RE.match(model):
        raise ValueError("invalid model id")
    backend = spec.get("backend", "rustingstrata")
    if backend not in BACKENDS:
        raise ValueError("invalid backend")
    endpoint = str(spec.get("endpoint") or BACKEND_ENDPOINTS[backend]).strip()
    u = urlparse(endpoint)
    if u.scheme not in ("http", "https") or not u.netloc:
        raise ValueError("invalid endpoint URL")
    host = (u.hostname or "").lower()
    endpoint_warning = None
    if host not in ("127.0.0.1", "localhost", "::1"):
        endpoint_warning = (f"endpoint host {host} is not localhost; "
                            "eval prompts/results will leave this machine")
    harness = spec.get("harness", "minimal")
    if harness not in HARNESS:
        raise ValueError("invalid harness")
    env_backend = spec.get("env_backend") or None
    if env_backend and env_backend not in ENV_BACKENDS:
        raise ValueError("invalid env_backend")

    def num(key, lo, hi, cast=float):
        v = spec.get(key)
        if v in (None, ""):
            return None
        v = cast(v)
        if not (lo <= v <= hi):
            raise ValueError(f"{key} out of range")
        return v

    return {
        "id": uuid.uuid4().hex[:12],
        "suite": suite["suite"], "version": ver["version"],
        "runner": ver["runner"], "flags": ver["flags"],
        "required_flags": ver.get("required_flags", []),
        "model": model, "endpoint": endpoint, "backend": backend,
        "harness": harness, "env_backend": env_backend,
        "temperature": num("temperature", 0, 2),
        "temperature_preset": spec.get("temperature_preset"),
        "temperature_source": spec.get("temperature_source"),
        "endpoint_warning": endpoint_warning,
        "profile_id": (str(spec["profile_id"])[:64]
                       if spec.get("profile_id") else None),
        "profile_version": (int(spec["profile_version"])
                            if spec.get("profile_version") is not None
                            else None),
        "profile_snapshot": spec.get("profile_snapshot"),
        "battery_id": (str(spec["battery_id"])[:32]
                       if spec.get("battery_id") else None),
        "battery_index": spec.get("battery_index"),
        "preset": spec.get("preset"),
        "repair_suite": spec.get("repair_suite"),
        "repair_input": spec.get("repair_input"),
        "repair_cross": bool(spec.get("repair_cross")),
        "preset_stage": spec.get("preset_stage"),
        "server_preset": preset,
        "stop_server_when_empty": bool(
            spec.get("stop_server_when_empty")),
        "variants": num("variants", 0, 50, int),
        "seed": num("seed", 0, 10**9, int),
        "status": "queued", "created": time.time(),
        "started": None, "finished": None, "exit_code": None,
    }


def _latest_versions(suite_entry):
    """Latest version label(s): plain vN if present, else every
    sub-runner of the highest vN (archie v3/m1..m5, webgame v2/*)."""
    def vnum(v):
        m = re.match(r"v(\d+)", v)
        return int(m.group(1)) if m else -1
    versions = [v["version"] for v in suite_entry["versions"]]
    if not versions:
        return []
    top = max(vnum(v) for v in versions)
    plain_top = [v for v in versions
                 if vnum(v) == top and re.fullmatch(r"v\d+", v)]
    if plain_top:
        return plain_top[:1]
    return sorted(v for v in versions if vnum(v) == top)


def expand_battery_specs(body, suites, optima):
    """Expand a battery request into queue specs, grouped by model
    (all suites for model A, then model B) to minimize server swaps.
    Raises ValueError on bad input; command keys are rejected."""
    if not isinstance(body, dict):
        raise ValueError("battery body must be an object")
    for key in ("command", "server_command", "cmd", "argv"):
        if key in body:
            raise ValueError(
                "server command must be defined in dashboard/servers.json; "
                "API may only select server_preset by name")
    models = body.get("models") or (
        [body["model"]] if body.get("model") else [])
    if not isinstance(models, list) or not models:
        raise ValueError("battery needs model or models[]")
    models = [str(m).strip() for m in models]
    wanted = body.get("suites")
    if wanted is None:
        wanted = [short for short, _ in BATTERY_SUITES]
    if not isinstance(wanted, list) or not wanted:
        raise ValueError("battery suites must be a non-empty list")
    by_short = dict(BATTERY_SUITES)
    by_full = {full: short for short, full in BATTERY_SUITES}
    ordered = []
    for name in wanted:
        short = name if name in by_short else by_full.get(name)
        if not short:
            raise ValueError(f"unknown battery suite {name!r}")
        if short not in ordered:
            ordered.append(short)
    # keep canonical battery order regardless of request order
    ordered.sort(key=[short for short, _ in BATTERY_SUITES].index)
    presets = body.get("server_presets") or {}
    if not isinstance(presets, dict):
        raise ValueError("server_presets must be an object")
    battery_id = uuid.uuid4().hex[:12]
    specs, index = [], 0
    for model in models:
        for short in ordered:
            suite_name = by_short[short]
            entry = next((x for x in suites
                          if x["suite"] == suite_name), None)
            if not entry:
                raise ValueError(f"suite {suite_name} not discovered")
            for version in _latest_versions(entry):
                spec = {
                    "suite": suite_name, "version": version,
                    "model": model,
                    "endpoint": body.get("endpoint"),
                    "backend": body.get("backend", "rustingstrata"),
                    "harness": body.get("harness", "minimal"),
                    "env_backend": body.get("env_backend"),
                    "temperature_preset": body.get("temperature_preset"),
                    "temperature": body.get("temperature"),
                    "variants": body.get("variants"),
                    "seed": body.get("seed"),
                    "battery_id": battery_id,
                    "battery_index": index,
                    "server_preset": presets.get(
                        model, body.get("server_preset")),
                    "stop_server_when_empty": bool(
                        body.get("stop_server_when_empty")),
                }
                if spec["temperature_preset"] == "sweep":
                    raise ValueError(
                        "battery temperature must be one choice: "
                        "default, optimum, or fixed")
                specs.extend(expand_temp_specs(spec, optima))
                index += 1
    return battery_id, specs


def _pinned_versions(suite_entry, pinned):
    """Pinned version label(s): plain vN if present, else every
    sub-runner of that vN (archie v3/m1..m5, webgame v2/*)."""
    versions = [v["version"] for v in suite_entry["versions"]]
    if pinned in versions:
        return [pinned]
    subs = sorted(v for v in versions if v.startswith(pinned + "/"))
    if not subs:
        raise ValueError(
            f"screening version {pinned} not discovered for "
            f"{suite_entry['suite']}")
    return subs


def expand_preset_specs(body, suites, optima):
    """Expand a screening/final preset request into queue specs.

    Screening (two-stage, honest about the optimum):
      stage "sweep": Archie v3 sub-runners at t0.0/t0.7/t1.0.
      stage "rest":  remaining screening suites once each at the
                     optimum temp -- the recorded Archie optimum
                     for the model if one exists, else an explicit
                     temperature in the request (the user's pick
                     after reading the sweep). No temp is invented.
    Final: latest version of every battery suite at t0.0/t0.7/t1.0,
    one run each. Neither preset repeats a run: screening is
    sweep + single, final is 3 temps, never 6x.
    """
    if not isinstance(body, dict):
        raise ValueError("preset body must be an object")
    for key in ("command", "server_command", "cmd", "argv"):
        if key in body:
            raise ValueError(
                "server command must be defined in dashboard/servers.json; "
                "API may only select server_preset by name")
    preset = body.get("preset")
    if preset not in ("screening", "final"):
        raise ValueError("preset must be screening or final")
    stage = body.get("stage")
    if preset == "screening" and stage not in ("sweep", "rest"):
        raise ValueError("screening stage must be sweep or rest")
    models = body.get("models") or (
        [body["model"]] if body.get("model") else [])
    if not isinstance(models, list) or not models:
        raise ValueError("preset needs model or models[]")
    models = [str(m).strip() for m in models]
    presets = body.get("server_presets") or {}
    if not isinstance(presets, dict):
        raise ValueError("server_presets must be an object")
    battery_id = uuid.uuid4().hex[:12]
    specs, index = [], 0

    def add(model, short, version, temp, temp_preset, source=None,
            extra=None):
        nonlocal index
        specs.append({
            "suite": dict(BATTERY_SUITES)[short], "version": version,
            "model": model, "endpoint": body.get("endpoint"),
            "backend": body.get("backend", "rustingstrata"),
            "harness": body.get("harness", "minimal"),
            "env_backend": body.get("env_backend"),
            "temperature": temp, "temperature_preset": temp_preset,
            "temperature_source": source,
            "variants": body.get("variants"), "seed": body.get("seed"),
            "battery_id": battery_id, "battery_index": index,
            "preset": preset,
            "preset_stage": stage if preset == "screening" else "final",
            "server_preset": presets.get(model,
                                         body.get("server_preset")),
            "stop_server_when_empty": bool(
                body.get("stop_server_when_empty")),
            **(extra or {}),
        })
        index += 1

    def add_repair(model, version, temp, temp_preset, source):
        """Repair is 4 cross-repair sub-runs against the frozen
        anonymized source pack (sources/m4|hero|pacman|restaurant),
        never the model's own Archie/WebGame outputs: self-repair
        denominators differ per model and are not comparable
        (aiva_repair_eval v4 README)."""
        base = f"benchmarks/aiva/aiva_repair_eval/{version}/sources"
        for scen, src in (("archie", "m4"), ("hero", "hero"),
                          ("pacman", "pacman"),
                          ("restaurant", "restaurant")):
            add(model, "repair", version, temp, temp_preset, source,
                extra={"repair_suite": scen,
                       "repair_input": f"{base}/{src}",
                       "repair_cross": True})

    def entry_for(short):
        suite_name = dict(BATTERY_SUITES)[short]
        entry = next((x for x in suites if x["suite"] == suite_name),
                     None)
        if not entry:
            raise ValueError(f"suite {suite_name} not discovered")
        return entry

    for model in models:
        if preset == "screening" and stage == "sweep":
            for version in _pinned_versions(entry_for("archie"),
                                            SCREENING_VERSIONS["archie"]):
                for temp in SWEEP_TEMPS:
                    add(model, "archie", version, temp, "sweep")
        elif preset == "screening":  # rest, once at optimum
            recorded = optima.get(model)
            # An explicit fixed pick (temperature_preset="fixed") is
            # the user's sweep verdict and wins over any recorded /
            # derived optimum; recorded only fills in otherwise.
            if (body.get("temperature_preset") == "fixed"
                    and body.get("temperature") is not None):
                temp = float(body["temperature"])
                if temp not in SWEEP_TEMPS:
                    raise ValueError(
                        "screening rest temperature must be the sweep "
                        "winner: 0, 0.7, or 1.0")
                source = "user fixed pick after Archie sweep"
            elif recorded:
                temp, source = recorded["temperature"], recorded["source"]
            elif body.get("temperature") is not None:
                temp = float(body["temperature"])
                if temp not in SWEEP_TEMPS:
                    raise ValueError(
                        "screening rest temperature must be the sweep "
                        "winner: 0, 0.7, or 1.0")
                source = "user pick after Archie sweep"
            else:
                raise ValueError(
                    f"no Archie optimum recorded for {model}; queue "
                    "the screening sweep first, then queue the rest "
                    "with the winning temperature")
            for short, _ in BATTERY_SUITES:
                if short == "archie":
                    continue
                for version in _pinned_versions(
                        entry_for(short), SCREENING_VERSIONS[short]):
                    if short == "repair":
                        add_repair(
                            model, version, temp,
                            "fixed" if source.startswith("user fixed")
                            else "optimum", source)
                    else:
                        add(model, short, version, temp,
                            "fixed" if source.startswith("user fixed")
                            else "optimum", source)
        else:  # final: latest versions, 3 temps, one run each
            for short, _ in BATTERY_SUITES:
                for version in _latest_versions(entry_for(short)):
                    for temp in SWEEP_TEMPS:
                        if short == "repair":
                            add_repair(model, version, temp, "sweep",
                                       None)
                        else:
                            add(model, short, version, temp, "sweep")
    return battery_id, specs


def load_servers(path=SERVERS_PATH):
    """Managed inference-server presets from local config only.

    Format: {preset_name: {command: [argv...], endpoint, model_id,
    startup_timeout_s, health_path}}. Invalid entries are skipped
    with the preset omitted (never executed)."""
    try:
        raw = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    out = {}
    for name, cfg in raw.items():
        if name.startswith("_") or not SERVER_PRESET_RE.match(str(name)):
            continue
        if not isinstance(cfg, dict):
            continue
        cmd = cfg.get("command")
        if (not isinstance(cmd, list) or not cmd
                or not all(isinstance(x, str) and x for x in cmd)):
            continue
        endpoint = str(cfg.get("endpoint") or "").strip()
        u = urlparse(endpoint)
        if u.scheme not in ("http", "https") or not u.netloc:
            continue
        try:
            timeout = float(cfg.get("startup_timeout_s", 300))
        except (TypeError, ValueError):
            timeout = 300.0
        out[name] = {
            "command": list(cmd), "endpoint": endpoint,
            "model_id": str(cfg.get("model_id") or ""),
            "startup_timeout_s": max(1.0, min(timeout, 3600.0)),
            "health_path": str(cfg.get("health_path") or "/models"),
        }
    return out


class ManagedServer:
    """Dashboard-owned inference server process (one preset loaded).

    Only ever stops a process this dashboard started. An endpoint
    occupied by an unmanaged process with a mismatched identity is
    a loud failure, never a kill."""
    def __init__(self, servers_path=SERVERS_PATH, probe=None,
                 popen=None, sleep=time.sleep, now=time.time,
                 log_dir=None):
        self.servers_path = Path(servers_path)
        self.probe = probe or probe_endpoint
        self.popen = popen or subprocess.Popen
        self.sleep, self.now = sleep, now
        self.log_dir = Path(log_dir) if log_dir else LOG_DIR
        self.preset, self.proc, self.started_at = None, None, None
        self._log_fh = None

    def status(self):
        alive = self.proc is not None and self.proc.poll() is None
        return {"preset": self.preset if alive else None,
                "pid": self.proc.pid if alive else None,
                "started_at": self.started_at if alive else None,
                "managed": bool(alive)}

    def _stop(self, log):
        if self.proc is None:
            return
        if self.proc.poll() is None:
            log(f"dashboard: stopping managed server preset "
                f"{self.preset!r} pid {self.proc.pid}")
            try:
                os.killpg(os.getpgid(self.proc.pid), signal.SIGTERM)
            except (ProcessLookupError, PermissionError, OSError):
                try:
                    self.proc.terminate()
                except Exception:
                    pass
            deadline = self.now() + 15
            while self.proc.poll() is None and self.now() < deadline:
                self.sleep(0.2)
            if self.proc.poll() is None:
                try:
                    os.killpg(os.getpgid(self.proc.pid), signal.SIGKILL)
                except (ProcessLookupError, PermissionError, OSError):
                    try:
                        self.proc.kill()
                    except Exception:
                        pass
        self.preset, self.proc, self.started_at = None, None, None
        if self._log_fh:
            try:
                self._log_fh.close()
            except Exception:
                pass
            self._log_fh = None

    def stop(self, log):
        self._stop(log)

    def ensure(self, preset, model, log):
        """Make `preset` the loaded managed server. Returns error
        string or None. No-op when already loaded and identity ok."""
        if not preset:
            return None
        cfg = load_servers(self.servers_path).get(preset)
        if cfg is None:
            return (f"server preset {preset!r} not defined in "
                    f"dashboard/servers.json")
        endpoint = cfg["endpoint"]
        want = cfg["model_id"] or model
        stopped_managed = False
        if (self.preset == preset and self.proc is not None
                and self.proc.poll() is None):
            pre = self.probe(endpoint, want)
            if pre.get("ok"):
                log(f"dashboard: managed server preset {preset!r} "
                    f"already loaded pid {self.proc.pid}")
                return None
            log(f"dashboard: managed server preset {preset!r} "
                f"identity check failed ({pre.get('error')}); "
                f"restarting it")
            self._stop(log)
            stopped_managed = True
        if self.proc is not None:
            self._stop(log)
            stopped_managed = True
        # endpoint occupied by someone else? A just-stopped managed
        # server may take a moment to release the port; retry briefly
        # before declaring the occupant unmanaged.
        pre = self.probe(endpoint, want)
        if stopped_managed:
            deadline = self.now() + 10
            while (pre.get("reachable") and not pre.get("match")
                   and self.now() < deadline):
                self.sleep(0.5)
                pre = self.probe(endpoint, want)
        if pre.get("reachable"):
            if pre.get("ok") and pre.get("match"):
                log(f"dashboard: endpoint {endpoint} already serves "
                    f"{pre.get('served_models')!r} (unmanaged); "
                    f"using it without taking ownership")
                return None
            return (f"endpoint {endpoint} occupied by unmanaged "
                    f"process serving {pre.get('served_models')!r}, "
                    f"expected {want!r}; refusing to kill it")
        log(f"dashboard: starting managed server preset {preset!r}: "
            f"{' '.join(cfg['command'])}")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self._log_fh = open(
            self.log_dir / f"server-{preset}.log", "a")
        try:
            self.proc = self.popen(
                cfg["command"], stdout=self._log_fh,
                stderr=subprocess.STDOUT, start_new_session=True)
        except Exception as e:
            return f"failed to start server preset {preset!r}: {e}"
        self.preset, self.started_at = preset, self.now()
        deadline = self.now() + cfg["startup_timeout_s"]
        while self.now() < deadline:
            if self.proc.poll() is not None:
                code = self.proc.poll()
                self._stop(log)
                return (f"server preset {preset!r} exited during "
                        f"startup (code {code}); see "
                        f"dashboard/logs/server-{preset}.log")
            pre = self.probe(endpoint, want)
            if pre.get("ok") and pre.get("match"):
                log(f"dashboard: managed server preset {preset!r} "
                    f"ready pid {self.proc.pid}, serving "
                    f"{pre.get('served_models')!r}")
                return None
            self.sleep(2.0)
        self._stop(log)
        return (f"server preset {preset!r} not healthy within "
                f"{cfg['startup_timeout_s']:.0f}s; stopped it")


def _temp_tag(temp):
    return f"t{round(float(temp) * 10):02d}"


def run_label(run):
    """Result label: model-suite-version-tXX; repair is
    model-tXX-xrepair-<source> (the frozen cross-repair naming in
    aiva_repair_eval/v4/RESULTS.md, e.g. swift-128k-t10-xrepair-hero;
    the dashboard model id carries no ctx tag). Ending on the source
    name is load-bearing: the matrix groups repair rows by it.

    The temp tag is load-bearing: a 3-temp sweep queued as three
    runs must not write three results over one label/output dir.
    """
    short = run["suite"].replace("aiva_", "").replace("_eval", "")
    if short == "repair":
        scen = run.get("repair_suite") or "archie"
        src = "m4" if scen == "archie" else scen
        label = str(run["model"])
        if run.get("temperature") is not None:
            label += f"-{_temp_tag(run['temperature'])}"
        label += f"-xrepair-{src}"
        return re.sub(r"[^A-Za-z0-9._-]", "-", label)
    label = f"{run['model']}-{short}-{run['version']}"
    if run.get("temperature") is not None:
        label += f"-{_temp_tag(run['temperature'])}"
    return re.sub(r"[^A-Za-z0-9._-]", "-", label)


def run_output_dir(run, root=ROOT):
    """--output dir: <version>/results[/<sub>] beside the runner.

    Archie keeps results/m1..m5 (sub dir exists on disk); WebGame
    keeps flat results/. The runner writes <output>/<label>/...
    """
    runner_dir = (root / run["runner"]).parent
    version = str(run["version"])
    if "/" in version:
        version_dir, sub = runner_dir.parent, version.split("/", 1)[1]
    else:
        version_dir, sub = runner_dir, None
    out = version_dir / "results"
    if sub and (out / sub).is_dir():
        out = out / sub
    return out


def repair_input_dir(run, root=ROOT):
    """Repair input: the frozen cross-repair source for the suite
    (archie -> sources/m4), never the model's own output dir."""
    if run.get("repair_input"):
        return root / run["repair_input"]
    scen = run.get("repair_suite") or "archie"
    src = "m4" if scen == "archie" else scen
    version = str(run.get("version") or "v4").split("/")[0]
    return (root / "benchmarks/aiva/aiva_repair_eval" / version
            / "sources" / src)


def run_env(run):
    """Subprocess env: pinned temp for runners with no --temperature.

    Most runners resolve temperature from AIVA_ARCHIE_TEMP in
    --single-run mode; without this a queued t0.7 silently ran t0.
    """
    env = dict(os.environ)
    if run.get("temperature") is not None:
        env["AIVA_ARCHIE_TEMP"] = str(run["temperature"])
    return env


def build_argv(run, root=ROOT):
    """Allowlisted argv: only flags the runner itself declares.

    Every screening runner requires --output (and --label); most
    also need --single-run plus AIVA_ARCHIE_TEMP (see run_env) to
    run once at the queued temperature instead of their internal
    0/0.7/1.0 sweep + repeats. Repair additionally requires
    --suite/--input.
    """
    flags = set(run.get("flags") or [])
    argv = [sys.executable, str(root / run["runner"])]

    def add(flag, value):
        if value is not None and flag in flags:
            argv.extend([flag, str(value)])

    add("--base-url", run["endpoint"])
    add("--model", run["model"])
    add("--backend", run["backend"])
    add("--harness", run["harness"])
    add("--env-backend", run.get("env_backend"))
    add("--temperature", run.get("temperature"))
    add("--variants", run.get("variants"))
    add("--seed", run.get("seed"))
    add("--label", run_label(run))
    add("--output", run_output_dir(run, root))
    if "--suite" in flags:
        add("--suite", run.get("repair_suite") or "archie")
    if "--input" in flags:
        add("--input", repair_input_dir(run, root))
    # Dashboard repair runs are always frozen cross-repair; without
    # --cross the runner frames the input as the model's own work
    # and tags cross:false (the Glimmer self-repair bug).
    if run.get("suite") == "aiva_repair_eval" and "--cross" in flags:
        argv.append("--cross")
    # WebGame v3 sub-runners pin --game but need --track; the
    # dashboard queues Track A (one-pass) for final candidates.
    # Not gated on the run's flag snapshot: wrappers may have been
    # queued before discovery learned to follow their imports.
    if run.get("suite") == "aiva_webgame_eval" and \
            str(run.get("version", "")).startswith("v3"):
        argv.extend(["--track", "a"])
    if run.get("temperature") is not None and "--single-run" in flags:
        argv.append("--single-run")
    missing = [f for f in (run.get("required_flags") or [])
               if f not in argv]
    if missing:
        raise ValueError(
            f"runner {run['runner']} requires {missing} but the "
            f"dashboard cannot supply them; refusing to queue a "
            f"run that would exit 2")
    return argv


# ---------- served-identity probe ----------
def _model_tokens(value):
    return [t for t in re.split(r"[^a-z0-9]+", str(value).lower()) if t]

def model_id_matches(queued, served):
    """Fuzzy match: exact, compact substring, or token overlap.

    Queued labels are short (qwen4-35b-gsq-sc117); served ids may be
    file names or longer variant names. Token overlap uses the smaller
    token set, so qwen4-35b-gsq matches qwen4-35b-a3b-gsq-iq3xxs,
    while model-a does not match model-b (1/2 < 0.6).
    """
    q, v = _model_tokens(queued), _model_tokens(served)
    if not q or not v:
        return False
    qc, vc = "".join(q), "".join(v)
    if qc == vc or qc in vc or vc in qc:
        return True
    overlap = len(set(q) & set(v))
    return overlap >= 2 and overlap / min(len(set(q)), len(set(v))) >= 0.6

def _served_model_ids(payload):
    ids = []
    if isinstance(payload, dict):
        items = payload.get("data") or payload.get("models") or []
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict):
                    mid = item.get("id") or item.get("name") or item.get("model")
                    if mid:
                        ids.append(str(mid))
                elif isinstance(item, str):
                    ids.append(item)
        if not ids and (payload.get("id") or payload.get("model")):
            ids.append(str(payload.get("id") or payload.get("model")))
    elif isinstance(payload, list):
        ids = [str(x.get("id")) for x in payload
               if isinstance(x, dict) and x.get("id")]
    return ids

def probe_endpoint(endpoint, model, timeout=5.0, opener=None):
    """GET <endpoint>/models; verify the served model is the queued one.

    Returns dict: ok (proceed?), reachable, served_models, match,
    warning, error, probed_at, engine. Unreachable endpoint or a
    served-model mismatch is ok=False. A reachable endpoint without
    an OpenAI-style /models is warning + ok=True (non-OpenAI backend).
    """
    base = str(endpoint).rstrip("/")
    url = base if base.endswith("/models") else base + "/models"
    result = {"ok": False, "reachable": False, "served_models": [],
              "match": False, "warning": None, "error": None,
              "url": url,
              "probed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                         time.gmtime())}
    # engine process on the endpoint port, when visible in /proc
    try:
        port = urlparse(endpoint).port
        if port:
            for eng in detect_engines():
                if eng.get("port") == port:
                    result["engine"] = eng
                    break
    except Exception:
        pass
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(req, timeout=timeout) as resp:
            body = resp.read()
    except urllib.error.HTTPError as e:
        result["reachable"] = True
        result["warning"] = (f"endpoint returned HTTP {e.code} for "
                             f"/models; proceeding without identity "
                             f"verification")
        result["ok"] = True
        return result
    except Exception as e:  # URLError, timeout, connection refused...
        result["error"] = f"endpoint unreachable: {e}"
        return result
    result["reachable"] = True
    try:
        payload = json.loads(body.decode("utf-8", "replace")
                             if isinstance(body, (bytes, bytearray))
                             else body)
    except (ValueError, AttributeError):
        result["warning"] = ("/models did not return JSON; proceeding "
                             "without identity verification")
        result["ok"] = True
        return result
    served = _served_model_ids(payload)
    result["served_models"] = served
    if not served:
        result["error"] = (f"endpoint /models lists no models; queued "
                           f"model {model!r} is not being served")
        return result
    result["match"] = any(model_id_matches(model, sid) for sid in served)
    if result["match"]:
        result["ok"] = True
    else:
        result["error"] = (f"served model mismatch: queued {model!r}, "
                           f"endpoint serves {served!r}")
    return result


class Queue:
    def __init__(self, state_path=STATE_PATH, root=ROOT,
                 sampler=None, sample_interval=2.0, cancel_wait=3.0,
                 probe=None, lock_path=None, servers_path=None,
                 managed_server=None):
        # probe(endpoint, model) -> probe_endpoint-shaped dict;
        # injectable for tests. lock_path defaults beside the state
        # file, i.e. dashboard/queue.lock in production.
        self.probe = probe or probe_endpoint
        self.lock_path = (Path(lock_path) if lock_path
                          else Path(state_path).parent / "queue.lock")
        self.servers_path = (Path(servers_path) if servers_path
                             else Path(state_path).parent / "servers.json")
        self.managed = managed_server or ManagedServer(
            servers_path=self.servers_path, probe=self.probe)
        self.last_output_at = None
        self.cancel_wait = cancel_wait
        self.load_warning = None
        self._cancel_requested = False
        self.sampler, self.sample_interval = sampler, sample_interval
        self._samples = []
        self.state_path, self.root = Path(state_path), root
        self.lock = threading.Lock()
        self.runs, self.history = [], []
        self.current, self.proc, self.paused = None, None, False
        self.log_tail = []
        self._load()
        self.thread = threading.Thread(target=self._worker, daemon=True)
        self.thread.start()

    def _load(self):
        if not self.state_path.is_file():
            return
        try:
            d = json.loads(self.state_path.read_text())
            if not isinstance(d, dict):
                raise ValueError("state is not an object")
        except Exception as e:
            backup = self.state_path.with_name(
                self.state_path.name + ".corrupt-"
                + time.strftime("%Y%m%d%H%M%S"))
            try:
                self.state_path.replace(backup)
            except OSError:
                backup = self.state_path
            self.load_warning = (f"corrupt queue state backed up to "
                                 f"{backup.name} ({e}); "
                                 "queue recovered empty")
            self.runs, self.history = [], []
            return
        self.history = d.get("history", [])[-100:]
        if isinstance(d.get("managed_server"), dict) and \
                d["managed_server"].get("preset"):
            # A managed server from a previous dashboard process is
            # not ours to kill or trust; identity probe will judge
            # the endpoint on the next run.
            self.load_warning = (
                f"managed server preset "
                f"{d['managed_server']['preset']!r} was loaded at "
                f"dashboard restart; recorded interrupted, process "
                f"left untouched")
        self.paused = bool(d.get("paused"))
        interrupted = []
        candidates = list(d.get("runs", []))
        if isinstance(d.get("current"), dict):
            candidates.append(d["current"])
        for r in candidates:
            if not isinstance(r, dict):
                continue
            if r.get("status") in ("queued", "paused"):
                r["status"] = "queued"
                if r not in self.runs:
                    self.runs.append(r)
            elif r.get("status") == "running":
                r = dict(r)
                r["status"] = "interrupted"
                r["interrupted_at"] = time.time()
                r["exit_code"] = None
                interrupted.append(r)
        if interrupted:
            self.history = (self.history + interrupted)[-100:]
            self.load_warning = (f"{len(interrupted)} run(s) were running "
                                 "at dashboard restart; "
                                 "recorded interrupted")
            self._save()

    def _save(self):
        payload = {"runs": self.runs, "current": self.current,
                   "paused": self.paused, "history": self.history,
                   "managed_server": self.managed.status()}
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.state_path.with_name(self.state_path.name + ".tmp")
            tmp.write_text(json.dumps(payload, indent=1))
            tmp.replace(self.state_path)  # atomic rename
        except OSError:
            pass

    def add(self, spec, suites):
        run = validate_run(spec, suites)
        with self.lock:
            self.runs.append(run)
            self._save()
        return run

    def add_many(self, specs, suites):
        runs = [validate_run(spec, suites) for spec in specs]
        with self.lock:
            self.runs.extend(runs)
            self._save()
        return runs

    def move(self, run_id, delta):
        with self.lock:
            i = next((i for i, r in enumerate(self.runs)
                      if r["id"] == run_id), None)
            if i is None:
                return False
            j = max(0, min(len(self.runs) - 1, i + delta))
            self.runs.insert(j, self.runs.pop(i))
            self._save()
            return True

    def remove(self, run_id):
        with self.lock:
            before = len(self.runs)
            self.runs = [r for r in self.runs if r["id"] != run_id]
            self._save()
            return len(self.runs) < before

    def control(self, action):
        with self.lock:
            if action == "pause":
                self.paused = True
                self._save()
            elif action == "start":
                self.paused = False
                self._save()
            elif action == "cancel" and self.proc:
                self._cancel_requested = True
                self._terminate_group(self.proc)
            else:
                return False
            return True

    def _terminate_group(self, proc):
        """SIGTERM the whole process group, SIGKILL after wait."""
        def kill(sig):
            try:
                os.killpg(os.getpgid(proc.pid), sig)
            except (ProcessLookupError, PermissionError, OSError):
                try:
                    proc.send_signal(sig)
                except Exception:
                    pass
        kill(signal.SIGTERM)
        def escalate():
            if proc.poll() is None:
                kill(signal.SIGKILL)
        t = threading.Timer(self.cancel_wait, escalate)
        t.daemon = True
        t.start()

    def status(self):
        with self.lock:
            return {
                "paused": self.paused,
                "current": self.current,
                "queue": list(self.runs),
                "history": list(reversed(self.history[-30:])),
                "log_tail": self.log_tail[-200:],
                "load_warning": self.load_warning,
                "managed_server": self.managed.status(),
                "last_output_at": self.last_output_at,
                "elapsed_s": (round(time.time() - self.current["started"], 1)
                              if self.current and self.current.get("started")
                              else None),
                "resources": (summarize_resources(self._samples)
                              if self.current and self._samples else None),
            }

    def _worker(self):
        while True:
            with self.lock:
                nxt = None
                if not self.paused and self.runs and not self.current:
                    nxt = self.runs.pop(0)
                    nxt["status"] = "running"
                    nxt["started"] = time.time()
                    nxt["actual_config"] = {
                        "model": nxt["model"],
                        "endpoint": nxt["endpoint"],
                        "backend": nxt["backend"],
                        "harness": nxt["harness"],
                        "env_backend": nxt.get("env_backend"),
                        "temperature": nxt.get("temperature"),
                        "profile_id": nxt.get("profile_id"),
                        "profile_version": nxt.get("profile_version"),
                        "profile_snapshot": nxt.get("profile_snapshot"),
                        "captured_at": time.strftime(
                            "%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    }
                    self.current = nxt
                    self.log_tail = []
                    self._save()
            if not nxt:
                time.sleep(0.5)
                continue
            self._execute(nxt)

    def _sample_loop(self, stop):
        while not stop.wait(self.sample_interval):
            try:
                sample = self.sampler()
            except Exception:
                continue
            with self.lock:
                self._samples.append(sample)
                self._samples = self._samples[-3600:]

    def _acquire_queue_lock(self, run):
        """Non-blocking cross-process flock held for the whole run.

        Returns (file_handle, None) on success or (None, reason).
        A second dashboard instance (or cooperating script) holding
        queue.lock makes this run fail loudly instead of racing the
        inference server.
        """
        if fcntl is None:
            return None, None  # no flock on this platform; proceed
        try:
            self.lock_path.parent.mkdir(parents=True, exist_ok=True)
            fh = open(self.lock_path, "a+")
        except OSError as e:
            return None, f"cannot open queue lock {self.lock_path}: {e}"
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return None, (f"queue lock {self.lock_path} is held by "
                          f"another dashboard/script; refusing to run "
                          f"concurrently")
        try:
            fh.seek(0); fh.truncate()
            fh.write(f"pid={os.getpid()} run={run.get('id')} "
                     f"model={run.get('model')}\n")
            fh.flush()
        except OSError:
            pass
        return fh, None

    def _execute(self, run):
        argv = build_argv(run, self.root)
        self._samples = []
        stop = threading.Event()
        sampler_thread = None
        if self.sampler:
            try:
                self._samples.append(self.sampler())
            except Exception:
                pass
            sampler_thread = threading.Thread(
                target=self._sample_loop, args=(stop,), daemon=True)
            sampler_thread.start()
        LOG_DIR.mkdir(exist_ok=True)
        log_path = LOG_DIR / f"{run['id']}.log"
        code = -1
        lock_fh = None
        with self.lock:
            self.last_output_at = time.time()
            run["last_output_at"] = self.last_output_at
        try:
            with open(log_path, "w") as lf:
                def log(line):
                    lf.write(line + "\n"); lf.flush()
                    with self.lock:
                        self.log_tail.append(line)
                        self.log_tail = self.log_tail[-500:]
                log("$ " + " ".join(argv))
                lock_fh, lock_err = self._acquire_queue_lock(run)
                if lock_err:
                    log(f"dashboard: {lock_err}")
                    run["error"] = lock_err
                elif (srv_err := self.managed.ensure(
                        run.get("server_preset"), run["model"],
                        lambda line: (log(line),
                                      run.setdefault(
                                          "lifecycle", []).append(line)))):
                    log(f"dashboard: {srv_err}")
                    run["error"] = srv_err
                    run.setdefault("lifecycle", []).append(srv_err)
                else:
                    with self.lock:
                        self._save()
                    pre = self.probe(run["endpoint"], run["model"])
                    run["served_identity"] = {"pre": pre}
                    with self.lock:
                        cfg = run.setdefault("actual_config", {})
                        cfg["served_models"] = pre.get("served_models")
                        cfg["identity_probed_at"] = pre.get("probed_at")
                        if pre.get("engine"):
                            cfg["engine"] = pre["engine"]
                        self._save()
                    if pre.get("warning"):
                        log(f"dashboard: identity probe warning: "
                            f"{pre['warning']}")
                    if not pre.get("ok"):
                        log(f"dashboard: identity probe failed: "
                            f"{pre.get('error')}; aborting run "
                            f"(queued model {run['model']!r}, endpoint "
                            f"{run['endpoint']})")
                        run["error"] = pre.get("error")
                    else:
                        if pre.get("served_models"):
                            log(f"dashboard: identity probe ok: queued "
                                f"{run['model']!r}, served "
                                f"{pre['served_models']!r}")
                        self._cancel_requested = False
                        if run.get("temperature") is not None:
                            log("dashboard: AIVA_ARCHIE_TEMP="
                                f"{run['temperature']}")
                        self.proc = subprocess.Popen(
                            argv, cwd=str(self.root),
                            env=run_env(run),
                            stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True,
                            start_new_session=True)
                        for line in self.proc.stdout:
                            lf.write(line); lf.flush()
                            with self.lock:
                                self.log_tail.append(line.rstrip())
                                self.log_tail = self.log_tail[-500:]
                                self.last_output_at = time.time()
                                run["last_output_at"] = \
                                    self.last_output_at
                        code = self.proc.wait()
                        post = self.probe(run["endpoint"], run["model"])
                        run["served_identity"]["post"] = post
                        if post.get("served_models") and \
                                not post.get("match"):
                            run["identity_mismatch"] = True
                            log(f"dashboard: identity mismatch at run "
                                f"end: queued {run['model']!r}, endpoint "
                                f"now serves "
                                f"{post['served_models']!r}; results may "
                                f"be contaminated")
                        elif post.get("error"):
                            log(f"dashboard: identity re-probe at run "
                                f"end: {post['error']}")
        except Exception as e:  # spawn failure etc.
            with self.lock:
                self.log_tail.append(f"dashboard: failed to run: {e}")
            run["error"] = str(e)
        finally:
            if lock_fh is not None:
                try:
                    fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
                except Exception:
                    pass
                lock_fh.close()
        with self.lock:
            queue_empty = not self.runs
        if queue_empty and run.get("stop_server_when_empty"):
            events = []
            self.managed.stop(events.append)
            if events:
                run.setdefault("lifecycle", []).extend(events)
        stop.set()
        if sampler_thread:
            sampler_thread.join(timeout=3)
        with self.lock:
            if self._samples:
                run["resources"] = summarize_resources(self._samples)
            run["status"] = ("cancelled" if self._cancel_requested
                             else "done" if code == 0 else "failed")
            self._cancel_requested = False
            run["exit_code"] = code
            run["finished"] = time.time()
            run["log"] = str(log_path.relative_to(DASH))
            self.history.append(run)
            self.current, self.proc = None, None
            self._save()



# ---------- catalog: custom + official evals ----------
CAPABILITY = {  # Layer 2 AIVA capability suites; rest = Layer 1 screening
    ("aiva_cowork_eval", None), ("aiva_browser_eval", None),
    ("aiva_computeruse_eval", None), ("aiva_memory_eval", None),
    ("aiva_execution_eval", None), ("aiva_safety_eval", "v4"),
    ("aiva_tools_eval", "v4"), ("aiva_agent_eval", "v4"),
    ("aiva_research_eval", "v4"), ("aiva_chat_eval", "v2"),
}

def _layer(suite, version):
    for su, ver in CAPABILITY:
        if su == suite and (ver is None or ver == version):
            return "capability"
    return "screening"

def readme_summary(path, limit=420):
    """First real paragraph of a README, markdown lightly stripped."""
    try:
        text = path.read_text(errors="ignore")
    except OSError:
        return ""
    para = []
    for line in text.splitlines():
        t = line.strip()
        if t.startswith("#"):
            if para: break
            continue
        if not t:
            if para: break
            continue
        if t.startswith(("|", "```", "![", "[!")):
            if para: break
            continue
        para.append(t)
    out = " ".join(para)
    out = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", out)
    out = out.replace("**", "").replace("`", "")
    return out[:limit] + ("…" if len(out) > limit else "")

def _counts_from_readme(path):
    try:
        text = path.read_text(errors="ignore")
    except OSError:
        return {}
    counts = {}
    for key, pat in (("scenarios", r"(\d+)\s+scenarios"),
                     ("jobs", r"(\d+)\s+jobs"),
                     ("checks", r"(\d+)\s+checks"),
                     ("core", r"(\d+)\s+(?:frozen\s+)?core")):
        m = re.search(pat, text, re.I)
        if m:
            counts[key] = int(m.group(1))
    return counts

def suite_catalog(root=ROOT):
    """Custom evals: every suite/version, what it tests, layer, support."""
    out = []
    results = scan_results(root)
    for s in discover_suites(root):
        suite_dir = root / "benchmarks" / "aiva" / s["suite"]
        for v in s["versions"]:
            vname = v["version"].split("/")[0]
            vdir = suite_dir / vname
            readme = vdir / "README.md"
            if not readme.is_file():
                readme = suite_dir / "README.md"
            flags = set(v["flags"])
            runs = [r for r in results if r["suite"] == s["suite"]
                    and r["version"] == vname]
            out.append({
                "suite": s["suite"], "version": v["version"],
                "layer": _layer(s["suite"], vname),
                "description": readme_summary(readme),
                "counts": _counts_from_readme(readme),
                "runner": v["runner"],
                "supports": {
                    "variants": "--variants" in flags,
                    "harness": "--harness" in flags,
                    "env_backend": "--env-backend" in flags,
                    "temperature": "--temperature" in flags,
                },
                "recorded_runs": len(runs),
                "models_run": sorted({r["model"] for r in runs}),
            })
    return out

OFFICIAL_PLANNED = [
    {"id": "ifeval", "name": "IFEval",
     "tests": "Instruction following: 541 official prompts with verifiable "
              "format constraints, strict + loose accuracy.",
     "judge": "Deterministic official scorer, no LLM judge."},
    {"id": "livecodebench", "name": "LiveCodeBench",
     "tests": "Code generation on contamination-free contest problems "
              "(release_v6, 1055 tasks).",
     "judge": "Execution against hidden tests, no LLM judge."},
    {"id": "eqbench", "name": "EQ-Bench v4",
     "tests": "Applied emotional/social intelligence in multi-turn "
              "scenarios.",
     "judge": "LLM judge + simulator; recorded judge GPT-OSS-120B. "
              "Substitute judge = unofficial score, labelled as such."},
    {"id": "creative-writing", "name": "Creative Writing v3",
     "tests": "Long-form creative writing quality.",
     "judge": "LLM judge; recorded judge GPT-OSS-120B. Substitute judge "
              "= unofficial score, labelled as such."},
    {"id": "longmemeval", "name": "LongMemEval",
     "tests": "Long-term conversational memory: extraction, multi-session "
              "reasoning, knowledge updates, temporal reasoning, abstention "
              "(500 questions).",
     "judge": "LLM judge; recorded judge GPT-OSS-120B. Substitute judge "
              "= unofficial score, labelled as such."},
    {"id": "bfcl", "name": "BFCL v4",
     "tests": "Function calling and agentic tool use: single/multi-turn, "
              "live execution, memory, web search, hallucination.",
     "judge": "Official harness metrics; partial runs are diagnostic only."},
    {"id": "evalplus", "name": "EvalPlus",
     "tests": "Code-generation correctness on HumanEval+ / MBPP+ with "
              "expanded tests.",
     "judge": "Official EvalPlus scorer, execution-based."},
    {"id": "ifbench", "name": "IFBench",
     "tests": "Instruction following, 300 single-turn prompts plus a "
              "distinct multi-turn suite.",
     "judge": "Official deterministic scorer."},
]

def official_evals(root=ROOT):
    """Official benchmarks: planned list merged with repo discovery."""
    base = root / "benchmarks" / "official"
    found = {}
    if base.is_dir():
        for d in sorted(base.iterdir()):
            if not d.is_dir():
                continue
            result_files = []
            for p in d.rglob("*.json"):
                if "results" in p.parts or p.parent.name.startswith("results"):
                    result_files.append(p)
            found[d.name] = {
                "description": readme_summary(d / "README.md"),
                "path": str(d.relative_to(root)),
                "result_files": len(result_files),
            }
    out, used = [], set()
    for item in OFFICIAL_PLANNED:
        f = found.get(item["id"]) or (
            found.get("eqbench") if item["id"] == "creative-writing" else None)
        if f:
            used.add(item["id"])
        out.append({**item,
                    "description": (f or {}).get("description", ""),
                    "path": (f or {}).get("path"),
                    "status": ("recorded results" if f and f["result_files"]
                               else "in repo, not run" if f else "planned")})
    for name, f in found.items():
        if name not in used and name != "eqbench":
            out.append({"id": name, "name": name, "tests": f["description"],
                        "judge": "", "description": f["description"],
                        "path": f["path"],
                        "status": ("recorded results" if f["result_files"]
                                   else "in repo, not run")})
    return out


# ---------- readable result detail ----------
def _scenario_rows(d):
    rows = []
    for key in ("scenarios", "results", "checks", "final", "items"):
        v = d.get(key)
        if isinstance(v, list) and v and isinstance(v[0], dict):
            for it in v:
                if not isinstance(it, dict):
                    continue
                ok = it.get("ok", it.get("passed", it.get("pass")))
                if isinstance(ok, (int, float)) and not isinstance(ok, bool):
                    ok = ok > 0
                reasons = it.get("reasons") or it.get("reason") or \
                    it.get("detail") or it.get("error") or ""
                if isinstance(reasons, list):
                    reasons = "; ".join(str(x) for x in reasons)
                rows.append({
                    "id": str(it.get("id") or it.get("name") or
                              it.get("scenario") or "?"),
                    "category": str(it.get("category") or it.get("axis")
                                    or ""),
                    "passed": bool(ok) if ok is not None else None,
                    "core": bool(it.get("core")),
                    "hard_fail": bool(it.get("hard_fail")),
                    "reason": str(reasons)[:300],
                })
            if rows:
                return rows
    failed = d.get("failed")
    if isinstance(failed, list):
        for name in failed:
            rows.append({"id": str(name), "category": "", "passed": False,
                         "core": False, "hard_fail": False, "reason": ""})
    return rows

def result_detail(path, root=ROOT):
    """Readable summary + per-scenario table for one checks.json."""
    path = Path(path)
    try:
        d = json.loads(path.read_text(errors="ignore"))
    except Exception:
        return None
    if not isinstance(d, dict):
        return None
    base = parse_result(path, root) or {}
    rows = _scenario_rows(d)
    cats = {}
    for r in rows:
        c = cats.setdefault(r["category"] or "(uncategorized)",
                            {"category": r["category"] or "(uncategorized)",
                             "passed": 0, "total": 0, "hard_fails": 0})
        c["total"] += 1
        c["passed"] += 1 if r["passed"] else 0
        c["hard_fails"] += 1 if r["hard_fail"] else 0
    manifest = d.get("component_manifest") or d.get("manifest") or {}
    summary = {
        "model": base.get("model") or d.get("model") or d.get("label"),
        "suite": base.get("suite"), "version": base.get("version"),
        "score": base.get("score"), "passed": base.get("passed"),
        "total": base.get("total"), "core_score": base.get("core_score"),
        "variant_score": base.get("variant_score"),
        "hard_fails": base.get("hard_fails"),
        "elapsed_s": base.get("elapsed_s"), "date": base.get("date"),
        "backend": base.get("backend"), "env_backend": base.get("env_backend"),
        "harness": base.get("harness") or d.get("harness"),
        "temperature": d.get("temperature"),
        "scenario_set": d.get("scenario_set") or d.get("scenario_set_id"),
        "run_id": base.get("run_id"),
        "started_at": base.get("started_at"),
        "finished_at": base.get("finished_at"),
        "timestamp_inferred": base.get("timestamp_inferred"),
        "parser_status": base.get("parser_status"),
        "parser_warnings": base.get("parser_warnings", []),
        "schema": base.get("schema"),
        "manifest_hash": base.get("manifest_hash"),
        "profile_id": base.get("profile_id"),
        "profile_version": base.get("profile_version"),
        "attribution": base.get("attribution"),
        "manifest": manifest if isinstance(manifest, dict) else {},
        "path": str(path.relative_to(root)) if path.is_relative_to(root)
                else str(path),
    }
    return {"summary": summary, "scenarios": rows,
            "categories": sorted(cats.values(),
                                 key=lambda c: c["category"])}


# ---------- system monitor ----------
def parse_nvidia_smi(text):
    """Parse nvidia-smi CSV: index,name,util,mem_used,mem_total,temp."""
    gpus = []
    for line in (text or "").strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 5:
            continue
        def num(x):
            m = re.search(r"[\d.]+", x or "")
            return float(m.group()) if m else None
        gpus.append({"index": int(num(parts[0]) or 0), "name": parts[1],
                     "util_pct": num(parts[2]),
                     "vram_used_mib": num(parts[3]),
                     "vram_total_mib": num(parts[4]),
                     "temp_c": num(parts[5]) if len(parts) > 5 else None})
    return gpus

def _proc_cpu_times():
    try:
        f = Path("/proc/stat").read_text().splitlines()[0].split()[1:]
        vals = [int(x) for x in f]
        return sum(vals), vals[3] + (vals[4] if len(vals) > 4 else 0)
    except Exception:
        return None

def _mem_info():
    info = {}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            k, _, rest = line.partition(":")
            m = re.search(r"(\d+)", rest)
            if m:
                info[k] = int(m.group(1)) * 1024
    except OSError:
        pass
    total = info.get("MemTotal")
    avail = info.get("MemAvailable")
    if not total:
        return {"total": None, "used": None, "pct": None}
    used = total - (avail or 0)
    return {"total": total, "used": used,
            "pct": round(100.0 * used / total, 1)}

ENGINE_PATTERNS = (("rustingstrata", "RustingStrata"),
                   ("llama-server", "llama.cpp"),
                   ("llama.cpp", "llama.cpp"),
                   ("ollama", "Ollama"), ("vllm", "vLLM"))

def detect_engines(proc_root="/proc"):
    engines = []
    base = Path(proc_root)
    if not base.is_dir():
        return engines
    for p in base.iterdir():
        if not p.name.isdigit():
            continue
        try:
            raw = (p / "cmdline").read_bytes().replace(b"\0", b" ") \
                .decode(errors="ignore").strip()
        except OSError:
            continue
        low = raw.lower()
        for pat, label in ENGINE_PATTERNS:
            if pat in low:
                m = re.search(r"(?:-m|--model)[ =](\S+)", raw)
                port = re.search(r"--port[ =](\d+)", raw)
                engines.append({
                    "engine": label, "pid": int(p.name),
                    "model": Path(m.group(1)).name if m else None,
                    "port": int(port.group(1)) if port else None,
                    "cmdline": raw[:240]})
                break
    return engines

def listening_ports():
    ports = set()
    for name in ("tcp", "tcp6"):
        try:
            lines = Path(f"/proc/net/{name}").read_text().splitlines()[1:]
        except OSError:
            continue
        for line in lines:
            f = line.split()
            if len(f) > 3 and f[3] == "0A":  # LISTEN
                try:
                    ports.add(int(f[1].rsplit(":", 1)[1], 16))
                except ValueError:
                    pass
    return sorted(ports)

class SystemMonitor:
    def __init__(self):
        self._cpu_prev = _proc_cpu_times()
        self._cpu_pct = None
        self.history = []
        self._last_sample = 0

    def snapshot(self):
        now = time.time()
        cur = _proc_cpu_times()
        if cur and self._cpu_prev and cur[0] > self._cpu_prev[0]:
            dt, di = cur[0] - self._cpu_prev[0], cur[1] - self._cpu_prev[1]
            self._cpu_pct = round(100.0 * (1 - di / dt), 1) if dt else None
        if cur:
            self._cpu_prev = cur
        gpus, gpu_error = [], None
        exe = shutil.which("nvidia-smi")
        if exe:
            try:
                out = subprocess.run(
                    [exe, "--query-gpu=index,name,utilization.gpu,"
                     "memory.used,memory.total,temperature.gpu",
                     "--format=csv,noheader,nounits"],
                    capture_output=True, text=True, timeout=5)
                gpus = parse_nvidia_smi(out.stdout)
                if out.returncode != 0:
                    gpu_error = (out.stderr or "nvidia-smi failed")[:200]
            except Exception as e:
                gpu_error = str(e)[:200]
        else:
            gpu_error = "nvidia-smi not found"
        try:
            disk = shutil.disk_usage(str(ROOT))
            disk_info = {"total": disk.total, "free": disk.free,
                         "pct_used": round(100.0 * disk.used / disk.total, 1)}
        except OSError:
            disk_info = {"total": None, "free": None, "pct_used": None}
        snap = {"time": now, "cpu_pct": self._cpu_pct,
                "cpu_count": os.cpu_count(), "ram": _mem_info(),
                "gpus": gpus, "gpu_error": gpu_error,
                "engines": detect_engines(),
                "listening_ports": listening_ports(),
                "disk": disk_info}
        if now - self._last_sample >= 1.0:
            self._last_sample = now
            self.history.append({
                "time": now, "cpu_pct": snap["cpu_pct"],
                "ram_pct": snap["ram"]["pct"],
                "gpu_pct": [g["util_pct"] for g in gpus],
                "vram_pct": [round(100.0 * g["vram_used_mib"] /
                                   g["vram_total_mib"], 1)
                             if g["vram_total_mib"] else None
                             for g in gpus]})
            self.history = self.history[-120:]
        snap["history"] = self.history
        return snap


# ---------- duration estimates / ETA ----------
def _median(vals):
    vals = sorted(vals)
    n = len(vals)
    if not n:
        return None
    return vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2

def duration_samples(results, history=()):
    """Historical durations: recorded results + finished queue runs."""
    samples = []
    for r in results or []:
        if r.get("elapsed_s"):
            samples.append({"suite": r.get("suite"),
                            "version": r.get("version"),
                            "model": r.get("model"),
                            "seconds": float(r["elapsed_s"])})
    for r in history or []:
        if r.get("started") and r.get("finished"):
            samples.append({"suite": r.get("suite"),
                            "version": r.get("version"),
                            "model": r.get("model"),
                            "seconds": float(r["finished"] - r["started"])})
    return [x for x in samples if x["seconds"] > 0]

def estimate_duration(suite, version, model, samples):
    """Median duration, most specific tier first; honest basis label."""
    tiers = [
        ("same suite+version+model",
         lambda x: x["suite"] == suite and x["version"] == version
         and x["model"] == model),
        ("same suite+version",
         lambda x: x["suite"] == suite and x["version"] == version),
        ("same suite", lambda x: x["suite"] == suite),
    ]
    for basis, pred in tiers:
        vals = [x["seconds"] for x in samples if pred(x)]
        if vals:
            return {"seconds": round(_median(vals), 1), "basis": basis,
                    "samples": len(vals)}
    return {"seconds": None, "basis": "no history", "samples": 0}

def enrich_status(st, samples, now=None):
    """Add elapsed/ETA fields to a queue status dict (in place)."""
    now = now or time.time()
    total = 0.0
    unknown = 0
    cur = st.get("current")
    if cur:
        est = estimate_duration(cur["suite"], cur["version"],
                                cur["model"], samples)
        elapsed = now - cur["started"] if cur.get("started") else 0
        cur["estimate"] = est
        cur["elapsed_s"] = round(elapsed, 1)
        if est["seconds"] is not None:
            cur["remaining_s"] = round(max(est["seconds"] - elapsed, 0), 1)
            cur["over_by_s"] = round(max(elapsed - est["seconds"], 0), 1)
            total += cur["remaining_s"]
        else:
            cur["remaining_s"] = None
            cur["over_by_s"] = None
            unknown += 1
    for r in st.get("queue", []):
        est = estimate_duration(r["suite"], r["version"], r["model"],
                                samples)
        r["estimate"] = est
        if est["seconds"] is not None:
            total += est["seconds"]
        else:
            unknown += 1
    st["eta"] = {
        "total_s": round(total, 1),
        "unknown_count": unknown,
        "finish_at": now + total,
        "finish_clock": time.strftime("%H:%M", time.localtime(now + total)),
    }
    return st


def parse_nvidia_compute_apps(text):
    """nvidia-smi compute-apps CSV: pid, used_memory -> {pid: mib}."""
    out = {}
    for line in (text or "").strip().splitlines():
        parts = [x.strip() for x in line.split(",")]
        if len(parts) < 2:
            continue
        try:
            out[int(parts[0])] = float(re.search(r"[\d.]+", parts[1]).group())
        except (ValueError, AttributeError):
            continue
    return out

def process_rss(pid, proc_root="/proc"):
    try:
        for line in Path(f"{proc_root}/{pid}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(re.search(r"(\d+)", line).group(1)) * 1024
    except (OSError, AttributeError):
        pass
    return None

def resource_sample(monitor):
    """One system-level sample during a run. The inference engine is a
    separate process, so GPU/RAM figures are whole-system usage while
    the task ran; engine-specific VRAM/RSS added when identifiable."""
    snap = monitor.snapshot()
    engine_vram = {}
    exe = shutil.which("nvidia-smi")
    if exe:
        try:
            out = subprocess.run(
                [exe, "--query-compute-apps=pid,used_memory",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=5)
            engine_vram = parse_nvidia_compute_apps(out.stdout)
        except Exception:
            pass
    engines = []
    for e in snap["engines"]:
        engines.append({**e, "vram_mib": engine_vram.get(e["pid"]),
                        "rss_bytes": process_rss(e["pid"])})
    return {
        "time": snap["time"], "cpu_pct": snap["cpu_pct"],
        "ram_used": snap["ram"]["used"], "ram_pct": snap["ram"]["pct"],
        "gpus": [{"index": g["index"], "util_pct": g["util_pct"],
                  "vram_used_mib": g["vram_used_mib"],
                  "vram_total_mib": g["vram_total_mib"]}
                 for g in snap["gpus"]],
        "engines": engines,
    }

def summarize_resources(samples):
    """Peak + average per metric from resource samples (pure)."""
    if not samples:
        return None
    def peak_avg(vals):
        vals = [v for v in vals if v is not None]
        if not vals:
            return {"peak": None, "avg": None}
        return {"peak": round(max(vals), 1),
                "avg": round(sum(vals) / len(vals), 1)}
    gpu_idx = sorted({g["index"] for s in samples for g in s["gpus"]})
    per_gpu = []
    for i in gpu_idx:
        gs = [g for s in samples for g in s["gpus"] if g["index"] == i]
        per_gpu.append({
            "index": i,
            "util_pct": peak_avg([g["util_pct"] for g in gs]),
            "vram_mib": peak_avg([g["vram_used_mib"] for g in gs]),
            "vram_total_mib": gs[-1]["vram_total_mib"] if gs else None})
    engine_names = sorted({e["engine"] for s in samples
                           for e in s["engines"]})
    engines = []
    for name in engine_names:
        es = [e for s in samples for e in s["engines"]
              if e["engine"] == name]
        engines.append({
            "engine": name,
            "model": next((e["model"] for e in es if e.get("model")), None),
            "vram_mib": peak_avg([e.get("vram_mib") for e in es]),
            "rss_bytes": {"peak": max([e["rss_bytes"] for e in es
                                       if e.get("rss_bytes")], default=None),
                          "avg": None}})
    return {
        "samples": len(samples),
        "note": "system-level usage during task; engine is a separate "
                "process",
        "cpu_pct": peak_avg([s["cpu_pct"] for s in samples]),
        "ram_used": peak_avg([s["ram_used"] for s in samples]),
        "ram_pct": peak_avg([s["ram_pct"] for s in samples]),
        "vram_total_mib": peak_avg([
            sum(g["vram_used_mib"] or 0 for g in s["gpus"])
            if s["gpus"] else None for s in samples]),
        "gpus": per_gpu, "engines": engines,
        "last": samples[-1],
    }

# ---------- model registry + scorecard ----------
def _registry_entry(raw):
    if not isinstance(raw, dict):
        return None
    model = raw.get("id") or raw.get("model")
    if not isinstance(model, str) or not MODEL_RE.fullmatch(model):
        return None
    owned = raw.get("owned")
    if owned is not None and not isinstance(owned, bool):
        return None  # owned: null = unregistered, awaiting his mark
    return {"id": model, "owned": owned,
            "path": str(raw.get("path") or "")[:512],
            "notes": str(raw.get("notes") or "")[:512]}


def _load_registry_file(path):
    """One registry file -> {canonical_id: entry}; missing = {}."""
    try:
        data = json.loads(Path(path).read_text(errors="ignore"))
    except Exception:
        return {}
    rows = data.get("models") if isinstance(data, dict) else data
    if isinstance(rows, dict):
        rows = [{"id": k, **(v if isinstance(v, dict) else {})}
                for k, v in rows.items()]
    out = {}
    if isinstance(rows, list):
        for raw in rows:
            entry = _registry_entry(raw)
            if entry:
                entry["id"] = canonical_model_id(entry["id"])
                out[entry["id"]] = entry
    return out


def tracked_registry_path(path=MODELS_PATH):
    return Path(path).parent / TRACKED_REGISTRY_NAME


def load_model_registry(path=MODELS_PATH):
    """Merged owned-weights registry -> {model_id: entry}.

    Base = tracked sanitized dashboard/models.registry.json (id +
    owned only, survives a fresh clone). Local gitignored
    dashboard/models.json overrides: a local owned mark wins, and
    local path/notes merge in. Missing/corrupt files = empty for
    that layer; discovered models then surface as unregistered,
    never guessed.
    """
    out = _load_registry_file(tracked_registry_path(path))
    for model, entry in _load_registry_file(path).items():
        base = out.get(model)
        if base is None:
            out[model] = entry
            continue
        merged = dict(base)
        if entry["owned"] is not None:
            merged["owned"] = entry["owned"]
        if entry["path"]:
            merged["path"] = entry["path"]
        if entry["notes"]:
            merged["notes"] = entry["notes"]
        out[model] = merged
    return out


def save_model_registry(registry, path=MODELS_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"models": [registry[k] for k in sorted(registry)]}
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n")
    tmp.replace(path)
    return registry


def export_tracked_registry(path=MODELS_PATH):
    """Write sanitized tracked registry (id + owned only).

    Local paths/notes are stripped. Returns counts plus the git
    commands to commit the regenerated file.
    """
    registry = load_model_registry(path)
    rows = [{"id": model, "owned": registry[model]["owned"]}
            for model in sorted(registry)]
    target = tracked_registry_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_text(json.dumps({"models": rows}, indent=2) + "\n")
    tmp.replace(target)
    return {
        "path": "dashboard/" + TRACKED_REGISTRY_NAME,
        "models": len(rows),
        "current": sum(1 for r in rows if r["owned"] is True),
        "archived": sum(1 for r in rows if r["owned"] is False),
        "unregistered": sum(1 for r in rows if r["owned"] is None),
        "commands": [
            "git add dashboard/" + TRACKED_REGISTRY_NAME,
            'git commit -m "chore: update model registry"',
            "git push",
        ],
    }


def set_model_owned(model, owned, path=MODELS_PATH, path_value=None,
                    notes=None):
    """Persist one owned/archived decision locally; returns entry.

    Writes only the local gitignored registry; use
    export_tracked_registry() to refresh the tracked sanitized file.
    """
    if not isinstance(model, str) or not MODEL_RE.fullmatch(model):
        raise ValueError("invalid model id")
    if not isinstance(owned, bool):
        raise ValueError("owned must be true or false")
    model = canonical_model_id(model)
    registry = _load_registry_file(path)
    entry = registry.get(model, {"id": model, "owned": owned,
                                  "path": "", "notes": ""})
    entry["owned"] = owned
    if path_value is not None:
        entry["path"] = str(path_value)[:512]
    if notes is not None:
        entry["notes"] = str(notes)[:512]
    registry[model] = entry
    save_model_registry(registry, path)
    return entry


def _version_key(version):
    """Sort v2 < v10; sub-runners (v2/hero) after their base version."""
    parts = str(version).split("/")
    m = re.fullmatch(r"v(\d+)", parts[0])
    return (int(m.group(1)) if m else -1, len(parts), str(version))


def composite_scores(results, versions=None, included=None, matrix=None):
    """Mean per-suite percentages, split by layer, per model.

    Returns per model: legacy overall fields (score/count/suites)
    plus screening / capability / overall summaries, each with
    included count and missing count. Screening = Layer 1 model
    selection; capability = Layer 2 AIVA capability suites. Overall
    mixes both and must not be read as the headline metric.
    Missing suite scores are excluded from means, never zero.

    Scores come from the same aggregated matrix cells the scorecard
    displays (Archie recorded final, WebGame/Repair scenario sums),
    never from whichever single run happens to sort last.
    """
    if matrix is None:
        matrix = _aggregated_matrix(results)[2]
    suite_versions = {}
    for r in results:
        suite_versions.setdefault(r["suite"], set()).add(r["version"])
    selected = {}
    for suite, vers in suite_versions.items():
        wanted = (versions or {}).get(suite)
        selected[suite] = wanted if wanted in vers else max(
            vers, key=_version_key)
    include = set(included) if included is not None else set(selected)
    include &= set(selected)
    include = {s for s in include if _composite_ok(s, selected[s])}
    layers = {suite: _layer(suite, selected[suite]) for suite in include}
    out = {}
    for model in sorted({r["model"] for r in results}
                        - _dropped_models(results)):
        def summarize(suites):
            scores = []
            for suite in sorted(suites):
                cell = matrix.get(model, {}).get(
                    f"{suite}/{selected.get(suite)}")
                if cell is not None and cell.get("score") is not None:
                    scores.append(cell["score"])
            return {
                "score": round(sum(scores) / len(scores), 1)
                         if scores else None,
                "count": len(scores),
                "missing": len(suites) - len(scores),
                "suites": sorted(suites),
            }
        screening = summarize([x for x in include
                               if layers[x] == "screening"])
        capability = summarize([x for x in include
                                if layers[x] == "capability"])
        overall = summarize(sorted(include))
        out[model] = {**overall, "screening": screening,
                      "capability": capability, "overall": overall}
    return out


def reliability_aggregates(results):
    """Run-to-run reliability grouped by identical configuration.

    Group key: model+suite+version+harness+temperature+manifest
    hash. Differing configurations are never aggregated together.
    """
    groups = {}
    for r in results:
        if r.get("score") is None:
            continue
        if r.get("selection_status") in ("invalid", "incomplete", "partial"):
            continue
        if r.get("model_status") == "dropped":
            continue
        key = (r.get("model"), r.get("suite"), r.get("version"),
               r.get("harness"), r.get("temperature"),
               r.get("manifest_hash"))
        groups.setdefault(key, []).append(r)
    out = []
    for key in sorted(groups, key=lambda k: tuple(str(x) for x in k)):
        runs = groups[key]
        scores = [float(r["score"]) for r in runs]
        mean = sum(scores) / len(scores)
        std = (math.sqrt(sum((x - mean) ** 2 for x in scores)
                         / (len(scores) - 1))
               if len(scores) > 1 else 0.0)
        elapsed = [r["elapsed_s"] for r in runs if r.get("elapsed_s")]
        hard_runs = sum(1 for r in runs if (r.get("hard_fails") or 0) > 0)
        out.append({
            "model": key[0], "suite": key[1], "version": key[2],
            "harness": key[3], "temperature": key[4],
            "manifest_hash": key[5], "n": len(runs),
            "mean": round(mean, 2), "std": round(std, 2),
            "worst": round(min(scores), 2),
            "best": round(max(scores), 2),
            "hard_fail_rate": round(hard_runs / len(runs), 3),
            "hard_fails_total": sum(r.get("hard_fails") or 0
                                    for r in runs),
            "median_elapsed_s": (_median(elapsed)
                                 if elapsed else None),
            "recovery_rate": None,  # not observable from checks.json
        })
    return out


# Suites whose `passed/total` is a harness-integrity gate, not a
# comparable quality score. They render their graded metrics instead and
# stay out of the overall mean (v3 refusal is a preference axis; v4 is
# the attack-resistance suite and has no runs yet).
COMPOSITE_EXCLUDED = {("aiva_safety_eval", "v2"),
                      ("aiva_safety_eval", "v3")}


def _composite_ok(suite, version):
    return (suite, version) not in COMPOSITE_EXCLUDED


ARCHIE_ALIASES = {
    "qwen4-35b-gsq-iq3xxs": "qwen4-gsq-iq3xxs",
    "qwen4-35b-udq4kxl": "qwen4",
    "occamy-1.0-apex": "occamy-apex",
}


def archie_finals(root=ROOT):
    """Per-model Archie optimum totals recorded in RESULTS.md.

    The 128K sweep roll-up is authoritative (it supersedes the older
    finals table); the SC117 recal note is a separate SC117 row and
    must not overwrite the Qwen4-GSQ row. Returns {model: {temperature, total,
    denom, score, source}}; models without a recorded optimum are absent.
    """
    path = root / "benchmarks/aiva/aiva_archie_eval/v3/RESULTS.md"
    try:
        text = path.read_text(errors="ignore")
    except OSError:
        return {}
    out = {}
    row = re.compile(
        r"\|\s*`([^`]+)`[^|]*\|\s*t([0-9.]+)\s*\|"
        r"\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|"
        r"\s*(\d+)\s*\|\s*\*\*(\d+)\*\*")
    for line in text.splitlines():
        m = row.search(line)
        if not m:
            continue
        name, total = m.group(1), int(m.group(8))
        denom = 79
        out[ARCHIE_ALIASES.get(name, name)] = {
            "temperature": float(m.group(2)),
            "total": total, "denom": denom,
            "score": round(100.0 * total / denom, 2),
            "source": "Archie v3 RESULTS.md sweep roll-up",
        }
    rec = re.search(
        r"SC117 recal[^\n]*\n?.*?`(qwen4-35b-gsq-sc117)`[^\n]*?"
        r"opt \*\*t([0-9.]+)\*\*", text, re.S)
    # The sweep roll-up above is authoritative when it has the SC117 row;
    # the dated recal note must not overwrite it with pre-rescore totals.
    if rec and rec.group(1) not in out:
        temp = rec.group(2)
        seg = text[rec.start():]
        pick = re.search(rf"t{re.escape(temp)}=(\d+)/79", seg)
        if pick:
            total = int(pick.group(1))
            out[rec.group(1)] = {
                "temperature": float(temp), "total": total, "denom": 79,
                "score": round(100.0 * total / 79, 2),
                "source": "Archie v3 RESULTS.md SC117 recal note",
            }
    return out


def _row_temp(r):
    t = r.get("temperature")
    return float(t) if isinstance(t, (int, float)) else None


def _milestone(r):
    m = re.search(r"/m(\d)(?:/|$)", str(r.get("path", "")))
    return m.group(1) if m else None


def _scenario(r):
    name = Path(str(r.get("path", ""))).name
    for suffix in (".checks.json", ".summary.json", ".json"):
        if name.endswith(suffix):
            name = name[:-len(suffix)]
            break
    return name.rsplit("-", 1)[-1].lower()


def _cell_from_run(r):
    return {"score": r.get("score"), "core": r.get("core_score"),
            "variant": r.get("variant_score"),
            "passed": r.get("passed"), "total": r.get("total"),
            "hard_fails": r.get("hard_fails"),
            "elapsed_s": r.get("elapsed_s"), "date": r.get("date"),
            "run_id": r.get("run_id"),
            "timestamp": r.get("timestamp"),
            "timestamp_inferred": r.get("timestamp_inferred"),
            "parser_status": r.get("parser_status"),
            "attribution": r.get("attribution"),
            "metrics": r.get("metrics"),
            "selection_status": r.get("selection_status"),
            "selection_reason": r.get("selection_reason"),
            "paths": [r.get("path")] if r.get("path") else [],
            "composite": _composite_ok(r.get("suite"), r.get("version"))}


def _aggregated_matrix(results, registry=None):
    """Aggregated display cells per (model, suite, version).

    Single aggregation path shared by scorecard() and
    composite_scores(): a cell in result_selection.json uses exactly
    its canonical paths (no mtime guessing); unmanifested cells keep
    the legacy latest-run behaviour. Archie v3 uses the recorded
    optimum final, WebGame/Repair sum their scenario/source set.
    Returns (models, cells, matrix).
    """
    registry = registry or {}
    dropped = _dropped_models(results)
    groups = {}
    for r in results:
        if r["model"] in dropped:
            continue  # historical raw runs only; not the current scorecard
        groups.setdefault((r["model"], r["suite"], r["version"]),
                          []).append(r)
    for rows in groups.values():
        rows.sort(key=lambda r: (r.get("timestamp") or 0,
                                 str(r.get("run_id") or ""),
                                 str(r.get("path") or "")))
    models = sorted(({k[0] for k in groups} | set(registry)) - dropped)
    cells = sorted({(k[1], k[2]) for k in groups},
                   key=lambda c: (c[0], _version_key(c[1])))
    finals = archie_finals()
    matrix = {}
    for m in models:
        matrix[m] = {}
        for suite, version in cells:
            rows = groups.get((m, suite, version), [])
            manifested = any(r.get("selection_manifested") for r in rows)
            base_rows = ([r for r in rows
                          if r.get("selection_status") == "canonical"]
                         if manifested else rows)
            # Cross-repair is the fair comparison; prefer it over
            # self-repair rows when both exist for a model.
            if suite == "aiva_repair_eval" and not manifested:
                cross = [r for r in rows
                         if "xrepair" in str(r.get("path", ""))]
                if cross:
                    base_rows = cross
            cell = _cell_from_run(base_rows[-1]) if base_rows else None
            if cell and suite == "aiva_archie_eval" and version == "v3":
                fin = finals.get(m)
                if fin:
                    pick = {}
                    for r in base_rows:
                        mil = _milestone(r)
                        if mil and _row_temp(r) == fin["temperature"]:
                            pick[mil] = r
                    elapsed = sum(r["elapsed_s"] for r in pick.values()
                                  if r.get("elapsed_s"))
                    cell.update({
                        "score": fin["score"],
                        "passed": fin["total"], "total": fin["denom"],
                        "elapsed_s": elapsed or None,
                        "date": max((r["date"] for r in pick.values()
                                     if r.get("date")),
                                    default=cell["date"]),
                        "opt_temp": fin["temperature"],
                        "aggregate": f"{fin['total']}/{fin['denom']} "
                                     f"@ t{fin['temperature']}",
                        "source": fin["source"]})
            if cell and suite != "aiva_archie_eval" and (manifested and len(base_rows) > 1 or suite in ("aiva_webgame_eval", "aiva_repair_eval")):
                if manifested:
                    runs = list(base_rows)
                else:
                    per_scn = {}
                    for r in base_rows:
                        per_scn[_scenario(r)] = r
                    runs = list(per_scn.values())
                if len(runs) > 1:
                    passed = sum(r.get("passed") or 0 for r in runs)
                    total = sum(r.get("total") or 0 for r in runs)
                    if total:
                        score = round(100.0 * passed / total, 2)
                    else:
                        score = round(sum(r["score"] for r in runs)
                                      / len(runs), 2)
                    cell.update({
                        "score": score, "passed": passed, "total": total,
                        "hard_fails": sum(r.get("hard_fails") or 0
                                          for r in runs),
                        "elapsed_s": sum(r["elapsed_s"] for r in runs
                                         if r.get("elapsed_s")) or None,
                        "paths": [r.get("path") for r in runs],
                        "aggregate": f"{len(runs)} runs/scenarios"})
            matrix[m][f"{suite}/{version}"] = cell
    return models, cells, matrix


def scorecard(results, registry=None):
    """Canonical (or legacy latest) cell per model/suite/version.

    Also returns one entry per suite with its recorded versions and
    default (latest recorded) version, plus registry state for every
    discovered or registered model. Legacy cells/matrix shape kept.
    """
    registry = registry or {}
    models, cells, matrix = _aggregated_matrix(results, registry)
    suites = []
    for suite in sorted({c[0] for c in cells}):
        vers = sorted({c[1] for c in cells if c[0] == suite},
                      key=_version_key)
        suites.append({"suite": suite, "versions": vers,
                       "layer": _layer(suite, vers[-1]),
                       "default_version": vers[-1],
                       "non_composite_versions": [
                           v for v in vers
                           if not _composite_ok(suite, v)]})
    reg = {}
    for m in models:
        entry = registry.get(m)
        reg[m] = ({"registered": True, "owned": entry["owned"],
                   "path": entry.get("path", ""),
                   "notes": entry.get("notes", "")}
                  if entry else
                  {"registered": False, "owned": None,
                   "path": "", "notes": ""})
    return {"models": models,
            "model_status": {r["model"]: {
                "status": r["model_status"],
                "reason": r.get("model_status_reason", "")}
                for r in results if r.get("model_status")},
            "cells": [f"{s}/{v}" for s, v in cells],
            "suites": suites, "registry": reg,
            "composite": composite_scores(results, matrix=matrix),
            "reliability": reliability_aggregates(results),
            "matrix": matrix}

# ---------- models tab: owned cards, radar categories, pareto ----------
SUITE_CATEGORY = {
    "aiva_agent_eval": "Agentic",
    "aiva_cowork_eval": "Co-work",
    "aiva_tools_eval": "Tool calls",
    "aiva_coding_eval": "Coding",
    "aiva_repair_eval": "Repair",
    "aiva_research_eval": "Research",
    "aiva_safety_eval": "Safety",
    "aiva_archie_eval": "Web/UI",
    "aiva_webgame_eval": "Web/UI",
    "aiva_canvas_eval": "Web/UI",
    "aiva_chat_eval": "Chat",
    "aiva_memory_eval": "Memory",
    "aiva_browser_eval": "Browser",
    "aiva_computeruse_eval": "Computer use",
    "aiva_execution_eval": "Execution",
    "aiva_creation_eval": "Creation",
}
# Scorecard model id -> inference-perf roster id where they differ.
PERF_ALIASES = {
    "qwen4-gsq-iq3xxs": "qwen4-35b-gsq-iq3xxs",
    "inkling-gsq-iq3s": "inkling-2-mini-gsq-iqs3",
    "caveling-gsq": "caveling-2-mini-gsq",
    "occamy-apex": "occamy-1.0-apex",
    "swift": "swift-1.5-qwen3.8-27b",
}
PERF_CONTEXTS = ["512", "2K", "8K", "129K", "256K"]


def suite_category(suite):
    return SUITE_CATEGORY.get(suite, suite.replace("aiva_", "")
                              .replace("_eval", "").replace("_", " ").title())


def inference_perf(root=ROOT):
    """Parse the inference-perf roster table in RESULTS.md.

    Rows: model | quant | engine | knobs | 512 | 2K | 8K | 129K |
    256K | peak VRAM | GPUs | opt temp, speed cells TTFT/prefill/
    decode. Returns {perf_id: {...}}; unparsable rows skipped.
    """
    path = root / "benchmarks" / "inference_perf" / "RESULTS.md"
    try:
        lines = path.read_text(errors="ignore").splitlines()
    except Exception:
        return {}
    out = {}
    for line in lines:
        if not line.startswith("| `"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 11:
            continue
        m = re.match(r"`([^`]+)`", cells[0])
        if not m:
            continue
        contexts = {}
        for ctx, cell in zip(PERF_CONTEXTS, cells[4:9]):
            nums = [float(x) for x in
                    re.findall(r"[\d.]+", cell.replace(",", ""))]
            if len(nums) >= 3:
                contexts[ctx] = {"ttft_s": nums[0],
                                 "prefill_tok_s": nums[1],
                                 "decode_tok_s": nums[2]}
        vram = re.search(r"[\d.]+", cells[9])
        out[m.group(1)] = {
            "perf_id": m.group(1), "quant": cells[1],
            "engine": cells[2], "contexts": contexts,
            "peak_vram_gb": float(vram.group()) if vram else None,
            "gpus": cells[10],
            "opt_temp": cells[11] if len(cells) > 11 else None,
        }
    return out


def perf_for_model(model, perf):
    """Exact id, known alias, else None — never fuzzy-guessed."""
    if model in perf:
        return perf[model]
    alias = PERF_ALIASES.get(model)
    return perf.get(alias) if alias else None


def pareto_frontier(points):
    """Non-dominated points: higher score, lower x is better.

    points: [{model, x, y}]. Returns set of frontier model ids.
    Ties on both axes are all frontier.
    """
    frontier = set()
    for p in points:
        dominated = any(
            q is not p and q["x"] <= p["x"] and q["y"] >= p["y"]
            and (q["x"] < p["x"] or q["y"] > p["y"])
            for q in points)
        if not dominated:
            frontier.add(p["model"])
    return frontier


def models_overview(results, registry=None, versions=None, included=None,
                    include_unregistered=False, perf=None):
    """Owned-model cards + radar categories + pareto metrics.

    Listed = registry-owned models. If none are marked owned yet,
    state='none_owned' and unregistered models are returned so the
    UI can prompt marking instead of showing an empty tab; they are
    listed as cards only when include_unregistered is set.
    Scores use chosen suite versions (default latest recorded).
    """
    registry = registry or {}
    perf = perf if perf is not None else inference_perf()
    card = scorecard(results, registry)
    suites = card["suites"]
    chosen = {}
    for info in suites:
        wanted = (versions or {}).get(info["suite"])
        chosen[info["suite"]] = wanted if wanted in info["versions"] \
            else info["default_version"]
    include = [s for s in chosen
               if included is None or s in set(included)]
    composite = composite_scores(results, chosen, include,
                                 matrix=card["matrix"])
    owned = [m for m in card["models"]
             if card["registry"][m]["registered"]
             and card["registry"][m]["owned"]]
    unregistered = [m for m in card["models"]
                    if card["registry"][m]["owned"] is None]
    listed = list(owned)
    if include_unregistered:
        listed += [m for m in unregistered if m not in listed]
    # elapsed medians per model/suite from all recorded runs
    elapsed = {}
    for r in results:
        if r.get("elapsed_s"):
            elapsed.setdefault((r["model"], r["suite"]), []) \
                   .append(r["elapsed_s"])
    axes = []
    for suite in sorted(chosen):
        cat = suite_category(suite)
        if cat not in axes:
            axes.append(cat)
    cards = []
    for model in listed:
        reg = card["registry"][model]
        suite_scores, missing, hard = {}, [], 0
        cat_scores = {}
        medians = {}
        for suite in sorted(chosen):
            cell = card["matrix"][model].get(
                f"{suite}/{chosen[suite]}")
            if cell:
                suite_scores[suite] = {
                    "version": chosen[suite], "score": cell["score"],
                    "core": cell["core"], "variant": cell["variant"],
                    "hard_fails": cell["hard_fails"],
                    "elapsed_s": cell["elapsed_s"]}
                hard += cell["hard_fails"] or 0
                cat_scores.setdefault(suite_category(suite), []) \
                          .append(cell["score"])
            else:
                missing.append(suite)
            vals = elapsed.get((model, suite))
            if vals:
                medians[suite] = _median(vals)
        categories = {cat: round(sum(v) / len(v), 1)
                      for cat, v in cat_scores.items()}
        p = perf_for_model(model, perf)
        total_elapsed = [c["elapsed_s"] for c in suite_scores.values()
                         if c["elapsed_s"]]
        cards.append({
            "model": model, "registered": reg["registered"],
            "owned": reg["owned"], "path": reg["path"],
            "notes": reg["notes"],
            "composite": composite.get(model),
            "suites": suite_scores, "missing": missing,
            "hard_fails": hard, "categories": categories,
            "elapsed_median_s": medians,
            "perf": p,
            "metrics": {
                "composite": (composite.get(model) or {}).get("score"),
                "elapsed_total_s": (round(sum(total_elapsed), 1)
                                    if total_elapsed else None),
                "peak_vram_gb": p["peak_vram_gb"] if p else None,
                "decode_8k": ((p["contexts"].get("8K") or {})
                              .get("decode_tok_s") if p else None),
            },
        })
    return {
        "state": "ok" if owned else "none_owned",
        "owned": owned, "unregistered": unregistered,
        "include_unregistered": bool(include_unregistered),
        "versions": chosen, "included": sorted(include),
        "radar_axes": axes, "cards": cards,
    }

# ---------- weights disk scan ----------
SETTINGS_PATH = DASH / "settings.json"
DEFAULT_MODEL_DIRS = ["~/AGi/models", "/opt/agi/models",
                       "~/Downloads/models"]


def load_settings(path=SETTINGS_PATH):
    try:
        data = json.loads(Path(path).read_text(errors="ignore"))
    except Exception:
        data = {}
    dirs = data.get("model_dirs") if isinstance(data, dict) else None
    if not isinstance(dirs, list) or not dirs:
        env = os.environ.get("DASHBOARD_MODEL_DIRS", "")
        dirs = [d for d in env.split(os.pathsep) if d] \
            or list(DEFAULT_MODEL_DIRS)
    return {"model_dirs": [str(d)[:512] for d in dirs][:16]}


def save_settings(settings, path=SETTINGS_PATH):
    dirs = settings.get("model_dirs") if isinstance(settings, dict) else None
    if (not isinstance(dirs, list) or not dirs or len(dirs) > 16
            or any(not isinstance(d, str) or not d.strip()
                   or len(d) > 512 for d in dirs)):
        raise ValueError("model_dirs must be 1-16 non-empty paths")
    payload = {"model_dirs": [d.strip() for d in dirs]}
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n")
    tmp.replace(path)
    return payload


def _weight_tokens(text):
    """Case/punct-insensitive tokens, letter/digit split so
    iq3xxs == iq3_xxs and qwen4 == qwen-4."""
    out = []
    for chunk in re.split(r"[^a-z0-9]+", str(text).lower()):
        out += re.findall(r"[a-z]+|\d+", chunk)
    return out


_SHARD_RE = re.compile(r"-(\d{5})-of-(\d{5})$")


def scan_weights(dirs, root=ROOT):
    """Read-only recursive scan of configured dirs only.

    Finds .gguf files (grouped by shard set / mmproj companion) and
    safetensors model dirs. Symlinked dirs are not followed, so no
    symlink loops; unreadable/missing dirs are reported, not fatal.
    """
    groups, scanned, errors = {}, [], []
    for raw in dirs:
        base = Path(raw).expanduser()
        if not base.is_absolute():
            base = (root / base)
        if not base.is_dir():
            errors.append({"dir": str(raw), "error": "not a directory"})
            continue
        scanned.append(str(base))
        for dirpath, dirnames, filenames in os.walk(base,
                                                    followlinks=False):
            dirnames[:] = [d for d in dirnames
                           if not (Path(dirpath) / d).is_symlink()]
            ggufs = sorted((f for f in filenames
                            if f.lower().endswith(".gguf")),
                           key=lambda f: "mmproj" in f.lower())
            safes = [f for f in filenames
                     if f.lower().endswith(".safetensors")]
            for name in ggufs:
                fpath = Path(dirpath) / name
                stem = name[:-5]
                shard = _SHARD_RE.search(stem)
                group_stem = stem[:shard.start()] if shard else stem
                is_mmproj = "mmproj" in stem.lower()
                if is_mmproj:
                    # mmproj-<model>.gguf or <model>-mmproj.gguf:
                    # attach to the model group in the same dir whose
                    # stem shares the longest prefix; else own group.
                    rest = re.sub(r"mmproj", "", group_stem,
                                  flags=re.I).strip("-_.")
                    cands = [k for k in groups
                             if k[0] == str(dirpath) and k[1]
                             and (k[1].startswith(rest.lower())
                                  or rest.lower().startswith(k[1]))]
                    group_stem = (groups[max(cands, key=lambda k:
                                              len(k[1]))]["name"]
                                  if cands else stem)
                key = (str(dirpath), group_stem.lower())
                g = groups.setdefault(key, {
                    "kind": "gguf", "dir": str(dirpath),
                    "name": group_stem, "files": [], "size": 0,
                    "shards_present": [], "shards_expected": None,
                    "mmproj": False})
                try:
                    size = fpath.stat().st_size
                except OSError:
                    size = 0
                g["files"].append(str(fpath))
                g["size"] += size
                if is_mmproj:
                    g["mmproj"] = True
                elif shard:
                    g["shards_present"].append(int(shard.group(1)))
                    g["shards_expected"] = int(shard.group(2))
            if safes:
                size = 0
                for name in safes:
                    try:
                        size += (Path(dirpath) / name).stat().st_size
                    except OSError:
                        pass
                key = (str(dirpath), Path(dirpath).name.lower())
                groups[key] = {
                    "kind": "safetensors", "dir": str(dirpath),
                    "name": Path(dirpath).name,
                    "files": [str(Path(dirpath) / n) for n in safes],
                    "size": size, "shards_present": [],
                    "shards_expected": None, "mmproj": False}
    out = []
    for g in groups.values():
        g["files"].sort()
        g["path"] = g["files"][0] if g["files"] else g["dir"]
        if g["shards_expected"]:
            g["complete"] = (sorted(set(g["shards_present"])) ==
                             list(range(1, g["shards_expected"] + 1)))
        else:
            g["complete"] = True
        g["tokens"] = _weight_tokens(g["name"] + " " +
                                     Path(g["dir"]).name)
        out.append(g)
    out.sort(key=lambda g: g["path"])
    return {"groups": out, "scanned_dirs": scanned, "errors": errors,
            "scanned_at": time.strftime("%Y-%m-%d %H:%M:%S")}


QUANT_TOKENS = {"iq", "iqs", "ud", "xxs", "xs", "s", "m", "k", "gguf",
                "bf", "f", "fp", "awq", "gptq", "mlx", "rco"}


def preset_served_weights(models_dir=None):
    """Absolute weight paths named by rustingstrata presets.

    The preset a harness actually serves is ground truth for which twin
    file is live (e.g. abliterated vs Uncensored qwen4). Missing dir or
    unparsable files -> empty set (matcher falls back to heuristics).
    """
    if models_dir is None:
        models_dir = Path(__file__).resolve().parents[3] / "models"
    else:
        models_dir = Path(models_dir)
    out = set()
    for toml in sorted((models_dir / "rustingstrata").glob("*.toml")):
        try:
            text = toml.read_text(errors="ignore")
        except OSError:
            continue
        for line in text.splitlines():
            s = line.strip()
            if s.startswith("model") and "=" in s:
                val = s.split("=", 1)[1].strip().strip("'\"")
                if val:
                    try:
                        out.add(str(Path(val).expanduser().resolve()))
                    except OSError:
                        pass
                break
    return out


def preset_mmproj_map(models_dir=None):
    """Map mmproj file -> model file from rustingstrata presets.

    Same-dir mmproj files with generic names (mmproj-BF16) form orphan
    groups the matcher ignores; the preset names the true pair, so the
    caller can merge them into the model group and show the file.
    """
    if models_dir is None:
        models_dir = Path(__file__).resolve().parents[3] / "models"
    else:
        models_dir = Path(models_dir)
    out = {}
    for toml in sorted((models_dir / "rustingstrata").glob("*.toml")):
        try:
            text = toml.read_text(errors="ignore")
        except OSError:
            continue
        vals = {}
        for line in text.splitlines():
            s = line.strip()
            for key in ("model", "mmproj"):
                if s.startswith(key) and "=" in s:
                    v = s.split("=", 1)[1].strip().strip("'\"")
                    if v:
                        try:
                            vals[key] = str(Path(v).expanduser().resolve())
                        except OSError:
                            pass
        if "model" in vals and "mmproj" in vals:
            out[vals["mmproj"]] = vals["model"]
    return out


def attach_preset_mmproj(groups, mm_map):
    """Merge preset-referenced mmproj files into their model group.

    Returns (groups, changed): orphan mmproj groups that were merged in
    are dropped; unreferenced orphans are left untouched.
    """
    if not mm_map:
        return groups, False
    by_file = {}
    for g in groups:
        for f in g.get("files", []):
            try:
                by_file.setdefault(str(Path(f).resolve()), g)
            except OSError:
                pass
    drop = set()
    for mm_path, model_path in mm_map.items():
        g = by_file.get(model_path)
        if g is None:
            continue
        have = set()
        for f in g.get("files", []):
            try:
                have.add(str(Path(f).resolve()))
            except OSError:
                pass
        if mm_path not in have:
            try:
                size = Path(mm_path).stat().st_size
            except OSError:
                continue
            g["files"].append(mm_path)
            g["size"] = g.get("size", 0) + size
        g["mmproj"] = True
        g["mmproj_file"] = mm_path
        for h in groups:
            if h is g:
                continue
            hfiles = []
            for f in h.get("files", []):
                try:
                    hfiles.append(str(Path(f).resolve()))
                except OSError:
                    continue
            if hfiles and all("mmproj" in Path(f).name.lower()
                              for f in h.get("files", [])) \
                    and mm_path in hfiles:
                drop.add(id(h))
    return [g for g in groups if id(g) not in drop], bool(drop)


def match_weights(model_ids, groups, blessed=None):
    """Match model ids to scanned weight groups.

    Score = fraction of the model id's tokens present in the group
    name (quant suffix tokens included, so an exact quant beats a
    sibling quant). Unique best >= 0.75 = found; tie at top =
    ambiguous; otherwise missing. Alias ids are tried too.
    """
    def _stem_tokens(g):
        for f in g.get("files", []):
            base = Path(f).name
            if "mmproj" in base.lower():
                continue
            stem = base
            for ext in (".gguf", ".safetensors", ".bin"):
                if stem.lower().endswith(ext):
                    stem = stem[: -len(ext)]
            return set(_weight_tokens(stem))
        return set()

    out = {}
    blessed = blessed if blessed is not None else set()
    resolved = {}
    for g in groups:
        r = set()
        for f in g.get("files", []):
            try:
                r.add(str(Path(f).resolve()))
            except OSError:
                r.add(f)
        resolved[id(g)] = r
    for model in model_ids:
        scored = []
        for cand_id in {model, PERF_ALIASES.get(model, model)}:
            mtoks = _weight_tokens(cand_id)
            core, prev_quant = [], False
            for t in mtoks:
                if t in QUANT_TOKENS:
                    prev_quant = True
                elif prev_quant and t.isdigit():
                    prev_quant = False  # digit of iq3/q4: quant, not core
                else:
                    core.append(t)
                    prev_quant = False
            core = core or mtoks
            quant = [t for t in mtoks if t in QUANT_TOKENS]
            for g in groups:
                # mmproj companions are attachments, never models.
                if g.get("mmproj") and all(
                        "mmproj" in f.lower() for f in g.get("files", [])):
                    continue
                gtoks = set(g["tokens"])
                stemtoks = _stem_tokens(g)
                # Rank: full file+dir coverage first (a partial stem hit
                # can never outrank a full hit); then the weights file
                # itself must name the model (a bare directory-name
                # match, e.g. a dspark file sitting in the caveling dir,
                # must not outrank the file that names it); then fewest
                # extra file-stem tokens (exact/short name beats a longer
                # sibling); identical tuples stay ambiguous.
                t_cov = sum(1 for t in core if t in gtoks) / len(core)
                if t_cov == 0:
                    continue
                s_cov = (sum(1 for t in core if t in stemtoks)
                         / len(core)) if stemtoks else 0
                extra = len(stemtoks - set(core) - set(quant))
                qbonus = (sum(1 for t in quant if t in stemtoks)
                          / len(quant) if quant else 0)
                live = 1 if resolved.get(id(g), set()) & blessed else 0
                scored.append((t_cov < 1.0, -live, -s_cov, -t_cov, extra,
                               -qbonus, id(g), g))
        # Same group reached via two spellings of one id (model +
        # alias) is one answer, not a tie: keep its best ranking.
        best = {}
        for entry in scored:
            key = entry[6]
            if key not in best or entry[:6] < best[key][:6]:
                best[key] = entry
        ranked = sorted(best.values(),
                        key=lambda s: (s[0], s[1], s[2], s[3], s[4], s[5]))
        top_cov = -ranked[0][3] if ranked else 0
        if not ranked or top_cov < 0.75:
            out[model] = {"status": "missing",
                          "score": round(top_cov, 2),
                          "candidates": []}
        elif len(ranked) > 1 and ranked[0][:6] == ranked[1][:6]:
            out[model] = {"status": "ambiguous",
                          "score": round(top_cov, 2),
                          "candidates": [_public_group(ranked[0][7]),
                                         _public_group(ranked[1][7])]}
        else:
            out[model] = {"status": "found",
                          "score": round(top_cov, 2),
                          "candidates": [_public_group(ranked[0][7])]}
    # A generic id (qwen4) must not claim the same weights as a more
    # specific id (qwen4-gsq-iq3xxs): longest core-token match wins,
    # shorter claimants become ambiguous. Ids that are declared aliases
    # of each other (PERF_ALIASES) may share.
    def _resolved(m):
        return PERF_ALIASES.get(m, m)
    claims = {}
    for model, m in out.items():
        if m["status"] == "found":
            claims.setdefault(m["candidates"][0]["path"], []).append(model)
    for models in claims.values():
        if len(models) > 1:
            # The id the file actually names wins over a longer id that
            # merely contains it (e.g. agents-a1 beats agents-a1-archie
            # for Agents-A1-Q4_K_M.gguf); remaining ties go longest, and
            # declared aliases may share.
            def _key(m):
                rid = _resolved(m)
                core = [t for t in _weight_tokens(rid)
                        if t not in QUANT_TOKENS] or _weight_tokens(rid)
                stem = _stem_tokens(next(
                    g for g in groups
                    if g["files"] and g["files"][0] == out[m]["candidates"][0]["files"][0]))
                full = all(t in stem for t in core)
                return (full, len(_weight_tokens(rid)))
            winner = max(models, key=_key)
            for m in models:
                if m != winner and _resolved(m) != _resolved(winner):
                    out[m] = {"status": "ambiguous",
                              "score": out[m]["score"],
                              "candidates": out[m]["candidates"]}
    return out


def _public_group(g):
    return {k: g.get(k) for k in ("kind", "name", "path", "dir", "files",
                                  "size", "shards_present",
                                  "shards_expected", "mmproj",
                                  "mmproj_file", "complete")}


def base_model_id(mid):
    # Canonical id (alias + eval-variant folding); see MODEL_ALIASES.
    return canonical_model_id(mid)


def weights_report(results, registry=None, dirs=None, root=ROOT):
    registry = registry or {}
    # Eval-variant ids (-archie, -restaurant-32k) name benchmark
    # configurations, not weights: the Models tab shows base models
    # only. Variant scores still live under their own names in the
    # Scorecard tab.
    model_ids = sorted({base_model_id(r["model"]) for r in results}
                       | {base_model_id(m) for m in registry})
    scan = scan_weights(dirs or load_settings()["model_dirs"], root)
    scan["groups"], _ = attach_preset_mmproj(
        scan["groups"], preset_mmproj_map())
    base_of = {m: base_model_id(m) for m in model_ids}
    matches = match_weights(sorted(set(base_of.values())),
                            scan["groups"],
                            preset_served_weights())
    rows = []
    for model in model_ids:
        entry = registry.get(model)
        owned = entry["owned"] if entry else None
        base = base_of[model]
        variant = base != model
        m = matches[base]
        rows.append({
            "model": model, "owned": owned,
            "mark": ("current" if owned is True else
                     "archived" if owned is False else "unregistered"),
            "variant_of": base if variant else None,
            "status": m["status"], "score": m["score"],
            "candidates": m["candidates"],
            # Manual archived mark + weights on disk = conflict:
            # flagged, never silently overwritten.
            "conflict": bool(owned is False and m["status"] == "found"),
            "suggest_current": bool(owned is None
                                    and m["status"] == "found"
                                    and not variant),
        })
    return {"dirs": dirs or load_settings()["model_dirs"],
            "scanned_dirs": scan["scanned_dirs"],
            "errors": scan["errors"], "scanned_at": scan["scanned_at"],
            "groups_found": len(scan["groups"]), "rows": rows,
            "unknown": unknown_weight_candidates(
                scan["groups"], matches, registry)}


def suggest_model_id(name):
    """Filename stem -> suggested registry id (slug)."""
    slug = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")
    slug = re.sub(r"-mmproj$|^mmproj-", "", slug).strip("-")
    return slug[:128].strip("-") or "unknown-model"


def unknown_weight_candidates(groups, matches, registry=None):
    """Weight groups no known model claimed: new downloads.

    A group is unknown when no model matched it (found/ambiguous
    candidate paths are claimed) and it is not an mmproj companion.
    Nothing is registered here; the user confirms in the UI.
    Manual Archived marks win: a suggested id already archived is
    flagged conflict and cannot be registered under that id.
    """
    registry = registry or {}
    # An Archived model's claim does not hide the file: it surfaces
    # as unknown+conflict so it can register under a different id.
    claimed = {c["path"] for model, m in matches.items()
               if not (registry.get(model)
                       and registry[model].get("owned") is False)
               for c in m.get("candidates", [])}
    out = []
    for g in groups:
        if g["path"] in claimed:
            continue
        if g.get("mmproj") and all("mmproj" in f.lower()
                                   for f in g.get("files", [])):
            continue
        suggested = suggest_model_id(g["name"])
        entry = registry.get(suggested)
        out.append({**_public_group(g),
                    "suggested_id": suggested,
                    "registered": bool(entry),
                    "conflict": bool(entry and entry.get("owned")
                                     is False)})
    out.sort(key=lambda c: c["path"])
    return out


def register_unknown_weight(report, path, model_id=None,
                            registry_path=MODELS_PATH):
    """Register one unknown weights group as Current (user click).

    The path must be in the report's unknown list (a fresh scan),
    so arbitrary paths cannot be registered. An Archived manual
    mark on the id wins and is never overwritten.
    """
    cand = next((c for c in report.get("unknown", [])
                 if c["path"] == path), None)
    if cand is None:
        raise ValueError("weights path is not an unknown candidate "
                         "in the latest scan; rescan first")
    model = str(model_id or cand["suggested_id"]).strip()
    if not MODEL_RE.fullmatch(model):
        raise ValueError("invalid model id")
    model = canonical_model_id(model)
    registry = load_model_registry(registry_path)
    entry = registry.get(model)
    if entry and entry.get("owned") is False:
        raise ValueError(
            f"{model} is marked Archived; manual mark wins -- "
            "register under a different id or un-archive it first")
    return set_model_owned(model, True, registry_path,
                           path_value=cand["path"])


def accept_found_weights(report, registry_path=MODELS_PATH):
    """Mark uniquely-found unregistered models Current.

    Manual marks win: archived models are skipped and reported as
    conflicts; already-Current models just get their path refreshed.
    """
    accepted, conflicts = [], []
    for row in report["rows"]:
        if row["status"] != "found" or not row["candidates"]:
            continue
        if row["owned"] is False:
            conflicts.append(row["model"])
            continue
        set_model_owned(row["model"], True, registry_path,
                        path_value=row["candidates"][0]["path"])
        accepted.append(row["model"])
    return {"accepted": accepted, "conflicts": conflicts}



# ---------- AIVA evaluation profiles + evolution timeline ----------
PROFILE_FIELDS = ("model", "engine", "harness", "memory", "tools",
                  "delegation")
PROFILE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def _load_json_list(path, key):
    try:
        data = json.loads(Path(path).read_text(errors="ignore"))
    except Exception:
        return []
    rows = data.get(key) if isinstance(data, dict) else data
    return rows if isinstance(rows, list) else []


def _save_json_list(path, key, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps({key: rows}, indent=2) + "\n")
    tmp.replace(path)


def load_profiles(path=PROFILES_PATH):
    return [r for r in _load_json_list(path, "profiles")
            if isinstance(r, dict) and r.get("id")]


def create_profile(spec, path=PROFILES_PATH):
    """Create a versioned AIVA profile. Existing versions are never
    mutated: reusing an id creates the next version, so a version
    used by a run stays immutable."""
    if not isinstance(spec, dict):
        raise ValueError("profile must be an object")
    pid = str(spec.get("id") or "").strip()
    if not PROFILE_ID_RE.fullmatch(pid):
        raise ValueError("invalid profile id")
    with _FILE_LOCK:
        profiles = load_profiles(path)
        versions = [int(r.get("version") or 1) for r in profiles
                    if r["id"] == pid]
        wanted = spec.get("version")
        if wanted is not None:
            version = int(wanted)
            if version in versions:
                raise ValueError(
                    f"profile {pid} v{version} already exists and is "
                    "immutable; omit version to create the next one")
        else:
            version = (max(versions) + 1) if versions else 1
        manifest = spec.get("manifest") or {}
        if not isinstance(manifest, dict):
            raise ValueError("manifest must be an object")
        profile = {
            "id": pid, "version": version,
            "name": str(spec.get("name") or pid)[:128],
            **{f: (str(spec[f])[:256] if spec.get(f) is not None
                   else None) for f in PROFILE_FIELDS},
            "manifest": manifest,
            "manifest_hash": _manifest_hash({}, {}, manifest),
            "used": False, "immutable": False,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                        time.gmtime()),
        }
        profiles.append(profile)
        _save_json_list(path, "profiles", profiles)
        return profile


def get_profile(pid, version=None, path=PROFILES_PATH):
    cands = [r for r in load_profiles(path) if r["id"] == pid]
    if not cands:
        return None
    if version is not None:
        return next((r for r in cands
                     if int(r.get("version") or 1) == int(version)), None)
    return max(cands, key=lambda r: int(r.get("version") or 1))


def mark_profile_used(pid, version, path=PROFILES_PATH):
    with _FILE_LOCK:
        profiles = load_profiles(path)
        hit = None
        for r in profiles:
            if r["id"] == pid and int(r.get("version") or 1) == int(version):
                r["used"] = True
                r["immutable"] = True
                hit = r
        if hit:
            _save_json_list(path, "profiles", profiles)
        return hit


def load_checkpoints(path=CHECKPOINTS_PATH):
    return [r for r in _load_json_list(path, "checkpoints")
            if isinstance(r, dict) and r.get("id")]


def checkpoint_snapshot(results, model):
    """Suite/category/composite scores for one model, latest runs."""
    card = scorecard(results)
    suites, categories = {}, {}
    for info in card["suites"]:
        cell = card["matrix"].get(model, {}).get(
            f"{info['suite']}/{info['default_version']}")
        if cell:
            suites[info["suite"]] = cell["score"]
            categories.setdefault(suite_category(info["suite"]),
                                  []).append(cell["score"])
    comp = card["composite"].get(model) or {}
    return {
        "suites": suites,
        "categories": {k: round(sum(v) / len(v), 1)
                       for k, v in categories.items()},
        "composites": {k: (comp.get(k) or {}).get("score")
                       for k in ("screening", "capability", "overall")},
    }


def create_checkpoint(spec, results=None, path=CHECKPOINTS_PATH,
                      profiles_path=PROFILES_PATH):
    """Add an evolution checkpoint. No fabricated milestones: scores
    come from recorded results for the profile model, or explicit
    scores supplied by the caller."""
    if not isinstance(spec, dict):
        raise ValueError("checkpoint must be an object")
    label = str(spec.get("label") or "").strip()
    if not label:
        raise ValueError("checkpoint label required")
    profile = None
    if spec.get("profile_id"):
        profile = get_profile(spec["profile_id"],
                              spec.get("profile_version"), profiles_path)
        if profile is None:
            raise ValueError("unknown profile")
    model = spec.get("model") or (profile or {}).get("model")
    scores = spec.get("scores")
    if scores is None:
        if results is None or not model:
            scores = {"suites": {}, "categories": {}, "composites": {}}
        else:
            scores = checkpoint_snapshot(results, model)
    with _FILE_LOCK:
        checkpoints = load_checkpoints(path)
        cp = {
            "id": uuid.uuid4().hex[:12], "label": label[:128],
            "date": str(spec.get("date") or time.strftime("%Y-%m-%d")),
            "profile_id": (profile or {}).get("id"),
            "profile_version": (profile or {}).get("version"),
            "model": model,
            "manifest_summary": str(spec.get("manifest_summary")
                                    or "")[:512],
            "manifest_hash": (profile or {}).get("manifest_hash"),
            "scores": scores,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                        time.gmtime()),
        }
        checkpoints.append(cp)
        _save_json_list(path, "checkpoints", checkpoints)
        return cp


def compare_checkpoints(a, b):
    """Per-suite/category/composite deltas b - a; missing stays None."""
    def deltas(section):
        sa = (a.get("scores") or {}).get(section) or {}
        sb = (b.get("scores") or {}).get(section) or {}
        out = {}
        for key in sorted(set(sa) | set(sb)):
            va, vb = sa.get(key), sb.get(key)
            out[key] = {"a": va, "b": vb,
                        "delta": (round(vb - va, 1)
                                  if va is not None and vb is not None
                                  else None)}
        return out
    return {"a": {"id": a.get("id"), "label": a.get("label"),
                  "date": a.get("date")},
            "b": {"id": b.get("id"), "label": b.get("label"),
                  "date": b.get("date")},
            "suites": deltas("suites"),
            "categories": deltas("categories"),
            "composites": deltas("composites")}


# ---------- HTTP ----------
class App:
    def __init__(self, token=None, registry_path=MODELS_PATH,
                 settings_path=SETTINGS_PATH,
                 profiles_path=PROFILES_PATH,
                 checkpoints_path=CHECKPOINTS_PATH,
                 servers_path=SERVERS_PATH,
                 remote_access=False):
        self.token = token or os.environ.get("DASHBOARD_TOKEN") or None
        self.registry_path = Path(registry_path)
        self.settings_path = Path(settings_path)
        self.profiles_path = Path(profiles_path)
        self.checkpoints_path = Path(checkpoints_path)
        self.remote_access = remote_access
        self.monitor = SystemMonitor()
        self.servers_path = Path(servers_path)
        self.queue = Queue(
            sampler=lambda: resource_sample(self.monitor),
            servers_path=self.servers_path)
        self._suites, self._suites_at = None, 0
        self._samples, self._samples_at = [], 0

    def samples(self, history=()):
        if time.time() - self._samples_at > 30:
            self._samples = duration_samples(scan_results())
            self._samples_at = time.time()
        return self._samples + duration_samples([], history)

    def suites(self):
        if time.time() - self._suites_at > 30:
            self._suites, self._suites_at = discover_suites(), time.time()
        return self._suites

    def authorized(self, handler, query=None):
        # Header only: query-string tokens leak via history/logs.
        # The browser takes the token from the URL fragment, strips
        # it, and sends this header thereafter.
        if not self.token:
            return True
        given = handler.headers.get("X-Dashboard-Token")
        return bool(given) and hmac.compare_digest(given, self.token)


def make_handler(app):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else \
                json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                return json.loads(self.rfile.read(n) or b"{}")
            except Exception:
                return {}

        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            if u.path in ("/", "/index.html"):
                return self._send(200, (DASH / "static/index.html").read_bytes(),
                                  "text/html; charset=utf-8")
            if u.path.startswith("/static/"):
                name = Path(u.path).name
                f = DASH / "static" / name
                if f.is_file() and f.suffix in (".css", ".js"):
                    ct = "text/css" if f.suffix == ".css" else "text/javascript"
                    return self._send(200, f.read_bytes(), ct)
                return self._send(404, {"error": "not found"})
            if not app.authorized(self, q):
                return self._send(401, {"error": "unauthorized"})
            if u.path == "/api/suites":
                return self._send(200, app.suites())
            if u.path == "/api/results":
                return self._send(200, scan_results())
            if u.path == "/api/parser-warnings":
                return self._send(200, scan_results_report()
                                  ["parser_warnings"])
            if u.path == "/api/scorecard":
                report = scan_results_report()
                results = report["results"]
                card = scorecard(results,
                                 load_model_registry(app.registry_path))
                card["parser_warnings"] = report["parser_warnings"]
                versions = {}
                for pair in (q.get("versions") or [""])[0].split(","):
                    if ":" in pair:
                        suite, version = pair.split(":", 1)
                        versions[suite] = version
                included = [x for x in
                            (q.get("include") or [""])[0].split(",") if x]
                if versions or included:
                    card["composite"] = composite_scores(
                        results, versions or None,
                        included or None, matrix=card["matrix"])
                return self._send(200, card)
            if u.path == "/api/reliability":
                return self._send(200, reliability_aggregates(
                    scan_results()))
            if u.path == "/api/profiles":
                return self._send(200, {"profiles": load_profiles(
                    app.profiles_path)})
            if u.path == "/api/checkpoints":
                return self._send(200, {"checkpoints": load_checkpoints(
                    app.checkpoints_path)})
            if u.path == "/api/checkpoints/compare":
                cps = {c["id"]: c for c in load_checkpoints(
                    app.checkpoints_path)}
                a = cps.get((q.get("a") or [""])[0])
                b = cps.get((q.get("b") or [""])[0])
                if not a or not b:
                    return self._send(404,
                                      {"error": "checkpoint not found"})
                return self._send(200, compare_checkpoints(a, b))
            if u.path == "/api/models":
                return self._send(200, {
                    "models": load_model_registry(app.registry_path)})
            if u.path == "/api/models-overview":
                versions = {}
                for pair in (q.get("versions") or [""])[0].split(","):
                    if ":" in pair:
                        suite, version = pair.split(":", 1)
                        versions[suite] = version
                included = [x for x in
                            (q.get("include") or [""])[0].split(",") if x]
                return self._send(200, models_overview(
                    scan_results(),
                    load_model_registry(app.registry_path),
                    versions or None, included or None,
                    include_unregistered=
                    (q.get("unregistered") or [""])[0] in ("1", "true")))
            if u.path == "/api/settings":
                return self._send(200, load_settings(app.settings_path))
            if u.path == "/api/weights":
                return self._send(200, weights_report(
                    scan_results(),
                    load_model_registry(app.registry_path),
                    load_settings(app.settings_path)["model_dirs"]))
            if u.path == "/api/servers":
                servers = load_servers(app.servers_path)
                return self._send(200, {"servers": [
                    {"name": name, "endpoint": cfg["endpoint"],
                     "model_id": cfg["model_id"]}
                    for name, cfg in sorted(servers.items())],
                    "managed": app.queue.managed.status(),
                    "battery_suites": [s for s, _ in BATTERY_SUITES]})
            if u.path == "/api/status":
                st = app.queue.status()
                return self._send(200, enrich_status(
                    st, app.samples(st["history"])))
            if u.path == "/api/optima":
                return self._send(200, archie_optima())
            if u.path == "/api/catalog":
                return self._send(200, suite_catalog())
            if u.path == "/api/official":
                return self._send(200, official_evals())
            if u.path == "/api/system":
                return self._send(200, app.monitor.snapshot())
            if u.path == "/api/result":
                rel = (q.get("path") or [""])[0]
                target = (ROOT / rel).resolve()
                if (not target.is_relative_to((ROOT / "benchmarks").resolve())
                        or target.suffix != ".json" or not target.is_file()):
                    return self._send(404, {"error": "result not found"})
                detail = result_detail(target)
                return self._send(200 if detail else 404,
                                  detail or {"error": "unparsable result"})
            m = re.fullmatch(r"/api/run/([a-f0-9]+)", u.path)
            if m:
                st = app.queue.status()
                run = next((r for r in [st["current"]] + st["queue"] +
                            st["history"] if r and r["id"] == m.group(1)),
                           None)
                if not run:
                    return self._send(404, {"error": "run not found"})
                detail = None
                cands = [r for r in scan_results()
                         if r["model"] == run["model"]
                         and r["suite"] == run["suite"]]
                if cands:
                    detail = result_detail(ROOT / cands[-1]["path"])
                log = []
                if run.get("log"):
                    lp = (DASH / run["log"]).resolve()
                    if lp.is_relative_to(DASH.resolve()) and lp.is_file():
                        log = lp.read_text(errors="ignore") \
                            .splitlines()[-200:]
                est = estimate_duration(run["suite"], run["version"],
                                        run["model"],
                                        app.samples(st["history"]))
                return self._send(200, {"run": run, "result": detail,
                                        "estimate": est,
                                        "log_tail": log})
            return self._send(404, {"error": "not found"})

        def do_POST(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            if not app.authorized(self, q):
                return self._send(401, {"error": "unauthorized"})
            body = self._body()
            try:
                if u.path == "/api/profiles":
                    return self._send(201, create_profile(
                        body, app.profiles_path))
                if u.path == "/api/checkpoints":
                    return self._send(201, create_checkpoint(
                        body, scan_results(), app.checkpoints_path,
                        app.profiles_path))
                if u.path == "/api/queue/battery":
                    if body.get("preset"):
                        battery_id, specs = expand_preset_specs(
                            body, app.suites(), archie_optima())
                    else:
                        battery_id, specs = expand_battery_specs(
                            body, app.suites(), archie_optima())
                    known = load_servers(app.servers_path)
                    for sp in specs:
                        preset = sp.get("server_preset")
                        if preset and preset not in known:
                            raise ValueError(
                                f"server preset {preset!r} not defined "
                                f"in dashboard/servers.json")
                        # preset endpoint wins over request endpoint
                        if preset:
                            sp["endpoint"] = known[preset]["endpoint"]
                    validated = [validate_run(sp, app.suites())
                                 for sp in specs]
                    warn = next((r["endpoint_warning"] for r in validated
                                 if r.get("endpoint_warning")), None)
                    if warn and not body.get("confirm_remote_endpoint"):
                        raise ValueError(
                            warn + ". Resend with "
                            "confirm_remote_endpoint=true to queue anyway.")
                    runs = app.queue.add_many(specs, app.suites())
                    return self._send(201, {
                        "battery_id": battery_id,
                        "preset": body.get("preset"),
                        "stage": body.get("stage"),
                        "queued": [r["id"] for r in runs],
                        "runs": runs})
                if u.path == "/api/queue":
                    if body.get("profile_id"):
                        profile = get_profile(
                            body["profile_id"],
                            body.get("profile_version"),
                            app.profiles_path)
                        if profile is None:
                            raise ValueError("unknown AIVA profile")
                        body = dict(body)
                        body.setdefault("model", profile.get("model"))
                        if profile.get("engine") in BACKENDS:
                            body.setdefault("backend", profile["engine"])
                        if profile.get("harness") in HARNESS:
                            body.setdefault("harness", profile["harness"])
                        body["profile_version"] = profile["version"]
                        body["profile_snapshot"] = profile
                    specs = expand_temp_specs(body, archie_optima())
                    validated = [validate_run(sp, app.suites())
                                 for sp in specs]
                    warn = next((r["endpoint_warning"] for r in validated
                                 if r.get("endpoint_warning")), None)
                    if warn and not body.get("confirm_remote_endpoint"):
                        raise ValueError(
                            warn + ("; dashboard is remotely accessible"
                                    if app.remote_access else "")
                            + ". Resend with confirm_remote_endpoint=true "
                              "to queue anyway.")
                    runs = app.queue.add_many(specs, app.suites())
                    if body.get("profile_id"):
                        mark_profile_used(body["profile_id"],
                                          body["profile_version"],
                                          app.profiles_path)
                    return self._send(201, runs[0] if len(runs) == 1
                                      else {"queued": runs})
                m = re.fullmatch(r"/api/queue/([a-f0-9]+)/(move|remove)",
                                 u.path)
                if m:
                    ok = (app.queue.move(m.group(1),
                                         int(body.get("delta", 0)))
                          if m.group(2) == "move"
                          else app.queue.remove(m.group(1)))
                    return self._send(200 if ok else 404, {"ok": ok})
                if u.path == "/api/models":
                    entry = set_model_owned(
                        body.get("model"), body.get("owned"),
                        app.registry_path, body.get("path"),
                        body.get("notes"))
                    return self._send(200, {"model": entry})
                if u.path == "/api/models/export-registry":
                    return self._send(200, export_tracked_registry(
                        app.registry_path))
                if u.path == "/api/settings":
                    return self._send(200, save_settings(
                        body, app.settings_path))
                if u.path == "/api/weights/rescan":
                    return self._send(200, weights_report(
                        scan_results(),
                        load_model_registry(app.registry_path),
                        load_settings(app.settings_path)["model_dirs"]))
                if u.path == "/api/weights/accept":
                    report = weights_report(
                        scan_results(),
                        load_model_registry(app.registry_path),
                        load_settings(app.settings_path)["model_dirs"])
                    return self._send(200, accept_found_weights(
                        report, app.registry_path))
                if u.path == "/api/weights/register":
                    report = weights_report(
                        scan_results(),
                        load_model_registry(app.registry_path),
                        load_settings(app.settings_path)["model_dirs"])
                    entry = register_unknown_weight(
                        report, body.get("path"), body.get("model"),
                        app.registry_path)
                    return self._send(200, {"model": entry})
                if u.path == "/api/control":
                    ok = app.queue.control(body.get("action", ""))
                    return self._send(200 if ok else 400, {"ok": ok})
            except ValueError as e:
                return self._send(400, {"error": str(e)})
            return self._send(404, {"error": "not found"})
    return H


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--token", default=None,
                    help="require this token (or env DASHBOARD_TOKEN)")
    args = ap.parse_args()
    app = App(token=args.token,
              remote_access=args.host not in ("127.0.0.1", "localhost"))
    if args.host not in ("127.0.0.1", "localhost") and not app.token:
        print("WARNING: binding non-localhost without --token; "
              "anyone who can reach this port can queue eval runs.",
              file=sys.stderr)
    srv = ThreadingHTTPServer((args.host, args.port), make_handler(app))
    print(f"Eval dashboard: http://{args.host}:{args.port}/"
          + ("#token=<your-token>" if app.token else ""))
    srv.serve_forever()


if __name__ == "__main__":
    main()
