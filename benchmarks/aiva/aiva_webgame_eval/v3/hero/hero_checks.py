#!/usr/bin/env python3
"""Generate and browser-test a self-contained hero arena game.

Third Web-Game scenario (v2), run sequentially after the restaurant
and Pac-Man games in the same run folder, separate files/scores per
game, no merged total: a number-gated path-choice puzzle in an isometric stone
arena — the hero's power number must grow past each enemy's level
number, through kills (+10 power) and chests, until he can beat the
boss Bone King (level 100). Player-controlled: arrows/WASD or the
on-screen d-pad move one cell per press; bump combat or the Attack
button fights an adjacent enemy.

Screening eval, same shape as aiva_webgame_eval/v2: one greedy run,
scripted browser play against the DOM test contract in PROMPT.md.
Determinism comes from the prompt, not luck: a fixed 12x12 arena,
pinned enemy levels and positions (a level 5 skeleton two cells
right of spawn, a level 50 gatekeeper directly above it, a +10 power
chest one cell right), pinned combat (damage = power, enemy HP =
level, a failed attack costs the hero 10 HP), and a pinned route to
the boss. All checks are DOM-based; none inspects Canvas pixels or
SVG internals.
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

GAME = 'hero'

TERMINAL_PHASES = ('victory', 'defeat', 'ended')

# Pinned by PROMPT.md: start power 10, HP 100, gold 0, 7 enemies.
START_POWER = 10
START_HP = 100
START_GOLD = 0
START_ENEMIES = 7
START_STAGE = 1
SPAWN = (1, 6)
POWER_GAIN_ON_KILL = 10
FAILED_ATTACK_HERO_DAMAGE = 10


def is_terminal_phase(phase):
    """A game-end phase: victory, defeat, or a generic 'ended'."""
    return phase in TERMINAL_PHASES


def attack_outcome(power, level):
    """Combat rule, as pinned in the prompt: one attack deals damage
    equal to the hero's power, and an enemy's HP equals its level, so
    an enemy whose level is below the hero's power falls in one hit.
    Attacking an enemy at or above the hero's power deals no damage
    to it and costs the hero 10 HP. Returns
    (damage_to_enemy, damage_to_hero)."""
    if power > level:
        return (power, 0)
    return (0, FAILED_ATTACK_HERO_DAMAGE)


def arena_contract_ok(state):
    """#game-status dataset at game start: power 10, HP 100, gold 0,
    7 enemies remaining, stage 1."""
    try:
        return (int(state.get('power', -1)) == START_POWER and
                int(state.get('hp', -1)) == START_HP and
                int(state.get('gold', -1)) == START_GOLD and
                int(state.get('enemies', -1)) == START_ENEMIES and
                int(state.get('stage', -1)) == START_STAGE)
    except (TypeError, ValueError):
        return False


def resource_amount(state, key, default=0):
    """Parse a numeric value from a #game-status dataset dict.

    Returns the default on a missing or non-numeric value instead of
    raising, so a malformed contract fails the check, not the runner.
    """
    try:
        return float(state.get(key, default))
    except (TypeError, ValueError):
        return float(default)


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
    "start_game",
    "strong_enemy_blocks",
    "hero_moves",
    "chest_opens",
    "dpad_moves_hero",
    "attack_works",
    "power_grows",
    "pause_freezes_timers",
    "resume",
    "boss_or_win",
    "game_ends",
    "restart_resets",
    "mobile_no_horizontal_overflow",
)


def _skipped_after_abort(recorded_names):
    """Canonical browser checks missing after a mid-scenario abort.

    Pure function (no browser needed) — unit-tested in
    test_hero_checks.py.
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
                return resource_amount(s, key)
            def hero():
                return page.locator('#hero').evaluate(
                    '(e) => ({x: Number(e.dataset.x), y: Number(e.dataset.y), '
                    'power: Number(e.dataset.power)})')
            def enemies():
                return page.locator('[data-enemy]').evaluate_all(
                    '(els) => els.map((e) => ({name: e.dataset.enemy, '
                    'level: Number(e.dataset.level), hp: Number(e.dataset.hp)}))')
            def enemy_named(name):
                for e in enemies():
                    if e['name'] == name:
                        return e
                return None
            def chests():
                return page.locator('[data-chest]').evaluate_all(
                    '(els) => els.map((e) => ({name: e.dataset.chest, '
                    'opened: e.dataset.opened}))')
            def chest_named(name):
                for c in chests():
                    if c['name'] == name:
                        return c
                return None
            def wait_state(expr, timeout=15000):
                page.wait_for_function(expr, timeout=timeout)
            def move(key, times=1):
                for _ in range(times):
                    page.keyboard.press(key)
                    page.wait_for_timeout(350)
            def dpad(direction):
                page.locator(f'[data-dir="{direction}"]').click()
                page.wait_for_timeout(350)
            initial = state()
            gatekeeper = enemy_named('gatekeeper')
            boss = enemy_named('bone-king')
            chest1 = chest_named('chest-1')
            record('welcome_state', initial.get('phase') == 'welcome' and
                   arena_contract_ok(initial) and hero() == {'x': 1, 'y': 6, 'power': 10} and
                   gatekeeper is not None and gatekeeper['level'] == 50 and
                   boss is not None and boss['level'] == 100 and
                   chest1 is not None and chest1['opened'] == 'false')
            page.locator('#start-game').click()
            record('start_game', wait_phase(page, 'running'))
            page.screenshot(path=str(path.with_suffix('.desktop.png')))
            # The gatekeeper (level 50) stands directly above spawn: a
            # bump attack at power 10 must fail — no damage to it, the
            # hero takes 10 damage and stays in place. This is the level
            # gating the whole scenario tests, checked before the main
            # path so the hero's HP is intact afterwards (restart).
            hp_before = number(state(), 'hp')
            move('ArrowUp')
            after_gate = state()
            gatekeeper = enemy_named('gatekeeper')
            record('strong_enemy_blocks', number(after_gate, 'enemies') == START_ENEMIES and
                   gatekeeper is not None and gatekeeper['hp'] == 50 and
                   number(after_gate, 'hp') == hp_before - FAILED_ATTACK_HERO_DAMAGE and
                   hero()['x'] == 1 and hero()['y'] == 6)
            # Fresh start for the main route: the gatekeeper test cost
            # 10 HP, and the route below assumes full HP and power 10.
            page.locator('#restart-game').click()
            wait_phase(page, 'welcome')
            page.locator('#start-game').click()
            wait_phase(page, 'running')
            # Chest-1 sits one cell right of spawn: stepping onto it
            # opens it (+10 power, +10 gold).
            pos_before = hero()
            move('ArrowRight')
            record('hero_moves', hero() != pos_before and hero()['x'] == 2 and hero()['y'] == 6)
            record('chest_opens', number(state(), 'power') == 20 and
                   number(state(), 'gold') == 10 and
                   chest_named('chest-1') is not None and
                   chest_named('chest-1')['opened'] == 'true')
            # The d-pad must move the hero exactly like the arrow keys.
            pos_before = hero()
            dpad('right')
            record('dpad_moves_hero', hero() != pos_before and hero()['x'] == 3 and hero()['y'] == 6)
            # Bump combat: moving right into skeleton-1 (level 5) at
            # power 20 defeats it — one hit, +10 power, +5 gold.
            power_before = number(state(), 'power')
            enemies_before = number(state(), 'enemies')
            move('ArrowRight')
            record('attack_works', number(state(), 'enemies') == enemies_before - 1 and
                   number(state(), 'power') == power_before + POWER_GAIN_ON_KILL and
                   number(state(), 'gold') == 15 and
                   hero()['x'] == 3 and hero()['y'] == 6)
            # The Attack button must fight the same way as a bump:
            # walk up to skeleton-2 (level 12) and kill it with the
            # button. Power rises again, proving the button, not just
            # the bump, deals damage.
            move('ArrowRight', 2)
            power_before = number(state(), 'power')
            enemies_before = number(state(), 'enemies')
            page.locator('#attack-enemy').click()
            page.wait_for_timeout(350)
            record('power_grows', number(state(), 'enemies') == enemies_before - 1 and
                   number(state(), 'power') == power_before + POWER_GAIN_ON_KILL and
                   number(state(), 'gold') == 27)
            # Pause early, while the game is safely running — nothing
            # moves on its own in this turn-based arena, so the check
            # is phase plus an unchanged snapshot.
            page.locator('#pause-game').click()
            paused = state()
            paused_pos = hero()
            page.wait_for_timeout(1200)
            record('pause_freezes_timers', paused.get('phase') == 'paused' and
                   state().get('power') == paused.get('power') and
                   state().get('hp') == paused.get('hp') and
                   state().get('gold') == paused.get('gold') and
                   state().get('enemies') == paused.get('enemies') and
                   hero() == paused_pos)
            page.locator('#pause-game').click()
            record('resume', wait_phase(page, 'running'))
            # The rest of the pinned route to the boss. Each step is a
            # single move or bump; chest cells open on entry.
            # (5,6) -> (6,6) -> (7,6) -> up to chest-2 (7,5): +15 power.
            move('ArrowRight', 2)
            move('ArrowUp')
            # Down to (7,6), right into skeleton-3 (8,6): kill.
            move('ArrowDown')
            move('ArrowRight')
            # Up to (7,5), right to (8,5), right into mage-1 (9,5): kill.
            move('ArrowUp')
            move('ArrowRight', 2)
            # Down to (8,6), right to (9,6), right into skeleton-4
            # (10,6): kill.
            move('ArrowDown')
            move('ArrowRight', 2)
            # Left to (8,6), down to chest-3 (8,7): +20 power.
            move('ArrowLeft')
            move('ArrowDown')
            # Up to (8,6), right to (9,6), down into mage-2 (9,7): kill.
            move('ArrowUp')
            move('ArrowRight')
            move('ArrowDown')
            # Right to (10,6), down into the boss Bone King (10,7).
            move('ArrowRight')
            move('ArrowDown')
            end = state()
            boss_after = enemy_named('bone-king')
            record('boss_or_win', end.get('phase') == 'victory' and
                   number(end, 'enemies') == 0 and
                   (boss_after is None or boss_after['hp'] == 0))
            try:
                wait_state(
                    '["victory","defeat","ended"].includes('
                    'document.querySelector("#game-status").dataset.phase)',
                    15000)
                end_phase = state().get('phase')
                record('game_ends', is_terminal_phase(end_phase),
                       f'phase={end_phase}')
            except Exception as exc:
                record('game_ends', False,
                       f'no game end in 15s: {str(exc)[:200]}')
            page.locator('#restart-game').click()
            wait_phase(page, 'welcome')
            reset = state()
            record('restart_resets', reset.get('phase') == 'welcome' and
                   arena_contract_ok(reset) and hero() == {'x': 1, 'y': 6, 'power': 10})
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
CRITICAL_CHECKS = ('html_only', 'inline_style_script', 'welcome_state', 'start_game', 'hero_moves', 'attack_works', 'power_grows', 'browser_scenario_completed')
