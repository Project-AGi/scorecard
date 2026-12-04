"""Unit tests for frontier_eval.py's pure functions.

Run with python -m unittest test_frontier_checks -v (from this directory).

No model endpoint, browser, or network: only static_checks(),
is_terminal_phase(), village_contract_ok(), resource_amount(), and the
prompt's test-contract tokens are exercised here. The browser checks
need Playwright and a generated game; they are covered by the runner
itself, not these tests.
"""
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("frontier_eval", HERE / "frontier_eval.py")
FRONTIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FRONTIER)


def check_map(html):
    """static_checks() returns a list of {name, ok, detail} dicts."""
    return {c["name"]: c["ok"] for c in FRONTIER.static_checks(html)}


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
        checks = check_map("Here is your frontier game, enjoy!")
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
                self.assertTrue(FRONTIER.is_terminal_phase(phase))

    def test_play_phases_are_not_terminal(self):
        for phase in ("welcome", "running", "paused", "gameover", "", None):
            with self.subTest(phase=phase):
                self.assertFalse(FRONTIER.is_terminal_phase(phase))


class TestVillageContract(unittest.TestCase):
    def test_empty_village_passes(self):
        self.assertTrue(FRONTIER.village_contract_ok({"buildings": "0", "raiders": "0"}))

    def test_buildings_present_fails(self):
        self.assertFalse(FRONTIER.village_contract_ok({"buildings": "1", "raiders": "0"}))

    def test_raiders_present_fails(self):
        self.assertFalse(FRONTIER.village_contract_ok({"buildings": "0", "raiders": "2"}))

    def test_missing_or_non_numeric_values_fail(self):
        self.assertFalse(FRONTIER.village_contract_ok({}))
        self.assertFalse(FRONTIER.village_contract_ok({"buildings": "0"}))
        self.assertFalse(FRONTIER.village_contract_ok({"buildings": "none", "raiders": "0"}))


class TestResourceAmount(unittest.TestCase):
    def test_numeric_value_parses(self):
        self.assertEqual(FRONTIER.resource_amount({"wood": "30"}, "wood"), 30)
        self.assertEqual(FRONTIER.resource_amount({"wood": "12.5"}, "wood"), 12.5)

    def test_missing_or_non_numeric_returns_default(self):
        self.assertEqual(FRONTIER.resource_amount({}, "wood"), 0)
        self.assertEqual(FRONTIER.resource_amount({"wood": "lots"}, "wood"), 0)
        self.assertEqual(FRONTIER.resource_amount({"wood": None}, "wood"), 0)


class TestPromptContract(unittest.TestCase):
    def test_prompt_names_test_contract(self):
        """The runner's checks depend on these tokens being in prompt.md."""
        for token in ("start-game", "pause-game", "restart-game",
                      "collect-resource", "recruit-villager",
                      "#game-status", "#warrior", "#village",
                      "data-dir", "data-building", "data-job",
                      "data-phase", "data-day", "data-population",
                      "data-wood", "data-raiders", "data-buildings",
                      "data-villager"):
            with self.subTest(token=token):
                self.assertIn(token, FRONTIER.PROMPT)

    def test_prompt_pins_resources_buildings_jobs_raids_and_win(self):
        """The runner's determinism depends on these being pinned."""
        for token in ("wood 30", "stone 20", "food 30", "gold 20", "iron 10",
                      "House 10 wood", "Farm 10 wood", "Lumber Camp 10 wood",
                      "Quarry 10 wood", "Workshop 15 wood", "Wall 5 wood",
                      "Watchtower 10 wood", "Market 15 wood",
                      "farmer produces 1 food", "woodcutter produces 1 wood",
                      "miner produces 1 stone and 1 iron", "trader produces 1 gold",
                      "guard defends",
                      "30 seconds into day",
                      "population at least 5",
                      "warrior counts toward population",
                      "phases of one continuous game"):
            with self.subTest(token=token):
                self.assertIn(token, FRONTIER.PROMPT)


if __name__ == "__main__":
    unittest.main()
