#!/usr/bin/env python3
"""Generate and browser-test a self-contained cartoon restaurant game."""
from __future__ import annotations
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPT = (HERE / 'PROMPT.md').read_text()

# v3: check code copied from v2 (dev bc633405) so v3 is self-contained
# and runnable side by side; v1/v2 untouched. Only change to the checks
# themselves is the denominator fix in browser_checks(). The v3 runner
# (../webgame_eval.py) owns generation, passes, and reporting.

GAME = 'restaurant'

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

# Canonical middle-scenario checks (browser-only, in run order), frozen
# from v2 with the same stable IDs. Excludes the two static checks
# (always recorded by the caller), the terminal
# browser_scenario_completed marker (v3: ALWAYS recorded, pass or fail
# -- see below), and the two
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
            for name in _skipped_after_abort([c['name'] for c in checks]):
                record(name, False,
                       f'skipped: scenario aborted before this check ({str(exc)[:200]})')
            record('browser_scenario_completed', False, str(exc)[:1200])
        else:
            # v3 denominator fix: v2 recorded this marker only on abort, so a
            # completed run filed one check fewer than an aborted one
            # (restaurant 23 vs 24, pacman/hero 18 vs 19) -- not the same
            # ruler. v3 always records it, True here, False above.
            record('browser_scenario_completed', True)
        finally:
            record('zero_browser_errors', not errors, '; '.join(errors)[:1500])
            record('no_network_requests', not network, '; '.join(network)[:1500])
            browser.close()
    return checks


# Critical checks: the core loop actually works end to end. Used for
# "acceptable"/"playable" and the early-stop rule (see ../README.md);
# never a substitute for the full automated fraction or human review.
CRITICAL_CHECKS = ('html_only', 'inline_style_script', 'welcome_state', 'start_day', 'seat_customer', 'cooking_started', 'cooking_finishes', 'payment_and_table_freed', 'browser_scenario_completed')
