"""Unit tests for hero_eval.py's pure functions.

Run with python -m unittest test_hero_checks -v (from this directory).

No model endpoint, browser, or network: only static_checks(),
is_terminal_phase(), attack_outcome(), arena_contract_ok(),
resource_amount(), the route math, and the prompt's test-contract
tokens are exercised here. The browser checks need Playwright and a
generated game; they are covered by the runner itself, not these
tests.
"""
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("hero_eval", HERE / "hero_eval.py")
HERO = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HERO)


def check_map(html):
    """static_checks() returns a list of {name, ok, detail} dicts."""
    return {c["name"]: c["ok"] for c in HERO.static_checks(html)}


def valid_html():
    """A minimal HTML document that passes both static checks."""
    return (
        "<!DOCTYPE html>\n<html><head><style>body{margin:0}</style></head>"
        "<body><div id=\"game-status\"></div>"
        "<script>document.getElementById('game-status').dataset.phase='welcome';</script>"
        "</body></html>\n"
    )


class TestStaticChecks(unittest.TestCase):
    def test_minimal_valid_html_passes(self):
        self.assertEqual(check_map(valid_html()),
                         {"html_only": True, "inline_style_script": True})

    def test_plain_text_fails_html_only(self):
        checks = check_map("Here is your hero game, enjoy!")
        self.assertFalse(checks["html_only"])

    def test_markdown_fences_fail_html_only(self):
        checks = check_map("```html\n" + valid_html() + "```\n")
        self.assertFalse(checks["html_only"])

    def test_leading_prose_fails_html_only(self):
        checks = check_map("Sure, here is the game:\n" + valid_html())
        self.assertFalse(checks["html_only"])

    def test_missing_script_fails_inline_style_script(self):
        html = ("<!DOCTYPE html>\n<html><head><style>body{margin:0}</style></head>"
                "<body><p>no script here</p></body></html>\n")
        checks = check_map(html)
        self.assertTrue(checks["html_only"])
        self.assertFalse(checks["inline_style_script"])

    def test_missing_style_fails_inline_style_script(self):
        html = ("<!DOCTYPE html>\n<html><head></head>"
                "<body><p>no style here</p><script>var x = 1;</script></body></html>\n")
        checks = check_map(html)
        self.assertTrue(checks["html_only"])
        self.assertFalse(checks["inline_style_script"])

    def test_empty_document_fails_both(self):
        self.assertEqual(check_map(""),
                         {"html_only": False, "inline_style_script": False})


class TestTerminalPhase(unittest.TestCase):
    def test_game_end_phases_are_terminal(self):
        for phase in ("victory", "defeat", "ended"):
            with self.subTest(phase=phase):
                self.assertTrue(HERO.is_terminal_phase(phase))

    def test_play_phases_are_not_terminal(self):
        for phase in ("welcome", "running", "paused", "gameover", "", None):
            with self.subTest(phase=phase):
                self.assertFalse(HERO.is_terminal_phase(phase))


class TestAttackOutcome(unittest.TestCase):
    def test_weaker_enemy_takes_full_power_damage(self):
        # Damage equals power; enemy HP equals level, so power > level
        # is a one-hit kill.
        self.assertEqual(HERO.attack_outcome(20, 5), (20, 0))
        self.assertEqual(HERO.attack_outcome(115, 100), (115, 0))

    def test_stronger_enemy_takes_no_damage_hero_takes_10(self):
        self.assertEqual(HERO.attack_outcome(10, 50), (0, 10))
        self.assertEqual(HERO.attack_outcome(30, 60), (0, 10))

    def test_equal_level_is_not_beatable(self):
        # The rule is strictly below: level must be BELOW power.
        self.assertEqual(HERO.attack_outcome(100, 100), (0, 10))

    def test_one_hit_kill_condition(self):
        # damage >= enemy HP (== level) exactly when power > level.
        for power, level in ((20, 5), (40, 12), (115, 100)):
            damage, _ = HERO.attack_outcome(power, level)
            self.assertGreaterEqual(damage, level)
        for power, level in ((10, 50), (100, 100)):
            damage, _ = HERO.attack_outcome(power, level)
            self.assertEqual(damage, 0)


class TestArenaContract(unittest.TestCase):
    def test_start_state_passes(self):
        self.assertTrue(HERO.arena_contract_ok(
            {"power": "10", "hp": "100", "gold": "0", "enemies": "7", "stage": "1"}))

    def test_wrong_values_fail(self):
        base = {"power": "10", "hp": "100", "gold": "0", "enemies": "7", "stage": "1"}
        for key in ("power", "hp", "gold", "enemies", "stage"):
            bad = dict(base)
            bad[key] = "99"
            with self.subTest(key=key):
                self.assertFalse(HERO.arena_contract_ok(bad))

    def test_missing_or_non_numeric_values_fail(self):
        self.assertFalse(HERO.arena_contract_ok({}))
        self.assertFalse(HERO.arena_contract_ok(
            {"power": "10", "hp": "100", "gold": "0", "enemies": "7"}))
        self.assertFalse(HERO.arena_contract_ok(
            {"power": "strong", "hp": "100", "gold": "0", "enemies": "7", "stage": "1"}))


class TestResourceAmount(unittest.TestCase):
    def test_numeric_value_parses(self):
        self.assertEqual(HERO.resource_amount({"power": "10"}, "power"), 10)
        self.assertEqual(HERO.resource_amount({"gold": "12.5"}, "gold"), 12.5)

    def test_missing_or_non_numeric_returns_default(self):
        self.assertEqual(HERO.resource_amount({}, "power"), 0)
        self.assertEqual(HERO.resource_amount({"power": "lots"}, "power"), 0)
        self.assertEqual(HERO.resource_amount({"power": None}, "power"), 0)


class TestRouteMath(unittest.TestCase):
    def test_pinned_route_reaches_and_beats_the_boss(self):
        """Simulate the runner's pinned route with the prompt's
        numbers: start power 10, chest-1 +10, kills +10 each, chest-2
        +15, chest-3 +20. The hero must arrive at the Bone King
        (level 100) with power above 100."""
        power = HERO.START_POWER
        hp = HERO.START_HP
        # Gatekeeper check costs 10 HP, then the run restarts: full HP.
        _, hero_damage = HERO.attack_outcome(power, 50)
        hp -= hero_damage
        self.assertEqual(hp, 90)
        power = HERO.START_POWER
        power += 10  # chest-1
        for level in (5, 12):  # skeleton-1, skeleton-2
            damage, _ = HERO.attack_outcome(power, level)
            self.assertGreaterEqual(damage, level)
            power += HERO.POWER_GAIN_ON_KILL
        power += 15  # chest-2
        for level in (20, 30, 45):  # skeleton-3, mage-1, skeleton-4
            damage, _ = HERO.attack_outcome(power, level)
            self.assertGreaterEqual(damage, level)
            power += HERO.POWER_GAIN_ON_KILL
        power += 20  # chest-3
        damage, _ = HERO.attack_outcome(power, 60)  # mage-2
        self.assertGreaterEqual(damage, 60)
        power += HERO.POWER_GAIN_ON_KILL
        damage, _ = HERO.attack_outcome(power, 100)  # Bone King
        self.assertGreaterEqual(damage, 100)
        self.assertGreater(power, 100)


class TestPromptContract(unittest.TestCase):
    def test_prompt_names_test_contract(self):
        """The runner's checks depend on these tokens being in PROMPT.md."""
        for token in ("start-game", "pause-game", "restart-game",
                      "attack-enemy",
                      "#game-status", "#hero",
                      "data-dir", "data-enemy", "data-chest",
                      "data-phase", "data-power", "data-hp",
                      "data-gold", "data-enemies", "data-stage",
                      "data-level", "data-opened",
                      "skeleton-1", "bone-king", "gatekeeper",
                      "chest-1"):
            with self.subTest(token=token):
                self.assertIn(token, HERO.PROMPT)

    def test_prompt_pins_arena_levels_chests_and_combat(self):
        """The runner's determinism depends on these being pinned."""
        for token in ("power 10, HP 100, gold 0",
                      "both 0-11",
                      "gatekeeper skeleton of level 50",
                      "skeleton-1 level 5",
                      "skeleton-2 level 12",
                      "skeleton-3 level 20",
                      "mage-1 level 30",
                      "skeleton-4 level 45",
                      "mage-2 level 60",
                      "boss Bone King level 100",
                      "chest-2 at (7, 5)",
                      "chest-3\nat (8, 7)",
                      "+10 power and +10 gold",
                      "+15 power and +25 gold",
                      "+20 power and +50 gold",
                      "HP equals its level",
                      "damage\nequal to the hero's power",
                      "takes 10 damage",
                      "+10 power and gold equal to the enemy's level"):
            with self.subTest(token=token):
                self.assertIn(token, HERO.PROMPT)


class FakePage:
    """Stand-in for a Playwright page: wait_for_function either
    succeeds at once or raises, as configured."""
    def __init__(self, raises=False):
        self.raises = raises
        self.last_expr = None

    def wait_for_function(self, expr, timeout=None):
        self.last_expr = expr
        if self.raises:
            raise TimeoutError("timeout")
        return None


class TestWaitPhase(unittest.TestCase):
    def test_phase_reached_returns_true(self):
        page = FakePage()
        self.assertTrue(HERO.wait_phase(page, "running"))
        self.assertIn('"running"', page.last_expr)

    def test_timeout_returns_false_instead_of_raising(self):
        # A game that never reaches the phase fails the check, not the
        # whole scenario — wait_phase must not raise.
        page = FakePage(raises=True)
        self.assertFalse(HERO.wait_phase(page, "running"))

    def test_welcome_phase_waits_for_welcome(self):
        page = FakePage()
        self.assertTrue(HERO.wait_phase(page, "welcome"))
        self.assertIn('"welcome"', page.last_expr)


class TestSkippedAfterAbort(unittest.TestCase):
    def test_no_missing_when_complete(self):
        recorded = list(HERO.CANONICAL_BROWSER_CHECKS)
        self.assertEqual(HERO._skipped_after_abort(recorded), [])

    def test_early_abort_backfills_rest(self):
        recorded = ["welcome_state", "start_game"]
        missing = HERO._skipped_after_abort(recorded)
        self.assertIn("boss_or_win", missing)
        self.assertIn("game_ends", missing)
        self.assertNotIn("welcome_state", missing)

    def test_skipped_neither_terminal_nor_tail(self):
        missing = HERO._skipped_after_abort([])
        self.assertNotIn("browser_scenario_completed", missing)
        self.assertNotIn("zero_browser_errors", missing)
        self.assertNotIn("no_network_requests", missing)

    def test_canonical_count(self):
        self.assertEqual(len(HERO.CANONICAL_BROWSER_CHECKS), 14)


if __name__ == "__main__":
    unittest.main()
