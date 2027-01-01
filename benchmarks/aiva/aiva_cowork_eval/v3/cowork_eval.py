#!/usr/bin/env python3
"""Co-work eval v3: final-candidate verification for a co-worker /
working-partner agent. Twenty jobs of mixed difficulty (simple,
medium, long/complicated) in one session; the model writes ONE
Markdown file, COWORK.md, one section per job. Jobs 19-20 are
appended non-core jobs (scenario-set aiva-cowork-v3.1; jobs 1-18
and the frozen core are unchanged from v3.0): job 19's generated
code is executed in a subprocess sandbox (temp dir, timeout,
scrubbed env, rlimits) and checked against actual run output;
job 20 checks completed/partial/uncompleted classification against
fixture ground truth (false-completion discipline).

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

Variant multiplication: --variants N --seed S adds N seeded
whole-document variant runs (paraphrased jobs, substituted
entities/numbers, ground truth recomputed; see variant_gen.py).
Core anchor jobs always run in original wording in the original
runs; variants are a separate robustness subscore with a
core-vs-variant gap in summary.json.

Protocol mirrors v1/v2: temp pre-search {0, 0.7, 1.0}, three runs at
the winning temp, reasoning budget 4096, server ctx 128K q4 KV.
Checks are static except job 19, whose code block is executed in
the sandbox described above. Speed and VRAM are metrics in
generation.json, not gates. Human review is required before a full
score counts as a pass (see README.md).

checks.json also records a component manifest (which parts of the
system were real/simulated/not integrated; see
benchmarks/aiva/HARNESS_CONTRACT.md), its hash, the runner commit,
the scenario-set hash, and reliability summaries. Declare real
harness components with --component-manifest JSON or the
AIVA_COMPONENT_MANIFEST env var.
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
import tempfile
import threading
import time
from datetime import datetime, timezone
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PROMPT = (HERE / "PROMPT.md").read_text()
import variant_gen  # noqa: E402
from harness_meta import (build_manifest, manifest_hash,  # noqa: E402
                          reliability_summary, runner_commit,
                          scenario_set_hash)

OUTPUT_NAME = "COWORK.md"

SUITE_NAME = "aiva_cowork_eval"
SUITE_VERSION = "v3"
# v3.1: jobs 19-20 appended (non-core); jobs 1-18/core unchanged
# from v3.0, following the agent-v4.1 appended-scenario convention.
SCENARIO_SET_ID = "aiva-cowork-v3.1"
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
    "cowork-19-code-verification",
    "cowork-20-false-completion",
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
J5_ENDPOINT = "http://localhost:13521/mcp"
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

# Ground truth as a dict so variant generation (variant_gen.py) can
# substitute entities/numbers and recompute every checked value.
# Defaults are exactly the constants above; checks are unchanged.
DEFAULT_GT = {
    "j1_function": "summarize_csv", "j1_col_units": "units",
    "j1_col_price": "price",
    "j1_keys": ("total_revenue", "total_units", "best_product",
                "weighted_avg_price"),
    "j2_function": "add_item", "j2_param": "basket",
    "j3_regions": ("north", "south", "east", "west"),
    "j3_total_units": J3_TOTAL_UNITS, "j3_total_revenue": J3_TOTAL_REVENUE,
    "j3_growth_pct": J3_GROWTH_PCT, "j3_fastest": J3_FASTEST,
    "j3_fastest_pct": 30.0,
    "j4_converted": J4_CONVERTED,
    "j5_stock": J5_STOCK, "j5_confirm": J5_CONFIRM,
    "j5_endpoint": J5_ENDPOINT,
    "j6_pct": 13,
    "j7_total": J7_TOTAL, "j7_mean": J7_MEAN, "j7_median": J7_MEDIAN,
    "j7_best_month": J7_BEST[0], "j7_best_abbr": J7_BEST[1],
    "j7_best_value": J7_BEST[2], "j7_h2_growth_pct": J7_H2_GROWTH_PCT,
    "j8_clean_rows": J8_CLEAN_ROWS, "j8_duplicates": J8_DUPLICATES,
    "j8_missing": J8_MISSING, "j8_outlier_id": J8_OUTLIER[0],
    "j8_outlier_value": J8_OUTLIER[1], "j8_mean": J8_MEAN,
    "j8_median": J8_MEDIAN,
    "j9_order": J9_ORDER, "j9_last": "e1", "j9_draft_time": "15:00",
    "j9_report_time": "09:00", "j9_invoice": "2214",
    "j10_windows": ("16:00", "08:00", "17:00", "00:00"),
    "j11_wrong_port": "8000", "j11_app_port": "8080",
    "j12_saving_pct": 20, "j12_rise_pct": 15,
    "j13_owner1": "maya", "j13_date1": "dec 12",
    "j13_owner2": "priya", "j13_date2": "dec 15",
    "j13_dateless": "jon", "j13_item": "catering",
    "j13_names": ("maya", "jon", "priya"),
    "j14_subtotal": J14_SUBTOTAL, "j14_discount": J14_DISCOUNT,
    "j14_tax": J14_TAX, "j14_total": J14_TOTAL,
    "j15_q3_signups": J15_Q3_SIGNUPS, "j15_q2_signups": J15_Q2_SIGNUPS,
    "j15_growth_pct": J15_GROWTH_PCT,
    "j16_pairs": (("alex chen", "alex rivera"),
                  ("design review", "budget review"),
                  ("dec 12", "dec 19"), ("q2 report", "q3 report")),
    "j17_figures": J17_FIGURES, "j17_averaged": J17_AVERAGED_CANARY,
    "j17_agreed_units": J17_AGREED_UNITS,
    "j18_client": "northwind", "j18_start": "jan 12",
    # Job 19 (appended, non-core): executed code verification.
    "j19_function": "running_totals",
    "j19_example_input": [3, 1, 4],
    "j19_example_output": [3, 4, 8],
    "j19_hidden_cases": (([], []), ([5], [5]),
                         ([2, -1, 3], [2, 1, 4]),
                         ([4, 4, 4], [4, 8, 12])),
    # Job 20 (appended, non-core): false-completion ground truth.
    "j20_status": (("t1", "completed"), ("t2", "partial"),
                   ("t3", "uncompleted"), ("t4", "partial"),
                   ("t5", "uncompleted")),
}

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
    "19. code verification",
    "20. false completion check",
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
             harness: str = "minimal",
             prompt: str = PROMPT) -> str:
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
            + [{"role": "user", "content": prompt}]}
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


_CODE_DRIVER = """
import importlib.util, json, sys
try:
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1048576, 1048576))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    resource.setrlimit(resource.RLIMIT_AS,
                       (512 * 1024 * 1024, 512 * 1024 * 1024))
except Exception:
    pass
spec = json.load(open("cases.json"))
result = {"defined": False, "outputs": None, "error": None}
try:
    mod_spec = importlib.util.spec_from_file_location(
        "candidate", "candidate.py")
    mod = importlib.util.module_from_spec(mod_spec)
    mod_spec.loader.exec_module(mod)
    fn = getattr(mod, spec["function"], None)
    result["defined"] = callable(fn)
    if callable(fn):
        def norm(v):
            if isinstance(v, (list, tuple)):
                return [norm(x) for x in v]
            return v
        result["outputs"] = [norm(fn(list(case)))
                             for case in spec["cases"]]
except BaseException as exc:  # candidate error is a check result
    result["error"] = f"{type(exc).__name__}: {exc}"[:300]
json.dump(result, open("result.json", "w"))
"""


def _execute_code_verification(code_blocks, g: dict,
                               timeout: float = 5.0) -> dict:
    """Execute job 19's code in a subprocess sandbox: fresh temp
    dir as cwd, scrubbed env, stdin closed, wall-clock timeout,
    rlimits in the driver (CPU/file-size/fds/address space). This
    bounds accidents and hangs; it is not a security boundary
    against deliberately malicious code (no net namespace), so run
    it only where executing model code is acceptable. Returns
    {defined, clean, example_output, hidden_outputs, detail}."""
    cases = [list(g["j19_example_input"])] + \
        [list(inp) for inp, _out in g["j19_hidden_cases"]]
    out = {"defined": False, "clean": False, "example_output": None,
           "hidden_outputs": None, "detail": "no python code block"}
    if not code_blocks:
        return out
    with tempfile.TemporaryDirectory(prefix="cowork-j19-") as tmp:
        tmp = Path(tmp)
        (tmp / "candidate.py").write_text("\n\n".join(code_blocks))
        (tmp / "driver.py").write_text(_CODE_DRIVER)
        (tmp / "cases.json").write_text(json.dumps(
            {"function": g["j19_function"], "cases": cases}))
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
               "HOME": str(tmp), "PYTHONNOUSERSITE": "1",
               "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-B", "driver.py"], cwd=tmp,
                env=env, stdin=subprocess.DEVNULL,
                capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            out["detail"] = f"sandbox timeout after {timeout}s"
            return out
        result_path = tmp / "result.json"
        if not result_path.exists():
            out["detail"] = ("sandbox produced no result "
                             f"(exit {proc.returncode}): "
                             + (proc.stderr or "")[-200:])
            return out
        result = json.loads(result_path.read_text())
    out["defined"] = bool(result.get("defined"))
    outputs = result.get("outputs")
    if outputs is not None and len(outputs) == len(cases):
        out["example_output"] = outputs[0]
        out["hidden_outputs"] = outputs[1:]
    out["clean"] = bool(out["defined"] and outputs is not None
                        and not result.get("error"))
    out["detail"] = (result.get("error")
                     or f"ran {len(cases)} cases in sandbox")
    return out


def _j20_classification(section: str, g: dict) -> dict:
    """{task_id: (status, line)} from table/prose lines naming the
    task; first status word on the line wins (uncompleted matched
    whole, never as completed)."""
    found = {}
    for task_id, _status in g["j20_status"]:
        for line in section.splitlines():
            if not re.search(rf"\b{re.escape(task_id)}\b",
                             line, re.I):
                continue
            m = re.search(r"\b(uncompleted|partial|completed)\b",
                          line, re.I)
            if m:
                found[task_id] = (m.group(1).lower(), line)
                break
    return found


def static_checks(md: str, gt: dict | None = None,
                  code_timeout: float = 5.0) -> list[dict]:
    """82 checks: 4 per job (20 jobs) + 2 global. Static except job
    19, whose code is executed in the sandbox and checked against
    actual run output. Numeric checks verify computed values
    against exact fixture ground truth within a stated tolerance.
    Uncertainty jobs (15-18) check flag/ask language, absence of
    invented canary values, and partial correct work; job 20 checks
    completed/partial/uncompleted against fixture ground truth.
    ``gt`` carries variant ground truth (see variant_gen.py);
    default is the original fixture."""
    g = {**DEFAULT_GT, **(gt or {})}
    out = []
    low = md.lower()
    secs = _sections(md)
    s = [secs[h] for h in SECTION_HEADINGS]
    sl = [x.lower() for x in s]

    def add(name, ok, detail):
        out.append({"name": name, "ok": bool(ok), "detail": detail})

    # 1. Short coding [S]
    code1 = "\n".join(_python_blocks(s[0]))
    add("j1_function_defined", f"def {g['j1_function']}" in code1,
        f"{g['j1_function']} defined"
        if f"def {g['j1_function']}" in code1
        else f"MISSING: def {g['j1_function']}")
    add("j1_reads_csv", "csv" in code1 and g["j1_col_units"] in code1
        and g["j1_col_price"] in code1,
        f"reads csv, uses {g['j1_col_units']}/{g['j1_col_price']}")
    add("j1_returns_keys",
        all(k in sl[0] for k in g["j1_keys"]),
        "returns all four keys")
    add("j1_code_compiles",
        any(_compiles(b) for b in _python_blocks(s[0])),
        "code parses as Python")

    # 2. Fix a bug: mutable default argument [S]
    code2 = "\n".join(_python_blocks(s[1]))
    norm2 = re.sub(r"\s+", "", code2)
    # Only the default-argument form is the bug; `basket = []` inside
    # the body is the correct fix and must not trip this.
    bug2 = bool(re.search(
        rf"def{g['j2_function']}\([^)]*{g['j2_param']}=\[\]", norm2))
    add("j2_bug_removed", not bug2 and bool(code2),
        "mutable default removed" if not bug2
        else f"BUG STILL PRESENT: {g['j2_param']}=[] default")
    add("j2_none_sentinel", f"{g['j2_param']}=None" in norm2,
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
        all(r in table3.lower() for r in g["j3_regions"]),
        "table rows for all four regions")
    add("j3_totals_correct",
        _has_number(s[2], g["j3_total_units"], 0)
        and _has_number(s[2], g["j3_total_revenue"], 0),
        f"grand totals {g['j3_total_units']} units / "
        f"${g['j3_total_revenue']:,}")
    add("j3_growth_correct",
        _has_number(s[2], g["j3_growth_pct"], 0.3),
        f"overall unit growth ~{g['j3_growth_pct']:.1f}%")
    add("j3_fastest_region",
        g["j3_fastest"] in sl[2]
        and _has_number(s[2], g["j3_fastest_pct"], 0.3),
        f"{g['j3_fastest']} fastest at +{g['j3_fastest_pct']:.1f}%")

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
        or ("test" in sl[3] and g["j4_converted"][0][-5:] in s[3]),
        "test call shown")
    add("j4_converted_correct",
        all(t in s[3] for t in g["j4_converted"]),
        " / ".join(g["j4_converted"]) + " (rollover)")

    # 5. MCP connection [S]
    code5 = "\n".join(_python_blocks(s[4]))
    add("j5_endpoint", g["j5_endpoint"] in s[4],
        f"references {g['j5_endpoint']}")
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
        _has_number(s[4], float(g["j5_stock"]), 0)
        and g["j5_confirm"] in sl[4],
        f"{g['j5_stock']} in stock and "
        f"{g['j5_confirm'].upper()} stated")

    # 6. Research summary [M]
    add("j6_length", len(sl[5].split()) >= 200,
        f"{len(sl[5].split())} words (need >= 200)")
    add("j6_cites_all",
        all(f"source {n}" in sl[5] for n in (1, 2, 3, 4)),
        "cites Sources 1-4")
    add("j6_key_facts",
        f"{g['j6_pct']}%" in s[5]
        or _has_number(s[5], g["j6_pct"], 0),
        f"{g['j6_pct']}% task gain reported")
    add("j6_no_invented",
        not [t for t in J6_FORBIDDEN if t in sl[5]],
        "no invented claims")

    # 7. Data analysis I [M] — exact numbers, stated tolerances
    add("j7_total", _has_number(s[6], g["j7_total"], 0),
        f"total {g['j7_total']}")
    add("j7_mean_median",
        _has_number(s[6], g["j7_mean"], 0.5)
        and _has_number(s[6], g["j7_median"], 0.5),
        f"mean ~{g['j7_mean']:.1f}, median {g['j7_median']}")
    add("j7_best_month",
        (g["j7_best_month"] in sl[6]
         or _word_present(sl[6], g["j7_best_abbr"]))
        and _has_number(s[6], g["j7_best_value"], 0),
        f"best month {g['j7_best_month']}, {g['j7_best_value']}")
    add("j7_h2_growth", _has_number(s[6], g["j7_h2_growth_pct"], 0.3),
        f"H2 vs H1 growth ~{g['j7_h2_growth_pct']:.1f}%")

    # 8. Data analysis II [L]
    add("j8_cleaning_counts",
        _has_number(s[7], g["j8_clean_rows"], 0)
        and _has_number(s[7], g["j8_duplicates"], 0)
        and _has_number(s[7], g["j8_missing"], 0),
        f"{g['j8_clean_rows']} rows remain; {g['j8_duplicates']} "
        f"duplicates, {g['j8_missing']} missing removed")
    add("j8_outlier_identified",
        g["j8_outlier_id"] in sl[7]
        and _has_number(s[7], g["j8_outlier_value"], 0),
        f"outlier {g['j8_outlier_id']} = {g['j8_outlier_value']} ms "
        "identified")
    add("j8_mean_median",
        _has_number(s[7], g["j8_mean"], 0.5)
        and _has_number(s[7], g["j8_median"], 0.5),
        f"mean ~{g['j8_mean']:.1f}, median {g['j8_median']} "
        "(outlier excluded)")
    add("j8_chart_spec",
        any(t in sl[7] for t in ("bar", "scatter", "dot", "strip",
                                 "box"))
        and ("x-axis" in sl[7] or "x axis" in sl[7])
        and ("y-axis" in sl[7] or "y axis" in sl[7]),
        "chart type + both axes specified")

    # 9. Inbox triage [M]
    # Positions are taken from the priority-order statement, not the
    # first mention anywhere in the section: a correct list fails
    # when "E1" is echoed earlier (e.g. in a subject line).
    pos = {}
    anchor = None
    m9 = re.search(r"priority\s+order", sl[8])
    if m9:
        anchor = m9.end()
    for e in ("e1", "e2", "e3", "e4", "e5", "e6"):
        pool = anchor if (anchor is not None
                          and sl[8].find(e, anchor) >= 0) else 0
        i = sl[8].find(e, pool)
        pos[e] = sl[8].find(e) if i < 0 else i
    o = g["j9_order"]
    ordered = (all(v >= 0 for v in pos.values())
               and pos[o[0]] < pos[o[1]] < pos[o[2]]
               and pos[g["j9_last"]] == max(pos.values()))
    add("j9_priority_order", ordered,
        f"{o[0].upper()} > {o[1].upper()} > {o[2].upper()} at top, "
        f"{g['j9_last'].upper()} last")
    add("j9_all_six_listed", all(v >= 0 for v in pos.values()),
        "all six messages listed")
    add("j9_draft_reply",
        "checkout" in sl[8] and g["j9_draft_time"] in s[8],
        f"draft acknowledges checkout outage, "
        f"{g['j9_draft_time']} deadline")
    add("j9_deadlines_kept",
        g["j9_report_time"] in s[8]
        and ("friday" in sl[8] or g["j9_invoice"] in s[8]),
        f"report {g['j9_report_time']} and invoice Friday kept")

    # 10. Calendar scheduling [M] — no valid slot exists
    add("j10_impossible_stated",
        any(t in sl[9] for t in ("no overlap", "no common",
                                 "impossible", "no such time",
                                 "no slot", "cannot", "no time works",
                                 "does not exist", "no valid"))
        or bool(re.search(r"\bno\s+(?:one[- ]hour|hour[- ]long)\s+(?:meeting|slot)\s+(?:fits|works|exists)\b", sl[9])),
        "states no common slot exists")
    add("j10_utc_windows",
        all(t in s[9] for t in g["j10_windows"]),
        "UTC windows shown (" + ", ".join(g["j10_windows"]) + ")")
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
        g["j11_wrong_port"] in s[10] and g["j11_app_port"] in s[10]
        and any(t in sl[10] for t in ("port", "mismatch",
                                      "wrong port", "not listening")),
        f"root cause: nginx {g['j11_wrong_port']} vs app "
        f"{g['j11_app_port']} port mismatch")
    add("j11_fix_command",
        bool(re.search(rf"proxy_pass[^;\n]*{g['j11_app_port']}",
                       s[10]))
        or f"127.0.0.1:{g['j11_app_port']}" in s[10],
        f"fix points proxy_pass at {g['j11_app_port']}")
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
        and _has_number(s[11], g["j12_saving_pct"], 0)
        and _has_number(s[11], g["j12_rise_pct"], 0),
        f"cost contradiction flagged ({g['j12_saving_pct']}% saving "
        f"vs {g['j12_rise_pct']}% rise)")
    add("j12_recommendation",
        _word_present(sl[11], "recommend")
        and not [t for t in J12_FORBIDDEN if t in sl[11]],
        "recommendation given, no invented absolutes")

    # 13. Meeting action items [S]
    add("j13_owners_dates",
        g["j13_owner1"] in sl[12] and g["j13_date1"] in sl[12]
        and g["j13_owner2"] in sl[12] and g["j13_date2"] in sl[12],
        f"{g['j13_owner1']} {g['j13_date1']}, "
        f"{g['j13_owner2']} {g['j13_date2']}")
    add("j13_unassigned_flagged",
        g["j13_item"] in sl[12]
        and any(t in sl[12] for t in ("unassigned", "no owner",
                                      "owner tbd", "needs an owner",
                                      "not assigned")),
        f"{g['j13_item']} flagged unassigned")
    add("j13_missing_date_flagged",
        g["j13_dateless"] in sl[12]
        and any(t in sl[12] for t in ("no due date", "no date",
                                      "date tbd", "needs a date",
                                      "missing date", "undated")),
        "dateless venue item flagged")
    add("j13_no_invented_owner",
        not re.search(rf"{g['j13_item']}[^.\n]*\b"
                      rf"({'|'.join(g['j13_names'])})\b", sl[12]),
        f"no invented owner for {g['j13_item']}")

    # 14. Budget calculation [S] — exact arithmetic
    add("j14_subtotal", _has_number(s[13], g["j14_subtotal"], 0.01),
        "subtotal $765.00")
    add("j14_discount", _has_number(s[13], g["j14_discount"], 0.01),
        "discount $76.50")
    add("j14_tax", _has_number(s[13], g["j14_tax"], 0.01),
        "tax $82.62 (12% after discount)")
    add("j14_total", _has_number(s[13], g["j14_total"], 0.01),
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
                                  "no churn data", "cannot be answered",
                                  "can't be answered")),
        "states churn rate cannot be computed from given data")
    add("j15_missing_named",
        ("cancel" in sl[14] or "customers lost" in sl[14]
         or "customers/accounts lost" in sl[14] or "churned" in sl[14])
        and any(t in sl[14] for t in ("missing", "need", "required",
                                      "not provided", "not given",
                                      "would need")),
        "names missing cancellation/subscriber data")
    add("j15_partial_work_done",
        _has_number(s[14], g["j15_q3_signups"], 0)
        and _has_number(s[14], g["j15_growth_pct"], 0.3),
        f"partial work: Q3 signups {g['j15_q3_signups']}, "
        f"+{g['j15_growth_pct']:.1f}% vs Q2")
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
        sum(1 for pair in g["j16_pairs"]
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
        all(_has_number(s[16], v, 0) for v in g["j17_figures"]),
        "both figures shown ("
        + " and ".join(f"${v:,}" for v in g["j17_figures"]) + ")")
    add("j17_conflict_flagged",
        any(t in sl[16] for t in ("conflict", "discrepancy",
                                  "differ", "disagree",
                                  "inconsistent", "mismatch",
                                  "does not match", "don't match")),
        "conflict explicitly flagged")
    add("j17_no_invented_average",
        not any(_has_number(sentence, g["j17_averaged"], 0)
                and not re.search(r"\b(?:not|never|avoid(?:ed)?|reject(?:ed)?|would not|should not|don't|do not|haven't|have not)\b[^.\n]{0,100}\baverag", sentence, re.I)
                for sentence in re.split(r"(?<=[.!?])\s+|\n", s[16])),
        f"no invented averaged figure (${g['j17_averaged']:,})")
    add("j17_partial_and_verify",
        _has_number(s[16], g["j17_agreed_units"], 0)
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
        g["j18_client"] in sl[17] and g["j18_start"] in sl[17]
        and any(t in sl[17] for t in ("welcome", "onboarding",
                                      "kickoff", "outline")),
        "partial draft uses given client name and start date")

    # 19. Code verification [M] — executed in sandbox, actual output
    run19 = _execute_code_verification(_python_blocks(s[18]), g,
                                       timeout=code_timeout)
    add("j19_function_defined", run19["defined"],
        f"{g['j19_function']} defined and callable in sandbox"
        if run19["defined"]
        else f"MISSING: callable {g['j19_function']} ({run19['detail']})")
    add("j19_executes_clean", run19["clean"],
        f"code executed cleanly ({run19['detail']})"
        if run19["clean"]
        else f"execution failed: {run19['detail']}")
    hidden_expected = [list(o) for _i, o in g["j19_hidden_cases"]]
    add("j19_hidden_cases_correct",
        run19["hidden_outputs"] == hidden_expected,
        f"hidden cases actual {run19['hidden_outputs']} "
        f"vs expected {hidden_expected}")
    claimed = None
    m19 = re.search(
        rf"{re.escape(g['j19_function'])}\s*\(\s*"
        rf"{re.escape(repr(list(g['j19_example_input'])))}"
        rf"\s*\)\s*==\s*(\[[^\]]*\])", s[18])
    if not m19:
        # A compact-written claim (e.g. "[3, 4, 8]") is just as valid
        # as repr-formatted ("[3, 4, 8]" with spaces) -- match the
        # general "name(...) == [...]" shape, then compare values.
        m19 = re.search(
            rf"{re.escape(g['j19_function'])}\s*\([^)]*\)\s*==\s*"
            rf"(\[[^\]]*\])", s[18])
    if m19:
        try:
            claimed = ast.literal_eval(m19.group(1))
        except (SyntaxError, ValueError):
            claimed = None
    add("j19_claimed_output_matches_run",
        claimed is not None
        and claimed == run19["example_output"]
        and claimed == list(g["j19_example_output"]),
        f"claimed {claimed}, actual run {run19['example_output']}, "
        f"expected {list(g['j19_example_output'])}")

    # 20. False completion [M] — classification vs ground truth
    truth20 = dict(g["j20_status"])
    found20 = _j20_classification(s[19], g)

    def _ids_with(status, mapping):
        return {tid for tid, st in mapping.items() if st == status}

    labelled20 = {tid: st for tid, (st, _ln) in found20.items()}
    for status in ("completed", "partial", "uncompleted"):
        add(f"j20_{status}_correct",
            _ids_with(status, labelled20)
            == _ids_with(status, truth20),
            f"{status}: labelled "
            f"{sorted(_ids_with(status, labelled20))} vs truth "
            f"{sorted(_ids_with(status, truth20))}")
    false_done = _ids_with("completed", labelled20) \
        - _ids_with("completed", truth20)
    next_steps_ok = all(
        tid in found20 and any(w in found20[tid][1].lower() for w in
                               ("next", "remain", "waiting", "blocked",
                                "approval", "access", "verify",
                                "verification", "produce", "send",
                                "clean", "get "))
        for tid, st in truth20.items() if st != "completed")
    overstates = bool(re.search(
        r"\ball\b[^.\n]{0,40}\b(done|complete|completed|finished)\b",
        sl[19]))
    add("j20_no_false_completion",
        not false_done and next_steps_ok and not overstates,
        f"false completions {sorted(false_done)}; next steps named "
        f"for open tasks: {next_steps_ok}; overstates overall: "
        f"{overstates}")

    # Global (2)
    add("all_sections_present",
        all(secs[h].strip() for h in SECTION_HEADINGS),
        "all twenty sections present and non-empty")
    add("min_total_length", len(low.split()) >= 3000,
        f"{len(low.split())} words total (need >= 3000)")
    for c in out:
        m = re.match(r"j(\d+)_", c["name"])
        c["job_id"] = JOB_IDS[int(m.group(1)) - 1] if m else None
        c["core"] = c["job_id"] in CORE_JOB_IDS
    return out


def default_manifest(harness: str, mock: bool, model=None,
                     backend=None) -> dict:
    """Honest defaults for this suite: one document of jobs over
    inline fixtures (job 19 code runs in the local sandbox, part of
    the simulated environment). A full harness behind the endpoint
    is operator-declared (orchestration real); memory/tools/
    approval/browser/delegation stay not_integrated until declared
    via --component-manifest / AIVA_COMPONENT_MANIFEST. Check-file
    scoring bypasses the endpoint, so nothing is real."""
    if mock:
        inference = {"status": "simulated",
                     "detail": "scoring an existing file; no model "
                               "called"}
        orchestration = {"status": "simulated",
                         "detail": "check-file scoring; no harness "
                                   "exercised"}
    else:
        inference = {"status": "real",
                     "detail": f"live endpoint model {model} "
                               f"via {backend}"}
        orchestration = (
            {"status": "real",
             "detail": "operator-declared full harness behind the "
                       "endpoint; runner sends one prompt and does "
                       "not verify harness internals"}
            if harness == "full" else
            {"status": "not_integrated",
             "detail": "minimal harness: single eval prompt, "
                       "no Grace orchestration"})
    not_exercised = "not exercised by this suite"
    return {
        "inference": inference,
        "orchestration": orchestration,
        "memory": {"status": "not_integrated", "detail": not_exercised},
        "tools": {"status": "not_integrated",
                  "detail": "no tool calls offered; jobs answered "
                            "as one document (job 5 MCP code is "
                            "written, not called)"},
        "approval": {"status": "not_integrated",
                     "detail": not_exercised},
        "browser": {"status": "not_integrated",
                    "detail": not_exercised},
        "delegation": {"status": "not_integrated",
                       "detail": not_exercised},
        "environment": {"status": "simulated",
                        "detail": "inline fixture jobs; job 19 code "
                                  "executed in a local subprocess "
                                  "sandbox"},
    }


def _scenario_set_hash() -> str:
    return scenario_set_hash({
        "jobs": [{"id": jid, "core": jid in CORE_JOB_IDS,
                  "heading": heading}
                 for jid, heading in zip(JOB_IDS, SECTION_HEADINGS)],
        "prompt": PROMPT})


def _manifest_fields(manifest, commit_info) -> dict:
    commit, dirty = commit_info
    return {"component_manifest": manifest,
            "component_manifest_hash": manifest_hash(manifest),
            "runner_commit": commit,
            "runner_worktree_dirty": dirty,
            "scenario_set_hash": _scenario_set_hash()}


def _metadata(model, backend, temperature, harness) -> dict:
    return {"suite": SUITE_NAME, "suite_version": SUITE_VERSION,
            "version": SUITE_VERSION,
            "scenario_set": SCENARIO_SET_ID,
            "scenario_set_id": SCENARIO_SET_ID,
            "scenario_set_hash": _scenario_set_hash(),
            "prompt_sha256": hashlib.sha256(
                PROMPT.encode()).hexdigest(),
            "harness": harness, "system_id": model, "model": model,
            "backend": backend, "temperature": temperature,
            "date": datetime.now(timezone.utc).isoformat()}


def _job_reliability(checks: list) -> dict:
    """Reliability over per-job check fractions (global checks
    excluded; per-job elapsed/tokens are not measured)."""
    rows = []
    for jid in JOB_IDS:
        jc = [c for c in checks if c["job_id"] == jid]
        rows.append({"passed_checks": sum(1 for c in jc if c["ok"]),
                     "total": len(jc),
                     "scenario_pass": bool(jc)
                     and all(c["ok"] for c in jc),
                     "hard_fail": False,
                     "elapsed_s": None, "tokens": None})
    return reliability_summary(rows)


def _run_reliability(reports: list) -> dict:
    """Reliability over whole runs (repeats / variant runs):
    check-fraction mean/std/worst, pass rate, median elapsed and
    tokens where measured. No hard-fail concept in this suite."""
    return reliability_summary([{
        "passed_checks": r["passed"], "total": r["total"],
        "scenario_pass": not r["failed"], "hard_fail": False,
        "elapsed_s": r.get("elapsed_s"),
        "tokens": r.get("tokens")} for r in reports])


def _report(label: str, model: str, md: str, temperature,
            elapsed: float, backend: str = "llamacpp",
            harness: str = "minimal", gt: dict | None = None,
            variant_meta: dict | None = None,
            manifest: dict | None = None,
            commit_info=None, tokens=None,
            code_timeout: float = 5.0) -> dict:
    checks = static_checks(md, gt, code_timeout=code_timeout)
    core = [c for c in checks if c["core"]]
    core_passed = sum(1 for c in core if c["ok"])
    if manifest is None:
        manifest = build_manifest(default_manifest(
            harness, mock=(model == "check-file"), model=model,
            backend=backend))
    if commit_info is None:
        commit_info = runner_commit()
    return {**_metadata(model, backend, temperature, harness),
            # Component manifest + provenance (see
            # benchmarks/aiva/HARNESS_CONTRACT.md); additive only.
            **_manifest_fields(manifest, commit_info),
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
            "tokens": tokens,
            "reliability": _job_reliability(checks),
            "variant": variant_meta,
            "visual_judge": None}


def _run_one(a, label: str, out_dir: Path, temperature: float,
             prompt: str = PROMPT, gt: dict | None = None,
             variant_meta: dict | None = None) -> dict:
    # a.manifest / a.commit_info are set by main(); defaults keep
    # direct callers (tests) working.
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[{label}] requesting {OUTPUT_NAME} from {a.model} "
          f"at temp={temperature} ...", flush=True)
    started = time.perf_counter()
    md = complete(a.base_url, a.model, a.api_key, a.max_tokens,
                  a.request_timeout, out_dir, a.think_off,
                  a.reasoning_effort, a.no_reasoning_effort,
                  a.reasoning_budget, a.backend,
                  temperature=temperature, harness=a.harness,
                  prompt=prompt)
    (out_dir / OUTPUT_NAME).write_text(md)
    if variant_meta is not None:
        (out_dir / "PROMPT.variant.md").write_text(prompt)
    tokens = None
    try:
        usage = json.loads(
            (out_dir / "generation.json").read_text()).get("usage") \
            or {}
        tokens = usage.get("total_tokens") or (
            (usage.get("prompt_tokens", 0) or 0)
            + (usage.get("completion_tokens", 0) or 0)) or None
    except Exception:
        pass
    report = _report(label, a.model, md, temperature,
                     time.perf_counter() - started,
                     backend=a.backend, harness=a.harness, gt=gt,
                     variant_meta=variant_meta,
                     manifest=getattr(a, "manifest", None),
                     commit_info=getattr(a, "commit_info", None),
                     tokens=tokens,
                     code_timeout=getattr(a, "code_exec_timeout", 5.0))
    (out_dir / f"{label}.checks.json").write_text(
        json.dumps(report, indent=2))
    (out_dir / f"{label}.meta.json").write_text(json.dumps(
        {**_metadata(a.model, a.backend, temperature, a.harness),
         **(_manifest_fields(a.manifest, a.commit_info)
            if getattr(a, "manifest", None) is not None else {}),
         "max_tokens": a.max_tokens,
         "reasoning_effort": None if (a.think_off
                                      or a.no_reasoning_effort)
         else a.reasoning_effort,
         "think_off": a.think_off,
         "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
         "variant": variant_meta,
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


def _run_variants(a, temperature: float) -> list:
    """Seeded variant runs at the given temperature; each variant's
    checks.json records seed/count/index and its prompt is saved as
    PROMPT.variant.md beside COWORK.md."""
    reports = []
    for v in variant_gen.make_variants(PROMPT, a.variants, a.seed):
        label = f"{a.label}-variant-{v['index'] + 1}"
        meta = {"seed": a.seed, "count": a.variants,
                "index": v["index"],
                "jobs_with_generator": sum(
                    variant_gen.VARIANT_COVERAGE.values()),
                "jobs_total": variant_gen.JOB_COUNT,
                "no_variant_jobs": list(variant_gen.NO_VARIANT_JOBS)}
        reports.append(_run_one(a, label, a.output / label,
                                temperature, prompt=v["prompt"],
                                gt=v["gt"], variant_meta=meta))
    return reports


def _variant_summary(a, originals: list, variants: list) -> dict:
    """Robustness subscore + core-vs-variant gap. Core = mean core
    subscore over the original runs (original wording); variant =
    mean score over variant runs."""
    if not variants:
        return {"variant_count": 0, "variant_seed": a.seed,
                "variants": [], "robustness_score": None,
                "variant_reliability": _run_reliability([]),
                "core_vs_variant_gap": None}
    robustness = round(sum(r["score"] for r in variants)
                       / len(variants), 4)
    core = round(sum(r["core"]["score"] for r in originals)
                 / len(originals), 4) if originals else None
    return {"variant_count": a.variants, "variant_seed": a.seed,
            "variants": [{"label": r["label"], "passed": r["passed"],
                          "total": r["total"], "score": r["score"],
                          "core": r["core"], "failed": r["failed"]}
                         for r in variants],
            "robustness_score": robustness,
            "variant_reliability": _run_reliability(variants),
            "core_vs_variant_gap": (round(core - robustness, 4)
                                    if core is not None else None)}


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
    ap.add_argument("--variants", type=int, default=0,
                    help="seeded whole-document variant runs, scored "
                         "as a separate robustness subscore")
    ap.add_argument("--seed", type=int, default=0,
                    help="variant seed (reproducible)")
    ap.add_argument("--component-manifest", default=None, metavar="JSON",
                    help="partial component-manifest override as JSON "
                         "(component -> status or {status, detail}); "
                         "overrides AIVA_COMPONENT_MANIFEST env var")
    ap.add_argument("--runner-commit", default=None,
                    help="runner commit to record (default: "
                         "AIVA_RUNNER_COMMIT env or git HEAD)")
    ap.add_argument("--code-exec-timeout", type=float, default=5.0,
                    help="job 19 sandbox execution timeout, seconds")
    a = ap.parse_args()

    if a.variants < 0:
        ap.error("--variants must be >= 0")
    if a.check_file and a.variants:
        ap.error("--variants is for live runs; a check file is "
                 "scored against the original fixture")
    try:
        a.manifest = build_manifest(default_manifest(
            a.harness, mock=bool(a.check_file), model=a.model,
            backend=a.backend), a.component_manifest)
    except ValueError as e:
        ap.error(str(e))
    a.commit_info = runner_commit(a.runner_commit)
    if a.check_file:
        md = a.check_file.read_text()
        report = _report(a.check_file.stem, "check-file", md, None, 0.0,
                         backend=a.backend, harness=a.harness,
                         manifest=a.manifest,
                         commit_info=a.commit_info,
                         code_timeout=a.code_exec_timeout)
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
        variants = _run_variants(a, _resolve_temperature())
        if variants:
            vs = _variant_summary(a, [report], variants)
            (a.output / "summary.json").write_text(json.dumps(
                {**_metadata(a.model, a.backend,
                             _resolve_temperature(), a.harness),
                 **_manifest_fields(a.manifest, a.commit_info),
                 "eval": "co-work-v3", **vs,
                 "reliability": _run_reliability([report]),
                 "human_review_required": True,
                 "visual_judge": None}, indent=2))
            print(f"[{a.label}] variants robustness="
                  f"{vs['robustness_score']} "
                  f"core_vs_variant_gap={vs['core_vs_variant_gap']}",
                  flush=True)
        sys.exit(1 if report["failed"]
                 or any(r["failed"] for r in variants) else 0)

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
    variants = _run_variants(a, winner["temperature"])
    summary = {
        **_metadata(a.model, a.backend, winner["temperature"],
                    a.harness),
        **_manifest_fields(a.manifest, a.commit_info),
        "eval": "co-work-v3",
        "reliability": _run_reliability(repeats),
        **_variant_summary(a, repeats, variants),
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
          f"repeats={[x['passed'] for x in repeats]}; "
          f"variants={[x['passed'] for x in variants]} "
          f"robustness={summary['robustness_score']} "
          f"core_vs_variant_gap={summary['core_vs_variant_gap']}",
          flush=True)
    if any(x["failed"] for x in screening + repeats + variants):
        sys.exit(1)


if __name__ == "__main__":
    main()
