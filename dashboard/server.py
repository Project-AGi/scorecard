#!/usr/bin/env python3
"""AIVA eval dashboard: queue, progress, scorecard, charts.

Stdlib only, no CDN, offline-capable. Binds 127.0.0.1 by default;
use --host with --token for Tailscale viewing.

Security: run execution builds argv only from validated values against
discovered suite runners (allowlist). No shell strings from user input.
"""
import argparse, hmac, json, os, re, shutil, subprocess, sys, threading, time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent.parent
DASH = Path(__file__).resolve().parent
STATE_PATH = DASH / "state.json"
MODELS_PATH = DASH / "models.json"
LOG_DIR = DASH / "logs"
MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
BACKENDS = {"llamacpp", "rustingstrata"}
HARNESS = {"minimal", "full"}
ENV_BACKENDS = {"simulated", "playwright", "vm", "local"}


# ---------- discovery ----------
def runner_flags(path):
    try:
        src = path.read_text(errors="ignore")
    except OSError:
        return set()
    return set(re.findall(r'add_argument\(\s*"(--[a-z0-9-]+)"', src))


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


def parse_result(path, root=ROOT):
    """Tolerant checks.json/summary.json parser -> normalized run dict."""
    try:
        d = json.loads(path.read_text(errors="ignore"))
    except Exception:
        return None
    if not isinstance(d, dict):
        return None
    rel = path.relative_to(root)
    parts = rel.parts
    suite = version = None
    for i, p in enumerate(parts):
        if p.startswith("aiva_") and i + 1 < len(parts):
            suite, version = p, parts[i + 1]
            break
    passed = _num(d, "passed", "checks_passed", "pass")
    total = _num(d, "total", "checks_total", "total_checks")
    score = _num(d, "score", "score_pct", "percent")
    if score is None and passed is not None and total:
        score = round(100.0 * passed / total, 2)
    if score is not None and score <= 1.0 and total:
        score = round(score * 100, 2)
    if score is None:
        return None
    meta = {}
    for cand in path.parent.glob("*.meta.json"):
        try:
            meta = json.loads(cand.read_text(errors="ignore"))
        except Exception:
            pass
        break
    core = d.get("core") if isinstance(d.get("core"), dict) else {}
    model = (d.get("model") or meta.get("model") or d.get("label")
             or path.parent.name)
    return {
        "suite": suite, "version": version, "model": str(model),
        "score": score, "passed": passed, "total": total,
        "core_score": _num(core, "score", "score_pct") or _num(d, "core_score"),
        "variant_score": _num(d, "variant_score", "robustness_score"),
        "hard_fails": _num(d, "hard_fails", "hard_fail_count") or 0,
        "backend": d.get("backend") or meta.get("backend"),
        "env_backend": d.get("env_backend"),
        "harness": d.get("harness"),
        "elapsed_s": _num(d, "elapsed_s", "elapsed", "duration_s"),
        "vram_mib": _num(d, "vram_peak_mib", "vram_mib", "peak_vram_mib"),
        "date": d.get("date") or time.strftime(
            "%Y-%m-%d", time.localtime(path.stat().st_mtime)),
        "path": str(rel),
    }


def scan_results(root=ROOT):
    out = []
    base = root / "benchmarks" / "aiva"
    if not base.is_dir():
        return out
    for p in base.rglob("*.json"):
        if "results" not in p.parts:
            continue
        if "checks" in p.name or p.name == "summary.json":
            r = parse_result(p, root)
            if r:
                out.append(r)
    out.sort(key=lambda r: (r["date"] or "", r["path"]))
    return out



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
            out[m.group(1)] = entry
            if m.group(2):
                out[m.group(2)] = entry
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
        best = {}
        for t, score in runs:
            best[t] = max(best.get(t, -1), score)
        win = min(best, key=lambda t: (-best[t], t))
        out[model] = {"temperature": win,
                      "source": f"derived from {len(runs)} recorded "
                                f"Archie runs across {len(temps)} temps "
                                f"(best {best[win]}% at t{win})"}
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
    endpoint = str(spec.get("endpoint", "http://127.0.0.1:8081/v1")).strip()
    u = urlparse(endpoint)
    if u.scheme not in ("http", "https") or not u.netloc:
        raise ValueError("invalid endpoint URL")
    backend = spec.get("backend", "rustingstrata")
    if backend not in BACKENDS:
        raise ValueError("invalid backend")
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
        "model": model, "endpoint": endpoint, "backend": backend,
        "harness": harness, "env_backend": env_backend,
        "temperature": num("temperature", 0, 2),
        "temperature_preset": spec.get("temperature_preset"),
        "temperature_source": spec.get("temperature_source"),
        "variants": num("variants", 0, 50, int),
        "seed": num("seed", 0, 10**9, int),
        "status": "queued", "created": time.time(),
        "started": None, "finished": None, "exit_code": None,
    }


def build_argv(run, root=ROOT):
    """Allowlisted argv: only flags the runner itself declares."""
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
    label = f"{run['model']}-{run['suite'].replace('aiva_', '').replace('_eval', '')}-{run['version']}"
    add("--label", re.sub(r"[^A-Za-z0-9._-]", "-", label))
    return argv


class Queue:
    def __init__(self, state_path=STATE_PATH, root=ROOT,
                 sampler=None, sample_interval=2.0):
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
        try:
            d = json.loads(self.state_path.read_text())
            self.runs = [r for r in d.get("runs", [])
                         if r.get("status") in ("queued", "paused")]
            for r in self.runs:
                r["status"] = "queued"
            self.history = d.get("history", [])[-100:]
        except Exception:
            pass

    def _save(self):
        try:
            self.state_path.write_text(json.dumps(
                {"runs": self.runs, "history": self.history}, indent=1))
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
            elif action == "start":
                self.paused = False
            elif action == "cancel" and self.proc:
                self.proc.terminate()
            else:
                return False
            return True

    def status(self):
        with self.lock:
            return {
                "paused": self.paused,
                "current": self.current,
                "queue": list(self.runs),
                "history": list(reversed(self.history[-30:])),
                "log_tail": self.log_tail[-200:],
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
        try:
            with open(log_path, "w") as lf:
                lf.write("$ " + " ".join(argv) + "\n")
                lf.flush()
                self.proc = subprocess.Popen(
                    argv, cwd=str(self.root), stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT, text=True)
                for line in self.proc.stdout:
                    lf.write(line)
                    lf.flush()
                    with self.lock:
                        self.log_tail.append(line.rstrip())
                        self.log_tail = self.log_tail[-500:]
                code = self.proc.wait()
        except Exception as e:  # spawn failure etc.
            with self.lock:
                self.log_tail.append(f"dashboard: failed to run: {e}")
        stop.set()
        if sampler_thread:
            sampler_thread.join(timeout=3)
        with self.lock:
            if self._samples:
                run["resources"] = summarize_resources(self._samples)
            run["status"] = "done" if code == 0 else "failed"
            run["exit_code"] = code
            run["finished"] = time.time()
            run["log"] = str(log_path.relative_to(DASH))
            self.history.append(run)
            self.current, self.proc = None, None
            self._save()



# ---------- catalog: custom + official evals ----------
CAPABILITY = {  # Layer 2 Grace capability suites; rest = Layer 1 screening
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


def load_model_registry(path=MODELS_PATH):
    """Local owned-weights registry -> {model_id: entry}.

    Accepts {"models": [entry, ...]} (the documented/template shape)
    or a {model_id: entry} mapping. Missing/corrupt file = empty;
    discovered models then surface as unregistered, never guessed.
    """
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
                out[entry["id"]] = entry
    return out


def save_model_registry(registry, path=MODELS_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"models": [registry[k] for k in sorted(registry)]}
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n")
    tmp.replace(path)
    return registry


def set_model_owned(model, owned, path=MODELS_PATH, path_value=None,
                    notes=None):
    """Persist one owned/archived decision; returns the entry."""
    if not isinstance(model, str) or not MODEL_RE.fullmatch(model):
        raise ValueError("invalid model id")
    if not isinstance(owned, bool):
        raise ValueError("owned must be true or false")
    registry = load_model_registry(path)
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


def composite_scores(results, versions=None, included=None):
    """Mean per-suite fraction over selected suites, per model.

    versions: {suite: version}; missing entries use the latest
    recorded version. included: iterable of suites (default all).
    Missing suite scores are excluded from the mean; the count used
    is reported beside it. Scores are percentages within each suite;
    this does not normalize difficulty across suites.
    """
    latest = {}
    suite_versions = {}
    for r in results:
        latest[(r["model"], r["suite"], r["version"])] = r
        suite_versions.setdefault(r["suite"], set()).add(r["version"])
    selected = {}
    for suite, vers in suite_versions.items():
        wanted = (versions or {}).get(suite)
        selected[suite] = wanted if wanted in vers else max(
            vers, key=_version_key)
    include = set(included) if included is not None else set(selected)
    out = {}
    for model in sorted({k[0] for k in latest}):
        scores = []
        for suite in sorted(include):
            r = latest.get((model, suite, selected.get(suite)))
            if r:
                scores.append(r["score"] / 100.0)
        out[model] = {
            "score": round(100.0 * sum(scores) / len(scores), 1)
                     if scores else None,
            "count": len(scores),
            "suites": sorted(include),
        }
    return out


def scorecard(results, registry=None):
    """Latest run per (model, suite, version); matrix + missing cells.

    Also returns one entry per suite with its recorded versions and
    default (latest recorded) version, plus registry state for every
    discovered or registered model. Legacy cells/matrix shape kept.
    """
    registry = registry or {}
    latest = {}
    for r in results:
        latest[(r["model"], r["suite"], r["version"])] = r
    models = sorted({k[0] for k in latest} | set(registry))
    cells = sorted({(k[1], k[2]) for k in latest},
                   key=lambda c: (c[0], _version_key(c[1])))
    matrix = {}
    for m in models:
        matrix[m] = {}
        for suite, version in cells:
            r = latest.get((m, suite, version))
            matrix[m][f"{suite}/{version}"] = (
                {"score": r["score"], "core": r["core_score"],
                 "variant": r["variant_score"],
                 "hard_fails": r["hard_fails"],
                 "elapsed_s": r["elapsed_s"], "date": r["date"]}
                if r else None)
    suites = []
    for suite in sorted({c[0] for c in cells}):
        vers = sorted({c[1] for c in cells if c[0] == suite},
                      key=_version_key)
        suites.append({"suite": suite, "versions": vers,
                       "default_version": vers[-1]})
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
            "cells": [f"{s}/{v}" for s, v in cells],
            "suites": suites, "registry": reg,
            "composite": composite_scores(results),
            "matrix": matrix}

# ---------- models tab: owned cards, radar categories, pareto ----------
SUITE_CATEGORY = {
    "aiva_agent_eval": "Agentic",
    "aiva_fastagent_eval": "Co-work",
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
    composite = composite_scores(results, chosen, include)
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
DEFAULT_MODEL_DIRS = ["~/AGi/models", "~/models", "./models"]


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


QUANT_TOKENS = {"iq", "ud", "xxs", "xs", "s", "m", "k", "gguf",
                "bf", "f", "fp", "awq", "gptq", "mlx", "rco"}


def match_weights(model_ids, groups):
    """Match model ids to scanned weight groups.

    Score = fraction of the model id's tokens present in the group
    name (quant suffix tokens included, so an exact quant beats a
    sibling quant). Unique best >= 0.75 = found; tie at top =
    ambiguous; otherwise missing. Alias ids are tried too.
    """
    out = {}
    for model in model_ids:
        best, best_score = [], 0.0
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
                gtoks = set(g["tokens"])
                score = (sum(1 for t in core if t in gtoks) / len(core)
                         + 0.01 * (sum(1 for t in quant if t in gtoks)
                                   / len(quant) if quant else 0))
                if score > best_score + 1e-9:
                    best, best_score = [g], score
                elif abs(score - best_score) < 1e-9 and score > 0 \
                        and g not in best:
                    best.append(g)
        if best_score < 0.75 or not best:
            out[model] = {"status": "missing", "score": round(best_score, 2),
                          "candidates": []}
        elif len(best) > 1:
            out[model] = {"status": "ambiguous",
                          "score": round(best_score, 2),
                          "candidates": [_public_group(g) for g in best]}
        else:
            out[model] = {"status": "found",
                          "score": round(best_score, 2),
                          "candidates": [_public_group(best[0])]}
    # A generic id (qwen4) must not claim the same weights as a more
    # specific id (qwen4-gsq-iq3xxs): longest core-token match wins,
    # shorter claimants become ambiguous.
    claims = {}
    for model, m in out.items():
        if m["status"] == "found":
            claims.setdefault(m["candidates"][0]["path"], []).append(model)
    for models in claims.values():
        if len(models) > 1:
            winner = max(models, key=lambda m:
                         len(_weight_tokens(PERF_ALIASES.get(m, m))))
            for m in models:
                if m != winner:
                    out[m] = {"status": "ambiguous",
                              "score": out[m]["score"],
                              "candidates": out[m]["candidates"]}
    return out


def _public_group(g):
    return {k: g[k] for k in ("kind", "name", "path", "dir", "files",
                               "size", "shards_present",
                               "shards_expected", "mmproj", "complete")}


def weights_report(results, registry=None, dirs=None, root=ROOT):
    registry = registry or {}
    model_ids = sorted({r["model"] for r in results} | set(registry))
    scan = scan_weights(dirs or load_settings()["model_dirs"], root)
    matches = match_weights(model_ids, scan["groups"])
    rows = []
    for model in model_ids:
        entry = registry.get(model)
        owned = entry["owned"] if entry else None
        m = matches[model]
        rows.append({
            "model": model, "owned": owned,
            "mark": ("current" if owned is True else
                     "archived" if owned is False else "unregistered"),
            "status": m["status"], "score": m["score"],
            "candidates": m["candidates"],
            # Manual archived mark + weights on disk = conflict:
            # flagged, never silently overwritten.
            "conflict": bool(owned is False and m["status"] == "found"),
            "suggest_current": bool(owned is None
                                    and m["status"] == "found"),
        })
    return {"dirs": dirs or load_settings()["model_dirs"],
            "scanned_dirs": scan["scanned_dirs"],
            "errors": scan["errors"], "scanned_at": scan["scanned_at"],
            "groups_found": len(scan["groups"]), "rows": rows}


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


# ---------- HTTP ----------
class App:
    def __init__(self, token=None, registry_path=MODELS_PATH,
                 settings_path=SETTINGS_PATH):
        self.token = token or os.environ.get("DASHBOARD_TOKEN") or None
        self.registry_path = Path(registry_path)
        self.settings_path = Path(settings_path)
        self.monitor = SystemMonitor()
        self.queue = Queue(
            sampler=lambda: resource_sample(self.monitor))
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

    def authorized(self, handler, query):
        if not self.token:
            return True
        given = handler.headers.get("X-Dashboard-Token") or \
            (query.get("token") or [None])[0]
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
            if not app.authorized(self, q):
                return self._send(401, {"error": "unauthorized"})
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
            if u.path == "/api/suites":
                return self._send(200, app.suites())
            if u.path == "/api/results":
                return self._send(200, scan_results())
            if u.path == "/api/scorecard":
                results = scan_results()
                card = scorecard(results,
                                 load_model_registry(app.registry_path))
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
                        included or None)
                return self._send(200, card)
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
                if u.path == "/api/queue":
                    specs = expand_temp_specs(body, archie_optima())
                    runs = app.queue.add_many(specs, app.suites())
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
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--token", default=None,
                    help="require this token (or env DASHBOARD_TOKEN)")
    args = ap.parse_args()
    app = App(token=args.token)
    if args.host not in ("127.0.0.1", "localhost") and not app.token:
        print("WARNING: binding non-localhost without --token; "
              "anyone who can reach this port can queue eval runs.",
              file=sys.stderr)
    srv = ThreadingHTTPServer((args.host, args.port), make_handler(app))
    print(f"Eval dashboard: http://{args.host}:{args.port}/")
    srv.serve_forever()


if __name__ == "__main__":
    main()
