#!/usr/bin/env python3
"""AIVA eval dashboard: queue, progress, scorecard, charts.

Stdlib only, no CDN, offline-capable. Binds 127.0.0.1 by default;
use --host with --token for Tailscale viewing.

Security: run execution builds argv only from validated values against
discovered suite runners (allowlist). No shell strings from user input.
"""
import argparse, hmac, json, os, re, subprocess, sys, threading, time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent.parent
DASH = Path(__file__).resolve().parent
STATE_PATH = DASH / "state.json"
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
    def __init__(self, state_path=STATE_PATH, root=ROOT):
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

    def _execute(self, run):
        argv = build_argv(run, self.root)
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
        with self.lock:
            run["status"] = "done" if code == 0 else "failed"
            run["exit_code"] = code
            run["finished"] = time.time()
            run["log"] = str(log_path.relative_to(DASH))
            self.history.append(run)
            self.current, self.proc = None, None
            self._save()


# ---------- scorecard ----------
def scorecard(results):
    """Latest run per (model, suite, version); matrix + missing cells."""
    latest = {}
    for r in results:
        latest[(r["model"], r["suite"], r["version"])] = r
    models = sorted({k[0] for k in latest})
    cells = sorted({(k[1], k[2]) for k in latest})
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
    return {"models": models,
            "cells": [f"{s}/{v}" for s, v in cells],
            "matrix": matrix}


# ---------- HTTP ----------
class App:
    def __init__(self, token=None):
        self.token = token or os.environ.get("DASHBOARD_TOKEN") or None
        self.queue = Queue()
        self._suites, self._suites_at = None, 0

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
                return self._send(200, scorecard(scan_results()))
            if u.path == "/api/status":
                return self._send(200, app.queue.status())
            return self._send(404, {"error": "not found"})

        def do_POST(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            if not app.authorized(self, q):
                return self._send(401, {"error": "unauthorized"})
            body = self._body()
            try:
                if u.path == "/api/queue":
                    return self._send(201, app.queue.add(body, app.suites()))
                m = re.fullmatch(r"/api/queue/([a-f0-9]+)/(move|remove)",
                                 u.path)
                if m:
                    ok = (app.queue.move(m.group(1),
                                         int(body.get("delta", 0)))
                          if m.group(2) == "move"
                          else app.queue.remove(m.group(1)))
                    return self._send(200 if ok else 404, {"ok": ok})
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
