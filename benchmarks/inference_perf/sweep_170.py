#!/usr/bin/env python3
"""TTFT-first knob sweep for RustingStrata 1.7.0.

Screens candidate server flags at a short context (default 16K, prompts
512 / 2048 / 8192) and keeps a candidate only when a TTFT+prefill score
improves by more than 2%.  Decode is measured and reported but does not
decide the winner: the selection priority is time-to-first-token and
prefill throughput.

Score per prompt length: sqrt((base_ttft / cand_ttft) *
(cand_prefill / base_prefill)); the stage score is the mean over the
prompt lengths.  A candidate with any failed repetition is rejected.

Every candidate is a new label under results/inference_perf/
<prefix>-<knob><value>; completed labels are skipped, so an interrupted
sweep resumes by re-running the same command.  Knob stages are greedy:
each stage starts from the config the previous stage chose.

Examples:
  sweep_170.py --preset /home/oppa-ai/AGi/models/rustingstrata/qwen4-35b-gsq-iq3xxs.toml \\
      --label-prefix 170gsq --baseline-label 170gsq-ctx16k \\
      --chunk 4096 --short 16 --spec-type ngram-mod --spec-ngram-size-n 6 \\
      --mtp 0 --device 0 --kv q4 --confirm-ctx 131072
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Reuse calibrate.py's Docker/native server management and perf runner.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import calibrate  # noqa: E402

SHORT_TARGETS = [512, 2048, 8192]
LONG_TARGET = 129024
DEFAULT_STAGES = ["chunk", "spec", "n", "draft", "mtp"]
NGRAM_TYPES = {"ngram-simple", "ngram-mod", "ngram-map-k", "ngram-map-k4v"}

KNOB_TAG = {
    "chunk": "chunk",
    "short": "short",
    "spec_type": "spec",
    "spec_ngram_size_n": "spn",
    "spec_draft_n_max": "draft",
    "mtp": "mtp",
}


def read_groups(label: str):
    """All prompt-length groups of a finished label, or None."""
    path = calibrate.RESULTS / label / "summary.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    groups = {}
    for g in data.get("groups", []):
        def med(key):
            val = g.get(key)
            return val.get("median") if isinstance(val, dict) else None

        ttft_ms = med("ttft_ms")
        groups[g.get("target_prompt_tokens")] = {
            "ttft_s": ttft_ms / 1000.0 if ttft_ms is not None else None,
            "prefill_tps": med("server_prefill_tps"),
            "decode_tps": med("server_decode_tps"),
            "vram_mib": g.get("vram_mib_peak"),
            "gpus": g.get("gpus"),
            "successful": g.get("successful", 0),
            "failed": g.get("failed", 0),
        }
    return groups


def group_ok(g) -> bool:
    return bool(g) and not g["failed"] and None not in (
        g["ttft_s"], g["prefill_tps"], g["decode_tps"])


def relative_score(base, cand, targets=SHORT_TARGETS):
    """Return (score, rows).  None if a target is missing or failed."""
    rows = []
    for t in targets:
        b, c = base.get(t), cand.get(t)
        if not group_ok(b) or not group_ok(c):
            return None, []
        if not b["ttft_s"] or not c["ttft_s"]:
            return None, []
        ttft_ratio = b["ttft_s"] / c["ttft_s"]
        prefill_ratio = c["prefill_tps"] / b["prefill_tps"]
        rows.append({
            "target": t,
            "ttft_ratio": ttft_ratio,
            "prefill_ratio": prefill_ratio,
            "score": (ttft_ratio * prefill_ratio) ** 0.5,
        })
    if not rows:
        return None, []
    return sum(r["score"] for r in rows) / len(rows), rows


def flags(cfg: dict, ctx: int) -> list[str]:
    out = [
        "--chunk", str(cfg["chunk"]),
        "--short", str(cfg["short"]),
        "--spec-type", str(cfg["spec_type"]),
        "--spec-ngram-size-n", str(cfg["spec_ngram_size_n"]),
        "--spec-draft-n-max", str(cfg["spec_draft_n_max"]),
        "--mtp", str(cfg["mtp"]),
        "--vram-margin", str(cfg["vram_margin"]),
        "--device", str(cfg["device"]),
        "--kv", str(cfg["kv"]),
    ]
    if cfg.get("k"):
        out += ["--k", str(cfg["k"])]
    if cfg.get("v"):
        out += ["--v", str(cfg["v"])]
    out += ["--ctx", str(ctx)]
    return out


def run_label(preset: str, alias: str, label: str, cfg: dict, ctx: int,
              targets: list[int], repeats: int = 3, warmup: int = 1):
    """Run one measured label unless it already exists; return its groups."""
    if (calibrate.RESULTS / label / "summary.json").exists():
        calibrate.log(f"SKIP {label} (complete)")
        return read_groups(label)
    if (calibrate.RESULTS / label).exists():
        calibrate.log(f"SKIP {label} (incomplete dir, not overwriting)")
        return read_groups(label)
    proc = calibrate.start_server(preset, alias, flags(cfg, ctx))
    if proc is None:
        calibrate.log(f"FAILED to load {label}")
        calibrate.kill_server()
        return None
    try:
        calibrate.run_perf(alias, label, targets,
                           repeats=repeats, warmup=warmup)
    finally:
        calibrate.kill_server()
    return read_groups(label)


def describe(groups: dict, targets=SHORT_TARGETS) -> str:
    parts = []
    for t in targets:
        g = (groups or {}).get(t)
        if not group_ok(g):
            parts.append(f"{t}:-")
            continue
        parts.append(f"{t}:{g['ttft_s']:.2f}s/{g['prefill_tps']:.0f}"
                     f"/{g['decode_tps']:.1f}")
    return " ".join(parts) + "  (ttft/prefill/decode)"


def run_stage(preset: str, alias: str, prefix: str, cfg: dict,
              best: dict, best_label: str, key: str, values: list,
              targets: list[int], repeats: int, warmup: int,
              min_gain: float, dry: bool, history: list):
    """Greedy one-variable stage.  Returns (cfg, best_groups, best_label)."""
    tag = KNOB_TAG[key]
    base_score_label = best_label
    calibrate.log(f"-- stage {tag}: incumbent {key}={cfg[key]} "
                  f"({base_score_label})")
    for value in values:
        if value == cfg[key]:
            continue
        label = f"{prefix}-{tag}{value}"
        if dry:
            calibrate.log(f"   would run {label}: {key}={value}")
            continue
        cand = run_label(preset, alias, label, dict(cfg, **{key: value}),
                         cfg["ctx"], targets, repeats, warmup)
        score, rows = (None, [])
        if cand is not None:
            score, rows = relative_score(best, cand, targets)
        if score is None:
            calibrate.log(f"   {label}: no usable result "
                          f"({describe(cand, targets)})")
            history.append({"stage": tag, "value": value, "label": label,
                            "score": None, "accepted": False})
            continue
        accepted = score >= min_gain
        calibrate.log(f"   {label}: score {score:.3f} "
                      f"{'ACCEPT' if accepted else 'keep'}")
        history.append({"stage": tag, "value": value, "label": label,
                        "score": score,
                        "rows": rows, "accepted": accepted})
        if accepted:
            cfg = dict(cfg, **{key: value})
            best, best_label = cand, label
            calibrate.log(f"   new incumbent {key}={value} ({label})")
    calibrate.log(f"-- stage {tag} winner: {key}={cfg[key]} ({best_label})")
    return cfg, best, best_label


def run_sweep(preset: str, alias: str, prefix: str, cfg: dict,
              baseline_label: str, stages: list[str],
              candidates: dict, targets: list[int],
              repeats: int = 3, warmup: int = 1, min_gain: float = 1.02,
              confirm_ctx: int = 0, confirm_target: int = LONG_TARGET,
              confirm_repeats: int = 2, confirm_kv: str | None = None,
              dry: bool = False) -> dict:
    """Greedy sweep plus optional long-context confirmation of the winner."""
    preset = str(Path(preset).resolve())
    calibrate.SCRIPTS.mkdir(parents=True, exist_ok=True)
    cfg = dict(cfg)
    cfg["ctx"] = 16384
    cfg.setdefault("spec_draft_n_max", 16)

    base = read_groups(baseline_label)
    if base is None and not dry:
        calibrate.log(f"baseline {baseline_label} missing; running it")
        base = run_label(preset, alias, baseline_label, cfg, cfg["ctx"],
                         targets, repeats, warmup)
    if base is None and not dry:
        calibrate.log(f"ABORT {prefix}: baseline could not be measured")
        return {"prefix": prefix, "error": "baseline failed"}

    # Score only the prompt lengths the baseline actually measured cleanly.
    score_targets = [t for t in targets if group_ok((base or {}).get(t))]
    if base is not None and not score_targets:
        calibrate.log(f"ABORT {prefix}: baseline has no usable target")
        return {"prefix": prefix, "error": "baseline targets failed"}
    if not score_targets:
        score_targets = targets  # dry run with no baseline yet

    calibrate.log(f"=== sweep {prefix} started "
                  f"(baseline {baseline_label}) ===")
    calibrate.log(f"base: {describe(base, targets)}")

    history = []
    best, best_label = base, baseline_label
    for stage_name in stages:
        if stage_name == "spec":
            cfg, best, best_label = run_stage(
                preset, alias, prefix, cfg, best, best_label, "spec_type",
                candidates["spec"], score_targets, repeats, warmup, min_gain,
                dry, history)
        elif stage_name == "n":
            if cfg["spec_type"] not in NGRAM_TYPES:
                calibrate.log("-- stage spn: skipped "
                              f"(spec_type={cfg['spec_type']} has no n-gram key)")
                continue
            cfg, best, best_label = run_stage(
                preset, alias, prefix, cfg, best, best_label,
                "spec_ngram_size_n", candidates["n"], score_targets, repeats,
                warmup, min_gain, dry, history)
        elif stage_name == "draft":
            if cfg["spec_type"] == "none" and cfg["mtp"] == 0:
                calibrate.log("-- stage draft: skipped (no drafter)")
                continue
            cfg, best, best_label = run_stage(
                preset, alias, prefix, cfg, best, best_label,
                "spec_draft_n_max", candidates["draft"], score_targets, repeats,
                warmup, min_gain, dry, history)
        elif stage_name in ("chunk", "short", "mtp"):
            key = stage_name
            cfg, best, best_label = run_stage(
                preset, alias, prefix, cfg, best, best_label, key,
                candidates[key], score_targets, repeats, warmup, min_gain,
                dry, history)
        else:
            calibrate.log(f"unknown stage {stage_name}, skipped")

    confirm = None
    if confirm_ctx and not dry:
        label = f"{prefix}-final-ctx{confirm_ctx // 1024}k"
        confirm_cfg = dict(cfg)
        if confirm_kv:
            confirm_cfg["kv"] = confirm_kv
        groups = run_label(preset, alias, label, confirm_cfg, confirm_ctx,
                           [confirm_target], confirm_repeats, 1)
        if groups is not None:
            confirm = {"label": label, "target": confirm_target,
                        "kv": confirm_cfg["kv"], "groups": groups}
            calibrate.log(f"long confirm {label}: "
                          f"{describe(groups, [confirm_target])}")
        else:
            calibrate.log(f"long confirm {label}: FAILED")

    report = {
        "preset": preset,
        "alias": alias,
        "prefix": prefix,
        "baseline_label": baseline_label,
        "targets": targets,
        "repeats": repeats,
        "warmup": warmup,
        "min_gain": min_gain,
        "chosen": cfg,
        "chosen_label": best_label,
        "stages": history,
        "long_confirm": confirm,
    }
    if not dry:
        out = calibrate.RESULTS / f"{prefix}-sweep.json"
        out.write_text(json.dumps(report, indent=2) + "\n")
        calibrate.log(f"wrote {out}")

    calibrate.log(f"=== sweep {prefix} winner ===")
    calibrate.log(f"  {json.dumps(cfg, sort_keys=True)}")
    final_score = relative_score(base, best, score_targets)[0] if best else None
    calibrate.log(f"  score vs baseline: "
                  f"{f'{final_score:.3f}' if final_score is not None else '-'}")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", required=True)
    ap.add_argument("--label-prefix", required=True)
    ap.add_argument("--baseline-label", required=True)
    ap.add_argument("--stages", nargs="+", default=DEFAULT_STAGES,
                    choices=["chunk", "short", "spec", "n", "draft", "mtp"])
    ap.add_argument("--targets", type=int, nargs="+", default=SHORT_TARGETS)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--min-gain", type=float, default=1.02,
                    help="accept a candidate above this score ratio (default 1.02)")
    ap.add_argument("--chunk", type=int, default=256)
    ap.add_argument("--short", type=int, default=32)
    ap.add_argument("--spec-type", default="ngram-simple")
    ap.add_argument("--spec-ngram-size-n", type=int, default=12)
    ap.add_argument("--spec-draft-n-max", type=int, default=16)
    ap.add_argument("--mtp", type=int, default=0)
    ap.add_argument("--vram-margin", type=int, default=512)
    ap.add_argument("--device", default="0")
    ap.add_argument("--kv", default="f16")
    ap.add_argument("--chunk-values", type=int, nargs="+",
                    default=[256, 1024, 2048, 4096])
    ap.add_argument("--short-values", type=int, nargs="+", default=[16, 32, 64])
    ap.add_argument("--spec-values", nargs="+",
                    default=["none", "suffix", "ngram-simple", "ngram-mod",
                             "ngram-cache"])
    ap.add_argument("--n-values", type=int, nargs="+", default=[6, 8, 12, 16])
    ap.add_argument("--draft-values", type=int, nargs="+", default=[8, 16])
    ap.add_argument("--mtp-values", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--confirm-ctx", type=int, default=131072,
                    help="long-context confirm after the sweep (0 disables)")
    ap.add_argument("--confirm-target", type=int, default=LONG_TARGET)
    ap.add_argument("--confirm-repeats", type=int, default=2)
    ap.add_argument("--confirm-kv", default=None,
                    help="KV type for the long confirm (default: the sweep KV)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = {
        "chunk": args.chunk,
        "short": args.short,
        "spec_type": args.spec_type,
        "spec_ngram_size_n": args.spec_ngram_size_n,
        "spec_draft_n_max": args.spec_draft_n_max,
        "mtp": args.mtp,
        "vram_margin": args.vram_margin,
        "device": args.device,
        "kv": args.kv,
    }
    candidates = {
        "chunk": args.chunk_values,
        "short": args.short_values,
        "spec": args.spec_values,
        "n": args.n_values,
        "draft": args.draft_values,
        "mtp": args.mtp_values,
    }
    alias = calibrate.alias_from_preset(str(Path(args.preset).resolve()))
    run_sweep(str(Path(args.preset).resolve()), alias, args.label_prefix, cfg,
              args.baseline_label, args.stages, candidates, args.targets,
              repeats=args.repeats, warmup=args.warmup,
              min_gain=args.min_gain, confirm_ctx=args.confirm_ctx,
              confirm_target=args.confirm_target,
              confirm_repeats=args.confirm_repeats,
              confirm_kv=args.confirm_kv, dry=args.dry_run)


if __name__ == "__main__":
    main()
