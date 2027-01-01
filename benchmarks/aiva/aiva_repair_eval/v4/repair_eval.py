#!/usr/bin/env python3
"""Repair loop: a model fixes its own filed failure, with the checker as judge.

Input is a completed Archie or restaurant output dir (label.html +
label.checks.json with at least one failed check). Each turn sends the broken
HTML plus the failed check names/details back to the same model with a fix
instruction, then re-runs the SAME checker from the originating suite.
Stops early when everything passes.

Usage:
  repair_eval.py --base-url http://127.0.0.1:8080/v1 --model agents-a1 \\
    --backend rustingstrata --suite restaurant \\
    --input benchmarks/aiva/aiva_webgame_eval/v2/results/agents-a1-v2-restaurant-32k \\
    --turns 2 --label agents-a1-v2-repair --output <outdir>
"""
from __future__ import annotations
import argparse
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCOREBOARD = HERE.parent.parent
REPAIR_TEMPLATE = (HERE / 'PROMPT.md').read_text()

# Cross-repair framing: the default template tells the model "You wrote ..."
# and "the full broken HTML you produced". When the input is another model's
# artifact (--cross), that false premise can derail weaker models, so swap
# both lines for neutral third-person wording. The repair instruction
# itself is byte-identical in both modes.
_CROSS_REPLACEMENTS = (
    ("You wrote a single self-contained HTML file, but it FAILED automated checks.",
     "Another model wrote a single self-contained HTML file, but it FAILED automated checks."),
    ("the full broken HTML you produced.",
     "the full broken HTML it produced."),
)


def cross_template():
    """Repair template with neutral authorship framing for cross-repair."""
    out = REPAIR_TEMPLATE
    for old, new in _CROSS_REPLACEMENTS:
        if old not in out:
            raise RuntimeError(f'repair PROMPT.md drifted; expected line missing: {old[:60]!r}')
        out = out.replace(old, new)
    return out


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_archie(mod, html, path):
    checks = mod.static_checks(html)
    bres = mod.browser_check(path)
    checks.append({"name": "browser_zero_errors", **{k: v for k, v in bres.items() if k in ('ok', 'detail', 'ran')}})
    dom = bres.get("dom", {})
    checks.append({"name": "non_blank_render",
                   "ok": bool((dom.get("pixel_std") or 0) > 5.0),
                   "detail": f"pixel_std={dom.get('pixel_std')}"})
    checks.append({"name": "has_drawn_content",
                   "ok": bool((dom.get("svg", 0) + dom.get("rect", 0) +
                               dom.get("circle", 0) + dom.get("path", 0)) > 5),
                   "detail": f"svg={dom.get('svg',0)} rect={dom.get('rect',0)} circle={dom.get('circle',0)} path={dom.get('path',0)}"})
    checks.append({"name": "has_real_motion",
                   "ok": bool((dom.get("motion_changed_pixels_pct") or 0) > 1.0),
                   "detail": f"{dom.get('motion_changed_pixels_pct')}% pixels changed after Play"})
    return checks


def check_restaurant(mod, html, path):
    checks = mod.static_checks(html)
    try:
        checks += mod.browser_checks(path)
    except Exception as exc:
        checks.append({'name': 'browser_available', 'ok': False, 'detail': str(exc)})
    return checks


SHIP_STATIC = [
    ('ship_reduced_motion',
     lambda h: '@media' in h.lower() and 'prefers-reduced-motion' in h.lower(),
     'prefers-reduced-motion media query present in CSS'),
    ('ship_focus_style',
     lambda h: ':focus-visible' in h.lower() or ':focus' in h.lower(),
     ':focus-visible/:focus style present in CSS'),
]


def ship_browser_checks(path, suite):
    """Shippability pack: warnings, keyboard, viewports, double-action."""
    from playwright.sync_api import sync_playwright
    checks, warnings = [], []

    def record(name, ok, detail=''):
        checks.append({'name': name, 'ok': bool(ok), 'detail': detail})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={'width': 1440, 'height': 900})
            page.on('console', lambda m: warnings.append(m.text) if m.type == 'warning' else None)
            page.on('pageerror', lambda e: warnings.append('pageerror: ' + str(e)))
            page.goto(path.resolve().as_uri(), wait_until='load')
            page.wait_for_timeout(1500)
            # All interactive elements reachable by Tab.
            n_interactive = page.evaluate(
                "() => document.querySelectorAll("
                "'button, a[href], input, select, textarea, [tabindex]:not([tabindex=\"-1\"]),"
                " [role=\"button\"]').length")
            seen, el = set(), None
            page.evaluate("() => { if (document.activeElement) document.activeElement.blur(); }")
            for _ in range(n_interactive + 2):
                page.keyboard.press('Tab')
                page.wait_for_timeout(120)
                tag = page.evaluate(
                    "() => { const e = document.activeElement; return e ? "
                    "(e.tagName + '|' + (e.id || e.getAttribute('data-table') || "
                    "e.getAttribute('data-action') || e.textContent.slice(0,12))) : 'none'; }")
                seen.add(tag)
            record('ship_keyboard_tab', len(seen) >= max(1, n_interactive),
                   f'tabbed through {len(seen)}/{n_interactive} interactives')
            # Enter activates the primary control.
            if suite == 'restaurant':
                page.keyboard.press('Shift+Tab')
                state0 = page.locator('#game-status').evaluate('(e) => ({...e.dataset})')
                page.locator('#start-day').focus()
                page.keyboard.press('Enter')
                page.wait_for_timeout(800)
                state1 = page.locator('#game-status').evaluate('(e) => ({...e.dataset})')
                record('ship_keyboard_activate', state1.get('phase') == 'running',
                       f"phase {state0.get('phase')} -> {state1.get('phase')} via keyboard")
                page.locator('#start-day').click()
                page.wait_for_timeout(500)
                state2 = page.locator('#game-status').evaluate('(e) => ({...e.dataset})')
                record('ship_double_action', state2.get('phase') == 'running',
                       f'double start-day keeps phase={state2.get("phase")}')
            else:
                t0 = page.evaluate(
                    "() => (document.body.innerText.match(/Stage\\s+\\d+\\s*\\/\\s*\\d+/i) || ['?'])[0]")
                play = page.locator("button:has-text('Play'), button:has-text('play'), "
                                    "#play, [data-action='play']").first
                try:
                    play.focus()
                    play.press('Enter')
                    page.wait_for_timeout(800)
                except Exception as exc:
                    record('ship_keyboard_activate', False, f'enter on Play failed: {exc}'[:300])
                    t1 = None
                else:
                    t1 = page.evaluate(
                        "() => (document.body.innerText.match(/Stage\\s+\\d+\\s*\\/\\s*\\d+/i) || ['?'])[0]")
                    record('ship_keyboard_activate', t1 != t0, f'stage {t0} -> {t1} via keyboard')
                try:
                    play.click()
                    page.wait_for_timeout(500)
                    record('ship_double_action', True, 'double Play press, no exception')
                except Exception as exc:
                    record('ship_double_action', False, str(exc)[:300])
            # Viewport overflow matrix on a fresh load each width.
            for w in (390, 768, 1440):
                page.set_viewport_size({'width': w, 'height': 800})
                page.goto(path.resolve().as_uri(), wait_until='load')
                page.wait_for_timeout(800)
                ok = page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                record(f'ship_viewport_{w}', ok, f'scrollWidth<=innerWidth at {w}px: {ok}')
        except Exception as exc:
            record('ship_harness', False, str(exc)[:500])
        finally:
            record('ship_no_warnings', not warnings, '; '.join(warnings)[:1000])
            browser.close()
    return checks


def score_key(checks):
    """Keep-last-good ranking: more passed wins; ties go to fewer failures.

    Passed count is primary (not fraction) so a shrunken denominator from
    an early-death run cannot outrank a fuller run that passed more checks.
    """
    passed = sum(1 for c in checks if c.get('ok') is True)
    failed = sum(1 for c in checks if not c.get('ok'))
    return (passed, -failed)


def is_better(checks, incumbent_checks):
    """True when checks strictly outrank the incumbent under score_key."""
    return score_key(checks) > score_key(incumbent_checks)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base-url', required=True)
    ap.add_argument('--model', required=True)
    ap.add_argument('--label', required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--suite', choices=['archie', 'restaurant', 'hero', 'pacman'], required=True)
    ap.add_argument('--input', type=Path, required=True,
                    help='Original (failed) output dir holding label.html + label.checks.json')
    ap.add_argument('--turns', type=int, default=2)
    ap.add_argument('--cross', action='store_true',
                    help='cross-repair: the input is another model\'s artifact, repaired '
                         'by this model. Uses neutral authorship framing and tags the '
                         'report with cross:true. Same turns, same checker.')
    ap.add_argument('--ship', action='store_true',
                    help='after functional recovery, grind ship-grade checks')
    ap.add_argument('--ship-turns', type=int, default=2)
    ap.add_argument('--max-tokens', type=int, default=32768)
    ap.add_argument('--reasoning-budget', type=int, default=4096)
    ap.add_argument('--reasoning-effort', default='medium')
    ap.add_argument('--backend', choices=['llamacpp', 'rustingstrata'], default='rustingstrata')
    ap.add_argument('--request-timeout', type=int, default=1800)
    ap.add_argument('--allow-clean-input', action='store_true',
                    help='if the input already passes, record a 0-turn result instead of aborting')
    args = ap.parse_args()
    if Path(args.label).name != args.label or args.label in ('.', '..'):
        ap.error('label must be a filename component')
    args.output.mkdir(parents=True, exist_ok=True)
    if (args.output / (args.label + '.html')).exists():
        ap.error('use a fresh output/label; existing artifacts are preserved')

    if args.suite == 'archie':
        suite_mod = load_module('archie_transport',
                                SCOREBOARD / 'aiva_archie_eval/v2/archie_eval.py')
        run_checks = check_archie
    elif args.suite == 'restaurant':
        suite_mod = load_module('restaurant_transport',
                                SCOREBOARD / 'aiva_webgame_eval/v2/restaurant/restaurant_eval.py')
        run_checks = check_restaurant
    elif args.suite == 'hero':
        suite_mod = load_module('hero_transport',
                                SCOREBOARD / 'aiva_webgame_eval/v2/hero/hero_eval.py')
        run_checks = check_restaurant
    else:
        suite_mod = load_module('pacman_transport',
                                SCOREBOARD / 'aiva_webgame_eval/v2/pacman/pacman_eval.py')
        run_checks = check_restaurant

    orig_htmls = [p for p in args.input.glob('*.html') if p.suffix == '.html']
    rep_paths = list(args.input.glob('*.checks.json'))
    # Suite-own artifact only: a WebGame results dir may hold multiple games.
    # For frozen single-source dirs (generic names) keep the only file.
    def _for_suite(paths, suffix):
        if args.suite == 'archie':
            return paths
        if args.suite == 'restaurant':
            out = [p for p in paths if not (p.name.endswith(f'-hero{suffix}') or p.name.endswith(f'-pacman{suffix}'))]
            return out or paths
        # hero/pacman: prefer matching suffix, fall back to any (frozen single-source)
        tag = f'-{args.suite}{suffix}'
        out = [p for p in paths if p.name.endswith(tag)]
        return out or paths
    orig_htmls = _for_suite(orig_htmls, '.html')
    rep_paths = _for_suite(rep_paths, '.checks.json')
    if not orig_htmls:
        ap.error(f'no suite .html in {args.input}')
    if not rep_paths:
        ap.error(f'no suite .checks.json in {args.input}')
    pairs = [(html, report) for html in orig_htmls for report in rep_paths
             if html.name.removesuffix('.html') == report.name.removesuffix('.checks.json')]
    if len(pairs) != 1:
        ap.error(f'expected exactly one matching HTML and checks pair for {args.suite}; found {len(pairs)}')
    html_path, report_path = pairs[0]
    orig_html = html_path.read_text()
    orig_report = json.loads(report_path.read_text())
    filed_passed, filed_total = orig_report.get('passed'), orig_report.get('total')
    failed0 = [c for c in orig_report.get('checks', []) if not c.get('ok')]
    if not failed0:
        if not args.allow_clean_input:
            ap.error('input already passes everything; nothing to repair')
        # Clean input: no repair turns needed. Fall through so the checker
        # re-scores the artifact with this run's ruler and writes a report
        # (turns_used=0, orig_failed=[]).

    transport = load_module('gen_transport',
                            SCOREBOARD / 'aiva_archie_eval/v2/archie_eval.py')
    started = time.perf_counter()
    html, turns_used = orig_html, 0
    # Same-ruler orig: re-score the input with this run's checker. The filed
    # report may come from a different suite revision (e.g. v3 archie /18 vs
    # this run's v2-derived /25), which would make orig->final deltas mix
    # rulers. The turn loop below re-checks with the same function, so the
    # turn-1 fresh score is the only comparable baseline.
    tmp0 = args.output / '_turn0_current.html'
    tmp0.write_text(html)
    cur0 = run_checks(suite_mod, html, tmp0)
    orig_passed = sum(1 for c in cur0 if c.get('ok') is True)
    orig_total = len(cur0)
    history = []
    # Keep-last-good: the original artifact is the incumbent. A repair
    # turn only replaces it by strictly outscoring it, so a later turn
    # that regresses (or crashes into prose) cannot destroy an earlier
    # turn's recovery. The loop still feeds each turn's own output to
    # the next turn; only the filed artifact is the best turn.
    best = {'turn': 0, 'html': html, 'checks': cur0}
    for turn in range(1, args.turns + 1):
        # Re-check current html so the failure list is always fresh.
        tmp_path = args.output / f'_turn{turn}_current.html'
        tmp_path.write_text(html)
        cur = run_checks(suite_mod, html, tmp_path)
        cur_failed = [{'name': c['name'], 'detail': str(c.get('detail', ''))[:800]}
                      for c in cur if not c.get('ok')]
        if not cur_failed:
            break
        failures_txt = '\n'.join(f"- {c['name']}: {c['detail']}" for c in cur_failed)
        template = cross_template() if args.cross else REPAIR_TEMPLATE
        prompt = (template
                  .replace('@@FAILURES@@', failures_txt)
                  .replace('@@HTML@@', html))
        transport.PROMPT = prompt
        turn_dir = args.output / f'turn{turn}'
        turn_dir.mkdir(parents=True, exist_ok=True)
        transport.complete(args.base_url, args.model, os.environ.get('OPENAI_API_KEY', 'EMPTY'),
                           args.max_tokens, args.request_timeout, turn_dir,
                           reasoning_effort=args.reasoning_effort,
                           no_reasoning_effort=args.backend == 'rustingstrata',
                           reasoning_budget=args.reasoning_budget, backend=args.backend)
        raw = json.loads((turn_dir / 'generation.json').read_text())
        html = raw['response']['choices'][0]['message'].get('content') or ''
        turns_used = turn
        # Cheap full re-check decides the stop, reusing the written file.
        (args.output / f'_turn{turn}_new.html').write_text(html)
        rec = run_checks(suite_mod, html, args.output / f'_turn{turn}_new.html')
        history.append({'turn': turn,
                        'failed_before': [c['name'] for c in cur_failed],
                        'passed': sum(1 for c in rec if c.get('ok') is True),
                        'total': len(rec)})
        if is_better(rec, best['checks']):
            best = {'turn': turn, 'html': html, 'checks': rec}
        if all(c.get('ok') for c in rec):
            break

    kept_turn = best['turn']
    html = best['html']
    final_path = args.output / (args.label + '.html')
    final_path.write_text(html)
    final_checks = best['checks']
    final_passed = sum(1 for c in final_checks if c.get('ok') is True)
    functional_ok = all(c.get('ok') for c in final_checks)

    ship_turns_used, ship_history, ship_final = 0, [], None
    if args.ship and functional_ok:
        for sturn in range(1, args.ship_turns + 1):
            ship_checks = [{'name': n, 'ok': bool(fn(html)),
                            'detail': detail} for n, fn, detail in SHIP_STATIC]
            ship_checks += ship_browser_checks(final_path, args.suite)
            ship_final = ship_checks
            if all(c.get('ok') for c in ship_checks):
                break
            ship_failures = '\n'.join(
                f"- {c['name']}: {c.get('detail','')}"[:800] for c in ship_checks
                if not c.get('ok'))
            template = cross_template() if args.cross else REPAIR_TEMPLATE
            prompt = (template
                      .replace('@@FAILURES@@',
                               'Functional checks already pass — do not break them.\n'
                               'Now fix these SHIP-GRADE issues:\n' + ship_failures)
                      .replace('@@HTML@@', html))
            transport.PROMPT = prompt
            prev_html, prev_checks = html, final_checks
            sdir = args.output / f'ship{sturn}'
            sdir.mkdir(parents=True, exist_ok=True)
            transport.complete(args.base_url, args.model,
                               os.environ.get('OPENAI_API_KEY', 'EMPTY'),
                               args.max_tokens, args.request_timeout, sdir,
                               reasoning_effort=args.reasoning_effort,
                               no_reasoning_effort=args.backend == 'rustingstrata',
                               reasoning_budget=args.reasoning_budget,
                               backend=args.backend)
            raw = json.loads((sdir / 'generation.json').read_text())
            html = raw['response']['choices'][0]['message'].get('content') or ''
            ship_turns_used = sturn
            ship_history.append({'ship_turn': sturn})
            final_path.write_text(html)
            final_checks = run_checks(suite_mod, html, final_path)
            if not all(c.get('ok') for c in final_checks):
                # Ship turn regressed functional: restore the last good
                # artifact and its checks, then stop.
                html, final_checks = prev_html, prev_checks
                final_path.write_text(html)
                break
        if ship_final is not None:
            final_path.write_text(html)
    report = {'label': args.label, 'model': args.model, 'suite': args.suite,
              'input': str(args.input),
              'cross': bool(args.cross),
              'orig_passed': orig_passed, 'orig_total': orig_total,
              'filed_passed': filed_passed, 'filed_total': filed_total,
              'orig_failed': [c['name'] for c in failed0],
              'turns_allowed': args.turns, 'turns_used': turns_used,
              'kept_turn': kept_turn,
              'history': history,
              'passed': final_passed, 'total': len(final_checks),
              'recovered': all(c.get('ok') for c in final_checks),
              'ship': None if ship_final is None else {
                  'turns_allowed': args.ship_turns, 'turns_used': ship_turns_used,
                  'history': ship_history,
                  'passed': sum(1 for c in ship_final if c.get('ok') is True),
                  'total': len(ship_final),
                  'recovered': all(c.get('ok') for c in ship_final),
                  'checks': ship_final},
              'settings': {'max_tokens': args.max_tokens,
                           'reasoning_budget': args.reasoning_budget,
                           'reasoning_effort': args.reasoning_effort
                           if args.backend == 'llamacpp' else None,
                           'backend': args.backend},
              'elapsed_s': time.perf_counter() - started,
              'bytes': len(html.encode()), 'checks': final_checks}
    (args.output / (args.label + '.checks.json')).write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in
                      ('label', 'model', 'suite', 'orig_passed', 'orig_total',
                       'orig_failed', 'turns_used', 'passed', 'total', 'recovered')}
                     | ({'ship': None} if report.get('ship') is None else
                        {'ship': {k: report['ship'][k] for k in
                                  ('turns_used', 'passed', 'total', 'recovered')}}),
                     indent=2))
    raise SystemExit(0 if report['recovered'] else 1)


if __name__ == '__main__':
    main()
