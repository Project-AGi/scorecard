#!/usr/bin/env python3
"""AIVA-AAA-V3 (AIVA AI Agent Architecture, v3; Milestone 5): model reads the pinned Aidon snapshot
(v3/snapshot/) and writes SLIDES.html — a single self-contained HTML slide
deck for potential customers, presenting Aidon. Same dark theme as M4
(mint, rose, dark green, glowing boxes, professional). Leads with Aidon's
sell point and the tagline "You give it one goal — it does the rest."

Usage (from the scorecard repo root on dev):
  python benchmarks/aiva/aiva_archie_eval/v3/m5/slides_eval.py \
    --base-url <openai-compatible /v1> --model <alias> \
    --output benchmarks/aiva/aiva_archie_eval/v3/results/m5 --label <label>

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
# Snapshot lives at v3/snapshot/ in the repo (this script is v3/m5/).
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

OUTPUT_NAME = "SLIDES.html"

FORBIDDEN_TERMS = ("aurora", "cnc", "tic", "hrm", "grace")

# Tagline: the dash may be an em dash, en dash, or hyphen in the model output.
TAGLINE_RE = re.compile(
    r"You give it one goal\s*[—–-]\s*it does the rest", re.I)

# Internal file paths / code that must not appear in a customer deck.
INTERNAL_PATH_RES = [
    re.compile(r"\bsrc/", re.I),
    re.compile(r"\.py\b"),
    re.compile(r"/home/"),
    re.compile(r"\b[A-Za-z_][\w]*\.py\b"),
]


def _resolve_temperature(temperature: float | None = None) -> float:
    """Effective sampling temperature: an explicit value wins, else the
    AIVA_ARCHIE_TEMP env override, else greedy 0."""
    if temperature is not None:
        return float(temperature)
    return float(os.environ.get("AIVA_ARCHIE_TEMP", "0"))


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
    # strip accidental fences around the whole HTML file
    m = re.search(r"```(?:html)?\s*(.*?)```", text, re.S | re.I)
    if m and "<html" in m.group(1).lower():
        return m.group(1).strip()
    return text.strip()


def _visible_text(html: str) -> str:
    """Visible text: strip <script>, <style>, comments, and tags."""
    body = re.sub(r"<!--.*?-->", " ", html, flags=re.S)
    body = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", body, flags=re.S | re.I)
    body = re.sub(r"<[^>]+>", " ", body)
    return re.sub(r"\s+", " ", body).strip()


def _word_present(text: str, term: str) -> bool:
    """True if term occurs as a whole word (or word stem)."""
    return re.search(rf"\b{re.escape(term)}\w*\b", text) is not None


def _slides(html: str) -> list[str]:
    """Slide texts: split the document at elements whose class contains
    'slide', and return each slide's visible text. Falls back to the
    whole document as one slide when no slide class is present."""
    opens = [m for m in re.finditer(
        r"<(?:div|section)[^>]*class=[\"'][^\"']*slide[^\"']*[\"'][^>]*>",
        html, re.I)]
    if not opens:
        return [_visible_text(html)] if _visible_text(html) else []
    texts = []
    for i, m in enumerate(opens):
        start = m.end()
        end = opens[i + 1].start() if i + 1 < len(opens) else len(html)
        chunk = html[start:end]
        # Cut at the closing tag of this slide's element is unreliable
        # with nested divs, so strip tags from the whole chunk: the next
        # slide's content is excluded because the chunk ends at the next
        # slide's opening tag.
        texts.append(_visible_text(chunk))
    return texts


def _find_button(html: str, label: str) -> bool:
    """True if a <button> (or input[type=button]) carries the label
    (case-insensitive), in its text, id, or aria-label."""
    lab = label.lower()
    for m in re.finditer(r"<button[^>]*>(.*?)</button>", html, re.S | re.I):
        attrs = m.group(0)[: m.group(0).find(">") + 1].lower()
        if lab in m.group(1).lower() or lab in attrs:
            return True
    for m in re.finditer(r"<input[^>]*type=[\"']button[\"'][^>]*>", html, re.I):
        if lab in m.group(0).lower():
            return True
    return False


_DARK_VALUE_RE = re.compile(r"(#[0-9a-f]{3,6}|rgb\(\s*\d{1,2}\s*,)", re.I)
_VAR_REF_RE = re.compile(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*)?)?\s*\)", re.I)


def _substitute_css_vars(value: str, variables: dict[str, str], depth: int = 0) -> str:
    """Replace var(--name[, fallback]) references with their defined values."""
    if depth > 4:
        return value

    def repl(m: re.Match) -> str:
        name, fallback = m.group(1), m.group(2)
        if name in variables:
            return variables[name]
        return fallback if fallback else m.group(0)

    new = _VAR_REF_RE.sub(repl, value)
    return _substitute_css_vars(new, variables, depth + 1) if new != value else new


def _has_dark_background(html: str) -> bool:
    """True if a background declaration resolves to a dark-looking colour.

    The old check only recognised a literal hex/rgb value immediately after
    background:/background-color:, so a page that sets its theme through
    CSS variables (body { background-color: var(--bg-color); } with
    --bg-color: #0f0f12) or a gradient ending in a dark colour failed even
    though it IS dark-themed. Eight finals runs failed dark_theme this way
    (2026-12-05, agents-a1-apex M4+M5 among them). Resolve var()
    references against the --var definitions in the file, then apply the
    same acceptance pattern to the resolved value. The darkness heuristic
    itself is unchanged: any hex colour, or an rgb() with a low red
    channel, counts — as before.
    """
    variables = {name: val.strip() for name, val in
                 re.findall(r"(--[\w-]+)\s*:\s*([^;{}]+);", html)}
    for m in re.finditer(r"background(?:-color)?\s*:\s*([^;{}]+)", html, re.I):
        if _DARK_VALUE_RE.search(_substitute_css_vars(m.group(1), variables)):
            return True
    return False


def static_checks(html: str) -> list[dict]:
    """14 static + DOM checks on the HTML: slide count, navigation,
    counter, tagline, sell point, pipeline steps, safety slide,
    how-it-works slide, closing slide, forbidden terms, dark theme,
    single file, title, content. No browser, no model. A high score
    establishes only what is tested, not visual quality or correctness.
    Human review is required before a full score counts as a pass
    (see RUBRIC.md)."""
    out = []
    low = html.lower()
    text = _visible_text(html)
    text_low = text.lower()
    words = len(text.split())
    slides = _slides(html)
    slide_lows = [s.lower() for s in slides]

    # --- Slide count (1) ---
    out.append({"name": "multiple_slides", "ok": len(slides) >= 5,
                "detail": f"{len(slides)} slide(s) (need >= 5)"})

    # --- Navigation (1) ---
    nav_ok = (_find_button(html, "next") and
              (_find_button(html, "prev") or _find_button(html, "previous")))
    out.append({"name": "has_navigation", "ok": nav_ok,
                "detail": ("next/prev controls present" if nav_ok
                           else "MISSING: next/prev controls")})

    # --- Slide counter (1) ---
    counter_ok = bool(re.search(r"id=[\"'][^\"']*counter[^\"']*[\"']", html, re.I)) or bool(
        re.search(r"\d+\s*/\s*\d+", text))
    out.append({"name": "has_slide_counter", "ok": counter_ok,
                "detail": ("slide counter present" if counter_ok
                           else "MISSING: slide counter (e.g. '2 / 8')")})

    # --- Tagline (1) ---
    tagline_ok = bool(TAGLINE_RE.search(text))
    out.append({"name": "tagline_present", "ok": tagline_ok,
                "detail": ("tagline present verbatim" if tagline_ok
                           else "MISSING tagline: 'You give it one goal — it does the rest.'")})

    # --- Sell point (1) ---
    not_chatbot = bool(re.search(r"not (?:a |just a |only a )?chatbot", text_low))
    one_goal = "one goal" in text_low
    does_rest = "does the rest" in text_low
    sell_ok = not_chatbot and one_goal and does_rest
    out.append({"name": "sell_point", "ok": sell_ok,
                "detail": ("sell point present (not a chatbot, one goal, does the rest)"
                           if sell_ok else
                           f"MISSING sell point parts: chatbot={not_chatbot}, one goal={one_goal}, does the rest={does_rest}")})

    # --- Pipeline steps (1) ---
    pipeline_terms = ("research", "dag", "sandbox", "approval", "execute", "learn")
    missing = [t for t in pipeline_terms if not _word_present(text_low, t)]
    out.append({"name": "pipeline_steps", "ok": not missing,
                "detail": ("pipeline steps present" if not missing
                           else f"MISSING step(s): {', '.join(missing)}")})

    # --- Safety slide (1) ---
    # "approv" and "human" are not useful third terms: "approval"
    # itself contains "approv", and the pipeline description mentions a
    # human, so any slide with sandbox + approval would pass. Require an
    # explicit safety framing instead (safe / safety / in charge).
    safety_ok = any(
        ("sandbox" in s and "approval" in s
         and ("safe" in s or "safety" in s or "in charge" in s))
        for s in slide_lows)
    out.append({"name": "safety_slide", "ok": safety_ok,
                "detail": ("safety slide present (sandbox + approval)" if safety_ok
                           else "MISSING: safety slide (sandbox + approval)")})

    # --- How-it-works slide (1) ---
    how_ok = any("how it works" in s for s in slide_lows)
    out.append({"name": "how_it_works_slide", "ok": how_ok,
                "detail": ("how-it-works slide present" if how_ok
                           else "MISSING: how-it-works slide")})

    # --- Closing slide (1) ---
    closing_words = ("thank", "get started", "next step", "try it", "contact",
                     "questions", "ready to")
    closing_ok = bool(slides) and any(
        w in slide_lows[-1] for w in closing_words)
    out.append({"name": "closing_slide", "ok": closing_ok,
                "detail": ("closing slide present" if closing_ok
                           else "MISSING: closing slide (thank you / next steps)")})

    # --- Forbidden terms + internal paths (1) ---
    found_forbidden = []
    for term in FORBIDDEN_TERMS:
        if term in ("tic", "cnc"):
            if re.search(rf"\b{term}\b", text_low):
                found_forbidden.append(term)
        elif term in text_low:
            found_forbidden.append(term)
    internal = [rx.pattern for rx in INTERNAL_PATH_RES if rx.search(text)]
    bad = found_forbidden + [f"internal path: {p}" for p in internal]
    out.append({"name": "no_forbidden_terms", "ok": not bad,
                "detail": ("no forbidden terms or internal paths" if not bad
                           else f"found: {', '.join(bad)}")})

    # --- Dark theme (1) ---
    dark = _has_dark_background(html)
    out.append({"name": "dark_theme", "ok": dark,
                "detail": ("dark background colour present" if dark
                           else "no dark background colour found")})

    # --- Single file (1) ---
    has_html = "<html" in low
    has_style = "<style" in low
    has_script = "<script" in low
    has_ext_css = bool(re.search(r"<link[^>]*rel=[\"']stylesheet[\"']", html, re.I))
    ext = bool(re.search(r"https?://", html)) or bool(re.search(r"\bfetch\s*\(", html))
    single_ok = has_html and has_style and has_script and not has_ext_css and not ext
    out.append({"name": "single_file", "ok": single_ok,
                "detail": ("single file, inline <style> + <script>, no external URLs"
                           if single_ok else "not a single self-contained file")})

    # --- Title (1) ---
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    title = (m.group(1).strip() if m else "")
    out.append({"name": "has_title", "ok": bool(title),
                "detail": (f"title: {title[:60]!r}" if title else "MISSING: <title>")})

    # --- Minimum content (1) ---
    out.append({"name": "min_content", "ok": words >= 300,
                "detail": f"{words} visible words (need >= 300)"})
    return out


def _run_one(a, label: str, out_dir: Path, temperature: float) -> dict:
    """Execute one independently-artifacted sample at a fixed temperature."""
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[{label}] requesting {OUTPUT_NAME} from {a.model} at temp={temperature} ...", flush=True)
    started = time.perf_counter()
    html = complete(a.base_url, a.model, a.api_key, a.max_tokens,
                    a.request_timeout, out_dir, a.think_off,
                    a.reasoning_effort, a.no_reasoning_effort,
                    a.reasoning_budget, a.backend, temperature=temperature)
    (out_dir / OUTPUT_NAME).write_text(html)
    checks = static_checks(html)
    passed = sum(1 for c in checks if c.get("ok") is True)
    failed = [c["name"] for c in checks if c.get("ok") is False]
    not_run = [c["name"] for c in checks if c.get("ok") is None]
    report = {"label": label, "model": a.model, "temperature": temperature,
              "bytes": len(html), "passed": passed, "total": len(checks),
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
        "milestone": "M5",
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
