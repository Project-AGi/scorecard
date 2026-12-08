#!/usr/bin/env python3
"""Print the RustingStrata 1.7.0 result table from the 170-* labels.

Reads results/inference_perf/170<key>-ctx16k, -ctx128k and -ctx256k and
emits a Markdown table in the RESULTS.md shape.  If <prefix>-sweep.json
exists (mode b), its chosen knobs are shown; otherwise the calibrated
base shape from rebaseline_170.ROSTER is used.

Opt temp is the Archie v3 sweep winner (a task-suite property, not an
inference flag); it is carried here only so speed and eval rows match.

Usage:
  summarize_170.py                # Markdown to stdout
  summarize_170.py --json         # raw rows as JSON
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import calibrate  # noqa: E402
import rebaseline_170 as rb  # noqa: E402

TEMP = {
    "gsq": "t0.0", "udq": "t1.0", "ink": "t0.0", "cav": "t0.7",
    "swi": "t1.0", "oap": "t0.0", "orn": "t0.7", "a1": "t0.7",
    "a1x": "t0.0", "cyb": "t0.0",
}
PERIODS = [(512, "512"), (2048, "2K"), (8192, "8K"),
           (rb.LONG_TARGET, "129K"), (rb.MAX_TARGET, "256K")]
THRESHOLD = 600


def read_groups(label: str):
    path = calibrate.RESULTS / label / "summary.json"
    if not path.exists():
        return None, None
    data = json.loads(path.read_text())
    return {g.get("target_prompt_tokens"): g for g in data.get("groups", [])}, \
        data.get("backend")


def cell(g):
    if not g:
        return "—"
    if g.get("failed"):
        return "FAIL"
    def med(key):
        val = g.get(key)
        return val.get("median") if isinstance(val, dict) else None
    ttft, pre, dec = med("ttft_ms"), med("server_prefill_tps"), med("server_decode_tps")
    if None in (ttft, pre, dec):
        return "—"
    return f"{ttft / 1000:.2f} / {pre:.0f} / {dec:.1f}"


def knobs_for(m: dict) -> str:
    report_path = calibrate.RESULTS / f"170{m['key']}-sweep.json"
    if report_path.exists():
        cfg = json.loads(report_path.read_text()).get("chosen", {})
        kv = cfg.get("kv", "f16")
        if cfg.get("k"):
            kv = f"k{cfg['k']}+v{cfg.get('v', kv)}"
        return (f"chunk{cfg.get('chunk')} / {cfg.get('spec_type')} "
                f"n{cfg.get('spec_ngram_size_n')} / mtp{cfg.get('mtp')} / "
                f"short{cfg.get('short')} / dev{cfg.get('device')} / {kv}")
    return (f"chunk{m['chunk']} / {m['spec']} n{m['n']} / mtp{m['mtp']} / "
            f"short{m['short']} / dev{m['device']} / {m['kv_short']}")


def row(m: dict) -> dict:
    short, backend = read_groups(rb.label_for(m, rb.SHORT_CTX))
    long, backend2 = read_groups(rb.label_for(m, rb.LONG_CTX))
    mx, backend3 = read_groups(rb.label_for(m, rb.MAX_CTX))
    merged = {}
    for groups in (short, long, mx):
        if groups:
            merged.update(groups)
    vram = [g.get("vram_mib_peak") for g in merged.values()
            if g.get("vram_mib_peak")]
    gpus = set()
    for g in merged.values():
        for key, info in (g.get("gpus") or {}).items():
            if (info or {}).get("process_mib_peak", 0) > 100:
                gpus.add(info.get("index", key))
    cells = {}
    for target, name in PERIODS:
        groups = (short if name in ("512", "2K", "8K")
                  else long if name == "129K" else mx)
        cells[name] = cell((groups or {}).get(target))
    return {
        "model": m["name"],
        "knobs": knobs_for(m),
        "cells": cells,
        "vram_gib": round(max(vram) / 1024, 1) if vram else None,
        "gpus": len(gpus) if gpus else None,
        "backend": backend or backend2 or backend3,
        "temp": TEMP.get(m["key"], "?"),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--only", default=None)
    args = ap.parse_args()

    models = rb.ROSTER
    if args.only:
        keys = [k.strip() for k in args.only.split(",") if k.strip()]
        models = [rb.model_by_key(k) for k in keys]

    rows = [row(m) for m in models]
    if args.json:
        print(json.dumps(rows, indent=2))
        return

    print("| Model | Knobs | 512 | 2K | 8K | 129K | 256K | Peak VRAM | GPUs | Engine | Opt temp |")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|")
    for r in rows:
        cells = r["cells"]
        vram = f"{r['vram_gib']} GB" if r["vram_gib"] else "—"
        print(f"| `{r['model']}` | {r['knobs']} | "
              + " | ".join(cells[name] for _, name in PERIODS)
              + f" | {vram} | {r['gpus'] or '—'} | "
              + f"{(r['backend'] or '—').replace('RustingStrata-', '')} | "
              + f"{r['temp']} |")
    print("\nCells: TTFT s / prefill tok/s / decode tok/s. "
          "VRAM is process peak (`vram_mib_peak`).")


if __name__ == "__main__":
    main()
