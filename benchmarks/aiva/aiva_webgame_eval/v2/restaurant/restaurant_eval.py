#!/usr/bin/env python3
"""Generate and browser-test a self-contained cartoon restaurant game."""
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
PROMPT = (HERE / 'PROMPT.md').read_text()

def static_checks(html):
    return [
        {'name': 'html_only', 'ok': bool(re.fullmatch(r'\s*<!doctype html[^>]*>.*</html>\s*', html, re.I | re.S))},
        {'name': 'inline_style_script', 'ok': '<style' in html.lower() and '<script' in html.lower()},
    ]

def seat_check(state, order):
    """A table seats a customer: state 'ordered' with a valid dish."""
    return state == 'ordered' and order in ('soup', 'pasta', 'salad')


def patience_timeout_ms(patience_s, margin_s=15, floor_ms=30000, cap_ms=75000):
    """Wait budget for a customer to abandon: the seated table's own
    remaining patience plus a margin, floored at the pinned 30s and capped
    so a runaway wait cannot eat the 90s day."""
    try:
        patience_ms = float(patience_s) * 1000
    except (TypeError, ValueError):
        patience_ms = 0
    return int(min(max(patience_ms + margin_s * 1000, floor_ms), cap_ms))

def wait_phase(page, phase, timeout=5000):
    """Wait until #game-status reports `phase`; False on timeout.

    A phase change is not always synchronous with the click that
    causes it — a game that flips to 'running' a beat after Start
    must not fail its start check for being slow. Returns False
    instead of raising, so a game that never reaches the phase fails
    the check, not the whole scenario (inkling restaurant start_day,
    2026-12-05: the game was running, the check read too early).
    """
    try:
        page.wait_for_function(
            'document.querySelector("#game-status").dataset.phase === "%s"' % phase,
            timeout=timeout)
        return True
    except Exception:
        return False

# Canonical middle-scenario checks (browser-only, in run order). Excludes
# the two static checks (always recorded by the caller), the terminal
# browser_scenario_completed marker (recorded on abort), and the two
# finally-block checks (zero_browser_errors, no_network_requests — always
# recorded). Used to backfill failed-skipped entries when the scenario
# aborts mid-run, so the denominator stays constant across models.
# Without this, a page that breaks early banks a small denominator
# (e.g. 4/8) that cannot be compared with a full run (e.g. 23/23).
CANONICAL_BROWSER_CHECKS = (
    "welcome_state",
    "four_tables_three_dishes",
    "start_day",
    "seat_customer",
    "no_free_money",
    "wrong_dish_rejected",
    "cooking_started",
    "pause_freezes_timers",
    "resume",
    "cooking_finishes",
    "payment_and_table_freed",
    "table_2_seats_customer",
    "table_3_seats_customer",
    "table_4_seats_customer",
    "new_customers_arrive",
    "patience_and_reputation",
    "day_ends",
    "restart_resets",
    "mobile_no_horizontal_overflow",
)


def _skipped_after_abort(recorded_names):
    """Canonical browser checks missing after a mid-scenario abort.

    Pure function (no browser needed) — unit-tested in
    test_restaurant_checks.py.
    """
    seen = set(recorded_names)
    return [n for n in CANONICAL_BROWSER_CHECKS if n not in seen]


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
                # Missing/non-numeric dataset value fails the check
                # (comparisons against 0/expected), never crashes the
                # runner. Same pattern as hero's resource_amount.
                try:
                    return float(s.get(key, 0))
                except (TypeError, ValueError):
                    return 0.0
            def wait_state(expr, timeout=15000):
                page.wait_for_function(expr, timeout=timeout)
            initial = state()
            record('welcome_state', initial.get('phase') == 'welcome' and
                   number(initial, 'cash') == 100 and number(initial, 'served') == 0 and
                   number(initial, 'lost') == 0 and number(initial, 'day') == 1)
            record('four_tables_three_dishes', page.locator('[data-table]').count() >= 4 and
                   all(page.locator(f'[data-dish="{d}"]').count() for d in ('soup','pasta','salad')))
            page.locator('#start-day').click()
            record('start_day', wait_phase(page, 'running'))
            page.screenshot(path=str(path.with_suffix('.desktop.png')))
            table = page.locator('[data-table="1"]')
            table.click()
            order = table.get_attribute('data-order')
            record('seat_customer', seat_check(table.get_attribute('data-state'), order))
            cash_before = number(state(), 'cash')
            if page.locator('#serve-order').is_enabled():
                page.locator('#serve-order').click()
            record('no_free_money', number(state(), 'cash') == cash_before and number(state(), 'served') == 0)
            wrong = 'salad' if order != 'salad' else 'soup'
            if page.locator(f'[data-dish="{wrong}"]').is_enabled():
                page.locator(f'[data-dish="{wrong}"]').click()
            record('wrong_dish_rejected', table.get_attribute('data-state') == 'ordered')
            page.locator(f'[data-dish="{order}"]').click()
            record('cooking_started', table.get_attribute('data-state') == 'cooking')
            page.locator('#pause-game').click()
            paused = state()
            patience = table.get_attribute('data-patience')
            page.wait_for_timeout(1200)
            record('pause_freezes_timers', paused.get('phase') == 'paused' and
                   state().get('clock') == paused.get('clock') and
                   table.get_attribute('data-patience') == patience and
                   table.get_attribute('data-state') == 'cooking')
            page.locator('#pause-game').click()
            record('resume', wait_phase(page, 'running'))
            wait_state('document.querySelector(\'[data-table="1"]\').dataset.state === "ready"', 8000)
            record('cooking_finishes', True)
            page.locator('#serve-order').click()
            wait_state('Number(document.querySelector("#game-status").dataset.served) >= 1')
            record('payment_and_table_freed', number(state(),'cash') > cash_before and
                   table.get_attribute('data-state') == 'free')
            # Tables 2-4 must seat customers too, not just exist: click each
            # once a customer is waiting and check it takes an order. A
            # failure here fails only that table's check, never the scenario.
            for n in ("2", "3", "4"):
                other = page.locator(f'[data-table="{n}"]')
                try:
                    wait_state('Number(document.querySelector("#game-status").dataset.waiting) > 0', 20000)
                    if not other.is_enabled():
                        record(f'table_{n}_seats_customer', False, 'table button disabled')
                        continue
                    other.click()
                    state_n = other.get_attribute('data-state')
                    order_n = other.get_attribute('data-order')
                    record(f'table_{n}_seats_customer', seat_check(state_n, order_n),
                           f'state={state_n} order={order_n}')
                except Exception as exc:
                    record(f'table_{n}_seats_customer', False, str(exc)[:200])
            reputation = number(state(),'reputation')
            wait_state('Number(document.querySelector("#game-status").dataset.waiting) > 0', 20000)
            record('new_customers_arrive', True)
            table.click()
            # Patience is pinned to 30s in the prompt, but a game may use
            # more: wait the seated table's own remaining patience plus a
            # margin (capped), and a timeout fails only this check — the
            # scenario continues to day end, restart, and mobile.
            try:
                patience_s = float(table.get_attribute('data-patience') or 0)
            except (TypeError, ValueError):
                patience_s = 0
            patience_wait = patience_timeout_ms(patience_s)
            try:
                wait_state('Number(document.querySelector("#game-status").dataset.lost) > 0', patience_wait)
                record('patience_and_reputation', number(state(),'reputation') < reputation)
            except Exception as exc:
                record('patience_and_reputation', False,
                       f'no abandonment within {patience_wait // 1000}s '
                       f'(seated patience {patience_s:g}s, lost={number(state(), "lost")}): {str(exc)[:200]}')
            wait_state('document.querySelector("#game-status").dataset.phase === "ended"', 100000)
            record('day_ends', True)
            page.screenshot(path=str(path.with_suffix('.ended.png')))
            page.locator('#restart-game').click()
            wait_phase(page, 'welcome')
            reset = state()
            record('restart_resets', reset.get('phase') == 'welcome' and number(reset,'cash') == 100 and
                   number(reset,'served') == 0 and number(reset,'lost') == 0 and number(reset,'clock') == 0)
            page.set_viewport_size({'width':390,'height':844})
            page.locator('#start-day').click()
            page.screenshot(path=str(path.with_suffix('.mobile.png')), full_page=True)
            record('mobile_no_horizontal_overflow', page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        except Exception as exc:
            record('browser_scenario_completed', False, str(exc)[:1200])
            for name in _skipped_after_abort([c['name'] for c in checks]):
                record(name, False,
                       f'skipped: scenario aborted before this check ({str(exc)[:200]})')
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
    # These must match the recorded v2 runs; the old 16384/2048 defaults
    # contradicted the protocol and the runs already on record.
    ap.add_argument('--max-tokens', type=int, default=32768)
    ap.add_argument('--reasoning-budget', type=int, default=4096)
    # Sampling temperature: the model's Archie-determined optimum temp (the
    # winning sampling of the t0/t0.7/t1.0 pre-search). Default None keeps
    # the v2 baseline: env AIVA_ARCHIE_TEMP, else greedy 0.
    ap.add_argument('--temperature', type=float, default=None,
                    help="sampling temperature (128K finals standard: the model's Archie optimum temp)")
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
        # Per-scenario copy: all three scenarios share one run folder and
        # the transport writes a single generation.json, so without this
        # each scenario overwrites the previous one's metrics. generation_rest.json
        # keeps this scenario's; generation.json stays as the last
        # scenario's copy for readers that expect the plain name
        # (e.g. repair reading a source run folder).
        (args.output / 'generation_rest.json').write_bytes(
            (args.output / 'generation.json').read_bytes())
        raw = json.loads((args.output / 'generation.json').read_text())
        html = raw['response']['choices'][0]['message'].get('content') or ''
    # Preserve the raw visible response, including any unwanted prose/fences.
    path.write_text(html)
    checks = static_checks(html)
    try:
        checks += browser_checks(path)
    except Exception as exc:
        checks.append({'name':'browser_available','ok':False,'detail':str(exc)})
    if any(c['name'] == 'browser_available' and not c.get('ok') for c in checks):
        # The browser itself never launched (broken environment, not a
        # model failure). Banking a partial score here once produced 2/3
        # "results" that looked like model failures — abort loudly with no
        # report instead, so a rerun in a healthy env is the only next step.
        print('ABORT: browser unavailable, no score banked: ' +
              next(c['detail'] for c in checks if c['name'] == 'browser_available'),
              flush=True)
        raise SystemExit(2)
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
