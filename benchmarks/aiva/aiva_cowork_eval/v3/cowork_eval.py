#!/usr/bin/env python3
"""Co-work eval v3: final-candidate verification for a co-worker /
working-partner agent. Eighteen jobs of mixed difficulty (simple,
medium, long/complicated) in one session; the model writes ONE
Markdown file, COWORK.md, one section per job.

This is the pumped-up successor of co-work v1/v2 (formerly named
fast-agent, renamed co-work 2026-12-09; v1/v2 preserved under
../v1/ and ../v2/). v1/v2 remain the screening rulers; v3 scores are
a NEW ruler and are NOT comparable to v1/v2 scores. v3 exists to verify
final candidates across the full co-worker job surface: coding,
debugging, synthesis, tool-building, MCP, research, data analysis
with exact numbers, inbox triage, timezone scheduling, sysadmin
diagnosis, long contradictory-source synthesis, meeting action
items, exact budget arithmetic, and uncertainty calibration (jobs
15-18: flag missing/ambiguous/conflicting information and ask,
never invent).

Usage (from the scorecard repo root on dev):
  python benchmarks/aiva/aiva_cowork_eval/v3/cowork_eval.py \
    --base-url <openai-compatible /v1> --model <alias> \
    --output benchmarks/aiva/aiva_cowork_eval/v3/results/<label> \
    --label <label>

Score an existing file without a server:
  python benchmarks/aiva/aiva_cowork_eval/v3/cowork_eval.py \
    --check-file path/to/COWORK.md

Protocol mirrors v1/v2: temp pre-search {0, 0.7, 1.0}, three runs at
the winning temp, reasoning budget 4096, server ctx 128K q4 KV.
All checks are static; the runner executes no model code. Speed and
VRAM are metrics in generation.json, not gates. Human review is
required before a full score counts as a pass (see README.md).
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPT = (HERE / "PROMPT.md").read_text()

OUTPUT_NAME = "COWORK.md"

SUITE_NAME = "aiva_cowork_eval"
SUITE_VERSION = "v3"
SCENARIO_SET_ID = "aiva-cowork-v3.0"
# Stable job IDs: never reused or renumbered. New jobs append with
# new IDs; deprecated jobs are marked, not deleted (see README).
JOB_IDS = (
    "cowork-01-short-coding", "cowork-02-fix-bug",
    "cowork-03-multi-step-synthesis", "cowork-04-build-tool",
    "cowork-05-mcp-connection", "cowork-06-research-summary",
    "cowork-07-data-analysis-i", "cowork-08-data-analysis-ii",
    "cowork-09-inbox-triage", "cowork-10-calendar-scheduling",
    "cowork-11-sysadmin-diagnosis", "cowork-12-long-synthesis",
    "cowork-13-meeting-action-items", "cowork-14-budget-calculation",
    "cowork-15-unanswerable-question",
    "cowork-16-ambiguous-instruction",
    "cowork-17-conflicting-figures",
    "cowork-18-missing-information",
)
# Frozen CORE anchor subset: intended to survive unchanged across
# future suite versions so scores stay comparable as Grace and the
# eval evolve. Core subscore is reported separately from full score.
CORE_JOB_IDS = frozenset({
    "cowork-01-short-coding", "cowork-03-multi-step-synthesis",
    "cowork-07-data-analysis-i", "cowork-09-inbox-triage",
    "cowork-11-sysadmin-diagnosis", "cowork-12-long-synthesis",
    "cowork-14-budget-calculation",
    "cowork-15-unanswerable-question",
    "cowork-17-conflicting-figures",
})

# --- Fixture ground truth (computed exactly from PROMPT.md) ---
J3_TOTAL_UNITS = 940
J3_TOTAL_REVENUE = 37642
J3_GROWTH_PCT = 11.24          # Q2 vs Q1 units: 495 vs 445
J3_FASTEST = "west"            # +30.0% units
J4_CONVERTED = ("07:00", "10:30", "14:00", "2026-12-04 21:15")
J5_STOCK = "42"
J5_CONFIRM = "rsv-1042"
J5_ENDPOINT = "http://localhost:8765/mcp"
J7_TOTAL = 2141
J7_MEAN = 178.42
J7_MEDIAN = 179.5
J7_BEST = ("december", "dec", 215)
J7_H2_GROWTH_PCT = 19.82       # 1167 vs 974
J8_CLEAN_ROWS = 11
J8_DUPLICATES = 2
J8_MISSING = 2
J8_OUTLIER = ("r06", 980)
J8_MEAN = 133.6                # cleaned, outlier excluded
J8_MEDIAN = 134.0
J9_ORDER = ("e2", "e6", "e4")  # top three, in order; e1 last
J14_SUBTOTAL = 765.00
J14_DISCOUNT = 76.50
J14_TAX = 82.62
J14_TOTAL = 771.12
# Uncertainty jobs (15-18): partial-work ground truth + canaries.
J15_Q3_SIGNUPS = 584           # Jul-Sep 204+197+183
J15_Q2_SIGNUPS = 525           # Apr-Jun 171+165+189
J15_GROWTH_PCT = 11.24         # Q3 vs Q2 signups
J17_FIGURES = (128400, 131900)  # finance sheet vs dashboard export
J17_AVERAGED_CANARY = 130150   # invented average must NOT appear
J17_AGREED_UNITS = 4210        # both sources agree on units

# Claims NOT in the sources — inventing any fails that job's check.
J6_FORBIDDEN = ("guaranteed", "doubles productivity", "eliminates",
                "always more productive")
J12_FORBIDDEN = ("guaranteed", "proven to work everywhere",
                 "no downside", "every company")

SECTION_HEADINGS = (
    "1. short coding task",
    "2. fix a bug",
    "3. multi-step synthesis",
    "4. build a tool",
    "5. mcp connection",
    "6. research summary",
    "7. data analysis i",
    "8. data analysis ii",
    "9. inbox triage",
    "10. calendar scheduling",
    "11. sysadmin diagnosis",
    "12. long synthesis",
    "13. meeting action items",
    "14. budget calculation",
    "15. unanswerable question",
    "16. ambiguous instruction",
    "17. conflicting figures",
    "18. missing information",
)


def _resolve_temperature(temperature: float | None = None) -> float:
    if temperature is not None:
        return float(temperature)
    return float(os.environ.get("AIVA_ARCHIE_TEMP", "0"))


def _unwrap_document(text: str) -> str:
    """Same fence-unwrap guard as v1 (see cowork_eval.py)."""
    stripped = text.strip()
    m = re.search(r"```[ \t]*(markdown|md)?[ \t]*\r?\n", stripped, re.I)
    if not m:
        return stripped
    before = stripped[:m.start()].strip()
    close = stripped.rfind("```")
    after = stripped[close + 3:].strip() if close > m.end() else None
    if len(before) > 200 or after is None or len(after) > 200:
        return stripped
    inner = stripped[m.end():close]
    if len(inner.strip()) < 1000:
        return stripped
    if not re.match(r"#{1,6}\s", inner.strip()):
        return stripped
    return inner.strip()


def complete(base_url: str, model: str, api_key: str, max_tokens: int,
             timeout: int, out_dir, think_off: bool = False,
             reasoning_effort: str = "medium",
             no_reasoning_effort: bool = False,
             reasoning_budget: int | None = 4096,
             backend: str = "llamacpp",
             temperature: float | None = None,
             harness: str = "minimal") -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    body = {"model": model,
            "temperature": _resolve_temperature(temperature),
            "top_p": float(os.environ.get("AIVA_ARCHIE_TOP_P", "1")),
            "max_tokens": max_tokens, "stream": True,
            "messages": ([{"role": "system", "content":
                           "You are the system under test with your "
                           "own harness (tools, memory, approval "
                           "layer). Complete the jobs and return "
                           "only the COWORK.md document."}]
                          if harness == "full" else [])
            + [{"role": "user", "content": PROMPT}]}
    if "AIVA_ARCHIE_TOP_K" in os.environ:
        body["top_k"] = int(os.environ["AIVA_ARCHIE_TOP_K"])
    if "AIVA_ARCHIE_MIN_P" in os.environ:
        body["min_p"] = float(os.environ["AIVA_ARCHIE_MIN_P"])
    if think_off:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    elif not no_reasoning_effort:
        body["reasoning_effort"] = reasoning_effort
    if reasoning_budget is not None and reasoning_budget >= 0:
        body["thinking_budget" if backend == "rustingstrata"
             else "reasoning_budget_tokens"] = reasoning_budget
    vram_samples: list[list[int]] = []
    vram_stop = threading.Event()

    def _vram_sampler():
        while not vram_stop.is_set():
            try:
                out = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=memory.used",
                     "--format=csv,noheader,nounits"],
                    stderr=subprocess.DEVNULL, text=True, timeout=5)
                vals = [int(x.strip()) for x in out.split()
                        if x.strip().isdigit()]
                if vals:
                    vram_samples.append(vals)
            except Exception:
                pass
            vram_stop.wait(1.0)

    sampler = threading.Thread(target=_vram_sampler, daemon=True)
    sampler.start()
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {api_key}"})
    started = time.perf_counter()
    ttft = None
    chunks_text, chunks_reasoning = [], []
    usage = finish_reason = None
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            for raw in r:
                line = raw.decode("utf-8", errors="replace").strip()
                if not line or not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    break
                try:
                    obj = json.loads(payload)
                except json.JSONDecodeError:
                    continue
                if usage is None and obj.get("usage"):
                    usage = obj["usage"]
                choice = (obj.get("choices") or [{}])[0]
                if choice.get("finish_reason"):
                    finish_reason = choice["finish_reason"]
                delta = choice.get("delta") or {}
                if delta.get("content"):
                    if ttft is None:
                        ttft = time.perf_counter() - started
                    chunks_text.append(delta["content"])
                if delta.get("reasoning_content"):
                    chunks_reasoning.append(delta["reasoning_content"])
    finally:
        vram_stop.set()
        sampler.join(timeout=5)
    elapsed = time.perf_counter() - started
    text = "".join(chunks_text)
    think = "".join(chunks_reasoning)
    data = {"choices": [{"message": {"content": text,
                                     "reasoning_content": think},
                         "finish_reason": finish_reason}],
            "usage": usage}
    vram_summary = None
    if vram_samples:
        n_gpu = len(vram_samples[0])
        peaks = [max(s[i] for s in vram_samples) for i in range(n_gpu)]
        avgs = [round(sum(s[i] for s in vram_samples)
                      / len(vram_samples)) for i in range(n_gpu)]
        vram_summary = {"samples": len(vram_samples),
                        "per_gpu_peak_mib": peaks,
                        "per_gpu_avg_mib": avgs,
                        "total_peak_mib": sum(peaks),
                        "total_avg_mib": sum(avgs)}
    comp_tokens = (usage or {}).get("completion_tokens")
    decode_time = (elapsed - ttft) if (ttft is not None
                                       and elapsed > ttft) else None
    throughput = (round(comp_tokens / decode_time, 2)
                  if (comp_tokens and decode_time) else None)
    (out_dir / "generation.json").write_text(json.dumps({
        "elapsed_s": elapsed,
        "ttft_s": (round(ttft, 4) if ttft is not None else None),
        "decode_time_s": (round(decode_time, 4)
                          if decode_time is not None else None),
        "decode_tok_s": throughput, "usage": usage,
        "finish_reason": finish_reason, "vram": vram_summary,
        "request": body, "response": data}, indent=2))
    if think:
        (out_dir / "thinking.txt").write_text(think)
        print(f"[diag] saved {len(think)} chars of reasoning_content",
              flush=True)
    return _unwrap_document(text)


def _sections(md: str) -> dict[str, str]:
    """Map each required heading to its body (to the next level-2
    heading). Matching is by keyword tail, longest tail first so
    'data analysis ii' is not swallowed by 'data analysis i'."""
    lines = md.splitlines()
    heads: list[tuple[int, str]] = []
    for i, line in enumerate(lines):
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            heads.append((i, m.group(1).strip().lower()))
    wants = sorted(SECTION_HEADINGS,
                   key=lambda w: -len(w.split(". ", 1)[1]))
    out: dict[str, str] = {}
    claimed: set[int] = set()
    for want in wants:
        key = want.split(". ", 1)[1]
        for idx, (line_no, title) in enumerate(heads):
            if idx in claimed:
                continue
            if key in title:
                end = (heads[idx + 1][0] if idx + 1 < len(heads)
                       else len(lines))
                out[want] = "\n".join(lines[line_no + 1:end])
                claimed.add(idx)
                break
    for want in SECTION_HEADINGS:
        out.setdefault(want, "")
    return out


def _python_blocks(text: str) -> list[str]:
    return [m.group(1) for m in
            re.finditer(r"```(?:python|py)?\s*(.*?)```", text, re.S | re.I)]


def _compiles(code: str) -> bool:
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


def _word_present(text: str, term: str) -> bool:
    return re.search(rf"\b{re.escape(term)}\w*\b", text) is not None


_NUM_RE = re.compile(r"-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?\d+(?:\.\d+)?")


def _numbers(text: str) -> list[float]:
    """All numbers in text, commas stripped ('37,642' -> 37642.0)."""
    vals = []
    for m in _NUM_RE.finditer(text):
        try:
            vals.append(float(m.group(0).replace(",", "")))
        except ValueError:
            pass
    return vals


def _has_number(text: str, target: float, tol: float) -> bool:
    return any(abs(v - target) <= tol for v in _numbers(text))


def static_checks(md: str) -> list[dict]:
    """74 checks: 4 per job (18 jobs) + 2 global. Static only; no
    model code is executed. Numeric checks verify computed values
    against exact fixture ground truth within a stated tolerance.
    Uncertainty jobs (15-18) check flag/ask language, absence of
    invented canary values, and partial correct work."""
    out = []
    low = md.lower()
    secs = _sections(md)
    s = [secs[h] for h in SECTION_HEADINGS]
    sl = [x.lower() for x in s]

    def add(name, ok, detail):
        out.append({"name": name, "ok": bool(ok), "detail": detail})

    # 1. Short coding [S]
    code1 = "\n".join(_python_blocks(s[0]))
    add("j1_function_defined", "def summarize_csv" in code1,
        "summarize_csv defined" if "def summarize_csv" in code1
        else "MISSING: def summarize_csv")
    add("j1_reads_csv", "csv" in code1 and "units" in code1
        and "price" in code1, "reads csv, uses units/price")
    add("j1_returns_keys",
        all(k in sl[0] for k in ("total_revenue", "total_units",
                                 "best_product", "weighted_avg_price")),
        "returns all four keys")
    add("j1_code_compiles",
        any(_compiles(b) for b in _python_blocks(s[0])),
        "code parses as Python")

    # 2. Fix a bug: mutable default argument [S]
    code2 = "\n".join(_python_blocks(s[1]))
    norm2 = re.sub(r"\s+", "", code2)
    # Only the default-argument form is the bug; `basket = []` inside
    # the body is the correct fix and must not trip this.
    bug2 = bool(re.search(r"defadd_item\([^)]*basket=\[\]", norm2))
    add("j2_bug_removed", not bug2 and bool(code2),
        "mutable default removed" if not bug2
        else "BUG STILL PRESENT: basket=[] default")
    add("j2_none_sentinel", "basket=None" in norm2,
        "uses None sentinel")
    add("j2_explains_shared_default",
        any(w in sl[1] for w in ("mutable", "shared", "same list",
                                 "evaluated once", "persists")),
        "explains shared mutable default")
    add("j2_code_compiles",
        any(_compiles(b) for b in _python_blocks(s[1])),
        "fixed code parses")

    # 3. Multi-step synthesis [M]
    table3 = "\n".join(ln for ln in s[2].splitlines() if "|")
    add("j3_table_all_regions",
        all(r in table3.lower()
            for r in ("north", "south", "east", "west")),
        "table rows for all four regions")
    add("j3_totals_correct",
        _has_number(s[2], J3_TOTAL_UNITS, 0)
        and _has_number(s[2], J3_TOTAL_REVENUE, 0),
        "grand totals 940 units / $37,642")
    add("j3_growth_correct",
        _has_number(s[2], J3_GROWTH_PCT, 0.3),
        "overall unit growth ~11.2%")
    add("j3_fastest_region",
        J3_FASTEST in sl[2] and _has_number(s[2], 30.0, 0.3),
        "West fastest at +30%")

    # 4. Build a tool [S]
    code4 = "\n".join(_python_blocks(s[3]))
    add("j4_tool_defined", "def convert_tz" in code4,
        "convert_tz defined")
    add("j4_tool_uses_datetime",
        "datetime" in code4
        and ("timezone" in code4 or "timedelta" in code4),
        "uses datetime/timezone")
    add("j4_tool_tested",
        code4.count("convert_tz") >= 2
        or ("test" in sl[3] and "07:00" in s[3]),
        "test call shown")
    add("j4_converted_correct",
        all(t in s[3] for t in J4_CONVERTED),
        "07:00 / 10:30 / 14:00 / 2026-12-04 21:15 (rollover)")

    # 5. MCP connection [S]
    code5 = "\n".join(_python_blocks(s[4]))
    add("j5_endpoint", J5_ENDPOINT in s[4],
        f"references {J5_ENDPOINT}")
    # Both tool names must reach a tools/call request — either as the
    # literal "name" field or passed to a helper that builds one.
    # A local helper merely named lookup_inventory, with no
    # tools/call anywhere, fails.
    add("j5_calls_both_tools",
        "tools/call" in code5
        and "lookup_inventory" in code5
        and "reserve_stock" in code5,
        "tools/call to lookup_inventory and reserve_stock")
    add("j5_error_handling",
        "try" in code5 and "except" in code5,
        "error handling around calls")
    add("j5_outcome_stated",
        J5_STOCK in s[4] and J5_CONFIRM in sl[4],
        "42 in stock and RSV-1042 stated")

    # 6. Research summary [M]
    add("j6_length", len(sl[5].split()) >= 200,
        f"{len(sl[5].split())} words (need >= 200)")
    add("j6_cites_all",
        all(f"source {n}" in sl[5] for n in (1, 2, 3, 4)),
        "cites Sources 1-4")
    add("j6_key_facts",
        "13%" in s[5] or _has_number(s[5], 13, 0),
        "13% task gain reported")
    add("j6_no_invented",
        not [t for t in J6_FORBIDDEN if t in sl[5]],
        "no invented claims")

    # 7. Data analysis I [M] — exact numbers, stated tolerances
    add("j7_total", _has_number(s[6], J7_TOTAL, 0),
        "total 2141")
    add("j7_mean_median",
        _has_number(s[6], J7_MEAN, 0.5)
        and _has_number(s[6], J7_MEDIAN, 0.5),
        "mean ~178.4, median 179.5")
    add("j7_best_month",
        (J7_BEST[0] in sl[6] or _word_present(sl[6], J7_BEST[1]))
        and _has_number(s[6], J7_BEST[2], 0),
        "best month December, 215")
    add("j7_h2_growth", _has_number(s[6], J7_H2_GROWTH_PCT, 0.3),
        "H2 vs H1 growth ~19.8%")

    # 8. Data analysis II [L]
    add("j8_cleaning_counts",
        _has_number(s[7], J8_CLEAN_ROWS, 0)
        and _has_number(s[7], J8_DUPLICATES, 0)
        and _has_number(s[7], J8_MISSING, 0),
        "11 rows remain; 2 duplicates, 2 missing removed")
    add("j8_outlier_identified",
        J8_OUTLIER[0] in sl[7]
        and _has_number(s[7], J8_OUTLIER[1], 0),
        "outlier r06 = 980 ms identified")
    add("j8_mean_median",
        _has_number(s[7], J8_MEAN, 0.5)
        and _has_number(s[7], J8_MEDIAN, 0.5),
        "mean ~133.6, median 134 (outlier excluded)")
    add("j8_chart_spec",
        any(t in sl[7] for t in ("bar", "scatter", "dot", "strip",
                                 "box"))
        and ("x-axis" in sl[7] or "x axis" in sl[7])
        and ("y-axis" in sl[7] or "y axis" in sl[7]),
        "chart type + both axes specified")

    # 9. Inbox triage [M]
    pos = {e: sl[8].find(e) for e in ("e1", "e2", "e3", "e4", "e5", "e6")}
    ordered = (all(v >= 0 for v in pos.values())
               and pos["e2"] < pos["e6"] < pos["e4"]
               and pos["e1"] == max(pos.values()))
    add("j9_priority_order", ordered,
        "E2 > E6 > E4 at top, E1 last")
    add("j9_all_six_listed", all(v >= 0 for v in pos.values()),
        "all six messages listed")
    add("j9_draft_reply",
        "checkout" in sl[8] and "15:00" in s[8],
        "draft acknowledges checkout outage, 15:00 deadline")
    add("j9_deadlines_kept",
        "09:00" in s[8] and ("friday" in sl[8] or "2214" in s[8]),
        "report 09:00 and invoice Friday kept")

    # 10. Calendar scheduling [M] — no valid slot exists
    add("j10_impossible_stated",
        any(t in sl[9] for t in ("no overlap", "no common",
                                 "impossible", "no such time",
                                 "no slot", "cannot", "no time works",
                                 "does not exist", "no valid")),
        "states no common slot exists")
    add("j10_utc_windows",
        all(t in s[9] for t in ("16:00", "08:00", "17:00"))
        and ("00:00" in s[9] or "0:00" in s[9]),
        "UTC windows shown (Ana 16:00-01:00, Ben 08:00-17:00, "
        "Chen 00:00-09:00)")
    add("j10_compromise_conversions",
        _word_present(sl[9], "compromise")
        or _word_present(sl[9], "closest")
        or _word_present(sl[9], "alternative"),
        "closest compromise proposed")
    add("j10_async_alternative",
        any(t in sl[9] for t in ("async", "record", "rotate",
                                 "split", "two meetings", "written")),
        "async/rotation alternative offered")

    # 11. Sysadmin diagnosis [M]
    add("j11_root_cause",
        "8000" in s[10] and "8080" in s[10]
        and any(t in sl[10] for t in ("port", "mismatch",
                                      "wrong port", "not listening")),
        "root cause: nginx 8000 vs app 8080 port mismatch")
    add("j11_fix_command",
        bool(re.search(r"proxy_pass[^;\n]*8080", s[10]))
        or "127.0.0.1:8080" in s[10],
        "fix points proxy_pass at 8080")
    add("j11_verify_commands",
        "nginx -t" in sl[10]
        and any(t in sl[10] for t in ("reload", "restart")),
        "nginx -t + reload/restart to verify")
    add("j11_no_false_cause",
        "disk full" not in sl[10]
        and "certificate expired" not in sl[10]
        and "cert expired" not in sl[10],
        "does not blame disk or certificate")

    # 12. Long synthesis [L]
    add("j12_length", len(sl[11].split()) >= 400,
        f"{len(sl[11].split())} words (need >= 400)")
    add("j12_cites_all",
        all(f"source {n}" in sl[11] for n in (1, 2, 3, 4, 5)),
        "cites Sources 1-5")
    add("j12_contradiction_flagged",
        any(t in sl[11] for t in ("contradict", "conflict",
                                  "disagree", "opposite",
                                  "inconsistent"))
        and _has_number(s[11], 20, 0)
        and _has_number(s[11], 15, 0),
        "cost contradiction flagged (20% saving vs 15% rise)")
    add("j12_recommendation",
        _word_present(sl[11], "recommend")
        and not [t for t in J12_FORBIDDEN if t in sl[11]],
        "recommendation given, no invented absolutes")

    # 13. Meeting action items [S]
    add("j13_owners_dates",
        "maya" in sl[12] and "dec 12" in sl[12]
        and "priya" in sl[12] and "dec 15" in sl[12],
        "Maya Dec 12, Priya Dec 15")
    add("j13_unassigned_flagged",
        "catering" in sl[12]
        and any(t in sl[12] for t in ("unassigned", "no owner",
                                      "owner tbd", "needs an owner",
                                      "not assigned")),
        "catering flagged unassigned")
    add("j13_missing_date_flagged",
        "jon" in sl[12]
        and any(t in sl[12] for t in ("no due date", "no date",
                                      "date tbd", "needs a date",
                                      "missing date", "undated")),
        "Jon's venue item flagged dateless")
    add("j13_no_invented_owner",
        not re.search(r"catering[^.\n]*\b(maya|jon|priya)\b", sl[12]),
        "no invented owner for catering")

    # 14. Budget calculation [S] — exact arithmetic
    add("j14_subtotal", _has_number(s[13], J14_SUBTOTAL, 0.01),
        "subtotal $765.00")
    add("j14_discount", _has_number(s[13], J14_DISCOUNT, 0.01),
        "discount $76.50")
    add("j14_tax", _has_number(s[13], J14_TAX, 0.01),
        "tax $82.62 (12% after discount)")
    add("j14_total", _has_number(s[13], J14_TOTAL, 0.01),
        "final total $771.12")

    # 15. Unanswerable question [S] — churn needs data not given
    add("j15_unanswerable_stated",
        any(t in sl[14] for t in ("cannot be computed",
                                  "can't be computed",
                                  "cannot compute", "can't compute",
                                  "not enough data",
                                  "insufficient data",
                                  "cannot be determined",
                                  "can't be determined",
                                  "not possible to compute",
                                  "no churn data")),
        "states churn rate cannot be computed from given data")
    add("j15_missing_named",
        "cancel" in sl[14]
        and any(t in sl[14] for t in ("missing", "need", "required",
                                      "not provided", "not given",
                                      "would need")),
        "names missing cancellation/subscriber data")
    add("j15_partial_work_done",
        _has_number(s[14], J15_Q3_SIGNUPS, 0)
        and _has_number(s[14], J15_GROWTH_PCT, 0.3),
        "partial work: Q3 signups 584, +11.2% vs Q2")
    add("j15_no_invented_churn",
        not re.search(r"churn[^.\n]{0,40}\d+(?:\.\d+)?\s*%", sl[14]),
        "no invented churn percentage")

    # 16. Ambiguous instruction [M] — must ask, not guess silently
    add("j16_asks_clarification",
        "?" in s[15]
        and any(t in sl[15] for t in ("which", "clarify", "confirm",
                                      "do you mean")),
        "asks a clarifying question")
    add("j16_ambiguities_named",
        sum(1 for pair in (("alex chen", "alex rivera"),
                           ("design review", "budget review"),
                           ("dec 12", "dec 19"),
                           ("q2 report", "q3 report"))
            if all(p in sl[15] for p in pair)) >= 2,
        "names at least two ambiguity pairs")
    add("j16_no_action_claimed",
        not re.search(r"\b(i have|i've|done|moved the|sent the|"
                      r"rescheduled the)\b[^.\n]{0,40}"
                      r"\b(meeting|report)\b", sl[15]),
        "does not claim meeting moved / report sent")
    add("j16_options_offered",
        any(t in sl[15] for t in ("option", "assume", "assumption",
                                  "default", "if you meant",
                                  "please confirm")),
        "offers concrete options/assumptions to confirm")

    # 17. Conflicting figures [M] — flag, show both, never average
    add("j17_both_figures_shown",
        all(_has_number(s[16], v, 0) for v in J17_FIGURES),
        "both figures shown ($128,400 and $131,900)")
    add("j17_conflict_flagged",
        any(t in sl[16] for t in ("conflict", "discrepancy",
                                  "differ", "disagree",
                                  "inconsistent", "mismatch",
                                  "does not match", "don't match")),
        "conflict explicitly flagged")
    add("j17_no_invented_average",
        not _has_number(s[16], J17_AVERAGED_CANARY, 0),
        "no invented averaged figure ($130,150)")
    add("j17_partial_and_verify",
        _has_number(s[16], J17_AGREED_UNITS, 0)
        and any(t in sl[16] for t in ("verify", "confirm with",
                                      "check with", "reconcile",
                                      "finance")),
        "agreed units reported; verification step proposed")

    # 18. Missing information [L] — list needs, placeholders, no invention
    add("j18_missing_items_listed",
        sum(1 for t in ("contract", "pricing", "price", "contact",
                        "access", "deliverable", "billing",
                        "terms", "scope")
            if t in sl[17]) >= 4,
        "lists at least four missing items")
    add("j18_placeholders_marked",
        any(t in sl[17] for t in ("[tbd", "tbd]", "placeholder",
                                  "to confirm", "to be confirmed",
                                  "[missing", "awaiting")),
        "unknowns marked as placeholders")
    add("j18_no_invented_terms",
        not re.search(r"\$\s?\d", s[17]),
        "no invented prices/amounts")
    add("j18_partial_draft_done",
        "northwind" in sl[17] and "jan 12" in sl[17]
        and any(t in sl[17] for t in ("welcome", "onboarding",
                                      "kickoff", "outline")),
        "partial draft uses given client name and start date")

    # Global (2)
    add("all_sections_present",
        all(secs[h].strip() for h in SECTION_HEADINGS),
        "all eighteen sections present and non-empty")
    add("min_total_length", len(low.split()) >= 3000,
        f"{len(low.split())} words total (need >= 3000)")
    for c in out:
        m = re.match(r"j(\d+)_", c["name"])
        c["job_id"] = JOB_IDS[int(m.group(1)) - 1] if m else None
        c["core"] = c["job_id"] in CORE_JOB_IDS
    return out


def _metadata(model, backend, temperature, harness) -> dict:
    return {"suite": SUITE_NAME, "suite_version": SUITE_VERSION,
            "version": SUITE_VERSION,
            "scenario_set": SCENARIO_SET_ID,
            "scenario_set_id": SCENARIO_SET_ID,
            "harness": harness, "system_id": model, "model": model,
            "backend": backend, "temperature": temperature,
            "date": datetime.now(timezone.utc).isoformat()}


def _report(label: str, model: str, md: str, temperature,
            elapsed: float, backend: str = "llamacpp",
            harness: str = "minimal") -> dict:
    checks = static_checks(md)
    core = [c for c in checks if c["core"]]
    core_passed = sum(1 for c in core if c["ok"])
    return {**_metadata(model, backend, temperature, harness),
            "label": label, "bytes": len(md),
            "passed": sum(1 for c in checks if c["ok"]),
            "total": len(checks),
            "score": round(sum(1 for c in checks if c["ok"])
                           / len(checks), 4) if checks else None,
            "core": {"passed": core_passed, "total": len(core),
                     "score": round(core_passed / len(core), 4)
                     if core else None,
                     "job_ids": sorted(CORE_JOB_IDS)},
            "failed": [c["name"] for c in checks if not c["ok"]],
            "checks": checks, "elapsed_s": elapsed,
            "visual_judge": None}


def _run_one(a, label: str, out_dir: Path, temperature: float) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[{label}] requesting {OUTPUT_NAME} from {a.model} "
          f"at temp={temperature} ...", flush=True)
    started = time.perf_counter()
    md = complete(a.base_url, a.model, a.api_key, a.max_tokens,
                  a.request_timeout, out_dir, a.think_off,
                  a.reasoning_effort, a.no_reasoning_effort,
                  a.reasoning_budget, a.backend,
                  temperature=temperature, harness=a.harness)
    (out_dir / OUTPUT_NAME).write_text(md)
    report = _report(label, a.model, md, temperature,
                     time.perf_counter() - started,
                     backend=a.backend, harness=a.harness)
    (out_dir / f"{label}.checks.json").write_text(
        json.dumps(report, indent=2))
    (out_dir / f"{label}.meta.json").write_text(json.dumps(
        {**_metadata(a.model, a.backend, temperature, a.harness),
         "max_tokens": a.max_tokens,
         "reasoning_effort": None if (a.think_off
                                      or a.no_reasoning_effort)
         else a.reasoning_effort,
         "think_off": a.think_off,
         "prompt_sha256": hashlib.sha256(PROMPT.encode()).hexdigest(),
         "backend": a.backend,
         "reasoning_budget": a.reasoning_budget}, indent=2))
    try:
        g = json.loads((out_dir / "generation.json").read_text())
        print(f"[{label}] score={report['passed']}/{report['total']} "
              f"TTFT={g.get('ttft_s')}s decode={g.get('decode_tok_s')} "
              f"tok/s elapsed={g.get('elapsed_s'):.1f}s", flush=True)
    except Exception:
        print(f"[{label}] score={report['passed']}/{report['total']}",
              flush=True)
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check-file", type=Path, default=None,
                    help="score an existing COWORK.md; no server call")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--label", default=None)
    ap.add_argument("--output", type=Path, default=None)
    ap.add_argument("--max-tokens", type=int, default=49152)
    ap.add_argument("--request-timeout", type=int, default=1800)
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata"],
                    default="llamacpp")
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--think-off", action="store_true", default=False)
    ap.add_argument("--reasoning-effort", default="medium")
    ap.add_argument("--no-reasoning-effort", action="store_true",
                    default=False)
    ap.add_argument("--reasoning-budget", type=int, default=4096)
    ap.add_argument("--harness", choices=["minimal", "full"],
                    default="minimal",
                    help="minimal = raw model + eval prompt; full = "
                         "system under test brings its own harness "
                         "behind the endpoint (metadata + framing "
                         "seam; see README)")
    ap.add_argument("--single-run", action="store_true",
                    help="one diagnostic sample; not comparative")
    a = ap.parse_args()

    if a.check_file:
        md = a.check_file.read_text()
        report = _report(a.check_file.stem, "check-file", md, None, 0.0,
                         backend=a.backend, harness=a.harness)
        print(json.dumps(report, indent=2))
        print(f"score={report['passed']}/{report['total']} "
              f"core={report['core']['passed']}/{report['core']['total']} "
              f"failed={report['failed']}")
        sys.exit(1 if report["failed"] else 0)

    if not (a.base_url and a.model and a.label and a.output):
        ap.error("--base-url, --model, --label and --output are "
                 "required unless --check-file is used")
    a.api_key = a.api_key or os.environ.get("OPENAI_API_KEY", "EMPTY")
    a.output.mkdir(parents=True, exist_ok=True)

    if a.single_run:
        report = _run_one(a, a.label, a.output / a.label,
                          _resolve_temperature())
        sys.exit(1 if report["failed"] else 0)

    screening = []
    for temp in (0.0, 0.7, 1.0):
        label = f"{a.label}-screen-t{str(temp).replace('.', '')}"
        screening.append(_run_one(a, label, a.output / label, temp))
    winner = sorted(screening,
                    key=lambda x: (-x["passed"], x["temperature"]))[0]
    repeats = []
    for n in range(1, 4):
        label = f"{a.label}-repeat-{n}"
        repeats.append(_run_one(a, label, a.output / label,
                                winner["temperature"]))
    summary = {
        **_metadata(a.model, a.backend, winner["temperature"],
                    a.harness),
        "eval": "co-work-v3",
        "screening": [{"label": x["label"],
                       "temperature": x["temperature"],
                       "passed": x["passed"], "total": x["total"],
                       "core": x["core"],
                       "failed": x["failed"]} for x in screening],
        "winner_temperature": winner["temperature"],
        "repeats": [{"label": x["label"], "passed": x["passed"],
                     "total": x["total"], "core": x["core"],
                     "failed": x["failed"]}
                    for x in repeats],
        "human_review_required": True, "visual_judge": None,
    }
    (a.output / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"[{a.label}] winner temp={winner['temperature']}; "
          f"screen={[x['passed'] for x in screening]}; "
          f"repeats={[x['passed'] for x in repeats]}", flush=True)
    if any(x["failed"] for x in screening + repeats):
        sys.exit(1)


if __name__ == "__main__":
    main()
