"""Unit tests for restaurant_eval.py's pure functions.

Run with python -m unittest test_restaurant_checks -v (from this directory).

No model endpoint, browser, or network: only static_checks(),
seat_check(), patience_timeout_ms(), wait_phase(), and the prompt's
test-contract tokens are exercised here. The browser checks need
Playwright and a generated game; they are covered by the runner itself,
not these tests.
"""
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("restaurant_eval", HERE / "restaurant_eval.py")
RESTAURANT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RESTAURANT)


def check_map(html):
    """static_checks() returns a list of {name, ok, detail} dicts."""
    return {c["name"]: c["ok"] for c in RESTAURANT.static_checks(html)}


def valid_html():
    """A minimal HTML document that passes both static checks."""
    return (
        "<!DOCTYPE html>\n<html><head><style>body{margin:0}</style></head>"
        "<body><div id=\"game-status\"></div>"
        "<script>document.getElementById('game-status').dataset.phase='welcome';</script>"
        "</body></html>\n"
    )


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


class TestStaticChecks(unittest.TestCase):
    def test_minimal_valid_html_passes(self):
        self.assertEqual(check_map(valid_html()),
                         {"html_only": True, "inline_style_script": True})

    def test_plain_text_fails_html_only(self):
        checks = check_map("Here is your restaurant game, enjoy!")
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


class TestSeatCheck(unittest.TestCase):
    def test_ordered_with_valid_dish_seats(self):
        for dish in ("soup", "pasta", "salad"):
            with self.subTest(dish=dish):
                self.assertTrue(RESTAURANT.seat_check("ordered", dish))

    def test_wrong_state_or_dish_fails(self):
        self.assertFalse(RESTAURANT.seat_check("free", "soup"))
        self.assertFalse(RESTAURANT.seat_check("cooking", "soup"))
        self.assertFalse(RESTAURANT.seat_check("ordered", "steak"))
        self.assertFalse(RESTAURANT.seat_check("ordered", ""))


class TestPatienceTimeout(unittest.TestCase):
    def test_pinned_30s_patience_gets_margin(self):
        # 30s patience + 15s margin = 45s.
        self.assertEqual(RESTAURANT.patience_timeout_ms(30), 45000)

    def test_zero_patience_floors_at_30s(self):
        self.assertEqual(RESTAURANT.patience_timeout_ms(0), 30000)
        self.assertEqual(RESTAURANT.patience_timeout_ms(None), 30000)

    def test_huge_patience_caps_at_75s(self):
        self.assertEqual(RESTAURANT.patience_timeout_ms(100), 75000)

    def test_non_numeric_patience_floors(self):
        self.assertEqual(RESTAURANT.patience_timeout_ms("abc"), 30000)


class TestWaitPhase(unittest.TestCase):
    def test_phase_reached_returns_true(self):
        page = FakePage()
        self.assertTrue(RESTAURANT.wait_phase(page, "running"))
        self.assertIn('"running"', page.last_expr)

    def test_timeout_returns_false_instead_of_raising(self):
        # A game that never reaches the phase fails the check, not the
        # whole scenario — wait_phase must not raise.
        page = FakePage(raises=True)
        self.assertFalse(RESTAURANT.wait_phase(page, "running"))

    def test_welcome_phase_waits_for_welcome(self):
        page = FakePage()
        self.assertTrue(RESTAURANT.wait_phase(page, "welcome"))
        self.assertIn('"welcome"', page.last_expr)


class TestPromptContract(unittest.TestCase):
    def test_prompt_names_test_contract(self):
        """The runner's checks depend on these tokens being in PROMPT.md."""
        for token in ("start-day", "pause-game", "restart-game",
                      "serve-order", "#game-status", "data-table",
                      "data-dish", "data-phase"):
            with self.subTest(token=token):
                self.assertIn(token, RESTAURANT.PROMPT)

    def test_prompt_pins_day_and_patience(self):
        self.assertIn("90 seconds", RESTAURANT.PROMPT)
        self.assertIn("30 seconds", RESTAURANT.PROMPT)


class TestSkippedAfterAbort(unittest.TestCase):
    def test_no_missing_when_complete(self):
        recorded = list(RESTAURANT.CANONICAL_BROWSER_CHECKS)
        self.assertEqual(RESTAURANT._skipped_after_abort(recorded), [])

    def test_early_abort_backfills_rest(self):
        # qwen4-udq4kxl restaurant 4/8 shape: scenario died at the first
        # table click — everything downstream must come back failed-skipped.
        recorded = ["welcome_state", "four_tables_three_dishes", "start_day"]
        missing = RESTAURANT._skipped_after_abort(recorded)
        self.assertIn("seat_customer", missing)
        self.assertIn("payment_and_table_freed", missing)
        self.assertIn("mobile_no_horizontal_overflow", missing)
        self.assertNotIn("welcome_state", missing)

    def test_skipped_never_includes_terminal_or_tail(self):
        # browser_scenario_completed, zero_browser_errors and
        # no_network_requests have their own recording paths.
        missing = RESTAURANT._skipped_after_abort([])
        self.assertNotIn("browser_scenario_completed", missing)
        self.assertNotIn("zero_browser_errors", missing)
        self.assertNotIn("no_network_requests", missing)

    def test_canonical_matches_full_pass(self):
        # The 23/23 full-pass run defines the denominator: 2 static +
        # 19 canonical middle + terminal/tail recorded separately.
        self.assertEqual(len(RESTAURANT.CANONICAL_BROWSER_CHECKS), 19)


if __name__ == "__main__":
    unittest.main()
