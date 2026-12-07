#!/usr/bin/env python3
"""Render final-election figures from an election JSON.

Usage:
    python3 render_charts.py <election>.json --out charts/

Produces (300 dpi PNG + SVG):
    dumbbell.png/svg   candidate vs incumbent, per criterion
    pareto.png/svg     weighted score vs decode speed (bubble = VRAM)
    benchmarks.png/svg headline benchmark scores with 3-run whiskers
    SUMMARY.md         weighted totals, gates, vetoes, and the verdict

The JSON is the source of truth. This script only draws it; it never fills in
missing numbers. Excluded candidates (failed gate or any veto) are plotted but
never ranked.
"""
import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# Okabe-Ito, colour-blind safe.
PALETTE = ["#0072B2", "#E69F00", "#009E73", "#D55E00",
           "#CC79A7", "#56B4E9", "#F0E442", "#000000"]
GREY = "#9e9e9e"
EXCLUDED = "#bdbdbd"
HYSTERESIS = 5.0


def load(path):
    with open(path) as f:
        data = json.load(f)
    validate(data)
    return data


def validate(data):
    criteria = data.get("criteria") or []
    if not criteria:
        sys.exit("error: no criteria")
    total = sum(c.get("weight", 0) for c in criteria)
    if abs(total - 100) > 0.01:
        sys.exit(f"error: weights sum to {total}, must be 100")
    ids = [c["id"] for c in criteria]
    if len(ids) != len(set(ids)):
        sys.exit("error: duplicate criterion ids")
    candidates = data.get("candidates") or []
    if not candidates:
        sys.exit("error: no candidates")
    incumbents = [c for c in candidates if c.get("incumbent")]
    if len(incumbents) > 1:
        sys.exit("error: more than one candidate marked incumbent")
    for c in candidates:
        if not c.get("gates"):
            sys.exit(f"error: {c.get('id', '?')} has no gate results")
        if not measured(c, criteria):
            sys.exit(f"error: {c.get('id', '?')} has no measured criteria")


def excluded_reason(c):
    failed = [k for k, v in (c.get("gates") or {}).items() if not v]
    reasons = []
    if failed:
        reasons.append("gate " + ",".join(failed))
    if c.get("vetoes"):
        reasons.append("veto " + ",".join(c["vetoes"]))
    return "; ".join(reasons)


def measured(c, criteria):
    return [x for x in criteria if (c.get("scores") or {}).get(x["id"]) is not None]


def coverage(c, criteria):
    """Percentage of total weight that has an actual score."""
    return sum(x["weight"] for x in measured(c, criteria))


def weighted(c, criteria):
    """Weighted score normalized over the weight that was actually measured."""
    ms = measured(c, criteria)
    tw = sum(x["weight"] for x in ms)
    if not tw:
        return 0.0
    return sum(c["scores"][x["id"]] / 10.0 * x["weight"] for x in ms) / tw * 100


def short(label, n=34):
    return label if len(label) <= n else label[: n - 1] + "…"


# ---------------------------------------------------------------- figures

def fig_dumbbell(data, outdir):
    criteria = data["criteria"]
    candidates = data["candidates"]
    incumbent = next((c for c in candidates if c.get("incumbent")), None)
    challengers = [c for c in candidates if c is not incumbent]
    if not challengers:
        return None

    cols = 1 if len(challengers) == 1 else 2
    rows = (len(challengers) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(7.2 * cols, 1.0 + 0.55 * len(criteria) * rows),
                             squeeze=False)
    ordered = sorted(criteria, key=lambda x: -x["weight"])
    y = list(range(len(ordered)))[::-1]

    for ax, cand in zip(axes.flat, challengers):
        for yy, crit in zip(y, ordered):
            inc = (incumbent["scores"].get(crit["id"]) if incumbent else None)
            new = cand["scores"].get(crit["id"])
            if new is None:
                ax.annotate("not measured", xy=(0.2, yy), va="center", fontsize=7.5,
                            color="#9e9e9e", style="italic")
                continue
            color = PALETTE[0] if not excluded_reason(cand) else EXCLUDED
            if inc is not None:
                ax.plot([inc, new], [yy, yy], color=GREY, lw=2, zorder=1)
                ax.scatter([inc], [yy], s=55, color=GREY, zorder=2,
                           edgecolor="white", linewidth=0.8)
            ax.scatter([new], [yy], s=70, color=color, zorder=3,
                       edgecolor="white", linewidth=0.8)
            if inc is not None:
                delta = (new - inc) / 10.0 * crit["weight"]
                color = "#2e7d32" if delta > 0 else ("#c62828" if delta < 0 else "#616161")
                if max(inc, new) > 9.4:
                    ax.annotate(f"{delta:+.1f} pts", xy=(min(inc, new) - 0.15, yy),
                                va="center", ha="right", fontsize=7.5, color=color)
                else:
                    ax.annotate(f"{delta:+.1f} pts", xy=(max(inc, new) + 0.15, yy),
                                va="center", ha="left", fontsize=7.5, color=color)
        ax.set_yticks(y)
        ax.set_yticklabels([f'{c["label"]}  ({c["weight"]}%)' for c in ordered], fontsize=8)
        ax.set_xlim(0, 10.6)
        ax.set_ylim(-0.7, len(ordered) - 0.3)
        ax.set_xticks(range(0, 11, 2))
        ax.set_xlabel("score (0–10)", fontsize=9)
        title = short(cand["label"], 46)
        reason = excluded_reason(cand)
        if reason:
            title += f"  [excluded: {reason}]"
        ax.set_title(title, fontsize=9.5, loc="left")
        ax.grid(axis="x", color="#e0e0e0", lw=0.6)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.tick_params(axis="y", length=0)

    for ax in list(axes.flat)[len(challengers):]:
        ax.set_visible(False)

    handles = [Line2D([], [], marker="o", ls="", color=GREY, label="incumbent", markersize=7),
               Line2D([], [], marker="o", ls="", color=PALETTE[0], label="challenger", markersize=7)]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("Candidate vs incumbent, by criterion", fontsize=12, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    return save(fig, outdir, "dumbbell")


def fig_pareto(data, outdir):
    criteria = data["criteria"]
    pts = [c for c in data["candidates"]
           if (c.get("metrics") or {}).get("decode_tps_8k") is not None]
    if not pts:
        return None

    xs = [c["metrics"]["decode_tps_8k"] for c in pts]
    ys = [weighted(c, criteria) for c in pts]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    xpad = max(2.0, (xmax - xmin) * 0.14)
    ypad = max(1.0, (ymax - ymin) * 0.14)

    fig, ax = plt.subplots(figsize=(7.6, 4.8))
    ax.set_xlim(xmin - xpad, xmax + xpad)
    ax.set_ylim(ymin - ypad, ymax + ypad)
    xr = (xmax + xpad) - (xmin - xpad)

    for i, c in enumerate(pts):
        x = c["metrics"]["decode_tps_8k"]
        y = weighted(c, criteria)
        excluded = bool(excluded_reason(c))
        vram = (c.get("metrics") or {}).get("vram_mib") or 8000
        if excluded:
            color, marker = EXCLUDED, "x"
        elif c.get("incumbent"):
            color, marker = GREY, "*"
        else:
            color, marker = PALETTE[i % len(PALETTE)], "o"
        ax.scatter(x, y, s=max(70, vram / 38), color=color,
                   alpha=0.9, edgecolor="white", linewidth=1.2,
                   marker=marker, zorder=3)
        near_right = (xmax + xpad - x) < 0.30 * xr
        ax.annotate(short(c["label"], 38), (x, y), textcoords="offset points",
                    xytext=(-10, 0) if near_right else (10, 7),
                    ha="right" if near_right else "left",
                    va="center" if near_right else "baseline", fontsize=8,
                    bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))

    notable = [(x, weighted(c, criteria)) for c, x in zip(pts, xs) if not excluded_reason(c)]
    if notable:
        best = -1.0
        frontier = []
        for x, y in sorted(notable, key=lambda p: -p[0]):
            if y > best:
                frontier.append((x, y))
                best = y
        if len(frontier) > 1:
            frontier.sort()
            ax.plot([p[0] for p in frontier], [p[1] for p in frontier],
                    ls="--", lw=1.1, color="#757575", zorder=2)

    handles = [Line2D([], [], marker="*", ls="", color=GREY, markersize=11, label="incumbent"),
               Line2D([], [], marker="o", ls="", color=PALETTE[0], markersize=7, label="candidate"),
               Line2D([], [], marker="x", ls="", color=EXCLUDED, markersize=7, label="excluded"),
               Line2D([], [], ls="--", color="#757575", lw=1.1, label="nondominated front")]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=8,
               bbox_to_anchor=(0.5, -0.02))
    ax.set_xlabel("decode tok/s at 8K", fontsize=9)
    ax.set_ylabel("weighted score (0–100)", fontsize=9)
    ax.set_title("Quality vs speed  (bubble area = VRAM)", fontsize=11, loc="left")
    ax.grid(color="#e0e0e0", lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return save(fig, outdir, "pareto")


def fig_benchmarks(data, outdir):
    names = []
    for c in data["candidates"]:
        for b in c.get("bench") or []:
            if b["name"] not in names:
                names.append(b["name"])
    if not names:
        return None
    cands = [c for c in data["candidates"]]
    n = len(cands)
    width = 0.8 / n
    fig, ax = plt.subplots(figsize=(max(7.2, 1.6 * len(names) + 3), 4.8))
    for i, c in enumerate(cands):
        vals = {b["name"]: b for b in (c.get("bench") or [])}
        xs, ys, err = [], [], [[], []]
        for j, name in enumerate(names):
            if name not in vals:
                continue
            b = vals[name]
            xs.append(j + (i - (n - 1) / 2) * width)
            ys.append(b["score"])
            lo = b.get("lo", b["score"])
            hi = b.get("hi", b["score"])
            err[0].append(max(0.0, b["score"] - lo))
            err[1].append(max(0.0, hi - b["score"]))
        ax.bar(xs, ys, width=width * 0.92, color=PALETTE[i % len(PALETTE)],
               label=short(c["label"], 30), alpha=0.9,
               hatch="//" if excluded_reason(c) else None,
               edgecolor="white", linewidth=0.5)
        if any(err[0]) or any(err[1]):
            ax.errorbar(xs, ys, yerr=err, fmt="none", ecolor="#424242",
                        elinewidth=1, capsize=2.5, zorder=4)
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(names, fontsize=8.5, rotation=20, ha="right")
    ax.set_ylim(0, 105)
    ax.set_ylabel("score (0–100, normalized)", fontsize=9)
    ax.set_title("Headline benchmarks  (whiskers = 3-run range)", fontsize=11, loc="left")
    ax.grid(axis="y", color="#e0e0e0", lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=8, ncol=min(n, 2))
    fig.tight_layout()
    return save(fig, outdir, "benchmarks")


def save(fig, outdir, stem):
    outdir.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(outdir / f"{stem}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)
    return outdir / f"{stem}.png"


# ---------------------------------------------------------------- summary

def verdict(data, criteria):
    inc = next((c for c in data["candidates"] if c.get("incumbent")), None)
    total_weight = sum(x["weight"] for x in criteria)
    lines = ["# Election summary", "",
             f"**Election:** `{data.get('election', '?')}`  ",
             f"**Role:** `{data.get('role', '?')}`  ",
             f"**Date:** {data.get('date', '?')}  ",
             f"**Protocol:** {data.get('protocol', {})}", "",
             "| Candidate | Weighted | Coverage | Gates | Vetoes | Status |",
             "|---|---:|---:|---|---|---|"]
    ranked = []
    partial = False
    for c in data["candidates"]:
        reason = excluded_reason(c)
        w = weighted(c, criteria)
        cov = coverage(c, criteria)
        if cov < total_weight:
            partial = True
        passed = sum(1 for v in (c.get("gates") or {}).values() if v)
        gates_total = len(c.get("gates") or {}) or 0
        gates = f"{passed}/{gates_total}"
        vetoes = ", ".join(c.get("vetoes") or []) or "—"
        status = f"EXCLUDED ({reason})" if reason else "ranked"
        lines.append(f"| {c['label']} | {w:.1f} | {cov:.0f}% | {gates} | {vetoes} | {status} |")
        if not reason:
            ranked.append((w, c))
    lines.append("")
    if partial:
        lines.append("**Partial scorecard:** the weighted totals are normalized over "
                     "the weight that was measured. Unmeasured criteria are not guessed; "
                     "treat the ranking as provisional until coverage reaches 100%.")
        lines.append("")
    ranked.sort(key=lambda t: -t[0])
    if inc and ranked:
        inc_w = weighted(inc, criteria)
        inc_cov = coverage(inc, criteria)
        lines.append(f"Incumbent **{inc['label']}** scores **{inc_w:.1f}** "
                     f"(coverage {inc_cov:.0f}%).")
        lines.append("")
        for w, c in ranked:
            if c is inc:
                continue
            margin = w - inc_w
            cov = coverage(c, criteria)
            if cov < total_weight or inc_cov < total_weight:
                d = f"**PROVISIONAL** — {margin:+.1f}, incomplete coverage; not an election result."
            elif margin >= HYSTERESIS:
                d = f"**ELECT** — {margin:+.1f}, clears the 5-point hysteresis bar."
            elif margin > 0:
                d = f"**HOLD** — {margin:+.1f}, ahead but inside the 5-point bar."
            else:
                d = f"**HOLD** — {margin:+.1f}, does not beat the incumbent."
            lines.append(f"- {c['label']}: {d}")
    lines.append("")
    lines.append("Vetoes and gates are binding; a high weighted score never overrides them.")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("election", help="election JSON")
    ap.add_argument("--out", default="charts", help="output directory (default: charts)")
    args = ap.parse_args()

    data = load(args.election)
    outdir = Path(args.out)
    criteria = data["criteria"]

    made = []
    for fn in (fig_dumbbell, fig_pareto, fig_benchmarks):
        p = fn(data, outdir)
        if p:
            made.append(p)
    (outdir / "SUMMARY.md").write_text(verdict(data, criteria))
    made.append(outdir / "SUMMARY.md")

    print(verdict(data, criteria))
    print("wrote:")
    for p in made:
        print(f"  {p}")


if __name__ == "__main__":
    main()
