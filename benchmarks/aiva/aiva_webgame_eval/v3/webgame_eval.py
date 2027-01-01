#!/usr/bin/env python3
"""Web-Game v3 runner: one-pass (Track A) vs autonomous refinement (Track B).

Same three games and frozen automated checks as v2 (copied into
<game>/<game>_checks.py, stable IDs, denominator fixed); v3 measures what
v2 cannot: visual quality (human rubric, RUBRIC.md) and whether a model
improves its own game over up to five passes with only automated feedback.
Protocol: README.md. v1/v2 are untouched and v3 scores are not comparable
with either.

Endpoint-agnostic: any OpenAI-compatible /chat/completions server, no
hardcoded model roster. v2 reused Archie's single-prompt transport; v3
carries its own because refinement passes need feedback messages and an
optional screenshot, which that transport cannot send. Request shape,
generation.json and checks.json fields follow v2 where possible
(no VRAM sampling -- recorded as null, see README limitations).
"""
from __future__ import annotations

import argparse
import base64
import difflib
import hashlib
import importlib.util
import json
import os
import statistics
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUITE_VERSION = "v3"
GAMES = ("restaurant", "pacman", "hero")
# v2 per-scenario generation copy names, kept for readers that expect them.
GENERATION_NAME = {"restaurant": "generation_rest.json",
                   "pacman": "generation_pacman.json",
                   "hero": "generation_hero.json"}
MAX_PASSES = 5
CHECKPOINTS = (1, 3, 5)
TAIL_CHECKS = ("zero_browser_errors", "no_network_requests")

# Priorities, not rigid assignments: a model may fix a crash on the visual
# pass or polish art while fixing function. Pass 1 is the bare game prompt,
# byte-identical in both tracks and with no mention of refinement, so
# Track A and Track B pass 1 are the same measurement.
PASS_PRIORITY = {
    2: "self-review and fix: re-read your game against the specification, "
       "find your own bugs, broken rules and unfinished pieces, and fix them",
    3: "functional completeness: every rule, state, control and DOM contract "
       "item in the specification working end to end, no console errors",
    4: "visual quality: art direction, detailed background/foreground, "
       "shadows, lighting, depth, animation, distinctive characters, "
       "polished typography and UI, no placeholders and no clutter",
    5: "final: play it in your head start to finish, fix anything still "
       "broken or ugly, and ship the finished game",
}


def load_game(game):
    spec = importlib.util.spec_from_file_location(
        f"webgame_v3_{game}_checks", HERE / game / f"{game}_checks.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def resolve_temperature(value):
    """v2 baseline: explicit --temperature, else env AIVA_ARCHIE_TEMP, else 0."""
    if value is not None:
        return float(value)
    env = os.environ.get("AIVA_ARCHIE_TEMP")
    return float(env) if env not in (None, "") else 0.0


def runner_commit(explicit=None):
    if explicit:
        return explicit
    try:
        out = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or None
    except Exception:
        return None


def provenance(cfg):
    return {
        "suite": "aiva_webgame_eval", "suite_version": SUITE_VERSION,
        "model": cfg.get("model"), "quant": cfg.get("quant"),
        "endpoint": cfg.get("base_url"), "backend": cfg.get("backend"),
        "temperature": cfg.get("temperature"), "ctx": cfg.get("ctx"),
        "kv_cache": cfg.get("kv"), "harness_level": cfg.get("harness_level"),
        "runner_commit": cfg.get("runner_commit"),
        "exclusive_server": bool(cfg.get("exclusive_server")),
        "vision_feedback": bool(cfg.get("vision")),
    }


# --- transport (OpenAI-compatible, streamed like v2) ------------------------

def chat_url(base_url):
    base = base_url.rstrip("/")
    return base if base.endswith("/chat/completions") else base + "/chat/completions"


def build_request(cfg, messages):
    req = {"model": cfg["model"], "temperature": cfg["temperature"], "top_p": 1.0,
           "max_tokens": cfg["max_tokens"], "stream": True, "messages": messages}
    # Same backend spellings v2's Archie transport sent. A plain
    # OpenAI-compatible server gets no vendor fields.
    if cfg.get("backend") == "rustingstrata":
        req["thinking_budget"] = cfg["reasoning_budget"]
    elif cfg.get("backend") == "llamacpp":
        req["reasoning_effort"] = cfg.get("reasoning_effort", "medium")
        req["reasoning_budget_tokens"] = cfg["reasoning_budget"]
    return req


def redact_request(req):
    """Copy for generation.json: screenshot bytes replaced by their hash."""
    out = json.loads(json.dumps(req))
    for msg in out.get("messages", []):
        if isinstance(msg.get("content"), list):
            for part in msg["content"]:
                url = (part.get("image_url") or {}).get("url", "")
                if url.startswith("data:"):
                    part["image_url"]["url"] = (
                        f"data:image/png;base64,<{len(url)} chars, "
                        f"sha256 {hashlib.sha256(url.encode()).hexdigest()}>")
    return out


def complete(cfg, messages, opener=urllib.request.urlopen):
    """One generation. Returns (html, generation_dict in v2's shape)."""
    req = build_request(cfg, messages)
    http = urllib.request.Request(
        chat_url(cfg["base_url"]), data=json.dumps(req).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + cfg.get(
                     "api_key", os.environ.get("OPENAI_API_KEY", "EMPTY"))})
    started = time.perf_counter()
    ttft = None
    content, reasoning, usage, finish, plain = [], [], None, None, []
    try:
        with opener(http, timeout=cfg.get("request_timeout", 1800)) as resp:
            for raw in resp:
                line = raw.decode("utf-8", "replace").strip()
                if not line:
                    continue
                if not line.startswith("data:"):
                    plain.append(line)  # non-streaming server: whole JSON body
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                chunk = json.loads(data)
                if ttft is None:
                    ttft = time.perf_counter() - started
                usage = chunk.get("usage") or usage
                for choice in chunk.get("choices") or []:
                    delta = choice.get("delta") or choice.get("message") or {}
                    if delta.get("content"):
                        content.append(delta["content"])
                    if delta.get("reasoning_content"):
                        reasoning.append(delta["reasoning_content"])
                    finish = choice.get("finish_reason") or finish
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"endpoint HTTP {exc.code}: "
                           f"{exc.read().decode('utf-8', 'replace')[:500]}") from exc
    if plain and not content:
        body = json.loads("\n".join(plain))
        choice = (body.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        content = [message.get("content") or ""]
        reasoning = [message.get("reasoning_content") or ""]
        usage, finish = body.get("usage"), choice.get("finish_reason")
    elapsed = time.perf_counter() - started
    html = "".join(content)
    message = {"role": "assistant", "content": html}
    if "".join(reasoning):
        message["reasoning_content"] = "".join(reasoning)
    decode = elapsed - ttft if ttft is not None else None
    tokens = (usage or {}).get("completion_tokens")
    generation = {
        "elapsed_s": elapsed, "ttft_s": ttft, "decode_time_s": decode,
        "decode_tok_s": (tokens / decode) if tokens and decode else None,
        "usage": usage, "finish_reason": finish, "vram": None,
        "request": redact_request(req),
        "response": {"choices": [{"message": message, "finish_reason": finish}],
                     "usage": usage},
    }
    return html, generation


# --- checks -----------------------------------------------------------------

def expected_check_names(module):
    return (["html_only", "inline_style_script"]
            + list(module.CANONICAL_BROWSER_CHECKS)
            + ["browser_scenario_completed"] + list(TAIL_CHECKS))


def ensure_denominator(module, checks, missing_detail="skipped: not recorded"):
    """Exactly the canonical IDs, in canonical order, on every run.

    The check modules already backfill aborts and always record
    browser_scenario_completed; this is the belt to that braces, and the
    path a missing browser takes, so no run can file a smaller (or larger)
    denominator than another.
    """
    by_name = {}
    for c in checks:
        by_name.setdefault(c["name"], {"name": c["name"], "ok": bool(c["ok"]),
                                       "detail": c.get("detail", "")})
    return [by_name.get(n, {"name": n, "ok": False, "detail": missing_detail})
            for n in expected_check_names(module)]


def capture_missing_screenshots(path):
    """Desktop+mobile shots for a pass whose scenario died before taking them.

    Same Playwright mechanism and viewports as the v2 checks, initial page
    only (no scripted play). Returns an error string or None; never raises.
    """
    wanted = [(path.with_suffix(".desktop.png"), {"width": 1440, "height": 900}),
              (path.with_suffix(".mobile.png"), {"width": 390, "height": 844})]
    wanted = [(p, v) for p, v in wanted if not p.exists()]
    if not wanted:
        return None
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            try:
                for shot, viewport in wanted:
                    page = browser.new_page(viewport=viewport)
                    page.route("**/*", lambda r: r.abort()
                               if r.request.url.startswith(("http:", "https:"))
                               else r.continue_())
                    page.goto(path.resolve().as_uri(), wait_until="load")
                    page.screenshot(path=str(shot), full_page=viewport["width"] < 500)
                    page.close()
            finally:
                browser.close()
        return None
    except Exception as exc:  # browser missing/broken: recorded, not fatal
        return f"{type(exc).__name__}: {exc}"[:500]


def evaluate(module, path, html, browser_check_fn=None, screenshot_fn=None):
    """Static + browser checks and screenshots for one artifact."""
    checks = module.static_checks(html)
    browser_available, browser_error = True, None
    try:
        checks += (browser_check_fn or module.browser_checks)(path)
    except Exception as exc:
        # Browser never launched (broken environment, not a model failure).
        # v2 aborted with nothing written; v3 keeps the artifact and a
        # full-denominator record flagged score_banked=False, and the CLI
        # still exits 2 -- a rerun in a healthy env is the only next step.
        browser_available = False
        browser_error = f"{type(exc).__name__}: {exc}"[:500]
    checks = ensure_denominator(
        module, checks,
        "skipped: browser unavailable" if not browser_available
        else "skipped: not recorded")
    shot_error = None
    if browser_available:
        shot_error = (screenshot_fn or capture_missing_screenshots)(path)
    screenshots = {}
    for kind in ("desktop", "mobile"):
        shot = path.with_suffix(f".{kind}.png")
        screenshots[kind] = shot.name if shot.exists() else None
    return {"checks": checks, "browser_available": browser_available,
            "browser_error": browser_error, "screenshots": screenshots,
            "screenshot_error": shot_error}


def critical_ok(module, checks):
    by_name = {c["name"]: c["ok"] for c in checks}
    return all(by_name.get(n) for n in module.CRITICAL_CHECKS)


# --- refinement feedback ----------------------------------------------------

def feedback_text(checks):
    """All a Track B model is told: check names pass/fail + console errors.

    No checker source, no check details (they can carry expected values
    beyond the specification), no human comments.
    """
    lines = [f"- {c['name']}: {'pass' if c['ok'] else 'fail'}" for c in checks]
    errors = next((c.get("detail", "") for c in checks
                   if c["name"] == "zero_browser_errors"), "")
    return ("Automated check results for your previous version "
            "(names and pass/fail only):\n" + "\n".join(lines)
            + "\n\nBrowser console errors:\n" + (errors or "(none)"))


def refinement_messages(module, pass_no, previous_html, checks,
                        screenshot=None, vision=False):
    """Messages for pass >=2, plus what feedback was actually attached."""
    text = f"""You are refining a game you wrote yourself. This is pass {pass_no} of at most {MAX_PASSES} (pass 1 was your first version). Priority for this pass: {PASS_PRIORITY[pass_no]}. That is a priority, not a restriction -- fix anything else that needs it, and never break something that already works.

{feedback_text(checks)}

Return the COMPLETE revised game and nothing else: ONLY <!DOCTYPE html> through </html>, without markdown fences, planning notes, explanations, or a diff. One self-contained HTML file, no internet, CDN, external APIs or downloads, meeting the specification below exactly, including its visual quality bar and DOM test contract.

SPECIFICATION
{module.PROMPT}
YOUR PREVIOUS VERSION
{previous_html}
"""
    attached = bool(vision and screenshot and Path(screenshot).exists())
    if attached:
        data = base64.b64encode(Path(screenshot).read_bytes()).decode()
        content = [{"type": "text", "text": text + "\nA desktop screenshot of "
                    "your previous version is attached; judge its visual "
                    "quality yourself.\n"},
                   {"type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{data}"}}]
    else:
        content = text
    record = {"check_names_pass_fail": True, "console_errors": True,
              "checker_source": False, "human_feedback": False,
              "vision_requested": bool(vision),
              "screenshot_attached": attached,
              "screenshot": Path(screenshot).name if attached else None}
    return [{"role": "user", "content": content}], record


# --- metrics ----------------------------------------------------------------

def diff_stat(previous, current):
    if previous is None:
        return None
    old, new = previous.splitlines(), current.splitlines()
    added = removed = 0
    for line in difflib.unified_diff(old, new, n=0, lineterm=""):
        if line.startswith("+") and not line.startswith("+++"):
            added += 1
        elif line.startswith("-") and not line.startswith("---"):
            removed += 1
    changed = added + removed
    return {"added_lines": added, "removed_lines": removed,
            "changed_lines": changed,
            "diff_ratio": changed / max(1, len(old) + len(new)),
            "previous_lines": len(old), "lines": len(new),
            "identical": previous == current}


def negligible_improvement(previous_pass, current_pass):
    """No automated gain AND barely any edit.

    The edit half matters: a visual pass that rewrites the art without
    moving the check count is real work, not a reason to stop.
    """
    if current_pass["passed"] > previous_pass["passed"]:
        return False
    diff = current_pass.get("diff") or {}
    return diff.get("changed_lines", 0) <= 20 or diff.get("diff_ratio", 0) < 0.02


def regressions(previous_checks, checks):
    before = {c["name"]: c["ok"] for c in previous_checks}
    return [c["name"] for c in checks if before.get(c["name"]) and not c["ok"]]


def _compact(p):
    return {k: p.get(k) for k in
            ("pass", "passed", "total", "critical_ok", "scenario_complete",
             "checkpoint", "elapsed_s", "generation_elapsed_s",
             "check_elapsed_s", "usage", "bytes", "diff", "screenshots",
             "regressions_from_previous", "artifact", "browser_available")}


def summarize(module, cfg, track, label, passes, early_stop, wanted=None):
    first, final = passes[0], passes[-1]
    usage = [p["usage"] for p in passes if p.get("usage")]
    return {
        "label": label, "game": module.GAME, "track": track,
        "suite_version": SUITE_VERSION, "provenance": provenance(cfg),
        "prompt_sha256": hashlib.sha256(module.PROMPT.encode()).hexdigest(),
        "critical_checks": list(module.CRITICAL_CHECKS),
        "actual_passes": len(passes), "max_passes": wanted or (1 if track == "a" else MAX_PASSES),
        "early_stop": early_stop,
        "score_banked": all(p["browser_available"] for p in passes),
        "initial": {"passed": first["passed"], "total": first["total"]},
        "final": {"passed": final["passed"], "total": final["total"],
                  "pass": final["pass"]},
        "improvement": {
            "passed_delta": final["passed"] - first["passed"],
            "fraction_delta": (final["passed"] / final["total"]
                               - first["passed"] / first["total"])},
        "per_pass": [_compact(p) for p in passes],
        "checkpoints": {str(n): next(({"passed": p["passed"], "total": p["total"]}
                                      for p in passes if p["pass"] == n), None)
                        for n in CHECKPOINTS},
        "passes_to_acceptable": next(
            (p["pass"] for p in passes if p["critical_ok"]), None),
        "regression_count": sum(len(p["regressions_from_previous"]) for p in passes),
        "total_time_s": sum(p["elapsed_s"] for p in passes),
        "total_tokens": (sum(u.get("total_tokens", 0) for u in usage)
                         if usage else None),
        # Human scores are never invented here and never blended with the
        # automated fraction (RUBRIC.md). Track B: review pass 1 and the
        # final pass (5, or the early-stop pass).
        "visual_judge": None,
        "human_review": {"pass_1": None,
                         "final": None if track == "b" else "same as pass_1"},
    }


def summarize_repeats(summaries):
    """Track A repeats: playable n/N and medians. Never the best run."""
    playable = sum(1 for s in summaries if s["passes_to_acceptable"] == 1)
    return {
        "repeats": len(summaries),
        "playable": f"{playable}/{len(summaries)}", "playable_n": playable,
        "median_passed": statistics.median(s["final"]["passed"] for s in summaries),
        "total_checks": summaries[0]["final"]["total"],
        "median_total_time_s": statistics.median(s["total_time_s"] for s in summaries),
        "score_banked": all(s["score_banked"] for s in summaries),
        "runs": [{"repeat": i + 1, "passed": s["final"]["passed"],
                  "total": s["final"]["total"],
                  "playable": s["passes_to_acceptable"] == 1,
                  "total_time_s": s["total_time_s"]}
                 for i, s in enumerate(summaries)],
        "note": "median and playable n/N only; no best-of-N selection",
        "visual_judge": None,
    }


# --- running ----------------------------------------------------------------

def run_track(module, cfg, track, label, run_dir, generate=None,
              browser_check_fn=None, screenshot_fn=None, html_source=None,
              max_passes=MAX_PASSES):
    """One game, one track, into a fresh run_dir. Returns the summary."""
    if run_dir.exists() and any(run_dir.iterdir()):
        raise FileExistsError(f"use a fresh output/label; {run_dir} is not empty")
    run_dir.mkdir(parents=True, exist_ok=True)
    wanted = 1 if track == "a" else max_passes
    passes, previous_html, previous_checks = [], None, None
    early_stop = {"stopped": False, "reason": None}
    negligible_streak = 0

    for pass_no in range(1, wanted + 1):
        started = time.perf_counter()
        pass_dir = run_dir / f"pass-{pass_no}"
        pass_dir.mkdir()
        feedback = None
        if html_source is not None:
            html, generation = html_source, None
        else:
            if pass_no == 1:
                messages = [{"role": "user", "content": module.PROMPT}]
            else:
                shot = (run_dir / f"pass-{pass_no - 1}"
                        / f"{module.GAME}.desktop.png")
                messages, feedback = refinement_messages(
                    module, pass_no, previous_html, previous_checks,
                    screenshot=shot, vision=cfg.get("vision"))
            html, generation = (generate or complete)(cfg, messages)
        generation_elapsed = time.perf_counter() - started
        path = pass_dir / f"{module.GAME}.html"
        path.write_text(html)  # raw response, prose/fences and all, as v2
        if generation is not None:
            (pass_dir / "generation.json").write_text(
                json.dumps(generation, indent=2) + "\n")
        if feedback is not None:
            (pass_dir / "feedback.json").write_text(
                json.dumps(feedback, indent=2) + "\n")
        check_started = time.perf_counter()
        result = evaluate(module, path, html, browser_check_fn, screenshot_fn)
        checks = result["checks"]
        report = {
            "label": label, "model": cfg.get("model"), "game": module.GAME,
            "track": track, "pass": pass_no, "suite_version": SUITE_VERSION,
            "prompt_sha256": hashlib.sha256(module.PROMPT.encode()).hexdigest(),
            "settings": {"max_tokens": cfg.get("max_tokens"),
                         "reasoning_budget": cfg.get("reasoning_budget"),
                         "reasoning_effort": (cfg.get("reasoning_effort")
                                              if cfg.get("backend") == "llamacpp"
                                              else None),
                         "backend": cfg.get("backend"),
                         "temperature": cfg.get("temperature")},
            "provenance": provenance(cfg), "feedback": feedback,
            "checkpoint": pass_no in CHECKPOINTS,
            "elapsed_s": time.perf_counter() - started,
            "generation_elapsed_s": generation_elapsed,
            "check_elapsed_s": time.perf_counter() - check_started,
            "usage": (generation or {}).get("usage"),
            "bytes": len(html.encode()), "artifact": f"pass-{pass_no}/{path.name}",
            "diff": diff_stat(previous_html, html),
            "passed": sum(c["ok"] is True for c in checks), "total": len(checks),
            "checks": checks, "critical_ok": critical_ok(module, checks),
            "scenario_complete": next(c["ok"] for c in checks
                                      if c["name"] == "browser_scenario_completed"),
            "regressions_from_previous": (regressions(previous_checks, checks)
                                          if previous_checks else []),
            "visual_judge": None, **{k: result[k] for k in
                                     ("browser_available", "browser_error",
                                      "screenshots", "screenshot_error")},
        }
        (pass_dir / "checks.json").write_text(json.dumps(report, indent=2) + "\n")
        passes.append(report)
        previous_html, previous_checks = html, checks

        if not result["browser_available"]:
            early_stop = {"stopped": pass_no < wanted,
                          "reason": "browser unavailable; no score banked"}
            break
        if track == "b" and pass_no > 1:
            negligible_streak = (negligible_streak + 1
                                 if negligible_improvement(passes[-2], report) else 0)
            if (pass_no < wanted and report["critical_ok"]
                    and negligible_streak >= 2):
                early_stop = {"stopped": True, "reason":
                              "critical checks pass and two consecutive "
                              "negligible improvements"}
                break

    summary = summarize(module, cfg, track, label, passes, early_stop, wanted)
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    # v2-shaped copies of the final pass at the run root.
    (run_dir / f"{label}.checks.json").write_text(
        json.dumps(passes[-1], indent=2) + "\n")
    final_generation = run_dir / f"pass-{passes[-1]['pass']}" / "generation.json"
    if final_generation.exists():
        for name in ("generation.json", GENERATION_NAME[module.GAME]):
            (run_dir / name).write_bytes(final_generation.read_bytes())
    return summary


def build_parser(game=None):
    ap = argparse.ArgumentParser(description=__doc__)
    if game is None:
        # Not required=True: dashboard flag discovery is textual
        # and cannot see the conditional; main() errors when absent.
        ap.add_argument("--game", choices=GAMES, default=None)
    ap.add_argument("--track", choices=["a", "b", "one-pass", "multi-pass"],
                    default="a",
                    help="a/one-pass (default) or b/multi-pass (max 5). "
                    "Default exists so the dashboard (which has no "
                    "track field) can queue Track A runs; pass "
                    "explicitly for anything else.")
    ap.add_argument("--base-url", help="OpenAI-compatible base, e.g. http://127.0.0.1:18080/v1")
    ap.add_argument("--model")
    ap.add_argument("--quant", help="quantisation on record, e.g. IQ3_XXS")
    ap.add_argument("--label", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--html", type=Path,
                    help="check an existing HTML file (Track A, no generation)")
    ap.add_argument("--repeats", type=int, default=1,
                    help="Track A only: N one-pass runs, playable n/N + median")
    ap.add_argument("--max-passes", type=int, default=MAX_PASSES,
                    help="Track B cap, 1-5 (protocol is 5; less is non-canonical)")
    ap.add_argument("--vision", action="store_true",
                    help="attach the previous desktop screenshot to refinement "
                         "passes (only for a vision model; recorded)")
    ap.add_argument("--ctx", type=int, default=131072, help="server ctx on record")
    ap.add_argument("--kv", choices=["f16", "q4"], default="q4",
                    help="KV cache on record (f16 and q4 runs are not comparable)")
    ap.add_argument("--harness-level", choices=["minimum", "full"], default="minimum")
    ap.add_argument("--exclusive-server", action=argparse.BooleanOptionalAction,
                    default=False, help="this run had the server to itself")
    ap.add_argument("--runner-commit", help="default: git HEAD here, if any")
    ap.add_argument("--max-tokens", type=int, default=32768)
    ap.add_argument("--reasoning-budget", type=int, default=4096)
    ap.add_argument("--temperature", type=float, default=None,
                    help="default: env AIVA_ARCHIE_TEMP, else 0")
    ap.add_argument("--reasoning-effort", default="medium")
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata", "openai"],
                    default="llamacpp")
    ap.add_argument("--request-timeout", type=int, default=1800)
    return ap


def main(argv=None, game=None):
    ap = build_parser(game)
    args = ap.parse_args(argv)
    game = game or args.game
    if game is None:
        ap.error("--game is required (or use a per-game wrapper runner)")
    track = {"a": "a", "one-pass": "a", "b": "b", "multi-pass": "b"}[args.track]
    if Path(args.label).name != args.label or args.label in (".", ".."):
        ap.error("label must be a filename component")
    if not args.html and not (args.base_url and args.model):
        ap.error("provide --html, or both --base-url and --model")
    if args.html and track != "a":
        ap.error("--html is a single existing artifact: Track A only")
    if track == "b" and args.repeats != 1:
        ap.error("--repeats is Track A only")
    if args.html and args.repeats != 1:
        ap.error("--html is one existing artifact; --repeats needs generation")
    if not 1 <= args.max_passes <= MAX_PASSES:
        ap.error(f"--max-passes must be 1-{MAX_PASSES}")
    if args.repeats < 1:
        ap.error("--repeats must be >= 1")
    cfg = {"base_url": args.base_url, "model": args.model, "quant": args.quant,
           "temperature": resolve_temperature(args.temperature),
           "ctx": args.ctx, "kv": args.kv, "harness_level": args.harness_level,
           "exclusive_server": args.exclusive_server, "vision": args.vision,
           "runner_commit": runner_commit(args.runner_commit),
           "max_tokens": args.max_tokens, "reasoning_budget": args.reasoning_budget,
           "reasoning_effort": args.reasoning_effort, "backend": args.backend,
           "request_timeout": args.request_timeout}
    module = load_game(game)
    run_dir = args.output / f"{args.label}-{game}-v3-track-{track}"
    try:
        if args.repeats > 1:
            summaries = [run_track(module, cfg, track, args.label,
                                   run_dir / f"repeat-{i}")
                         for i in range(1, args.repeats + 1)]
            result = {"label": args.label, "game": game, "track": track,
                      "provenance": provenance(cfg),
                      **summarize_repeats(summaries)}
            (run_dir / "repeats_summary.json").write_text(
                json.dumps(result, indent=2) + "\n")
            banked = result["score_banked"]
            clean = all(s["final"]["passed"] == s["final"]["total"] for s in summaries)
        else:
            result = run_track(module, cfg, track, args.label, run_dir,
                               html_source=args.html.read_text() if args.html else None,
                               max_passes=args.max_passes)
            banked = result["score_banked"]
            clean = result["final"]["passed"] == result["final"]["total"]
    except FileExistsError as exc:
        ap.error(str(exc))
    print(json.dumps(result, indent=2))
    if not banked:
        print("ABORT: browser unavailable, no score banked (artifacts kept, "
              "score_banked=false)", flush=True)
        raise SystemExit(2)
    raise SystemExit(0 if clean else 1)  # v2 convention: 1 = not a full pass


if __name__ == "__main__":
    main()
