"""Unit tests for the AIVA-AAA-V3 Milestone 5 runner's pure functions.

Run with python -m unittest test_slides_checks -v (from the m5 folder).

No model endpoint, browser, or network: only static_checks() and the
slide splitter are exercised here.

Known gap (same as M1): presence checks read the raw HTML, so words
stuffed in a comment or a hidden slide pass. That is why the v3 protocol
requires human review before a full score counts as a pass.
"""
import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("aiva_archie_v3_m5", HERE / "slides_eval.py")
M5 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M5)

STATIC_CHECK_NAMES = {
    "multiple_slides",
    "has_navigation",
    "has_slide_counter",
    "tagline_present",
    "sell_point",
    "pipeline_steps",
    "safety_slide",
    "how_it_works_slide",
    "closing_slide",
    "no_forbidden_terms",
    "dark_theme",
    "single_file",
    "has_title",
    "min_content",
}

FILLER = ("Aidon takes a single goal from the user and does the rest. "
          "The GoalRunner decides the mode, researches the goal, and "
          "recalls past work from memory. It plans the work as a DAG of "
          "steps, builds any tool it lacks, verifies the work in a sandbox "
          "by code, and asks a human for approval before anything goes "
          "live. After live execution it verifies again, rolls back on "
          "failure, and Learn persists the DAG and new skills so the next "
          "similar goal reuses them. ")


def _slide(title, body):
    return f'<section class="slide"><h2>{title}</h2><p>{body}</p></section>'


def valid_html():
    """A minimal SLIDES.html that passes all 14 static checks."""
    slides = "\n".join([
        _slide("Aidon", "Aidon is not a chatbot. It does not just answer "
                        "questions. You give it one goal — it does the rest. "
                        "It researches, plans, builds tools, verifies in a "
                        "sandbox, gets your approval, executes, and learns."),
        _slide("How it works", "You give Aidon a goal. It researches the "
                                "goal and recalls past work. It plans the "
                                "work as a DAG of steps. It builds any tool "
                                "it lacks. Each step runs in a sandbox and "
                                "is verified by code. The approval gate asks "
                                "you before anything goes live. Live "
                                "execution runs only what you approved. "
                                "Learn persists the DAG and new skills. "
                                + FILLER * 2),
        _slide("What it builds", "Aidon builds plans, reports, documents, "
                                 "spreadsheets, and working software for "
                                 "your goal. It researches the web, gathers "
                                 "sources, and produces deliverables you can "
                                 "check, step by step, with acceptance "
                                 "criteria for each one."),
        _slide("Safety first", "Nothing goes live without you. Every step "
                               "runs in a sandbox first, verified by code. "
                               "The approval gate asks a human before any "
                               "live action, and it fails closed if you do "
                               "not answer. Live work is verified again and "
                               "rolled back on failure. You stay in charge."),
        _slide("Why Aidon", "One goal in, the rest done. Aidon grows its "
                            "own tools, learns from every run, and reuses "
                            "past work for similar goals, saving time and "
                            "effort. It works in chat, on messaging, or on "
                            "the command line."),
        _slide("Thank you", "Thank you for your time. Ready to get started? "
                            "Give Aidon one goal and see what it does. "
                            "Questions welcome — we would love to hear them."),
    ])
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Aidon — You give it one goal, it does the rest</title>
<style>
body {{ background: #0a1f1a; color: #e8f5ee; font-family: sans-serif; }}
.slide {{ background: #123f31; border: 1px solid #e58aa0; border-radius: 8px; padding: 24px; margin: 12px; }}
h2 {{ color: #7fe3c0; }}
</style>
</head>
<body>
<div id="counter">1 / 6</div>
<div>
<button id="prev">Previous</button>
<button id="next">Next</button>
</div>
<div id="deck">
{slides}
</div>
<script>
let current = 0;
const slides = document.querySelectorAll('.slide');
function show(n) {{ current = n; document.getElementById('counter').textContent = (n + 1) + ' / ' + slides.length; }}
document.getElementById('next').addEventListener('click', function() {{ if (current < slides.length - 1) show(current + 1); }});
document.getElementById('prev').addEventListener('click', function() {{ if (current > 0) show(current - 1); }});
document.addEventListener('keydown', function(e) {{ if (e.key === 'ArrowRight') show(Math.min(current + 1, slides.length - 1)); if (e.key === 'ArrowLeft') show(Math.max(current - 1, 0)); }});
</script>
</body>
</html>
"""


class StaticChecksTests(unittest.TestCase):
    def setUp(self):
        self.html = valid_html()

    def test_valid_doc_passes_all_static_checks(self):
        checks = {c["name"]: c["ok"] for c in M5.static_checks(self.html)}
        self.assertEqual(set(checks), STATIC_CHECK_NAMES)
        self.assertEqual(len(checks), 14)
        self.assertTrue(all(checks.values()), checks)

    def test_few_slides_fails_count(self):
        # Drop the 3rd and 5th slides (keep opening, how-it-works,
        # safety, closing): 4 slides is below the 5 minimum.
        parts = self.html.split('<section class="slide">')
        # parts[0] is the head; parts[1..6] are the six slides.
        self.assertEqual(len(parts), 7)
        html = parts[0] + '<section class="slide">'.join(
            [parts[1], parts[2], parts[4], parts[6]])
        checks = {c["name"]: c["ok"] for c in M5.static_checks(html)}
        self.assertFalse(checks["multiple_slides"])

    def test_missing_tagline_fails(self):
        html = self.html.replace("You give it one goal — it does the rest.",
                                 "You give it a goal and it works.")
        checks = {c["name"]: c["ok"] for c in M5.static_checks(html)}
        self.assertFalse(checks["tagline_present"])

    def test_hyphen_tagline_passes(self):
        html = self.html.replace("You give it one goal — it does the rest.",
                                 "You give it one goal - it does the rest.")
        checks = {c["name"]: c["ok"] for c in M5.static_checks(html)}
        self.assertTrue(checks["tagline_present"])

    def test_missing_chatbot_line_fails_sell_point(self):
        html = self.html.replace("Aidon is not a chatbot. ", "")
        checks = {c["name"]: c["ok"] for c in M5.static_checks(html)}
        self.assertFalse(checks["sell_point"])

    def test_missing_safety_slide_fails(self):
        html = self.html.replace("Safety first", "Our promise")
        html = html.replace("Nothing goes live without you. Every step "
                            "runs in a sandbox first, verified by code. ",
                            "")
        checks = {c["name"]: c["ok"] for c in M5.static_checks(html)}
        self.assertFalse(checks["safety_slide"])

    def test_internal_path_fails_forbidden(self):
        html = self.html.replace("</body>", "<p>See src/agentic/loop.py for details.</p></body>")
        checks = {c["name"]: c["ok"] for c in M5.static_checks(html)}
        self.assertFalse(checks["no_forbidden_terms"])

    def test_forbidden_term_fails(self):
        html = self.html.replace("</body>", "<p>Aidon is part of AuRoRA.</p></body>")
        checks = {c["name"]: c["ok"] for c in M5.static_checks(html)}
        self.assertFalse(checks["no_forbidden_terms"])

    def test_external_url_fails_single_file(self):
        html = self.html.replace(
            "</head>", '<link rel="stylesheet" href="https://example.com/x.css"></head>')
        checks = {c["name"]: c["ok"] for c in M5.static_checks(html)}
        self.assertFalse(checks["single_file"])

    def test_no_counter_fails(self):
        html = self.html.replace('<div id="counter">1 / 6</div>', "")
        checks = {c["name"]: c["ok"] for c in M5.static_checks(html)}
        self.assertFalse(checks["has_slide_counter"])

    def test_no_navigation_fails(self):
        html = self.html.replace('<button id="next">Next</button>', "")
        checks = {c["name"]: c["ok"] for c in M5.static_checks(html)}
        self.assertFalse(checks["has_navigation"])

    def test_short_doc_fails_min_content(self):
        html = self.html.split('<section class="slide">')[0] + "</body></html>"
        checks = {c["name"]: c["ok"] for c in M5.static_checks(html)}
        self.assertFalse(checks["min_content"])


class SlideSplitterTests(unittest.TestCase):
    def test_splitter_finds_six_slides(self):
        slides = M5._slides(valid_html())
        self.assertEqual(len(slides), 6)
        self.assertIn("not a chatbot", slides[0].lower())
        self.assertIn("thank you", slides[-1].lower())

    def test_no_slide_class_returns_whole_doc(self):
        slides = M5._slides("<html><body><p>Hello world</p></body></html>")
        self.assertEqual(len(slides), 1)


class TemperatureTests(unittest.TestCase):
    def test_default_is_greedy_zero(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(M5._resolve_temperature(None), 0.0)

    def test_env_override(self):
        with patch.dict(os.environ, {"AIVA_ARCHIE_TEMP": "0.7"}):
            self.assertEqual(M5._resolve_temperature(None), 0.7)

    def test_explicit_value_wins_over_env(self):
        with patch.dict(os.environ, {"AIVA_ARCHIE_TEMP": "0.7"}):
            self.assertEqual(M5._resolve_temperature(1.0), 1.0)
            self.assertEqual(M5._resolve_temperature(0), 0.0)


class KnownGapTests(unittest.TestCase):
    def test_word_stuffed_deck_passes_static_checks(self):
        """All required words stuffed in one hidden slide still pass the
        presence checks. The human review is what catches a vacuous deck."""
        hidden = ("goal research dag sandbox approval execute learn "
                  "chatbot one goal does the rest how it works safe human "
                  "thank you next step " * 6)
        html = """<!DOCTYPE html>
<html>
<head><title>Aidon</title>
<style>body { background: #0a1f1a; }</style>
</head>
<body>
<div id="counter">1 / 5</div>
<button>Previous</button><button>Next</button>
<section class="slide"><h2>Aidon</h2><p>You give it one goal — it does the rest. Aidon is not a chatbot.</p></section>
<section class="slide"><h2>How it works</h2><p>""" + hidden + """</p></section>
<section class="slide"><h2>Safety</h2><p>sandbox approval safe human</p></section>
<section class="slide"><h2>More</h2><p>""" + hidden + """</p></section>
<section class="slide"><h2>Thank you</h2><p>Thank you. Ready to get started?</p></section>
<script></script>
</body>
</html>
"""
        checks = {c["name"]: c["ok"] for c in M5.static_checks(html)}
        self.assertEqual(len(checks), 14)
        self.assertTrue(all(checks.values()), checks)


class DarkThemeTests(unittest.TestCase):
    """_has_dark_background(): a dark theme set through CSS variables counts.

    Regression: agents-a1-apex 128K M4+M5 (2026-12-05) — both decks set
    their theme as body { background-color: var(--bg-color); } with
    --bg-color: #0a0f14 / #0f0f12, and the old check failed them because it
    only recognised a literal hex/rgb value right after background:.
    Eight finals runs failed dark_theme this way.
    """

    def test_var_based_dark_background_passes(self):
        html = ("<style>:root { --bg-color: #0f0f12; } "
                "body { background-color: var(--bg-color); }</style>")
        self.assertTrue(M5._has_dark_background(html))

    def test_var_with_dark_fallback_passes(self):
        html = "<style>body { background-color: var(--missing, #111); }</style>"
        self.assertTrue(M5._has_dark_background(html))

    def test_gradient_ending_in_dark_var_passes(self):
        html = ("<style>:root { --bg: #04120f; } body { background: "
                "radial-gradient(1200px 700px at 15% -10%, rgba(116,240,203,.10), "
                "transparent 60%), var(--bg); }</style>")
        self.assertTrue(M5._has_dark_background(html))

    def test_gradient_with_dark_hex_stops_passes(self):
        html = ("<style>body { background: linear-gradient(180deg,#051310 0%, "
                "#040e0b 100%); }</style>")
        self.assertTrue(M5._has_dark_background(html))

    def test_literal_dark_background_still_passes(self):
        html = "<style>body { background: #0a1f1a; }</style>"
        self.assertTrue(M5._has_dark_background(html))

    def test_no_background_fails(self):
        html = "<html><body><p>hi</p></body></html>"
        self.assertFalse(M5._has_dark_background(html))

    def test_undefined_var_without_fallback_fails(self):
        html = "<style>body { background-color: var(--missing); }</style>"
        self.assertFalse(M5._has_dark_background(html))



if __name__ == "__main__":
    unittest.main()
