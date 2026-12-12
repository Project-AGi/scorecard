#!/usr/bin/env python3
"""Generate and browser-test a self-contained Pac-Man-style maze game.

Second Web-Game scenario (v2), run sequentially after the restaurant
game in the same run folder, separate files/scores per game, no merged
total. The twist is a 3D isometric view (maze floor receding into
depth, walls as raised 3D blocks, rounded 3D characters) plus an
original maze layout — not the classic flat top-down view, not the
classic maze — so a memorised classic Pac-Man dump fails.

Screening eval, same shape as aiva_webgame_eval/v2: one greedy run,
scripted browser play against the DOM test contract in PROMPT.md.
Determinism comes from the prompt, not luck: a clear corridor right of
spawn (pellets, no wall for >=8 cells), a wall directly above spawn,
the first power pellet within 8 cells right, and ghosts that chase.
All checks are DOM-based; none inspects Canvas pixels or SVG internals.
"""
from __future__ import annotations
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPT = (HERE / 'PROMPT.md').read_text()

# v3: check code copied from v2 (dev bc633405) so v3 is self-contained
# and runnable side by side; v1/v2 untouched. Only change to the checks
# themselves is the denominator fix in browser_checks(). The v3 runner
# (../webgame_eval.py) owns generation, passes, and reporting.

GAME = 'pacman'

TERMINAL_PHASES = ('gameover', 'victory', 'ended')


def is_terminal_phase(phase):
    """A game-end phase: game over, victory, or a generic 'ended'."""
    return phase in TERMINAL_PHASES


def maze_contract_ok(maze):
    """#maze dataset at game start: at least 4 ghosts in play and
    4 power pellets remaining."""
    try:
        return int(maze.get('ghosts', 0)) >= 4 and int(maze.get('power', -1)) == 4
    except (TypeError, ValueError):
        return False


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

def static_checks(html):
    return [
        {'name': 'html_only', 'ok': bool(re.fullmatch(r'\s*<!doctype html[^>]*>.*</html>\s*', html, re.I | re.S))},
        {'name': 'inline_style_script', 'ok': '<style' in html.lower() and '<script' in html.lower()},
    ]

# Canonical middle-scenario checks (browser-only, in run order), frozen
# from v2 with the same stable IDs. Excludes the two static checks
# (always recorded by the caller), the terminal
# browser_scenario_completed marker (v3: ALWAYS recorded, pass or fail
# -- see below), and the two
# finally-block checks (zero_browser_errors, no_network_requests — always
# recorded). Used to backfill failed-skipped entries when the scenario
# aborts mid-run, so the denominator stays constant across models.
CANONICAL_BROWSER_CHECKS = (
    "welcome_state",
    "four_ghosts_and_dpad",
    "start_game",
    "pellet_eaten",
    "dpad_moves_hero",
    "wall_blocked",
    "ghost_moves",
    "power_pellet_frightened",
    "pause_freezes_timers",
    "resume",
    "life_lost_on_ghost",
    "game_ends",
    "restart_resets",
    "mobile_no_horizontal_overflow",
)


def _skipped_after_abort(recorded_names):
    """Canonical browser checks missing after a mid-scenario abort.

    Pure function (no browser needed) — unit-tested in
    test_pacman_checks.py.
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
            def pac():
                return page.locator('#pacman').evaluate('(e) => ({x: e.dataset.x, y: e.dataset.y})')
            def ghosts():
                return page.locator('[data-ghost]').evaluate_all(
                    '(els) => els.map((e) => ({name: e.dataset.ghost, x: e.dataset.x, y: e.dataset.y}))')
            def maze_attrs():
                try:
                    return page.locator('#maze').evaluate('(e) => ({...e.dataset})')
                except Exception:
                    return {}
            def wait_state(expr, timeout=15000):
                page.wait_for_function(expr, timeout=timeout)
            initial = state()
            record('welcome_state', initial.get('phase') == 'welcome' and
                   number(initial, 'score') == 0 and number(initial, 'lives') == 3 and
                   number(initial, 'pellets') > 0 and number(initial, 'level') == 1 and
                   initial.get('mode') == 'normal')
            record('four_ghosts_and_dpad', page.locator('[data-ghost]').count() >= 4 and
                   all(page.locator(f'[data-dir="{d}"]').count() for d in ('up', 'down', 'left', 'right')) and
                   maze_contract_ok(maze_attrs()))
            page.locator('#start-game').click()
            record('start_game', wait_phase(page, 'running'))
            page.screenshot(path=str(path.with_suffix('.desktop.png')))
            score_before = number(state(), 'score')
            pellets_before = number(state(), 'pellets')
            pos_before = pac()
            for _ in range(4):
                page.keyboard.press('ArrowRight')
                page.wait_for_timeout(350)
            after = state()
            record('pellet_eaten', number(after, 'score') > score_before and
                   number(after, 'pellets') < pellets_before and pac() != pos_before)
            # The on-screen d-pad must move the hero exactly like the
            # arrow keys. The spawn corridor runs >=8 cells right, so
            # one more right step from here is wall-safe.
            pos_before = pac()
            page.locator('[data-dir="right"]').click()
            page.wait_for_timeout(350)
            record('dpad_moves_hero', pac() != pos_before)
            # Wall directly above spawn per the prompt contract: moving up
            # from the corridor must leave the hero in place. Re-check from
            # the current cell is not wall-safe, so verify against a fresh
            # restart instead: restart, start, press up once.
            page.locator('#restart-game').click()
            wait_phase(page, 'welcome')
            page.locator('#start-game').click()
            wait_phase(page, 'running')
            spawn = pac()
            page.keyboard.press('ArrowUp')
            page.wait_for_timeout(350)
            record('wall_blocked', pac() == spawn)
            g1 = ghosts()
            page.wait_for_timeout(2000)
            g2 = ghosts()
            record('ghost_moves', g1 != g2 and len(g1) >= 4)
            # Drive right towards the power pellet (within 8 cells of spawn
            # per the contract) until frightened mode appears.
            frightened = False
            for _ in range(10):
                if state().get('mode') == 'frightened':
                    frightened = True
                    break
                page.keyboard.press('ArrowRight')
                page.wait_for_timeout(350)
            record('power_pellet_frightened', frightened)
            page.locator('#pause-game').click()
            paused = state()
            paused_pos = pac()
            page.wait_for_timeout(1200)
            record('pause_freezes_timers', paused.get('phase') == 'paused' and
                   state().get('score') == paused.get('score') and pac() == paused_pos)
            page.locator('#pause-game').click()
            record('resume', wait_phase(page, 'running'))
            # Ghosts chase per the contract, so contact should cost a life
            # within the wait. Same flakiness trade-off as the webgame
            # patience step: a model whose ghosts never catch the hero
            # fails here rather than passing on an untested rule.
            lives_before = number(state(), 'lives')
            try:
                wait_state(
                    'Number(document.querySelector("#game-status").dataset.lives) < %d' % lives_before,
                    60000)
                record('life_lost_on_ghost', True)
            except Exception:
                record('life_lost_on_ghost', False,
                       'no life lost in 60s: ghosts may not chase')
            # End of game: victory (all pellets eaten) or game over (no
            # lives left). Ghosts keep chasing after a life is lost, so
            # game over is the realistic path; victory is unlikely in a
            # scripted run. A timeout fails only this check — the
            # scenario continues to restart and mobile.
            try:
                wait_state(
                    '["gameover","victory","ended"].includes('
                    'document.querySelector("#game-status").dataset.phase)',
                    180000)
                end_phase = state().get('phase')
                record('game_ends', is_terminal_phase(end_phase),
                       f'phase={end_phase}')
            except Exception as exc:
                record('game_ends', False,
                       f'no game end in 180s (lives={number(state(), "lives")}, '
                       f'pellets={number(state(), "pellets")}): {str(exc)[:200]}')
            page.locator('#restart-game').click()
            wait_phase(page, 'welcome')
            reset = state()
            record('restart_resets', reset.get('phase') == 'welcome' and number(reset, 'score') == 0 and
                   number(reset, 'lives') == 3 and number(reset, 'pellets') == pellets_before and
                   number(reset, 'level') == 1)
            page.set_viewport_size({'width': 390, 'height': 844})
            page.locator('#start-game').click()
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
CRITICAL_CHECKS = ('html_only', 'inline_style_script', 'welcome_state', 'start_game', 'pellet_eaten', 'wall_blocked', 'ghost_moves', 'browser_scenario_completed')
