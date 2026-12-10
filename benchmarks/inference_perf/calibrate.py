#!/usr/bin/env python3
"""RustingStrata calibration sweep — canonical runner (see CALIBRATION.md).

One knob at a time, winner-takes-chain: baseline -> chunk -> short ->
spec-type -> n-gram size -> MTP -> draft -> vram margin -> single-GPU probe
(512/2048 only, never the winner) -> q8 KV -> 32K fallback (single-GPU +
q8, comparability noted, never the winner).

Winner rule: highest median server decode tok/s at 8192 among successful,
VRAM-fitting runs. Every label is a new results directory; finished labels
are never overwritten (skip on re-run, so resume is just re-invoking).

Server backend: Docker by default (one `docker run` per config, image
`rustingstrata`, same mounts as AIVA/setup.sh). Set
STRATA_CALIB_BACKEND=native to use ~/RustingStrata's built binary.

Speed: a restart per candidate is mandatory (every swept knob is a
`serve` startup flag: KV layout, expert placement, graphs, MTP heads
are fixed at load; there is no reload API). The dominant cost is the
perf requests themselves, so screen cheaply: run stages with
`--targets 8192 --repeats 2 --warmup 0` (the winner rule only uses
median@8192), then re-measure baseline + winner with the full
`--targets 512 2048 8192 --repeats 3` for the prefill/VRAM table.

Examples:
  calibrate.py --preset models/rustingstrata/cyber-tiel.toml
  calibrate.py --preset models/rustingstrata/caveling-2-mini.toml \\
      --no-mtp --draft-model /path/to/dspark.gguf
  calibrate.py --preset models/rustingstrata/caveling-gsq-rco.toml \\
      --no-mtp --chunk-values 128,512,1024,2048 --dry-run
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import time
import urllib.request
from pathlib import Path

RS = "/home/oppa-ai/RustingStrata/target/release/rustingstrata"

# Where the server comes from. "docker" (default) runs a fresh
# `docker run` per config, so chunk/ctx/spec/device flags can change between
# labels exactly as they do with the native binary; the image entrypoint is
# already `rustingstrata`. Set STRATA_CALIB_BACKEND=native to use the
# checkout binary instead (e.g. on a machine without the image).
BACKEND_MODE = os.environ.get("STRATA_CALIB_BACKEND", "docker").lower()
DOCKER_IMAGE = os.environ.get("STRATA_CALIB_IMAGE", "rustingstrata")
CONTAINER = f"strata-calib-{os.getpid()}"
AGI_ROOT = Path(__file__).resolve().parents[4]
HOME_DIR = Path.home()
# Mirrors AIVA/setup.sh's container mounts: presets where --preset expects
# them and both model roots at their host paths. The cache is a separate
# calibration dir so the container (running as the host user) can write the
# expert profile even when ~/.cache/rustingstrata was created by root.
CACHE_DIR = HOME_DIR / ".cache" / "rustingstrata-calib"
MOUNTS = [
    f"{AGI_ROOT / 'models' / 'rustingstrata'}:/opt/agi/models/rustingstrata:ro",
    # Mount full AGi models dir at host path so presets can reference
    # AGi/models/<symlink>/... and resolve through mounted targets.
    f"{AGI_ROOT / 'models'}:{AGI_ROOT / 'models'}:ro",
    "/opt/agi/models:/opt/agi/models:ro",
    f"{HOME_DIR / 'Downloads' / 'models'}:{HOME_DIR / 'Downloads' / 'models'}:ro",
    f"{CACHE_DIR}:/cache:rw",
]
PY = "/home/oppa-ai/AGi/AIVA/.venv/bin/python"
BACKEND = "RustingStrata-1.6.1"  # fallback if version detection fails
# Runtime knobs that live in the environment rather than on the command line.
# Docker does not inherit the host environment, so forward the ones a sweep
# sets explicitly (STRATA_KV_HOST=all, STRATA_STEP_ROWS, ...) into the
# container.  The STRATA_CALIB_* variables stay host-side.
FORWARD_ENV = (
    "STRATA_KV_HOST", "STRATA_KV_GROW_MOE", "STRATA_KV_WINDOW",
    "STRATA_MAP_EXPERTS", "STRATA_STEP_ROWS", "STRATA_ATT_GQA_MIN",
    "STRATA_HA_MAILBOX", "STRATA_HA_NO_STAGE", "STRATA_HA_PROF",
    "STRATA_HA_THREADS",
)


def detect_backend_version() -> str | None:
    """Detect the RustingStrata version from the binary/image in use.

    Runs `rustingstrata --version` (native binary, or `docker run --rm`
    on the calibrate image) and extracts the X.Y.Z version. Returns None
    if the binary/image is unavailable or the output is unparseable, in
    which case BACKEND keeps its fallback value.
    """
    if BACKEND_MODE == "docker":
        cmd = ["docker", "run", "--rm", DOCKER_IMAGE, "--version"]
    else:
        cmd = [RS, "--version"]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        m = re.search(r"(\d+\.\d+\.\d+)", (out.stdout or "") + (out.stderr or ""))
        if m:
            return m.group(1)
    except Exception:
        pass
    return None


_detected_version = detect_backend_version()
if _detected_version:
    BACKEND = f"RustingStrata-{_detected_version}"
PORT = 8080
BASE = f"http://127.0.0.1:{PORT}/v1"
LOAD_TIMEOUT = 480
SMOKE_TIMEOUT = 420
RESULTS = Path(__file__).resolve().parents[2] / "results" / "inference_perf"
SCRIPTS = RESULTS / "_scripts"
LOG = SCRIPTS / "calibrate.log"
SERVER_LOG = SCRIPTS / "server.log"

CHUNK_VALUES = [128, 512, 1024, 2048, 4096]
SHORT_VALUES = [16, 64]
SPEC_VALUES = ["none", "suffix", "ngram-mod", "ngram-map-k4v"]
SPN_VALUES = [6, 8, 16]
MTP_VALUES = [1, 2]
VRM_VALUES = [128, 256]


def log(msg: str) -> None:
    line = f"[{time.strftime('%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a") as fh:
        fh.write(line + "\n")


def http_json(url: str, payload: dict | None = None, timeout: int = 10):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer EMPTY"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def port_busy() -> bool:
    try:
        http_json(BASE + "/models", timeout=2)
        return True
    except Exception:
        return False


def kill_server() -> None:
    if BACKEND_MODE == "docker":
        subprocess.run(["docker", "kill", CONTAINER], capture_output=True)
        subprocess.run(["docker", "rm", "-f", CONTAINER], capture_output=True)
        # Only scan for orphans from interrupted earlier sweeps when the
        # port is still held; in the clean case this saves a docker ps/rm
        # round-trip per label.
        try:
            busy = port_busy()
        except Exception:
            busy = True
        if busy:
            # Sweep containers left by an interrupted earlier sweep (same name
            # prefix, possibly another pid).
            orphans = subprocess.run(
                ["docker", "ps", "-aq", "--filter", "name=strata-calib-"],
                capture_output=True, text=True).stdout.split()
            if orphans:
                subprocess.run(["docker", "rm", "-f", *orphans], capture_output=True)
    else:
        subprocess.run(["pkill", "-x", "rustingstrata"], capture_output=True)
        subprocess.run(["pkill", "-f", "rustingstrata serve"], capture_output=True)
    for _ in range(45):
        if not port_busy():
            return
        time.sleep(1)
    if BACKEND_MODE != "docker":
        subprocess.run(["pkill", "-9", "-x", "rustingstrata"], capture_output=True)
    time.sleep(2)


def wait_port_free(seconds: int = 60) -> bool:
    deadline = time.time() + seconds
    while time.time() < deadline:
        # The container's process is not visible to pgrep on the host; for
        # Docker the port check alone decides.
        if BACKEND_MODE != "docker":
            running = subprocess.run(["pgrep", "-f", "rustingstrata serve"],
                                     capture_output=True).returncode == 0
            if running:
                time.sleep(1)
                continue
        if not port_busy():
            return True
        time.sleep(1)
    return False


def server_cmd(preset: str, flags: list[str]) -> list[str]:
    if BACKEND_MODE == "docker":
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        # Presets are mounted at /opt/agi/models/rustingstrata inside the
        # container; every model path inside them is mounted at its host
        # path, so only the preset argument itself needs translating.
        preset_host_dir = AGI_ROOT / "models" / "rustingstrata"
        preset_path = Path(preset)
        if preset_path.parent == preset_host_dir:
            preset = f"/opt/agi/models/rustingstrata/{preset_path.name}"
        cmd = ["docker", "run", "--name", CONTAINER,
               "--gpus", "all", "--network", "host",
               "--user", f"{os.getuid()}:{os.getgid()}",
               "-e", "HOME=/tmp", "-e", "XDG_CACHE_HOME=/cache"]
        for name in FORWARD_ENV:
            if os.environ.get(name):
                cmd += ["-e", f"{name}={os.environ[name]}"]
        for mount in MOUNTS:
            cmd += ["-v", mount]
        cmd += [DOCKER_IMAGE, "serve", "--preset", preset,
                "--addr", f"127.0.0.1:{PORT}"]
    else:
        cmd = [RS, "serve", "--preset", preset, "--addr", f"127.0.0.1:{PORT}"]
    return cmd + flags


def log_container_tail() -> None:
    out = subprocess.run(["docker", "logs", "--tail", "20", CONTAINER],
                         capture_output=True, text=True)
    for line in (out.stderr or out.stdout).splitlines()[-6:]:
        log("  container: " + line)


def start_server(preset: str, alias: str, flags: list[str]):
    cmd = server_cmd(preset, flags)
    for attempt in range(1, 4):
        kill_server()
        if not wait_port_free(60):
            log(f"port {PORT} still busy before attempt {attempt}")
            time.sleep(3)
            continue
        log(f"start (attempt {attempt}) " + " ".join(cmd))
        with open(SERVER_LOG, "a") as fh:
            proc = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT,
                                    start_new_session=True)
        deadline = time.time() + LOAD_TIMEOUT
        while time.time() < deadline:
            if proc.poll() is not None:
                log(f"server exited rc={proc.returncode} (attempt {attempt})")
                if BACKEND_MODE == "docker":
                    log_container_tail()
                break
            try:
                models = http_json(BASE + "/models", timeout=5)
                if any(m.get("id") == alias for m in models.get("data", [])):
                    try:
                        http_json(BASE + "/chat/completions", {
                            "model": alias,
                            "messages": [{"role": "user", "content": "hi"}],
                            "max_tokens": 1, "stream": False},
                            timeout=SMOKE_TIMEOUT)
                        log(f"loaded {alias}")
                        time.sleep(2)
                        return proc
                    except Exception as exc:
                        log(f"smoke not ready: {type(exc).__name__}: {exc}")
            except Exception:
                pass
            time.sleep(2)
        else:
            log(f"load timeout (attempt {attempt})")
            if BACKEND_MODE == "docker":
                log_container_tail()
        kill_server()
        time.sleep(5)
    log("all load attempts failed")
    return None


def read_summary(label: str):
    path = RESULTS / label / "summary.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    for group in data.get("groups", []):
        if group.get("target_prompt_tokens") == 8192:
            t = group.get("server_decode_tps", {})
            return {"median": t.get("median"), "mean": t.get("mean"),
                    "successful": group.get("successful"),
                    "failed": group.get("failed")}
    return {"median": None, "mean": None, "successful": None, "failed": None}


def run_perf(alias: str, label: str, targets: list[int],
             repeats: int = 3, warmup: int = 1):
    out = RESULTS / label
    if (out / "summary.json").exists():
        log(f"SKIP {label} (complete)")
        return read_summary(label)
    if out.exists():
        log(f"SKIP {label} (incomplete dir, not overwriting)")
        return read_summary(label)
    log(f"perf {label} targets={targets} repeats={repeats} warmup={warmup}")
    cmd = [PY, str(Path(__file__).resolve().parent / "inference_perf.py"),
           "--base-url", BASE, "--model", alias,
           "--backend", BACKEND, "--label", label,
           "--prompt-tokens", *[str(t) for t in targets],
           "--output-tokens", "256", "--repeats", str(repeats),
           "--warmup", str(warmup)]
    with open(LOG, "a") as fh:
        rc = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT).returncode
    log(f"perf {label} rc={rc}")
    return read_summary(label)


def build_flags(inc: dict, **overrides) -> list[str]:
    cfg = dict(inc)
    cfg.update(overrides)
    flags = [
        "--chunk", str(cfg["chunk"]),
        "--short", str(cfg["short"]),
        "--spec-type", str(cfg["spec_type"]),
        "--spec-ngram-size-n", str(cfg["spec_ngram_size_n"]),
        "--mtp", str(cfg["mtp"]),
        "--vram-margin", str(cfg["vram_margin"]),
        "--device", str(cfg["device"]),
        "--kv", str(cfg["kv"]),
        "--ctx", str(cfg["ctx"]),
    ]
    if cfg.get("draft_model"):
        flags += ["--draft-model", str(cfg["draft_model"])]
    return flags


def plan_only(preset: str, alias: str, inc: dict, stages: list[tuple]) -> None:
    print(f"model={alias} preset={preset}")
    print(f"start: {inc}")
    for label, key, value, _ in stages:
        print(f"  {label}: {key}={value} (from {key}={inc[key]})")
    print("dry run: no servers started, nothing measured.")


def stage(preset: str, model_alias: str, label_prefix: str, inc: dict,
          inc_label: str, prefix: str, key: str, candidates: list[tuple],
          targets: list[int], compare: bool = True, dry: bool = False,
          repeats: int = 3, warmup: int = 1):
    base = read_summary(inc_label)
    best_med = base["median"] if base else None
    best_val = inc[key]
    best_label = inc_label
    log(f"-- stage {prefix}: incumbent {key}={inc[key]} "
        f"median@8192={best_med}")
    start_cfg = dict(inc)
    for value, suffix in candidates:
        label = f"{label_prefix}-{prefix}{suffix}"
        if dry:
            log(f"   would run {label}: {key}={value}")
            continue
        existing = read_summary(label)
        if existing is not None:
            log(f"SKIP {label} (complete, median={existing['median']})")
            med = existing["median"]
        elif (RESULTS / label).exists():
            log(f"SKIP {label} (incomplete dir)")
            med = None
        else:
            proc = start_server(preset, model_alias,
                                build_flags(start_cfg, **{key: value}))
            if proc is None:
                log(f"FAILED to load {label}")
                kill_server()
                med = None
            else:
                try:
                    r = run_perf(model_alias, label, targets,
                                 repeats=repeats, warmup=warmup)
                    med = r["median"] if r else None
                    log(f"   {label}: median@8192={med}")
                finally:
                    kill_server()
        if compare and med is not None and (best_med is None or med > best_med):
            best_med, best_val, best_label = med, value, label
    inc[key] = best_val
    log(f"-- stage {prefix} winner: {key}={best_val} "
        f"median@8192={best_med} label={best_label}")
    return inc, best_label


def alias_from_preset(preset: str) -> str:
    for line in Path(preset).read_text().splitlines():
        line = line.strip()
        if line.startswith("alias"):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit(f"no alias= line in preset {preset}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--preset", required=True)
    ap.add_argument("--label-prefix", default=None,
                    help="default: alias from the preset")
    ap.add_argument("--targets", type=int, nargs="+",
                    default=[512, 2048, 8192])
    ap.add_argument("--repeats", type=int, default=3,
                    help="measured repeats per prompt length (default: 3; use 2 to screen faster)")
    ap.add_argument("--warmup", type=int, default=1,
                    help="warmup requests per length, excluded from medians (default: 1; use 0 to screen faster)")
    ap.add_argument("--dev0-targets", type=int, nargs="+", default=[512, 2048])
    ap.add_argument("--device", default="0,1",
                    help="GPU device list for every sweep stage (default: 0,1)")
    ap.add_argument("--kv-start", default="f16", choices=["f16", "q8", "q4"],
                    help="KV cache type for every sweep stage (default: f16; "
                         "single-card 11GB shapes need q4)")
    ap.add_argument("--vram-values", type=int, nargs="+", default=VRM_VALUES,
                    help="vram-margin candidates in MB (default: 128 256)")
    ap.add_argument("--chunk-values", type=int, nargs="+", default=CHUNK_VALUES)
    ap.add_argument("--no-mtp", action="store_true",
                    help="skip the MTP stage (no MTP head, e.g. Caveling)")
    ap.add_argument("--draft-model", default=None,
                    help="adds a DSpark draft stage (Caveling family)")
    ap.add_argument("--skip-ctx32k", action="store_true",
                    help="skip the 32K fallback measurement")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    SCRIPTS.mkdir(parents=True, exist_ok=True)
    model_alias = alias_from_preset(args.preset)
    label_prefix = args.label_prefix or model_alias
    inc = {"chunk": 256, "short": 32, "spec_type": "ngram-simple",
           "spec_ngram_size_n": 12, "mtp": 0, "vram_margin": 512,
           "device": args.device, "kv": args.kv_start, "ctx": 16384, "draft_model": None}
    inc_label = f"{label_prefix}-baseline"

    if args.dry_run:
        print(f"model={model_alias} label_prefix={label_prefix} "
              f"preset={args.preset}")
        print(f"would run: baseline + chunk{args.chunk_values} + short{SHORT_VALUES} "
              f"+ spec{SPEC_VALUES} + sp-n{SPN_VALUES} "
              f"+ {'mtp skipped' if args.no_mtp else f'mtp{MTP_VALUES}'} "
              f"+ {'draft ' + args.draft_model if args.draft_model else 'no draft'} "
              f"+ vrm{args.vram_values} + device {args.device} "
              f"+ {'no dev probe' if args.device == '0' else 'dev0 probe'} + kvq8 (from {args.kv_start}) "
              f"+ {'no ctx32k' if args.skip_ctx32k else 'ctx32768 fallback'}")
        return

    log(f"=== calibrate {label_prefix} started ===")
    log(f"backend: {BACKEND}")

    base = read_summary(inc_label)
    if base is None and not (RESULTS / inc_label).exists():
        proc = start_server(args.preset, model_alias, [])
        if proc is None:
            log("baseline failed to load; aborting")
            kill_server()
            return
        try:
            base = run_perf(model_alias, inc_label, args.targets,
                            repeats=args.repeats, warmup=args.warmup)
        finally:
            kill_server()
        if base is None:
            log("baseline failed; aborting")
            return
    else:
        log(f"SKIP {inc_label} (exists)")

    inc, inc_label = stage(args.preset, model_alias, label_prefix, inc, inc_label, "chunk",
                           "chunk", [(v, str(v)) for v in args.chunk_values],
                           args.targets, repeats=args.repeats, warmup=args.warmup)
    inc, inc_label = stage(args.preset, model_alias, label_prefix, inc, inc_label, "short",
                           "short", [(v, str(v)) for v in SHORT_VALUES],
                           args.targets, repeats=args.repeats, warmup=args.warmup)
    inc, inc_label = stage(args.preset, model_alias, label_prefix, inc, inc_label, "spec-",
                           "spec_type", [(v, v) for v in SPEC_VALUES],
                           args.targets, repeats=args.repeats, warmup=args.warmup)

    if inc["spec_type"] == "ngram-mod":
        inc, inc_label = stage(args.preset, model_alias, label_prefix, inc, inc_label, "sp-n",
                               "spec_ngram_size_n",
                               [(v, str(v)) for v in SPN_VALUES], args.targets,
                               repeats=args.repeats, warmup=args.warmup)
    else:
        log("skip sp-n: ngram-mod is not the incumbent spec type")

    if not args.no_mtp:
        inc, inc_label = stage(args.preset, model_alias, label_prefix, inc, inc_label, "mtp",
                               "mtp", [(v, str(v)) for v in MTP_VALUES],
                               args.targets, repeats=args.repeats, warmup=args.warmup)
    else:
        log("skip mtp stage (--no-mtp)")

    if args.draft_model:
        inc, inc_label = stage(args.preset, model_alias, label_prefix, inc, inc_label, "draft",
                               "draft_model", [(args.draft_model, "on")],
                               args.targets, repeats=args.repeats, warmup=args.warmup)

    inc, inc_label = stage(args.preset, model_alias, label_prefix, inc, inc_label, "vrm",
                           "vram_margin", [(v, str(v)) for v in args.vram_values],
                           args.targets, repeats=args.repeats, warmup=args.warmup)

    if inc["device"] == "0":
        log("skip dev probe: already single-GPU")
    else:
        stage(args.preset, model_alias, label_prefix, inc, inc_label, "dev", "device",
              [("0", "0")], targets=args.dev0_targets, compare=False,
              repeats=args.repeats, warmup=args.warmup)

    inc, inc_label = stage(args.preset, model_alias, label_prefix, inc, inc_label, "kv", "kv",
                           [("q8", "q8")], args.targets,
                           repeats=args.repeats, warmup=args.warmup)

    if not args.skip_ctx32k:
        ctx_cfg = dict(inc)
        ctx_cfg.update({"device": "0", "kv": "q8", "ctx": 32768})
        label = f"{label_prefix}-ctx32768"
        if read_summary(label) is None and not (RESULTS / label).exists():
            proc = start_server(args.preset, model_alias, build_flags(ctx_cfg))
            if proc is not None:
                try:
                    run_perf(model_alias, label, args.targets,
                             repeats=args.repeats, warmup=args.warmup)
                finally:
                    kill_server()

    log(f"=== calibrate {label_prefix} finished: {inc} label={inc_label} ===")


if __name__ == "__main__":
    main()
