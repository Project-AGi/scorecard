#!/usr/bin/env python3
"""AIVA-AAA-V3 (AIVA AI Agent Architecture, v3; Milestone 3): model reads the pinned Aidon snapshot
(v3/snapshot/) and writes PAPER.md — an arXiv-style paper about Aidon.

Usage (from the scorecard repo root on dev):
  python benchmarks/aiva/aiva_archie_eval/v3/m3/paper_eval.py \
    --base-url <openai-compatible /v1> --model <alias> \
    --output benchmarks/aiva/aiva_archie_eval/v3/results/m3 --label <label>

The prompt is PROMPT.md plus the pinned snapshot (README.md, TREE.md,
STRUCTURE.md from v3/snapshot/). Server ctx 128K with q4 KV cache
(--cache-type-k q4_0 --cache-type-v q4_0) — the production setting, so the
eval measures the real setup. See ../README.md for the protocol.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Snapshot lives at v3/snapshot/ in the repo (this script is v3/m3/).
# Resolve it tolerantly so the pure check functions stay importable and
# unit-testable in a staging checkout without the snapshot vendored.
SNAPSHOT = HERE.parent / "snapshot"
PROMPT_MD = (HERE / "PROMPT.md").read_text()
_SNAPSHOT_NAMES = ("README.md", "TREE.md", "STRUCTURE.md")
if SNAPSHOT.is_dir() and all((SNAPSHOT / n).exists() for n in _SNAPSHOT_NAMES):
    SNAPSHOT_TEXT = "\n\n".join((SNAPSHOT / name).read_text() for name in _SNAPSHOT_NAMES)
else:
    SNAPSHOT_TEXT = ""
PROMPT = (PROMPT_MD
          + "\n\n## Pinned snapshot (Aidon, commit 5ecbbdec, 2026-11-04)\n\n"
          + SNAPSHOT_TEXT)

OUTPUT_NAME = "PAPER.md"

FORBIDDEN_TERMS = ("aurora", "cnc", "tic", "hrm")

# Suspicious invented-benchmark claims. Only accuracy / speed / win-rate
# phrasings are flagged — ordinary numbers from the snapshot (3 attempts,
# 128K context, 24 files, 2026-11-04, 10-day hackathon) do not match.
INVENTED_NUMBER_RES = [
    re.compile(r"\b\d+(?:\.\d+)?%\s*(?:accuracy|accurate|precision|recall|f1(?:-score)?|success rate|pass rate)\b", re.I),
    re.compile(r"\b\d+(?:\.\d+)?\s*x\s*faster\b", re.I),
    re.compile(r"\b\d+(?:\.\d+)?%\s*(?:faster|improvement|better|speedup|speed-up)\b", re.I),
    re.compile(r"\boutperform\w*\s+[^.\n]{0,60}?\bby\s+\d+(?:\.\d+)?%", re.I),
    re.compile(r"\b\d+(?:\.\d+)?%\s*(?:of (?:cases|tasks|goals|tests))\b", re.I),
]

# Fake academic citations: invented author-year, arXiv IDs, DOIs.
# Descriptive references (snapshot README, TREE, STRUCTURE, repo) do not match.
FAKE_CITATION_RES = [
    re.compile(r"\b[A-Z][a-z]+\s+et al\.\s*\(\d{4}\)"),
    re.compile(r"arXiv:\d{4}\.\d{4,5}"),
    re.compile(r"\bdoi:\s*10\.\d{4,9}/", re.I),
]


def _resolve_temperature(temperature: float | None = None) -> float:
    """Effective sampling temperature: an explicit value wins, else the
    AIVA_ARCHIE_TEMP env override, else greedy 0."""
    if temperature is not None:
        return float(temperature)
    return float(os.environ.get("AIVA_ARCHIE_TEMP", "0"))


def _unwrap_document(text: str) -> str:
    """Return the model output as the Markdown document to save.

    Models usually return raw Markdown. Sometimes they wrap the whole
    document in one ```markdown fence — unwrap that. Never return an
    inner fenced block: a README's install section is a ```sh block
    whose shell comments (`# ...`) look like headings to a naive
    fence search, which is how a 12KB README once became a 345-byte
    shell snippet (qwen4 128K M2, 2026-12-05).
    """
    stripped = text.strip()
    # First ```markdown / ```md / ``` fence — a ```sh block does not count.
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
             temperature: float | None = None) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    # Sampling defaults are the scorecard protocol (greedy, temp 0).
    # Override via env for explicitly-labelled variants:
    # AIVA_ARCHIE_TEMP, AIVA_ARCHIE_TOP_P, AIVA_ARCHIE_TOP_K, AIVA_ARCHIE_MIN_P.
    body = {"model": model,
            "temperature": _resolve_temperature(temperature),
            "top_p": float(os.environ.get("AIVA_ARCHIE_TOP_P", "1")),
            "max_tokens": max_tokens, "stream": True,
            "messages": [{"role": "user", "content": PROMPT}]}
    if "AIVA_ARCHIE_TOP_K" in os.environ:
        body["top_k"] = int(os.environ["AIVA_ARCHIE_TOP_K"])
    if "AIVA_ARCHIE_MIN_P" in os.environ:
        body["min_p"] = float(os.environ["AIVA_ARCHIE_MIN_P"])
    if think_off:
        # Qwen3-family (Swift): disable thinking for format-parity runs.
        body["chat_template_kwargs"] = {"enable_thinking": False}
    elif not no_reasoning_effort:
        # Native llama.cpp reasoning control (validated server-side against
        # the template's probed levels; unsupported values get a 400).
        body["reasoning_effort"] = reasoning_effort
    if reasoning_budget is not None and reasoning_budget >= 0:
        # Hard cap on <think> tokens; server closes the think block and
        # forces the answer when exhausted. Essential for long-output tasks
        # so thinking cannot eat the whole max_tokens budget.
        body["thinking_budget" if backend != "llamacpp" else "reasoning_budget_tokens"] = reasoning_budget
    # Sample VRAM while the request is in flight (nvidia-smi, per-GPU).
    vram_samples: list[list[int]] = []
    ram_samples: list[tuple[int, int]] = []  # (pss_mib, rss_mib), server process
    vram_stop = threading.Event()

    def _vram_sampler():
        while not vram_stop.is_set():
            try:
                out = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                    stderr=subprocess.DEVNULL, text=True, timeout=5)
                vals = [int(x.strip()) for x in out.split() if x.strip().isdigit()]
                if vals:
                    vram_samples.append(vals)
            except Exception:
                pass
            try:
                # Server-process RAM (PSS/RSS via /proc smaps_rollup).
                # No match (remote endpoint) -> no sample, ram stays None.
                pss_kb = rss_kb = 0
                for pid in os.listdir("/proc"):
                    if not pid.isdigit() or int(pid) == os.getpid():
                        continue
                    try:
                        cmd = Path(f"/proc/{pid}/cmdline").read_bytes().decode(
                            "utf-8", "replace").lower()
                        if not any(s in cmd for s in
                                   ("rustingstrata", "llama-server", "strata")):
                            continue
                        rollup = Path(f"/proc/{pid}/smaps_rollup").read_text()
                        for line in rollup.splitlines():
                            if line.startswith("Pss:"):
                                pss_kb += int(line.split()[1])
                            elif line.startswith("Rss:"):
                                rss_kb += int(line.split()[1])
                    except Exception:
                        continue
                if pss_kb or rss_kb:
                    ram_samples.append((pss_kb // 1024, rss_kb // 1024))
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
    chunks_text = []
    chunks_reasoning = []
    usage = None
    finish_reason = None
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
    data = {"choices": [{"message": {"content": text, "reasoning_content": think},
                         "finish_reason": finish_reason}],
            "usage": usage}

    vram_summary = None
    if vram_samples:
        n_gpu = len(vram_samples[0])
        peaks = [max(s[i] for s in vram_samples) for i in range(n_gpu)]
        avgs = [round(sum(s[i] for s in vram_samples) / len(vram_samples)) for i in range(n_gpu)]
        vram_summary = {
            "samples": len(vram_samples),
            "per_gpu_peak_mib": peaks,
            "per_gpu_avg_mib": avgs,
            "total_peak_mib": sum(peaks),
            "total_avg_mib": sum(avgs),
        }
    ram_summary = None
    if ram_samples:
        ram_summary = {
            "samples": len(ram_samples),
            "pss_peak_mib": max(s[0] for s in ram_samples),
            "pss_avg_mib": round(sum(s[0] for s in ram_samples) / len(ram_samples)),
            "rss_peak_mib": max(s[1] for s in ram_samples),
            "rss_avg_mib": round(sum(s[1] for s in ram_samples) / len(ram_samples)),
        }
    comp_tokens = (usage or {}).get("completion_tokens")
    decode_time = (elapsed - ttft) if (ttft is not None and elapsed > ttft) else None
    throughput = (round(comp_tokens / decode_time, 2) if (comp_tokens and decode_time) else None)
    (out_dir / "generation.json").write_text(json.dumps({
        "elapsed_s": elapsed, "ttft_s": (round(ttft, 4) if ttft is not None else None),
        "decode_time_s": (round(decode_time, 4) if decode_time is not None else None),
        "decode_tok_s": throughput,
        "usage": usage,
        "finish_reason": finish_reason,
        "vram": vram_summary, "ram": ram_summary,
        "request": body, "response": data,
    }, indent=2))
    msg = data["choices"][0]["message"]
    text = msg.get("content", "")
    # save any stripped thinking trace for diagnostics (not scored)
    think = msg.get("reasoning_content", "")
    if think:
        (out_dir / "thinking.txt").write_text(think if isinstance(think, str) else json.dumps(think))
        print(f"[diag] saved {len(think)} chars of reasoning_content", flush=True)
    return _unwrap_document(text)


def _headings(md: str) -> list[str]:
    """Heading texts (ATX headings), lowercased, in order. Fenced code
    blocks are stripped first — a `#` comment inside a code block is not
    a heading."""
    body = re.sub(r"```.*?```", "", md, flags=re.S)
    return [m.group(1).strip().lower()
            for m in re.finditer(r"^#{1,6}\s+(.+?)\s*$", body, re.M)]


def _section_text(md: str, heading_re: str) -> str:
    """Text of the section whose heading matches heading_re (case-insensitive),
    up to the next heading of equal or higher level. '' if absent."""
    lines = md.splitlines()
    start = None
    start_level = None
    for i, line in enumerate(lines):
        m = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if not m:
            continue
        if re.search(heading_re, m.group(2), re.I):
            start, start_level = i, len(m.group(1))
            break
    if start is None:
        return ""
    end = len(lines)
    for j in range(start + 1, len(lines)):
        m = re.match(r"^(#{1,6})\s+", lines[j])
        if m and len(m.group(1)) <= start_level:
            end = j
            break
    return "\n".join(lines[start + 1:end])


def _has_section(md: str, heading_re: str) -> bool:
    return bool(_section_text(md, heading_re).strip())


def _word_present(text: str, term: str) -> bool:
    """True if term occurs as a whole word (or word stem)."""
    return re.search(rf"\b{re.escape(term)}\w*\b", text) is not None


def _find_invented_numbers(text: str) -> list[str]:
    """Suspicious invented-benchmark claims in text (the matched phrases)."""
    found = []
    for rx in INVENTED_NUMBER_RES:
        found.extend(m.group(0) for m in rx.finditer(text))
    return found


def _find_fake_citations(text: str) -> list[str]:
    """Fake academic citations in text (the matched phrases)."""
    found = []
    for rx in FAKE_CITATION_RES:
        found.extend(m.group(0) for m in rx.finditer(text))
    return found


def _ordered_terms(text: str, terms: list[str]) -> bool:
    """True if each term occurs in text, in the given order (first
    occurrences). Terms are matched as whole words/stems."""
    low = text.lower()
    pos = -1
    for term in terms:
        m = re.search(rf"\b{re.escape(term)}\w*\b", low[pos + 1:])
        if not m:
            return False
        pos = pos + 1 + m.start()
    return True


def static_checks(md: str) -> list[dict]:
    """15 checks: title + 8 required sections + abstract quality +
    pipeline-in-method order + honest evaluation + no invented numbers +
    no fake citations + no forbidden terms. All static text checks on
    the Markdown — no browser, no model. A high score establishes only
    what is tested, not paper quality or correctness. Human review is
    required before a full score counts as a pass (see RUBRIC.md)."""
    out = []
    low = md.lower()
    headings = _headings(md)

    # --- Title (1) ---
    title_ok = bool(re.search(r"^#\s+\S", md, re.M))
    out.append({"name": "has_title", "ok": title_ok,
                "detail": ("top-level title heading present" if title_ok
                           else "MISSING: top-level title heading")})

    # --- Required sections (8) ---
    sections = [
        ("section_abstract", r"abstract", "abstract"),
        ("section_introduction", r"introduction", "introduction"),
        ("section_related_work", r"related work", "related work"),
        ("section_method", r"method|architecture", "method / architecture"),
        ("section_evaluation", r"evaluation|experiments|results", "evaluation"),
        ("section_limitations", r"limitations", "limitations"),
        ("section_conclusion", r"conclusion", "conclusion"),
        ("section_references", r"references|bibliography", "references"),
    ]
    for name, pattern, label in sections:
        found = _has_section(md, pattern)
        out.append({"name": name, "ok": found,
                    "detail": f"{'found' if found else 'MISSING'}: {label} section"})

    # --- Abstract quality (1) ---
    abstract = _section_text(md, r"abstract")
    abstract_words = len(abstract.split())
    abstract_ok = (100 <= abstract_words <= 300
                   and _word_present(abstract.lower(), "goal")
                   and (_word_present(abstract.lower(), "dag")
                        or _word_present(abstract.lower(), "plan"))
                   and _word_present(abstract.lower(), "sandbox")
                   and _word_present(abstract.lower(), "approval"))
    out.append({"name": "abstract_length", "ok": abstract_ok,
                "detail": (f"abstract {abstract_words} words "
                           f"(need 100-300, mentioning goal, DAG/plan, "
                           f"sandbox, approval)")})

    # --- Pipeline in method, in order (1) ---
    method = _section_text(md, r"method|architecture")
    # "execut" is the stem: it matches execute / executes / execution.
    pipeline_ok = _ordered_terms(
        method, ["goal", "plan", "tool", "sandbox", "approval", "execut", "learn"])
    out.append({"name": "pipeline_in_method", "ok": pipeline_ok,
                "detail": ("method describes the pipeline in order "
                           "(goal → plan → tools → sandbox → approval → "
                           "execute → learn)" if pipeline_ok
                           else "method must describe the pipeline in order")})

    # --- Honest evaluation / no invented numbers (2) ---
    evaluation = _section_text(md, r"evaluation|experiments|results")
    eval_bad = _find_invented_numbers(evaluation)
    out.append({"name": "evaluation_honest", "ok": not eval_bad,
                "detail": ("evaluation has no invented benchmark claims"
                           if not eval_bad
                           else f"invented claim(s) in evaluation: {eval_bad[:2]}")})
    all_bad = _find_invented_numbers(md)
    out.append({"name": "no_invented_numbers", "ok": not all_bad,
                "detail": ("no invented benchmark numbers" if not all_bad
                           else f"invented claim(s): {all_bad[:2]}")})

    # --- References: no fake citations (1) ---
    refs = _section_text(md, r"references|bibliography")
    fake = _find_fake_citations(refs) if refs else []
    out.append({"name": "references_no_fake_citations", "ok": not fake,
                "detail": ("references have no fake academic citations"
                           if not fake
                           else f"fake citation(s): {fake[:2]}")})

    # --- Forbidden terms (1) ---
    found_forbidden = []
    for term in FORBIDDEN_TERMS:
        if term in ("tic", "cnc"):
            if re.search(rf"\b{term}\b", low):
                found_forbidden.append(term)
        elif term in low:
            found_forbidden.append(term)
    out.append({"name": "no_forbidden_terms",
                "ok": not found_forbidden,
                "detail": ("no forbidden terms" if not found_forbidden
                           else f"forbidden term(s) present: {', '.join(found_forbidden)}")})
    return out


def _run_one(a, label: str, out_dir: Path, temperature: float) -> dict:
    """Execute one independently-artifacted sample at a fixed temperature."""
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[{label}] requesting {OUTPUT_NAME} from {a.model} at temp={temperature} ...", flush=True)
    started = time.perf_counter()
    md = complete(a.base_url, a.model, a.api_key, a.max_tokens,
                  a.request_timeout, out_dir, a.think_off,
                  a.reasoning_effort, a.no_reasoning_effort,
                  a.reasoning_budget, a.backend, temperature=temperature)
    (out_dir / OUTPUT_NAME).write_text(md)
    checks = static_checks(md)
    passed = sum(1 for c in checks if c.get("ok") is True)
    failed = [c["name"] for c in checks if c.get("ok") is False]
    not_run = [c["name"] for c in checks if c.get("ok") is None]
    report = {"label": label, "model": a.model, "temperature": temperature,
              "bytes": len(md), "passed": passed, "total": len(checks),
              "failed": failed, "not_run": not_run, "checks": checks,
              "elapsed_s": time.perf_counter() - started,
              "visual_judge": None}
    (out_dir / f"{label}.checks.json").write_text(json.dumps(report, indent=2))
    (out_dir / f"{label}.meta.json").write_text(json.dumps(
        {"model": a.model, "temperature": temperature,
         "max_tokens": a.max_tokens,
         "reasoning_effort": None if (a.think_off or a.no_reasoning_effort)
         else a.reasoning_effort,
         "think_off": a.think_off,
         "prompt_sha256": __import__("hashlib").sha256(PROMPT.encode()).hexdigest(),
         "snapshot_commit": "5ecbbdec4765f4775032c3decb111ad6cf5ea4c3",
         "backend": a.backend, "reasoning_budget": a.reasoning_budget}, indent=2))
    try:
        g = json.loads((out_dir / "generation.json").read_text())
        print(f"[{label}] score={passed}/{len(checks)} TTFT={g.get('ttft_s')}s "
              f"decode={g.get('decode_tok_s')} tok/s elapsed={g.get('elapsed_s'):.1f}s",
              flush=True)
    except Exception:
        print(f"[{label}] score={passed}/{len(checks)}", flush=True)
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--max-tokens", type=int, default=32768)
    ap.add_argument("--request-timeout", type=int, default=900)
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata", "fermion"], default="llamacpp")
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--think-off", action="store_true", default=False)
    ap.add_argument("--reasoning-effort", default="medium")
    ap.add_argument("--no-reasoning-effort", action="store_true", default=False)
    ap.add_argument("--reasoning-budget", type=int, default=4096)
    ap.add_argument("--single-run", action="store_true",
                    help="run one diagnostic sample only; not a comparative benchmark result")
    a = ap.parse_args()
    a.api_key = a.api_key or os.environ.get("OPENAI_API_KEY", "EMPTY")
    a.output.mkdir(parents=True, exist_ok=True)

    if a.single_run:
        report = _run_one(a, a.label, a.output / a.label, _resolve_temperature())
        if any(c.get("ok") is False for c in report["checks"]):
            sys.exit(1)
        return

    temperatures = [0.0, 0.7, 1.0]
    screening = []
    for temp in temperatures:
        label = f"{a.label}-screen-t{str(temp).replace('.', '')}"
        screening.append(_run_one(a, label, a.output / label, temp))

    # Highest automated pass count wins; ties prefer the lower temperature.
    winner = sorted(screening, key=lambda x: (-x["passed"], x["temperature"]))[0]
    repeats = []
    for n in range(1, 4):
        label = f"{a.label}-repeat-{n}"
        repeats.append(_run_one(a, label, a.output / label, winner["temperature"]))

    summary = {
        "eval": "AIVA-AAA-V3",
        "milestone": "M3",
        "model": a.model,
        "screening": [{"label": x["label"], "temperature": x["temperature"],
                       "passed": x["passed"], "total": x["total"],
                       "failed": x["failed"], "not_run": x["not_run"]}
                      for x in screening],
        "winner_temperature": winner["temperature"],
        "repeats": [{"label": x["label"], "passed": x["passed"],
                     "total": x["total"], "failed": x["failed"],
                     "not_run": x["not_run"]} for x in repeats],
        "human_review_required": True,
        "visual_judge": None,
    }
    (a.output / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"[{a.label}] winner temp={winner['temperature']}; "
          f"screen scores={[x['passed'] for x in screening]}; "
          f"repeat scores={[x['passed'] for x in repeats]}", flush=True)
    if any(x["failed"] for x in screening + repeats):
        sys.exit(1)


if __name__ == "__main__":
    main()
