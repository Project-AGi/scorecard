#!/usr/bin/env python3
"""Generate and browser-test a self-contained frontier settlement game.

Third Web-Game scenario (v2), run sequentially after the restaurant
and Pac-Man games in the same run folder, separate files/scores per
game, no merged total. The difficult tier: a wandering warrior
discovers an abandoned settlement, rebuilds it, and defends it —
exploration, settlement, survival, and defence in one continuous game.

Screening eval, same shape as aiva_webgame_eval/v2: one greedy run,
scripted browser play against the DOM test contract in prompt.md.
Determinism comes from the prompt, not luck: 3 days of 60s, raids at a
fixed 30s into day 2 (2 raiders) and day 3 (4 raiders + 1 beast), a tree
directly right of spawn and a berry bush directly below it, pinned
starting resources (wood 30, stone 20, food 30, gold 20, iron 10) and
building costs, and villagers producing 1 unit per 8s. All checks are
DOM-based; none inspects Canvas pixels or SVG internals.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
import re
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPT = (HERE / 'prompt.md').read_text()

TERMINAL_PHASES = ('victory', 'defeat', 'ended')


def is_terminal_phase(phase):
    """A game-end phase: victory, defeat, or a generic 'ended'."""
    return phase in TERMINAL_PHASES


def village_contract_ok(village):
    """#village dataset at game start: no buildings built, no raiders."""
    try:
        return int(village.get('buildings', -1)) == 0 and int(village.get('raiders', -1)) == 0
    except (TypeError, ValueError):
        return False


def resource_amount(state, key, default=0):
    """Parse a resource value from a #game-status dataset dict.

    Returns the default on a missing or non-numeric value instead of
    raising, so a malformed contract fails the check, not the runner.
    """
    try:
        return float(state.get(key, default))
    except (TypeError, ValueError):
        return float(default)


def static_checks(html):
    return [
        {'name': 'html_only', 'ok': bool(re.fullmatch(r'\s*<!doctype html[^>]*>.*</html>\s*', html, re.I | re.S))},
        {'name': 'inline_style_script', 'ok': '<style' in html.lower() and '<script' in html.lower()},
    ]

def browser_checks(path):
    from playwright.sync_api import sync_playwright
    checks, errors, network = [], [], []
    def record(name, ok, detail=''):
        checks.append({'name': name, 'ok': bool(ok), 'detail': detail})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={'width': 1440, 'height': 900})
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
            def route(req):
                if req.request.url.startswith(('http:', 'https:')):
                    network.append(req.request.url)
                    req.abort()
                else:
                    req.continue_()
            page.route('**/*', route)
            page.goto(path.resolve().as_uri(), wait_until='load')
            def state():
                return page.locator('#game-status').evaluate('(e) => ({...e.dataset})')
            def number(s, key):
                return resource_amount(s, key)
            def warrior():
                return page.locator('#warrior').evaluate('(e) => ({x: e.dataset.x, y: e.dataset.y})')
            def village():
                return page.locator('#village').evaluate('(e) => ({...e.dataset})')
            def village_attrs():
                try:
                    return village()
                except Exception:
                    return {}
            def jobs():
                return page.locator('[data-villager]').evaluate_all(
                    '(els) => els.map((e) => e.dataset.job)')
            def wait_state(expr, timeout=15000):
                page.wait_for_function(expr, timeout=timeout)
            initial = state()
            record('welcome_state', initial.get('phase') == 'welcome' and
                   number(initial, 'day') == 1 and number(initial, 'population') == 3 and
                   number(initial, 'wood') == 30 and number(initial, 'stone') == 20 and
                   number(initial, 'food') == 30 and number(initial, 'gold') == 20 and
                   number(initial, 'iron') == 10 and number(initial, 'clock') == 0 and
                   village_contract_ok(village_attrs()))
            page.locator('#start-game').click()
            record('start_game', state().get('phase') == 'running')
            page.screenshot(path=str(path.with_suffix('.desktop.png')))
            # Read wood BEFORE moving: the tree stands directly right of
            # spawn, and a model may collect on move or on the Collect
            # button — either way wood must rise above the start value.
            wood_before = number(state(), 'wood')
            pos_before = warrior()
            page.locator('[data-dir="right"]').click()
            page.wait_for_timeout(350)
            record('warrior_moves', warrior() != pos_before)
            page.locator('#collect-resource').click()
            page.wait_for_timeout(350)
            record('resource_collected', number(state(), 'wood') > wood_before)
            # A house costs 10 wood and raises capacity 3 -> 5, which the
            # recruit step needs. Starting wood 30 covers it.
            wood_before = number(state(), 'wood')
            buildings_before = number(village(), 'buildings')
            page.locator('[data-building="house"]').click()
            page.wait_for_timeout(350)
            record('build_structure', number(village(), 'buildings') == buildings_before + 1 and
                   number(state(), 'wood') < wood_before)
            pop_before = number(state(), 'population')
            page.locator('#recruit-villager').click()
            page.wait_for_timeout(350)
            record('recruit_villager', number(state(), 'population') == pop_before + 1)
            page.locator('[data-job="woodcutter"]').click()
            page.wait_for_timeout(350)
            record('assign_job', 'woodcutter' in jobs())
            # A guard is defence setup for the day 2 raid, not a check.
            page.locator('[data-job="guard"]').click()
            page.wait_for_timeout(350)
            # Pause early, while the game is safely running (day 1) — the
            # 180s game clock means a late pause could land after the end.
            wood_before_pause = number(state(), 'wood')
            page.locator('#pause-game').click()
            paused = state()
            paused_pos = warrior()
            # Wait longer than one 8s production tick: if production is
            # not frozen, the woodcutter's tick fires inside the pause
            # and wood rises, failing the check.
            page.wait_for_timeout(9000)
            record('pause_freezes_timers', paused.get('phase') == 'paused' and
                   state().get('clock') == paused.get('clock') and warrior() == paused_pos and
                   number(state(), 'wood') == wood_before_pause)
            page.locator('#pause-game').click()
            record('resume', state().get('phase') == 'running')
            # The woodcutter produces 1 wood per 8s with no further input;
            # a rise here proves autonomous production, not click farming.
            wood_before = number(state(), 'wood')
            try:
                wait_state(
                    'Number(document.querySelector("#game-status").dataset.wood) > %d' % wood_before,
                    45000)
                record('autonomous_production', True)
            except Exception as exc:
                record('autonomous_production', False,
                       f'wood did not rise in 45s (wood={wood_before:g}): {str(exc)[:200]}')
            # Day 2 starts at 60s elapsed.
            try:
                wait_state(
                    'Number(document.querySelector("#game-status").dataset.day) >= 2',
                    75000)
                record('day_advances', True)
            except Exception as exc:
                record('day_advances', False,
                       f'day stayed 1: {str(exc)[:200]}')
            # Day 2 raid: 2 raiders, fixed at 30s into day 2 (90s elapsed).
            peak = 0
            try:
                wait_state(
                    'Number(document.querySelector("#village").dataset.raiders) > 0',
                    60000)
                peak = number(village(), 'raiders')
                # Raiders may spawn staggered; poll once more after 3s
                # and take the max, so a staggered spawn is not mistaken
                # for a short raid. The day 2 raid is exactly 2 raiders.
                page.wait_for_timeout(3000)
                peak = max(peak, number(village(), 'raiders'))
                record('raid_arrives', peak == 2, f'raiders={peak:g} (day 2 raid is 2)')
            except Exception as exc:
                record('raid_arrives', False,
                       f'no raiders in 60s: {str(exc)[:200]}')
            # A guard or the warrior defeats a raider within ~10s of
            # fighting per the contract, so 2 raiders should fall well
            # inside this 45s window — which also ends before the day 3
            # raid at 150s, so the counts cannot be confused.
            if peak > 0:
                try:
                    wait_state(
                        'Number(document.querySelector("#village").dataset.raiders) < %d' % peak,
                        45000)
                    record('defence_works', True,
                           f'raiders fell below {peak:g}')
                except Exception as exc:
                    record('defence_works', False,
                           f'raiders stayed at {peak:g} for 45s: {str(exc)[:200]}')
            else:
                record('defence_works', False, 'no raid arrived, nothing to defend against')
            # End of game: victory (3 days survived, >=5 villagers) or
            # defeat (warrior falls or all villagers die). A timeout fails
            # only this check — the scenario continues to restart and
            # mobile.
            try:
                wait_state(
                    '["victory","defeat","ended"].includes('
                    'document.querySelector("#game-status").dataset.phase)',
                    240000)
                end_phase = state().get('phase')
                record('game_ends', is_terminal_phase(end_phase),
                       f'phase={end_phase}')
            except Exception as exc:
                record('game_ends', False,
                       f'no game end in 240s (day={number(state(), "day"):g}, '
                       f'phase={state().get("phase")}): {str(exc)[:200]}')
            page.locator('#restart-game').click()
            reset = state()
            record('restart_resets', reset.get('phase') == 'welcome' and number(reset, 'day') == 1 and
                   number(reset, 'population') == 3 and number(reset, 'wood') == 30 and
                   number(reset, 'stone') == 20 and number(reset, 'food') == 30 and
                   number(reset, 'gold') == 20 and number(reset, 'iron') == 10 and
                   number(reset, 'clock') == 0)
            page.set_viewport_size({'width': 390, 'height': 844})
            page.locator('#start-game').click()
            page.screenshot(path=str(path.with_suffix('.mobile.png')), full_page=True)
            record('mobile_no_horizontal_overflow', page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        except Exception as exc:
            record('browser_scenario_completed', False, str(exc)[:1200])
        finally:
            record('zero_browser_errors', not errors, '; '.join(errors)[:1500])
            record('no_network_requests', not network, '; '.join(network)[:1500])
            browser.close()
    return checks

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base-url')
    ap.add_argument('--model')
    ap.add_argument('--label', required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--html', type=Path, help='Check an existing HTML file without generation')
    # v2 protocol defaults (see README.md): 32K ctx/output, reasoning 4096.
    ap.add_argument('--max-tokens', type=int, default=32768)
    ap.add_argument('--reasoning-budget', type=int, default=4096)
    # Retest temperature: the model's Archie-determined optimum temp (the
    # winning sampling of the t0/t0.7/t1.0 pre-search). Default None keeps
    # the v2 baseline: env AIVA_ARCHIE_TEMP, else greedy 0.
    ap.add_argument('--temperature', type=float, default=None,
                    help="sampling temperature for a retest at the model's Archie optimum temp")
    ap.add_argument('--reasoning-effort', default='medium')
    ap.add_argument('--backend', choices=['llamacpp','rustingstrata'], default='llamacpp')
    ap.add_argument('--request-timeout', type=int, default=1800)
    args = ap.parse_args()
    if Path(args.label).name != args.label or args.label in ('.','..'):
        ap.error('label must be a filename component')
    if not args.html and not (args.base_url and args.model):
        ap.error('provide --html, or both --base-url and --model')
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / (args.label + '.html')
    if path.exists():
        ap.error('use a fresh output/label; existing artifacts are preserved')
    started = time.perf_counter()
    temp_used = None
    if args.html:
        html = args.html.read_text()
    else:
        # Reuse Archie's transport and raw-response/timing capture with this prompt.
        spec = importlib.util.spec_from_file_location('archie_transport', HERE.parent.parent.parent / 'aiva_archie_eval/v2/archie_eval.py')
        transport = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(transport)
        transport.PROMPT = PROMPT
        temp_used = transport._resolve_temperature(args.temperature)
        transport.complete(args.base_url,args.model,os.environ.get('OPENAI_API_KEY','EMPTY'),
                           args.max_tokens,args.request_timeout,args.output,
                           reasoning_effort=args.reasoning_effort,
                           no_reasoning_effort=args.backend == 'rustingstrata',
                           reasoning_budget=args.reasoning_budget,backend=args.backend,
                           temperature=args.temperature)
        raw = json.loads((args.output / 'generation.json').read_text())
        html = raw['response']['choices'][0]['message'].get('content') or ''
    # Preserve the raw visible response, including any unwanted prose/fences.
    path.write_text(html)
    checks = static_checks(html)
    try:
        checks += browser_checks(path)
    except Exception as exc:
        checks.append({'name':'browser_available','ok':False,'detail':str(exc)})
    report = {'label':args.label,'model':args.model,'prompt_sha256':hashlib.sha256(PROMPT.encode()).hexdigest(),
              'settings':{'max_tokens':args.max_tokens,'reasoning_budget':args.reasoning_budget,
                          'reasoning_effort':args.reasoning_effort if args.backend == 'llamacpp' else None,
                          'backend':args.backend,'temperature':temp_used},
              'elapsed_s':time.perf_counter()-started,'bytes':len(html.encode()),
              'passed':sum(c['ok'] is True for c in checks),'total':len(checks),'checks':checks,
              'scenario_complete':not any(c['name'] in ('browser_scenario_completed','browser_available') for c in checks),
              'visual_judge':None}
    (args.output / (args.label+'.checks.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    raise SystemExit(0 if report['scenario_complete'] and all(c['ok'] for c in checks) else 1)

if __name__ == '__main__':
    main()
