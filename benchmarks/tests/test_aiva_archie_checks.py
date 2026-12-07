"""Unit tests for the Archie v2 runner's pure functions.

Run with python -m unittest discover -s benchmarks/tests -v.

No model endpoint, browser, or network: only static_checks() and
_forbidden_check() are exercised here. The browser checks
(Play/Step advance, non-blank, drawn content, real motion) are covered by
live runs, not by this file.

Known gap pinned by test_word_stuffed_blank_page_passes_static_checks:
presence checks read the raw HTML, so words stuffed in a comment or a
hidden div pass. That is why the v2 protocol requires human review before
a full score counts as a pass.
"""
import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "aiva" / "aiva_archie_eval" / "v2"
SPEC = importlib.util.spec_from_file_location("aiva_archie_eval_v2", ROOT / "archie_eval.py")
ARCHIE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ARCHIE)

STATIC_CHECK_NAMES = {
    "single_html_doctype",
    "no_external_urls",
    "mentions_webui",
    "mentions_rosbridge",
    "mentions_telepathy",
    "mentions_interactive",
    "mentions_llama_cpp",
    "mentions_ministral",
    "mentions_memory",
    "mentions_canvas",
    "mentions_launch_sh",
    "excludes_aurora",
    "excludes_cnc",
    "excludes_hrm",
    "excludes_tic",
    "has_animation",
    "control_play",
    "control_pause",
    "control_step",
    "control_restart",
    "has_script_style",
}


def check_map(html):
    """static_checks() returns a list of {name, ok, detail} dicts."""
    return {c["name"]: c["ok"] for c in ARCHIE.static_checks(html)}


def valid_html():
    """A minimal page that passes all 20 static checks."""
    return """<!DOCTYPE html>
<html><head><style>@keyframes spin { from { opacity: 0; } to { opacity: 1; } }</style></head>
<body>
<p>The webui talks to rosbridge and telepathy, an interactive demo using
llama.cpp and Ministral, with memory and canvas, launched by launch.sh.</p>
<button>Play</button><button>Pause</button><button>Step</button><button>Restart</button>
<script>document.querySelector('button');</script>
</body></html>"""


class StaticChecksTests(unittest.TestCase):
    def setUp(self):
        self.html = valid_html()

    def test_valid_page_passes_all_static_checks(self):
        checks = check_map(self.html)
        self.assertEqual(set(checks), STATIC_CHECK_NAMES)
        self.assertEqual(len(checks), 21)
        self.assertTrue(all(checks.values()), checks)

    def test_missing_required_word_fails_only_that_check(self):
        tokens = {
            "webui": "mentions_webui",
            "rosbridge": "mentions_rosbridge",
            "telepathy": "mentions_telepathy",
            "interactive": "mentions_interactive",
            "llama.cpp": "mentions_llama_cpp",
            "Ministral": "mentions_ministral",
            "memory": "mentions_memory",
            "canvas": "mentions_canvas",
            "launch.sh": "mentions_launch_sh",
        }
        for token, check in tokens.items():
            with self.subTest(word=token):
                checks = check_map(self.html.replace(token, "", 1))
                self.assertFalse(checks[check])
                self.assertTrue(all(v for k, v in checks.items() if k != check))

    def test_missing_doctype_fails_only_that_check(self):
        checks = check_map(self.html.replace("<!DOCTYPE html>", "", 1))
        self.assertFalse(checks["single_html_doctype"])
        self.assertTrue(all(v for k, v in checks.items() if k != "single_html_doctype"))

    def test_external_url_fails_no_external_urls(self):
        html = self.html.replace("</body>", '<img src="https://example.com/cat.png"></body>')
        checks = check_map(html)
        self.assertFalse(checks["no_external_urls"])
        self.assertTrue(all(v for k, v in checks.items() if k != "no_external_urls"))

    def test_w3_org_namespace_url_is_allowed(self):
        html = self.html.replace("<html>", '<html xmlns="http://www.w3.org/2000/svg">')
        self.assertTrue(check_map(html)["no_external_urls"])

    def test_missing_control_fails_only_that_check(self):
        for label, check in [("Play", "control_play"), ("Pause", "control_pause"),
                             ("Step", "control_step"), ("Restart", "control_restart")]:
            with self.subTest(control=label):
                html = self.html.replace(f"<button>{label}</button>", "", 1)
                checks = check_map(html)
                self.assertFalse(checks[check])
                self.assertTrue(all(v for k, v in checks.items() if k != check))

    def test_no_animation_fails_only_that_check(self):
        html = self.html.replace("@keyframes spin { from { opacity: 0; } to { opacity: 1; } }", "")
        checks = check_map(html)
        self.assertFalse(checks["has_animation"])
        self.assertTrue(all(v for k, v in checks.items() if k != "has_animation"))

    def test_missing_script_fails_script_style_check(self):
        html = self.html.replace("<script>document.querySelector('button');</script>", "")
        self.assertFalse(check_map(html)["has_script_style"])


class ForbiddenWordsTests(unittest.TestCase):
    def test_bare_forbidden_mention_fails(self):
        for word, check in [("AuRoRA", "excludes_aurora"), ("CNC", "excludes_cnc"),
                            ("HRM", "excludes_hrm")]:
            with self.subTest(word=word):
                html = valid_html().replace("</body>", f"<p>Built on {word}.</p></body>")
                self.assertFalse(check_map(html)[check])

    def test_forbidden_mention_in_exclusion_note_passes(self):
        html = valid_html().replace(
            "</body>",
            "<p>AuRoRA is a separate system and is not part of this pipeline.</p></body>")
        self.assertTrue(check_map(html)["excludes_aurora"])

    def test_forbidden_mention_split_by_markup_in_exclusion_note_passes(self):
        html = valid_html().replace(
            "</body>", "<p><b>AuRoRA</b> is a separate system.</p></body>")
        self.assertTrue(check_map(html)["excludes_aurora"])

    def test_forbidden_check_window(self):
        ok, _ = ARCHIE._forbidden_check("nothing here", "aurora")
        self.assertTrue(ok)
        ok, _ = ARCHIE._forbidden_check("the aurora system", "aurora")
        self.assertFalse(ok)
        ok, _ = ARCHIE._forbidden_check("aurora is a separate system", "aurora")
        self.assertTrue(ok)
        # Exclusion word beyond the 200-char window does not count.
        ok, _ = ARCHIE._forbidden_check("aurora " + "x " * 125 + "separate", "aurora")
        self.assertFalse(ok)

    def test_tic_inside_ordinary_words_does_not_trip(self):
        # Whole-word matching: "tic" inside authentic/statistics/pragmatic
        # is not a forbidden-system mention.
        html = valid_html().replace(
            "</body>", "<p>An authentic, pragmatic statistics demo.</p></body>")
        self.assertTrue(check_map(html)["excludes_tic"])

    def test_standalone_tic_fails(self):
        html = valid_html().replace(
            "</body>", "<p>The TIC module handles routing.</p></body>")
        self.assertFalse(check_map(html)["excludes_tic"])

    def test_tic_in_compound_token_fails(self):
        for token in ("TIC/HRM", "(TIC)"):
            with self.subTest(token=token):
                html = valid_html().replace("</body>", f"<p>Built on {token}.</p></body>")
                self.assertFalse(check_map(html)["excludes_tic"])

    def test_forbidden_list_covers_all_prompt_words(self):
        """Prompt forbids AuRoRA/CNC/TIC/HRM; the checker must cover all four."""
        self.assertEqual(ARCHIE.FORBIDDEN_WORDS, ["aurora", "cnc", "hrm", "tic"])


class TemperatureTests(unittest.TestCase):
    def test_default_is_greedy_zero(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(ARCHIE._resolve_temperature(None), 0.0)

    def test_env_override(self):
        with patch.dict(os.environ, {"AIVA_ARCHIE_TEMP": "0.7"}):
            self.assertEqual(ARCHIE._resolve_temperature(None), 0.7)

    def test_explicit_value_wins_over_env(self):
        with patch.dict(os.environ, {"AIVA_ARCHIE_TEMP": "0.7"}):
            self.assertEqual(ARCHIE._resolve_temperature(1.0), 1.0)
            self.assertEqual(ARCHIE._resolve_temperature(0), 0.0)


class KnownGapTests(unittest.TestCase):
    def test_word_stuffed_blank_page_passes_static_checks(self):
        """A blank page with every required word hidden still scores 21/21.

        This is the documented reason human review is required before a full
        score counts as a pass: the static checks cannot see visibility.
        """
        html = """<!DOCTYPE html>
<html><head><style>@keyframes spin {}</style></head>
<body><div style="display:none"><!-- webui rosbridge telepathy interactive
llama.cpp ministral memory canvas launch.sh <button>Play</button>
<button>Pause</button><button>Step</button><button>Restart</button> --></div>
<script></script></body></html>"""
        checks = check_map(html)
        self.assertEqual(len(checks), 21)
        self.assertTrue(all(checks.values()), checks)


if __name__ == "__main__":
    unittest.main()
