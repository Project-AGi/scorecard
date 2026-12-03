#!/usr/bin/env python3
"""RustingStrata calibration sweep — canonical runner (see CALIBRATION.md).

One knob at a time, winner-takes-chain: baseline -> chunk -> short ->
spec-type -> n-gram size -> MTP -> draft -> vram margin -> single-GPU probe
(512/2048 only, never the winner) -> q8 KV -> 32K fallback (single-GPU +
q8, comparability noted, never the winner).

Winner rule: highest median server decode tok/s at 8192 among successful,
VRAM-fitting runs. Every label is a new results directory; finished labels
are never overwritten (skip on re-run, so resume is just re-invoking).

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
import subprocess
import time
import urllib.request
from pathlib import Path

RS = "/home/oppa-ai/RustingStrata/target/release/rustingstrata"
PY = "/home/oppa-ai/AGi/AIVA/.venv/bin/python"
BACKEND = "RustingStrata-1.4.5"
PORT = 8081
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
    subprocess.run(["pkill", "-x", "rustingstrata"], capture_output=True)
    subprocess.run(["pkill", "-f", "rustingstrata serve"], capture_output=True)
    for _ in range(45):
        if not port_busy():
            return
        time.sleep(1)
    subprocess.run(["pkill", "-9", "-x", "rustingstrata"], capture_output=True)
    time.sleep(2)


def wait_port_free(seconds: int = 60) -> bool:
    deadline = time.time() + seconds
    while time.time() < deadline:
        running = subprocess.run(["pgrep", "-f", "rustingstrata serve"],
                                 capture_output=True).returncode == 0
        if not running and not port_busy():
            return True
        time.sleep(1)
    return False


def start_server(preset: str, alias: str, flags: list[str]):
    cmd = [RS, "serve", "--preset", preset, "--addr", f"127.0.0.1:{PORT}"] + flags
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
                        time.sleep(3)
                        return proc
                    except Exception as exc:
                        log(f"smoke not ready: {type(exc).__name__}: {exc}")
            except Exception:
                pass
            time.sleep(5)
        else:
            log(f"load timeout (attempt {attempt})")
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


def run_perf(alias: str, label: str, targets: list[int]):
    out = RESULTS / label
    if (out / "summary.json").exists():
        log(f"SKIP {label} (complete)")
        return read_summary(label)
    if out.exists():
        log(f"SKIP {label} (incomplete dir, not overwriting)")
        return read_summary(label)
    log(f"perf {label} targets={targets}")
    cmd = [PY, str(Path(__file__).resolve().parent / "inference_perf.py"),
           "--base-url", BASE, "--model", alias,
           "--backend", BACKEND, "--label", label,
           "--prompt-tokens", *[str(t) for t in targets],
           "--output-tokens", "256", "--repeats", "3", "--warmup", "1"]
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


def stage(preset: str, alias: str, inc: dict, inc_label: str, prefix: str,
          key: str, candidates: list[tuple], targets: list[int],
          compare: bool = True, dry: bool = False):
    base = read_summary(inc_label)
    best_med = base["median"] if base else None
    best_val = inc[key]
    best_label = inc_label
    log(f"-- stage {prefix}: incumbent {key}={inc[key]} "
        f"median@8192={best_med}")
    start_cfg = dict(inc)
    for value, suffix in candidates:
        label = f"{alias}-{prefix}{suffix}"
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
            proc = start_server(preset, alias,
                                build_flags(start_cfg, **{key: value}))
            if proc is None:
                log(f"FAILED to load {label}")
                kill_server()
                med = None
            else:
                try:
                    r = run_perf(alias, label, targets)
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
    ap.add_argument("--dev0-targets", type=int, nargs="+", default=[512, 2048])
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
    alias = args.label_prefix or alias_from_preset(args.preset)
    inc = {"chunk": 256, "short": 32, "spec_type": "ngram-simple",
           "spec_ngram_size_n": 12, "mtp": 0, "vram_margin": 512,
           "device": "0,1", "kv": "f16", "ctx": 16384, "draft_model": None}
    inc_label = f"{alias}-baseline"

    if args.dry_run:
        print(f"model={alias} preset={args.preset}")
        print(f"would run: baseline + chunk{args.chunk_values} + short{SHORT_VALUES} "
              f"+ spec{SPEC_VALUES} + sp-n{SPN_VALUES} "
              f"+ {'mtp skipped' if args.no_mtp else f'mtp{MTP_VALUES}'} "
              f"+ {'draft ' + args.draft_model if args.draft_model else 'no draft'} "
              f"+ vrm{VRM_VALUES} + dev0 probe + kvq8 "
              f"+ {'no ctx32k' if args.skip_ctx32k else 'ctx32768 fallback'}")
        return

    log(f"=== calibrate {alias} started ===")

    base = read_summary(inc_label)
    if base is None and not (RESULTS / inc_label).exists():
        proc = start_server(args.preset, alias, [])
        if proc is None:
            log("baseline failed to load; aborting")
            kill_server()
            return
        try:
            base = run_perf(alias, inc_label, args.targets)
        finally:
            kill_server()
        if base is None:
            log("baseline failed; aborting")
            return
    else:
        log(f"SKIP {inc_label} (exists)")

    inc, inc_label = stage(args.preset, alias, inc, inc_label, "chunk",
                           "chunk", [(v, str(v)) for v in args.chunk_values],
                           args.targets)
    inc, inc_label = stage(args.preset, alias, inc, inc_label, "short",
                           "short", [(v, str(v)) for v in SHORT_VALUES],
                           args.targets)
    inc, inc_label = stage(args.preset, alias, inc, inc_label, "spec-",
                           "spec_type", [(v, v) for v in SPEC_VALUES],
                           args.targets)

    if inc["spec_type"] == "ngram-mod":
        inc, inc_label = stage(args.preset, alias, inc, inc_label, "sp-n",
                               "spec_ngram_size_n",
                               [(v, str(v)) for v in SPN_VALUES], args.targets)
    else:
        log("skip sp-n: ngram-mod is not the incumbent spec type")

    if not args.no_mtp:
        inc, inc_label = stage(args.preset, alias, inc, inc_label, "mtp",
                               "mtp", [(v, str(v)) for v in MTP_VALUES],
                               args.targets)
    else:
        log("skip mtp stage (--no-mtp)")

    if args.draft_model:
        inc, inc_label = stage(args.preset, alias, inc, inc_label, "draft",
                               "draft_model", [(args.draft_model, "on")],
                               args.targets)

    inc, inc_label = stage(args.preset, alias, inc, inc_label, "vrm",
                           "vram_margin", [(v, str(v)) for v in VRM_VALUES],
                           args.targets)

    stage(args.preset, alias, inc, inc_label, "dev", "device",
          [("0", "0")], targets=args.dev0_targets, compare=False)

    inc, inc_label = stage(args.preset, alias, inc, inc_label, "kv", "kv",
                           [("q8", "q8")], args.targets)

    if not args.skip_ctx32k:
        ctx_cfg = dict(inc)
        ctx_cfg.update({"device": "0", "kv": "q8", "ctx": 32768})
        label = f"{alias}-ctx32768"
        if read_summary(label) is None and not (RESULTS / label).exists():
            proc = start_server(args.preset, alias, build_flags(ctx_cfg))
            if proc is not None:
                try:
                    run_perf(alias, label, args.targets)
                finally:
                    kill_server()

    log(f"=== calibrate {alias} finished: {inc} label={inc_label} ===")


if __name__ == "__main__":
    main()
