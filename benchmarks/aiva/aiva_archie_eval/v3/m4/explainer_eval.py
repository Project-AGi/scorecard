#!/usr/bin/env python3
"""AIVA-AAA-V3 (AIVA AI Agent Architecture, v3; Milestone 4): model reads the pinned Aidon snapshot
(v3/snapshot/) and writes EXPLAINER.html — a single self-contained HTML file
rendering a professional animated explainer of Aidon's goal-execution
architecture. Same task shape as the v2 Archie HTML explainer, new subject
(Aidon) and new style (dark, glowing boxes, mint/rose/dark green).

Usage (from the scorecard repo root on dev):
  python benchmarks/aiva/aiva_archie_eval/v3/m4/explainer_eval.py \
    --base-url <openai-compatible /v1> --model <alias> \
    --output benchmarks/aiva/aiva_archie_eval/v3/results/m4 --label <label>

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
# Snapshot lives at v3/snapshot/ in the repo (this script is v3/m4/).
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

OUTPUT_NAME = "EXPLAINER.html"

FORBIDDEN_TERMS = ("aurora", "cnc", "tic", "hrm", "grace")

# Pipeline terms the explainer must show (case-insensitive, whole words).
PIPELINE_TERMS = ("goal", "research", "dag", "sandbox", "approval",
                  "live", "learn", "repair")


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


def _find_button(html: str, label: str) -> bool:
    """True if a <button> (or input[type=button]) carries the label
    (case-insensitive), in its text, id, or aria-label."""
    low = html.lower()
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
    """12 static checks on the HTML: single file, no external URLs,
    title, centred title, dark theme, controls, stage indicator,
    pipeline terms, forbidden terms, stage nodes, animation, content.
    No browser, no model. A high score establishes only what is tested,
    not visual quality or correctness. Human review is required before
    a full score counts as a pass (see RUBRIC.md)."""
    out = []
    low = html.lower()
    text = _visible_text(html)
    text_low = text.lower()
    words = len(text.split())

    # --- Single file (1) ---
    has_html = "<html" in low
    has_style = "<style" in low
    has_script = "<script" in low
    has_ext_css = bool(re.search(r"<link[^>]*rel=[\"']stylesheet[\"']", html, re.I))
    single_ok = has_html and has_style and has_script and not has_ext_css
    out.append({"name": "single_file", "ok": single_ok,
                "detail": ("single file, inline <style> + <script>"
                           if single_ok else
                           "need <html> + inline <style> + inline <script>, no external stylesheet")})

    # --- No external URLs (1) ---
    ext = []
    if re.search(r"https?://", html):
        ext.append("http(s):// URL")
    if re.search(r"""src\s*=\s*["']//""", html):
        ext.append("protocol-relative src")
    if re.search(r"""<img[^>]*src\s*=\s*["']https?:""", html, re.I):
        ext.append("external <img>")
    if re.search(r"\bfetch\s*\(", html):
        ext.append("fetch()")
    if re.search(r"XMLHttpRequest", html):
        ext.append("XMLHttpRequest")
    if re.search(r"@import", html):
        ext.append("@import")
    out.append({"name": "no_external_urls", "ok": not ext,
                "detail": ("no external URLs" if not ext
                           else f"external reference(s): {', '.join(ext)}")})

    # --- Title (2) ---
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    title = (m.group(1).strip() if m else "")
    out.append({"name": "has_title", "ok": bool(title),
                "detail": (f"title: {title[:60]!r}" if title else "MISSING: <title>")})
    centred = bool(re.search(r"text-align\s*:\s*center", html, re.I))
    out.append({"name": "title_centred", "ok": centred,
                "detail": ("title centred (text-align: center present)"
                           if centred else "title not centred")})

    # --- Dark theme (1) ---
    dark = _has_dark_background(html)
    out.append({"name": "dark_theme", "ok": dark,
                "detail": ("dark background colour present" if dark
                           else "no dark background colour found")})

    # --- Controls (1) ---
    controls = {c: _find_button(html, c) for c in ("Play", "Pause", "Restart", "Step")}
    missing = [c for c, ok in controls.items() if not ok]
    out.append({"name": "controls_present", "ok": not missing,
                "detail": ("Play/Pause/Restart/Step buttons present" if not missing
                           else f"MISSING button(s): {', '.join(missing)}")})

    # --- Stage indicator (1) ---
    indicator = bool(re.search(r"stage", low)) and bool(
        re.search(r"id=[\"'][^\"']*stage[^\"']*[\"']", html, re.I)
        or re.search(r"Stage\s*\d", text))
    out.append({"name": "stage_indicator", "ok": indicator,
                "detail": ("stage indicator present" if indicator
                           else "MISSING: stage indicator (id or 'Stage N' text)")})

    # --- Pipeline terms (1) ---
    missing_terms = [t for t in PIPELINE_TERMS if not _word_present(text_low, t)]
    out.append({"name": "pipeline_terms", "ok": not missing_terms,
                "detail": ("pipeline terms present" if not missing_terms
                           else f"MISSING term(s): {', '.join(missing_terms)}")})

    # --- Forbidden terms (1) ---
    found_forbidden = []
    for term in FORBIDDEN_TERMS:
        if term in ("tic", "cnc"):
            if re.search(rf"\b{term}\b", text_low):
                found_forbidden.append(term)
        elif term in text_low:
            found_forbidden.append(term)
    out.append({"name": "no_forbidden_terms",
                "ok": not found_forbidden,
                "detail": ("no forbidden terms" if not found_forbidden
                           else f"forbidden term(s) present: {', '.join(found_forbidden)}")})

    # --- Stage nodes (1) ---
    node_hits = len(re.findall(
        r"""(?:class|id|data-stage|data-node)\s*=\s*["'][^"']*(?:node|stage)[^"']*["']""",
        html, re.I))
    # Also count SVG groups / elements that look like nodes.
    node_hits += len(re.findall(r"<g[^>]*(?:class|id)\s*=\s*[\"'][^\"']*node", html, re.I))
    nodes_ok = node_hits >= 5
    out.append({"name": "has_stage_nodes", "ok": nodes_ok,
                "detail": f"{node_hits} node-like elements (need >= 5)"})

    # --- Animation (1) ---
    animated = ("@keyframes" in low) or ("requestanimationframe" in low)
    out.append({"name": "has_animation", "ok": animated,
                "detail": ("animation present (@keyframes / requestAnimationFrame)"
                           if animated else "no animation found")})

    # --- Minimum content (1) ---
    out.append({"name": "min_content", "ok": words >= 300,
                "detail": f"{words} visible words (need >= 300)"})
    return out


def _stage_number(text: str) -> int | None:
    """First integer in a stage indicator string ('Stage 3/9' -> 3)."""
    m = re.search(r"(\d+)", text or "")
    return int(m.group(1)) if m else None


def browser_checks(html_path: Path) -> list[dict]:
    """6 browser checks, run with Playwright (Chromium) when available.

    Mirrors the M1 mermaid render check: when the tooling is absent the
    checks are recorded as not-run (ok None), never as a pass or a fail.
    The checks click the real controls and read the stage indicator, so
    dead or fake controls fail here even when the static checks pass.
    """
    names = ["browser_loads", "browser_play_advances", "browser_step_advances_one",
             "browser_pause_stops", "browser_restart_resets",
             "browser_stage_indicator_updates"]

    def _not_run(detail: str) -> list[dict]:
        return [{"name": n, "ok": None, "detail": detail} for n in names]

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return _not_run("playwright not installed; browser checks not run")

    out = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            errors: list[str] = []
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto(html_path.resolve().as_uri())
            page.wait_for_timeout(500)

            def stage_text() -> str:
                # Prefer an element whose id mentions "stage"; fall back to
                # any element whose text starts with "Stage".
                for sel in ("[id*='stage' i]", "[class*='stage' i]"):
                    try:
                        el = page.locator(sel).first
                        if el.count() and el.inner_text().strip():
                            return el.inner_text().strip()
                    except Exception:
                        pass
                try:
                    body = page.inner_text("body")
                except Exception:
                    return ""
                for line in body.splitlines():
                    if line.strip().lower().startswith("stage"):
                        return line.strip()
                return ""

            def click(label: str) -> bool:
                try:
                    page.get_by_role("button", name=re.compile(label, re.I)).first.click(timeout=2000)
                    return True
                except Exception:
                    try:
                        page.locator(f"button:has-text('{label}')").first.click(timeout=2000)
                        return True
                    except Exception:
                        return False

            out.append({"name": "browser_loads", "ok": not errors,
                        "detail": ("no console/page errors" if not errors
                                   else f"console error(s): {errors[:2]}")})

            # Step advances exactly one stage.
            initial = stage_text()
            n0 = _stage_number(initial)
            stepped = click("Step")
            page.wait_for_timeout(300)
            after_step = stage_text()
            n1 = _stage_number(after_step)
            if not stepped:
                step_ok, step_detail = False, "Step button not clickable"
            elif n0 is not None and n1 is not None:
                step_ok = (n1 == n0 + 1)
                step_detail = f"stage {n0} -> {n1} after Step"
            else:
                step_ok = (after_step != initial and bool(after_step))
                step_detail = f"stage text changed after Step: {after_step[:60]!r}"
            out.append({"name": "browser_step_advances_one", "ok": step_ok,
                        "detail": step_detail})

            # Restart returns to stage 1 (or the first stage).
            restarted = click("Restart")
            page.wait_for_timeout(300)
            after_restart = stage_text()
            nr = _stage_number(after_restart)
            if not restarted:
                restart_ok, restart_detail = False, "Restart button not clickable"
            elif nr is not None:
                restart_ok = (nr == 1)
                restart_detail = f"stage after Restart: {nr}"
            else:
                restart_ok = (after_restart == initial and bool(after_restart))
                restart_detail = f"stage text after Restart: {after_restart[:60]!r}"
            out.append({"name": "browser_restart_resets", "ok": restart_ok,
                        "detail": restart_detail})

            # Play auto-advances. 3s: slow renders need longer than 1.5s
            # to visibly advance a stage.
            played = click("Play")
            page.wait_for_timeout(3000)
            after_play = stage_text()
            np_ = _stage_number(after_play)
            nr2 = _stage_number(stage_text())
            if not played:
                play_ok, play_detail = False, "Play button not clickable"
            elif np_ is not None and nr is not None:
                play_ok = (np_ > nr)
                play_detail = f"stage {nr} -> {np_} after Play"
            else:
                play_ok = (after_play != after_restart and bool(after_play))
                play_detail = f"stage text changed after Play: {after_play[:60]!r}"
            out.append({"name": "browser_play_advances", "ok": play_ok,
                        "detail": play_detail})

            # Pause stops auto-advance.
            paused = click("Pause")
            page.wait_for_timeout(200)
            before_wait = stage_text()
            page.wait_for_timeout(1500)
            after_wait = stage_text()
            if not paused:
                pause_ok, pause_detail = False, "Pause button not clickable"
            else:
                pause_ok = (before_wait == after_wait)
                pause_detail = ("stage unchanged while paused" if pause_ok
                                else f"stage kept moving while paused: {before_wait[:40]!r} -> {after_wait[:40]!r}")
            out.append({"name": "browser_pause_stops", "ok": pause_ok,
                        "detail": pause_detail})

            # Stage indicator updates to match the current stage.
            indicator_ok = bool(stage_text()) and (
                _stage_number(stage_text()) is not None
                or "stage" in stage_text().lower())
            out.append({"name": "browser_stage_indicator_updates",
                        "ok": indicator_ok,
                        "detail": (f"stage indicator reads: {stage_text()[:60]!r}"
                                   if indicator_ok else "stage indicator missing/empty")})
            browser.close()
    except Exception as e:
        return _not_run(f"browser check error: {e}")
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
    html_path = out_dir / OUTPUT_NAME
    html_path.write_text(html)
    checks = static_checks(html) + browser_checks(html_path)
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
        "milestone": "M4",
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
