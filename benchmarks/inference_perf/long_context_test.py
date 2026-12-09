#!/usr/bin/env python3
"""Long-context inference-perf test — one model, several ctx lengths.

Measures median server decode / prefill / TTFT at a fixed prompt size
while the server's context window grows (default 16K -> 129K -> 256K).
This is the long-context leg that calibrate.py does NOT do: calibrate.py
sweeps knobs at a fixed 16K ctx (plus a 32K fallback); this script holds
the knobs fixed (pass the calibrate winner flags) and varies only --ctx.

It reuses calibrate.py's server management (Docker/native backend, port,
mounts, logging) and inference_perf.py for the measurement, so results
land in the same tree: results/inference_perf/<label>-ctx<k>/summary.json.
Finished labels are never overwritten (skip on re-run, so resume is just
re-invoking).

Examples:
  long_context_test.py --preset /home/oppa-ai/AGi/models/rustingstrata/agents-a1-apex.toml
  long_context_test.py --preset /home/oppa-ai/AGi/models/rustingstrata/qwen4-35b-gsq-iq3xxs.toml \\
      --chunk 4096 --spec-type ngram-mod --spec-ngram-size-n 6 --mtp 0 \\
      --kv q4 --device 0 --ctx-values 16384 131072 262144
  long_context_test.py --preset /home/oppa-ai/AGi/models/rustingstrata/cyber-tiel.toml --dry-run
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Reuse calibrate.py's server + measurement machinery. It lives next to
# this file; its `if __name__ == "__main__"` guard makes the import safe.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import calibrate  # noqa: E402

DEFAULT_CTX_VALUES = [16384, 131072, 262144]


def read_longctx(label: str):
    """Decode/prefill/TTFT medians for a finished long-context label."""
    path = calibrate.RESULTS / label / "summary.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    out = {}
    for group in data.get("groups", []):
        tgt = group.get("target_prompt_tokens")
        dec = group.get("server_decode_tps", {})
        pre = group.get("server_prefill_tps", {})
        # inference_perf.py writes TTFT in milliseconds (ttft_ms); convert to
        # seconds to match the printed column and the calibration reports.
        ttft_ms = group.get("ttft_ms", {})
        ttft_median_ms = ttft_ms.get("median")
        out[tgt] = {
            "decode_median": dec.get("median"),
            "prefill_median": pre.get("median"),
            "ttft_median_s": (ttft_median_ms / 1000.0
                              if ttft_median_ms is not None else None),
            "successful": group.get("successful"),
            "failed": group.get("failed"),
        }
    return out or None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--preset", required=True,
                    help="RustingStrata preset TOML for the model")
    ap.add_argument("--label-prefix", default=None,
                    help="default: alias from the preset")
    ap.add_argument("--ctx-values", type=int, nargs="+",
                    default=DEFAULT_CTX_VALUES,
                    help="context windows to measure (default: 16384 131072 262144)")
    ap.add_argument("--targets", type=int, nargs="+", default=[8192],
                    help="prompt-token targets per ctx (default: 8192; "
                         "the point is ctx, not prompt length)")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--warmup", type=int, default=1)
    # Winner flags from calibrate.py (incumbent defaults if not given).
    ap.add_argument("--chunk", type=int, default=256)
    ap.add_argument("--short", type=int, default=32)
    ap.add_argument("--spec-type", default="ngram-simple")
    ap.add_argument("--spec-ngram-size-n", type=int, default=12)
    ap.add_argument("--mtp", type=int, default=0)
    ap.add_argument("--vram-margin", type=int, default=512)
    ap.add_argument("--device", default="0,1")
    ap.add_argument("--kv", default="f16",
                    choices=["f16", "q8", "q4", "q2", "turbo4", "turbo4-3", "turbo4-2", "turbo3", "turbo2", "turbo3-2"])
    ap.add_argument("--draft-model", default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    # Resolve to an absolute path: calibrate.server_cmd only rewrites the
    # preset into its container path when it is an absolute host path.
    args.preset = str(Path(args.preset).resolve())

    calibrate.SCRIPTS.mkdir(parents=True, exist_ok=True)
    model_alias = calibrate.alias_from_preset(args.preset)
    label_prefix = args.label_prefix or model_alias
    base_flags = {
        "chunk": args.chunk, "short": args.short,
        "spec_type": args.spec_type,
        "spec_ngram_size_n": args.spec_ngram_size_n,
        "mtp": args.mtp, "vram_margin": args.vram_margin,
        "device": args.device, "kv": args.kv,
        "draft_model": args.draft_model,
    }

    if args.dry_run:
        print(f"model={model_alias} label_prefix={label_prefix} "
              f"preset={args.preset}")
        print(f"flags: {base_flags}")
        for ctx in args.ctx_values:
            print(f"  would run ctx={ctx}: "
                  f"results/inference_perf/{label_prefix}-ctx{ctx // 1024}k")
        print("dry run: no servers started, nothing measured.")
        return

    calibrate.log(f"=== long_context {label_prefix} started "
                  f"ctx={args.ctx_values} targets={args.targets} ===")
    table = {}
    for ctx in args.ctx_values:
        label = f"{label_prefix}-ctx{ctx // 1024}k"
        existing = read_longctx(label)
        if existing is not None:
            calibrate.log(f"SKIP {label} (complete)")
            table[ctx] = existing
            continue
        if (calibrate.RESULTS / label).exists():
            calibrate.log(f"SKIP {label} (incomplete dir, not overwriting)")
            table[ctx] = None
            continue
        flags = calibrate.build_flags(base_flags, ctx=ctx)
        proc = calibrate.start_server(args.preset, model_alias, flags)
        if proc is None:
            calibrate.log(f"FAILED to load {label} (ctx={ctx})")
            calibrate.kill_server()
            table[ctx] = None
            continue
        try:
            calibrate.run_perf(model_alias, label, args.targets,
                               repeats=args.repeats, warmup=args.warmup)
        finally:
            calibrate.kill_server()
        table[ctx] = read_longctx(label)

    # Summary table: one row per ctx, decode/prefill/TTFT at the first target.
    calibrate.log(f"=== long_context {label_prefix} finished ===")
    tgt = args.targets[0]
    print(f"{'ctx':>8} {'decode':>10} {'prefill':>10} {'ttft_s':>8}")
    for ctx in args.ctx_values:
        row = (table.get(ctx) or {}).get(tgt) or {}
        dec = row.get("decode_median")
        pre = row.get("prefill_median")
        tt = row.get("ttft_median_s")
        print(f"{ctx:>8} "
              f"{f'{dec:.1f}' if dec is not None else '-':>10} "
              f"{f'{pre:.1f}' if pre is not None else '-':>10} "
              f"{f'{tt:.2f}' if tt is not None else '-':>8}")


if __name__ == "__main__":
    main()
