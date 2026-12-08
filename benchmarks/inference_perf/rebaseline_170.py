#!/usr/bin/env python3
"""RustingStrata 1.7.0 inference re-baseline for the agentic roster.

Modes
  a   Re-baseline all ten agentic models at their calibrated winner shape:
      short context (16K ctx; 512 / 2048 / 8192-token prompts), then
      128K ctx / 129024-token prompt, then 256K ctx / 258048-token prompt.
  b   TTFT-first knob re-sweep on the four Archie leaders (gsq, udq4kxl,
      inkling, caveling), then confirm each winner at 128K ctx.
  c   256K KV variants on the single-card leaders (q2, turbo4, host-KV).
  all a then b.
  smoke  One short-context run (qwen4-gsq) to validate the toolchain.

Label convention: results/inference_perf/170<key>-ctx16k, -ctx128k and
-ctx256k.  A "128k" label is --ctx 131072 with a 129024-token prompt; a
"256k" label is --ctx 262144 with a 258048-token prompt (long_context_test.py
names labels by the context window).  Completed labels are never overwritten,
so re-running the same mode resumes.

Run through v2_rs170.sh (preflight + logging) rather than calling this file
directly.  Nothing here is destructive: it only starts/stops its own
`strata-calib-*` containers and writes new result directories.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import calibrate  # noqa: E402
import sweep_170 as sweep  # noqa: E402

PRESET_DIR = calibrate.AGI_ROOT / "models" / "rustingstrata"

# Calibrated winner shape per model.  kv_short is the shape used at 16K
# (matching the model's 1.6.1 calibration); kv_long is the 128K-gate default
# (q4).  device "0,1" marks the 20 GB trio that is not judged single-card.
ROSTER = [
    dict(key="gsq", name="qwen4-gsq", preset="qwen4-35b-gsq-iq3xxs.toml",
         chunk=4096, short=16, spec="ngram-mod", n=6, mtp=0, vrm=512,
         device="0", kv_short="q4", kv_long="q4", mtp_head=True),
    dict(key="udq", name="qwen4-udq4kxl", preset="qwen4-35b-udq4kxl.toml",
         chunk=256, short=32, spec="ngram-simple", n=12, mtp=0, vrm=512,
         device="0", kv_short="q4", kv_long="q4", mtp_head=True),
    dict(key="ink", name="inkling-2-mini", preset="inkling-2-mini.toml",
         chunk=256, short=32, spec="ngram-simple", n=12, mtp=0, vrm=128,
         device="0,1", kv_short="f16", kv_long="q4", mtp_head=True),
    dict(key="cav", name="caveling-2-mini", preset="caveling-gsq-rco.toml",
         chunk=2048, short=32, spec="ngram-mod", n=6, mtp=0, vrm=512,
         device="0,1", kv_short="f16", kv_long="q4", mtp_head=False),
    dict(key="swi", name="swift-1.5", preset="swift.toml",
         chunk=256, short=32, spec="ngram-simple", n=12, mtp=0, vrm=512,
         device="0,1", kv_short="f16", kv_long="q4", mtp_head=True),
    dict(key="oap", name="occamy-apex", preset="occamy-1.0-apex.toml",
         chunk=4096, short=32, spec="ngram-simple", n=12, mtp=0, vrm=512,
         device="0", kv_short="q4", kv_long="q4", mtp_head=True),
    dict(key="orn", name="occamy-ornith", preset="occamy-ornith.toml",
         chunk=4096, short=32, spec="ngram-simple", n=12, mtp=0, vrm=512,
         device="0", kv_short="q4", kv_long="q4", mtp_head=True),
    dict(key="a1", name="agents-a1", preset="agents-a1.toml",
         chunk=4096, short=32, spec="ngram-simple", n=12, mtp=0, vrm=512,
         device="0", kv_short="q4", kv_long="q4", mtp_head=True),
    dict(key="a1x", name="agents-a1-apex", preset="agents-a1-apex.toml",
         chunk=4096, short=32, spec="ngram-mod", n=8, mtp=2, vrm=512,
         device="0", kv_short="q4", kv_long="q4", mtp_head=True),
    dict(key="cyb", name="cyber-tiel", preset="cyber-tiel.toml",
         chunk=4096, short=32, spec="ngram-simple", n=12, mtp=0, vrm=512,
         device="0", kv_short="q4", kv_long="q4", mtp_head=True),
]

B_MODELS = ["gsq", "udq", "ink", "cav"]
C_MODELS = ["gsq", "a1x"]
C_VARIANTS = ["q2", "turbo4", "hostkv"]

SHORT_CTX = 16384
LONG_CTX = 131072
LONG_TARGET = 129024
MAX_CTX = 262144
MAX_TARGET = 258048


def model_by_key(key: str, models=None):
    for m in (models or ROSTER):
        if m["key"] == key:
            return m
    raise SystemExit(f"unknown model key {key!r}; known: "
                     + ", ".join(m["key"] for m in ROSTER))


def preset_path(m: dict) -> Path:
    path = PRESET_DIR / m["preset"]
    if not path.exists():
        raise SystemExit(f"missing preset {path}")
    return path


def cfg_for(m: dict, kv: str) -> dict:
    return {
        "chunk": m["chunk"],
        "short": m["short"],
        "spec_type": m["spec"],
        "spec_ngram_size_n": m["n"],
        "spec_draft_n_max": 16,
        "mtp": m["mtp"],
        "vram_margin": m["vrm"],
        "device": m["device"],
        "kv": kv,
    }


def label_for(m: dict, ctx: int) -> str:
    return f"170{m['key']}-ctx{ctx // 1024}k"


def run_ctx(m: dict, ctx: int, targets: list[int], kv: str,
            repeats: int, warmup: int, dry: bool = False):
    cfg = cfg_for(m, kv)
    label = label_for(m, ctx)
    if dry:
        calibrate.log(f"would run {label}: ctx={ctx} targets={targets} "
                      f"kv={kv} repeats={repeats} warmup={warmup} "
                      f"flags={' '.join(sweep.flags(cfg, ctx))}")
        return None
    calibrate.log(f"--- {m['name']} {label} ctx={ctx} targets={targets} "
                  f"kv={kv} repeats={repeats} warmup={warmup} ---")
    try:
        groups = sweep.run_label(str(preset_path(m)), m["alias"], label, cfg,
                                 ctx, targets, repeats, warmup)
    except Exception as exc:  # keep the batch alive on one model failure
        calibrate.log(f"ERROR {label}: {type(exc).__name__}: {exc}")
        calibrate.kill_server()
        return None
    if groups:
        calibrate.log(f"DONE {label}: {sweep.describe(groups, targets)}")
    else:
        calibrate.log(f"FAILED {label} (no metrics)")
    return groups


def mode_a(models: list[dict], dry: bool):
    calibrate.log("=== mode a: 1.7.0 re-baseline, short ===")
    for m in models:
        run_ctx(m, SHORT_CTX, [512, 2048, 8192], m["kv_short"],
                repeats=3, warmup=1, dry=dry)
    calibrate.log("=== mode a: 1.7.0 re-baseline, 128K gate ===")
    for m in models:
        run_ctx(m, LONG_CTX, [LONG_TARGET], m["kv_long"],
                repeats=2, warmup=1, dry=dry)
    calibrate.log("=== mode a: 1.7.0 re-baseline, 256K stretch ===")
    for m in models:
        run_ctx(m, MAX_CTX, [MAX_TARGET], m["kv_long"],
                repeats=2, warmup=0, dry=dry)


def b_candidates(m: dict) -> dict:
    return {
        "chunk": [256, 512, 1024, 2048, 4096],
        "short": [16, 32, 64],
        "spec": ["none", "suffix", "ngram-simple", "ngram-mod", "ngram-cache"],
        "n": [6, 8, 12, 16],
        "draft": [8, 16],
        "mtp": [0, 1, 2] if m["mtp_head"] else [0],
    }


def mode_b(models: list[dict], dry: bool):
    calibrate.log("=== mode b: TTFT-first knob re-sweep ===")
    for m in models:
        m["alias"] = calibrate.alias_from_preset(str(preset_path(m)))
        calibrate.log(f"--- sweep {m['name']} ({m['key']}) ---")
        try:
            sweep.run_sweep(
                str(preset_path(m)), m["alias"], f"170{m['key']}",
                cfg_for(m, m["kv_short"]),
                baseline_label=label_for(m, SHORT_CTX),
                stages=sweep.DEFAULT_STAGES,
                candidates=b_candidates(m),
                targets=[512, 2048, 8192],
                repeats=3, warmup=1, min_gain=1.02,
                confirm_ctx=LONG_CTX, confirm_target=LONG_TARGET,
                confirm_repeats=2, confirm_kv=m["kv_long"], dry=dry)
        except Exception as exc:
            calibrate.log(f"ERROR sweep {m['name']}: "
                          f"{type(exc).__name__}: {exc}")
            calibrate.kill_server()


@contextlib.contextmanager
def env_var(name: str, value: str):
    old = os.environ.get(name)
    os.environ[name] = value
    try:
        yield
    finally:
        if old is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = old


def mode_c(models: list[dict], variants: list[str], dry: bool):
    calibrate.log("=== mode c: 256K KV variants ===")
    for m in models:
        m["alias"] = calibrate.alias_from_preset(str(preset_path(m)))
        for variant in variants:
            cfg = cfg_for(m, m["kv_long"])
            ctx_env = contextlib.nullcontext()
            env_note = ""
            if variant == "q2":
                cfg["kv"] = "q2"
            elif variant == "turbo4":
                cfg["kv"] = "turbo4"
            elif variant == "mixk8":
                cfg["k"] = "q8"      # K q8, V q4 (--k overrides --kv)
            elif variant == "hostkv":
                ctx_env = env_var("STRATA_KV_HOST", "all")
                env_note = "STRATA_KV_HOST=all"
            else:
                raise SystemExit(f"unknown KV variant {variant!r}")
            label = f"170{m['key']}-kv{variant}-ctx{MAX_CTX // 1024}k"
            if dry:
                calibrate.log(f"would run {label}: "
                              f"flags={' '.join(sweep.flags(cfg, MAX_CTX))} "
                              f"env={env_note}")
                continue
            calibrate.log(f"--- {m['name']} {label} variant={variant} ---")
            try:
                with ctx_env:
                    groups = sweep.run_label(
                        str(preset_path(m)), m["alias"], label, cfg, MAX_CTX,
                        [MAX_TARGET], repeats=2, warmup=0)
            except Exception as exc:
                calibrate.log(f"ERROR {label}: {type(exc).__name__}: {exc}")
                calibrate.kill_server()
                continue
            if groups:
                calibrate.log(f"DONE {label}: "
                              f"{sweep.describe(groups, [MAX_TARGET])}")
            else:
                calibrate.log(f"FAILED {label} (no metrics)")


def gpu_used_mib() -> list[int]:
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10).stdout
        return [int(x) for x in out.split()]
    except Exception:
        return []


def port_busy() -> bool:
    try:
        urllib.request.urlopen("http://127.0.0.1:8081/v1/models", timeout=2)
        return True
    except Exception:
        return False


def preflight(force: bool):
    used = gpu_used_mib()
    if port_busy():
        raise SystemExit("port 8081 is serving; stop that server first")
    if any(u > 1500 for u in used) and not force:
        raise SystemExit(f"GPU memory in use {used} MiB; free it or pass --force")
    try:
        out = subprocess.run(
            ["docker", "run", "--rm", calibrate.DOCKER_IMAGE, "--version"],
            capture_output=True, text=True, timeout=60)
        version = (out.stdout or out.stderr).strip()
    except Exception as exc:
        raise SystemExit(f"cannot run {calibrate.DOCKER_IMAGE}: {exc}")
    if "1.7.0" not in version:
        msg = f"expected rustingstrata 1.7.0, got: {version!r}"
        if not force:
            raise SystemExit(msg + " (pass --force to run anyway)")
        calibrate.log("WARNING: " + msg)
    calibrate.log(f"preflight ok: {version}; gpu_used={used} MiB")


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", default="a",
                    choices=["a", "b", "c", "all", "smoke"])
    ap.add_argument("--only", default=None,
                    help="comma-separated model keys (default: mode roster)")
    ap.add_argument("--kv-variants", nargs="+", default=C_VARIANTS,
                    choices=["q2", "turbo4", "mixk8", "hostkv"])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true",
                    help="run even if GPUs look busy or the image is not 1.7.0")
    ap.add_argument("--skip-preflight", action="store_true")
    args = ap.parse_args()

    models = ROSTER
    if args.only:
        keys = [k.strip() for k in args.only.split(",") if k.strip()]
        models = [model_by_key(k) for k in keys]
    for m in models:
        m["alias"] = calibrate.alias_from_preset(str(preset_path(m)))

    calibrate.SCRIPTS.mkdir(parents=True, exist_ok=True)

    if not args.dry_run and not args.skip_preflight:
        preflight(args.force)

    calibrate.log(f"rebaseline_170 mode={args.mode} "
                  f"models={[m['key'] for m in models]} "
                  f"backend={calibrate.BACKEND}")

    if args.mode == "smoke":
        m = model_by_key("gsq", models)
        m["alias"] = calibrate.alias_from_preset(str(preset_path(m)))
        label = "170smoke-ctx16k"
        if args.dry_run:
            calibrate.log(f"would run {label}")
        else:
            groups = sweep.run_label(
                str(preset_path(m)), m["alias"], label,
                cfg_for(m, m["kv_short"]), SHORT_CTX,
                [512, 2048, 8192], repeats=3, warmup=1)
            calibrate.log(f"smoke: {sweep.describe(groups or {}, [512, 2048, 8192])}")
        return

    if args.mode in ("a", "all"):
        mode_a(models, args.dry_run)
    if args.mode in ("b", "all"):
        b_models = [m for m in models if m["key"] in B_MODELS] \
            if not args.only else models
        mode_b(b_models, args.dry_run)
    if args.mode == "c":
        c_models = [m for m in models if m["key"] in C_MODELS] \
            if not args.only else models
        mode_c(c_models, args.kv_variants, args.dry_run)

    calibrate.log(f"rebaseline_170 mode={args.mode} finished")


if __name__ == "__main__":
    main()
