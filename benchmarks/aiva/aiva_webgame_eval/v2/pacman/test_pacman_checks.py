"""Unit tests for pacman_eval.py's pure functions.

Run with python -m unittest test_pacman_checks -v (from this directory).

No model endpoint, browser, or network: only static_checks(),
is_terminal_phase(), maze_contract_ok(), and the prompt's test-contract
tokens are exercised here. The browser checks need Playwright and a
generated game; they are covered by the runner itself, not these tests.
"""
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("pacman_eval", HERE / "pacman_eval.py")
PACMAN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PACMAN)


def check_map(html):
    """static_checks() returns a list of {name, ok, detail} dicts."""
    return {c["name"]: c["ok"] for c in PACMAN.static_checks(html)}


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
        checks = check_map("Here is your Pac-Man game, enjoy!")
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
        for phase in ("gameover", "victory", "ended"):
            with self.subTest(phase=phase):
                self.assertTrue(PACMAN.is_terminal_phase(phase))

    def test_play_phases_are_not_terminal(self):
        for phase in ("welcome", "running", "paused", "", None):
            with self.subTest(phase=phase):
                self.assertFalse(PACMAN.is_terminal_phase(phase))


class TestMazeContract(unittest.TestCase):
    def test_full_maze_passes(self):
        self.assertTrue(PACMAN.maze_contract_ok({"ghosts": "4", "power": "4"}))

    def test_too_few_ghosts_fails(self):
        self.assertFalse(PACMAN.maze_contract_ok({"ghosts": "3", "power": "4"}))

    def test_wrong_power_count_fails(self):
        self.assertFalse(PACMAN.maze_contract_ok({"ghosts": "4", "power": "3"}))

    def test_missing_keys_fail(self):
        self.assertFalse(PACMAN.maze_contract_ok({}))
        self.assertFalse(PACMAN.maze_contract_ok({"ghosts": "4"}))

    def test_non_numeric_values_fail(self):
        self.assertFalse(PACMAN.maze_contract_ok({"ghosts": "four", "power": "4"}))


class TestPromptContract(unittest.TestCase):
    def test_prompt_names_test_contract(self):
        """The runner's checks depend on these tokens being in PROMPT.md."""
        for token in ("start-game", "pause-game", "restart-game",
                      "#game-status", "#maze", "#pacman", "data-ghosts",
                      "data-power", "data-dir", "data-phase", "data-mode"):
            with self.subTest(token=token):
                self.assertIn(token, PACMAN.PROMPT)

    def test_prompt_requires_3d_view_and_original_maze(self):
        self.assertIn("3D isometric", PACMAN.PROMPT)
        self.assertIn("ORIGINAL maze layout", PACMAN.PROMPT)
        self.assertIn("NOT the classic", PACMAN.PROMPT)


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
        self.assertTrue(PACMAN.wait_phase(page, "running"))
        self.assertIn('"running"', page.last_expr)

    def test_timeout_returns_false_instead_of_raising(self):
        # A game that never reaches the phase fails the check, not the
        # whole scenario — wait_phase must not raise.
        page = FakePage(raises=True)
        self.assertFalse(PACMAN.wait_phase(page, "running"))

    def test_welcome_phase_waits_for_welcome(self):
        page = FakePage()
        self.assertTrue(PACMAN.wait_phase(page, "welcome"))
        self.assertIn('"welcome"', page.last_expr)


class TestSkippedAfterAbort(unittest.TestCase):
    def test_no_missing_when_complete(self):
        recorded = list(PACMAN.CANONICAL_BROWSER_CHECKS)
        self.assertEqual(PACMAN._skipped_after_abort(recorded), [])

    def test_early_abort_backfills_rest(self):
        # qwen4-udq4kxl pacman 4/7 shape: scenario died at #start-game —
        # everything downstream must come back failed-skipped.
        recorded = ["welcome_state", "four_ghosts_and_dpad"]
        missing = PACMAN._skipped_after_abort(recorded)
        self.assertIn("start_game", missing)
        self.assertIn("game_ends", missing)
        self.assertNotIn("welcome_state", missing)

    def test_skipped_never_includes_terminal_or_tail(self):
        missing = PACMAN._skipped_after_abort([])
        self.assertNotIn("browser_scenario_completed", missing)
        self.assertNotIn("zero_browser_errors", missing)
        self.assertNotIn("no_network_requests", missing)

    def test_canonical_count(self):
        self.assertEqual(len(PACMAN.CANONICAL_BROWSER_CHECKS), 14)


if __name__ == "__main__":
    unittest.main()
