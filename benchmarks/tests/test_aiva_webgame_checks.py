"""Unit tests for the Web-Game v2 runner's pure functions.

Run with python -m unittest discover -s benchmarks/tests -v.

No model endpoint, browser, or network: only static_checks(), seat_check(),
and patience_timeout_ms() are exercised here. The browser checks (start day,
seat, order, cook, serve, pay, patience, end-of-day) are covered by live
runs, not by this file.
"""
import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / "aiva" / "aiva_webgame_eval" / "v2"
SPEC = importlib.util.spec_from_file_location("aiva_webgame_eval_v2", ROOT / "restaurant_eval.py")
WEBGAME = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(WEBGAME)


def check_map(html):
    """static_checks() returns a list of {name, ok} dicts."""
    return {c["name"]: c["ok"] for c in WEBGAME.static_checks(html)}


def valid_html():
    """A minimal page that passes both static checks."""
    return """<!DOCTYPE html>
<html><head><style>body { margin: 0; }</style></head>
<body><div id="game"></div><script>startGame();</script></body></html>"""


class StaticChecksTests(unittest.TestCase):
    def test_valid_page_passes_all_static_checks(self):
        checks = check_map(valid_html())
        self.assertEqual(set(checks), {"html_only", "inline_style_script"})
        self.assertTrue(all(checks.values()), checks)

    def test_prose_prefix_fails_html_only(self):
        html = "Here is your restaurant game:\n" + valid_html()
        checks = check_map(html)
        self.assertFalse(checks["html_only"])
        self.assertTrue(checks["inline_style_script"])

    def test_missing_closing_html_fails_html_only(self):
        html = valid_html().replace("</html>", "")
        self.assertFalse(check_map(html)["html_only"])

    def test_missing_style_fails_inline_style_script(self):
        html = valid_html().replace("<style>body { margin: 0; }</style>", "")
        checks = check_map(html)
        self.assertFalse(checks["inline_style_script"])
        self.assertTrue(checks["html_only"])

    def test_missing_script_fails_inline_style_script(self):
        html = valid_html().replace("<script>startGame();</script>", "")
        checks = check_map(html)
        self.assertFalse(checks["inline_style_script"])
        self.assertTrue(checks["html_only"])

    def test_empty_response_fails_both(self):
        checks = check_map("")
        self.assertEqual(checks, {"html_only": False, "inline_style_script": False})

    def test_surrounding_whitespace_is_allowed(self):
        html = "\n  " + valid_html() + "\n\n"
        self.assertTrue(all(check_map(html).values()))


class CliTests(unittest.TestCase):
    def test_temperature_flag_exists(self):
        # The retest runs at the model's Archie optimum temp via --temperature.
        out = subprocess.run([sys.executable, str(ROOT / "restaurant_eval.py"), "--help"],
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0)
        self.assertIn("--temperature", out.stdout)


class SeatCheckTests(unittest.TestCase):
    """seat_check: a table seats a customer only when state is 'ordered'
    with a valid dish. Shared by table 1 and the tables 2-4 coverage."""

    def test_valid_seating_passes(self):
        for dish in ('soup', 'pasta', 'salad'):
            with self.subTest(dish=dish):
                self.assertTrue(WEBGAME.seat_check('ordered', dish))

    def test_wrong_state_fails(self):
        for state in ('free', 'cooking', 'served', ''):
            with self.subTest(state=state):
                self.assertFalse(WEBGAME.seat_check(state, 'soup'))

    def test_invalid_or_missing_order_fails(self):
        for order in ('pizza', '', None):
            with self.subTest(order=order):
                self.assertFalse(WEBGAME.seat_check('ordered', order))


class PatienceTimeoutTests(unittest.TestCase):
    def test_pinned_thirty_seconds(self):
        self.assertEqual(WEBGAME.patience_timeout_ms(30), 45000)

    def test_short_patience_gets_margin(self):
        self.assertEqual(WEBGAME.patience_timeout_ms(18), 33000)

    def test_unreadable_patience_falls_back_to_floor(self):
        for value in (0, None, "abc"):
            with self.subTest(value=value):
                self.assertEqual(WEBGAME.patience_timeout_ms(value), 30000)

    def test_long_patience_is_capped(self):
        self.assertEqual(WEBGAME.patience_timeout_ms(60), 75000)
        self.assertEqual(WEBGAME.patience_timeout_ms(120), 75000)


if __name__ == "__main__":
    unittest.main()
