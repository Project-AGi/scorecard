"""Unit tests for the AIVA-AAA-V3 Milestone 4 runner's pure functions.

Run with python -m unittest test_explainer_checks -v (from the m4 folder).

No model endpoint, browser, or network: only static_checks() is
exercised, plus the browser-check not-run fallback (Playwright is not
installed in this environment, so browser_checks() must record ok=None,
never a pass). The live browser checks need Playwright + Chromium; they
are exercised on the eval machine, not here.

Known gap (same as M1): presence checks read the raw HTML, so words
stuffed in a comment or a hidden block pass. That is why the v3 protocol
requires human review before a full score counts as a pass.
"""
import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("aiva_archie_v3_m4", HERE / "explainer_eval.py")
M4 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M4)

STATIC_CHECK_NAMES = {
    "single_file",
    "no_external_urls",
    "has_title",
    "title_centred",
    "dark_theme",
    "controls_present",
    "stage_indicator",
    "pipeline_terms",
    "no_forbidden_terms",
    "has_stage_nodes",
    "has_animation",
    "min_content",
}

BROWSER_CHECK_NAMES = {
    "browser_loads",
    "browser_play_advances",
    "browser_step_advances_one",
    "browser_pause_stops",
    "browser_restart_resets",
    "browser_stage_indicator_updates",
}

FILLER = ("Aidon takes a single goal from the user and does the rest. "
          "The GoalRunner decides the mode, researches the goal, and "
          "recalls past work from memory. It plans the work as a DAG of "
          "steps, builds any tool it lacks, verifies the work in a sandbox "
          "by code, and asks a human for approval before anything goes "
          "live. After live execution it verifies again, rolls back on "
          "failure, and Learn persists the DAG and new skills so the next "
          "similar goal reuses them. The repair loop fixes only the failed "
          "steps and tries the sandbox again, at most three attempts. ")


def _node(n, label, desc):
    return (f'<div class="node" data-stage="{n}">'
            f'<strong>{label}</strong><span>{desc}</span></div>')


def valid_html():
    """A minimal EXPLAINER.html that passes all 12 static checks."""
    nodes = "\n".join([
        _node(1, "User goal", "One goal in plain language."),
        _node(2, "GoalRunner", "Runs the goal loop."),
        _node(3, "Mode decision", "Ask, Plan, or Execute."),
        _node(4, "Research", "Web search and memory recall."),
        _node(5, "Plan as DAG", "Steps with deliverables."),
        _node(6, "Sandbox", "Runs steps in isolation."),
        _node(7, "verify_plan", "Checks results by code."),
        _node(8, "Repair", "Fixes failed steps, retries."),
        _node(9, "ApprovalGate", "Human approves before live."),
        _node(10, "Live execution", "Runs only what was approved."),
        _node(11, "Learn", "Persists the DAG and skills."),
    ])
    body = FILLER * 4
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>How Aidon Works</title>
<style>
body {{ background: #0a1f1a; color: #e8f5ee; font-family: sans-serif; text-align: center; }}
h1 {{ text-align: center; color: #7fe3c0; }}
.node {{ background: #123f31; border: 1px solid #e58aa0; border-radius: 8px; padding: 8px; margin: 6px; }}
.dot {{ animation: flow 2s linear infinite; }}
@keyframes flow {{ from {{ left: 0; }} to {{ left: 100%; }} }}
</style>
</head>
<body>
<h1>How Aidon Works</h1>
<div id="stage-indicator">Stage 1/11: User goal</div>
<div>
<button id="play">Play</button>
<button id="pause">Pause</button>
<button id="restart">Restart</button>
<button id="step">Step</button>
</div>
<div id="diagram">
{nodes}
</div>
<div class="legend">Legend: mint is a step, rose is a decision or gate, dark green is the background. The repair loop goes back to the sandbox.</div>
<p>{body}</p>
<script>
let stage = 1;
const total = 11;
const indicator = document.getElementById('stage-indicator');
function show(n) {{ stage = n; indicator.textContent = 'Stage ' + n + '/11: step ' + n; }}
document.getElementById('play').addEventListener('click', function() {{ setInterval(function() {{ if (stage < total) show(stage + 1); }}, 1000); }});
document.getElementById('pause').addEventListener('click', function() {{ clearInterval(0); }});
document.getElementById('restart').addEventListener('click', function() {{ show(1); }});
document.getElementById('step').addEventListener('click', function() {{ if (stage < total) show(stage + 1); }});
function animate() {{ requestAnimationFrame(animate); }}
animate();
</script>
</body>
</html>
"""


class StaticChecksTests(unittest.TestCase):
    def setUp(self):
        self.html = valid_html()

    def test_valid_doc_passes_all_static_checks(self):
        checks = {c["name"]: c["ok"] for c in M4.static_checks(self.html)}
        self.assertEqual(set(checks), STATIC_CHECK_NAMES)
        self.assertEqual(len(checks), 12)
        self.assertTrue(all(checks.values()), checks)

    def test_missing_step_button_fails_controls(self):
        html = self.html.replace('<button id="step">Step</button>', "")
        checks = {c["name"]: c["ok"] for c in M4.static_checks(html)}
        self.assertFalse(checks["controls_present"])

    def test_external_url_fails(self):
        html = self.html.replace(
            "</head>", '<link rel="stylesheet" href="https://example.com/x.css"></head>')
        checks = {c["name"]: c["ok"] for c in M4.static_checks(html)}
        self.assertFalse(checks["no_external_urls"])
        self.assertFalse(checks["single_file"])

    def test_fetch_call_fails_external_urls(self):
        html = self.html.replace("animate();", "fetch('/api'); animate();")
        checks = {c["name"]: c["ok"] for c in M4.static_checks(html)}
        self.assertFalse(checks["no_external_urls"])

    def test_missing_pipeline_term_fails(self):
        html = self.html.replace("Repair", "Fix").replace("repair", "fix")
        checks = {c["name"]: c["ok"] for c in M4.static_checks(html)}
        self.assertFalse(checks["pipeline_terms"])

    def test_forbidden_term_fails(self):
        html = self.html.replace("</body>", "<p>Aidon is part of AuRoRA.</p></body>")
        checks = {c["name"]: c["ok"] for c in M4.static_checks(html)}
        self.assertFalse(checks["no_forbidden_terms"])

    def test_no_animation_fails(self):
        html = self.html.replace("@keyframes flow", "@keyframe flow")
        html = html.replace("requestAnimationFrame", "requestAnimationFram")
        checks = {c["name"]: c["ok"] for c in M4.static_checks(html)}
        self.assertFalse(checks["has_animation"])

    def test_few_nodes_fails_stage_nodes(self):
        # Strip the node class and data-stage from 8 of the 11 nodes; 3
        # nodes + the stage indicator is 4 node-like elements, below
        # the 5 minimum.
        html = self.html
        for n in range(4, 12):
            html = html.replace(f'class="node" data-stage="{n}"',
                                'class="box"')
        checks = {c["name"]: c["ok"] for c in M4.static_checks(html)}
        self.assertFalse(checks["has_stage_nodes"])

    def test_short_doc_fails_min_content(self):
        html = self.html.split("<p>")[0] + "</body></html>"
        checks = {c["name"]: c["ok"] for c in M4.static_checks(html)}
        self.assertFalse(checks["min_content"])


class BrowserChecksTests(unittest.TestCase):
    def test_playwright_missing_records_not_run(self):
        # Playwright is not installed in this environment.
        res = M4.browser_checks(Path("/tmp/does-not-exist.html"))
        self.assertEqual({c["name"] for c in res}, BROWSER_CHECK_NAMES)
        self.assertEqual(len(res), 6)
        self.assertTrue(all(c["ok"] is None for c in res), res)

    def test_relative_path_is_resolved_before_goto(self):
        """A relative --output path must not kill the browser checks.

        Regression: qwen4 128K M4 (2026-12-05) — all 6 browser checks
        came back not-run with 'relative path can't be expressed as a
        file URI', because browser_checks() called Path.as_uri() on the
        relative out_dir path. The path is resolved to absolute first.
        Playwright is faked here: goto records its URL, then raises to
        stop the flow; the checks still come back not-run, but goto must
        have been reached with an absolute file:// URL.
        """
        import sys
        from unittest.mock import MagicMock
        seen = {}
        page = MagicMock()
        page.on.return_value = None

        def _goto(url):
            seen["url"] = url
            raise RuntimeError("stop after goto")

        page.goto.side_effect = _goto
        browser = MagicMock()
        browser.new_page.return_value = page
        pw = MagicMock()
        pw.chromium.launch.return_value = browser
        sync_pw = MagicMock()
        sync_pw.return_value.__enter__.return_value = pw
        fake_api = MagicMock()
        fake_api.sync_playwright = sync_pw
        fake_pkg = MagicMock()
        fake_pkg.sync_api = fake_api
        with patch.dict(sys.modules, {"playwright": fake_pkg,
                                      "playwright.sync_api": fake_api}):
            res = M4.browser_checks(Path("results/m4/<label>/EXPLAINER.html"))
        self.assertTrue(seen["url"].startswith("file:///"), seen)
        self.assertEqual({c["name"] for c in res}, BROWSER_CHECK_NAMES)
        self.assertTrue(all(c["ok"] is None for c in res), res)

    def test_stage_number_parsing(self):
        self.assertEqual(M4._stage_number("Stage 3/9: GoalRunner"), 3)
        self.assertEqual(M4._stage_number("Stage 1/11"), 1)
        self.assertIsNone(M4._stage_number("no number here"))


class TemperatureTests(unittest.TestCase):
    def test_default_is_greedy_zero(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(M4._resolve_temperature(None), 0.0)

    def test_env_override(self):
        with patch.dict(os.environ, {"AIVA_ARCHIE_TEMP": "0.7"}):
            self.assertEqual(M4._resolve_temperature(None), 0.7)

    def test_explicit_value_wins_over_env(self):
        with patch.dict(os.environ, {"AIVA_ARCHIE_TEMP": "0.7"}):
            self.assertEqual(M4._resolve_temperature(1.0), 1.0)
            self.assertEqual(M4._resolve_temperature(0), 0.0)


class KnownGapTests(unittest.TestCase):
    def test_word_stuffed_html_passes_static_checks(self):
        """All pipeline words stuffed in one hidden div still pass the
        presence checks. The browser checks and human review are what
        catch a vacuous diagram."""
        html = """<!DOCTYPE html>
<html>
<head><title>How Aidon Works</title>
<style>body { background: #0a1f1a; text-align: center; }
@keyframes flow { from { left: 0; } to { left: 100%; } }</style>
</head>
<body>
<h1>How Aidon Works</h1>
<div id="stage-indicator">Stage 1/1: goal</div>
<button>Play</button><button>Pause</button><button>Restart</button><button>Step</button>
<div style="display:none">goal research dag sandbox approval live learn repair</div>
<div class="node">a</div><div class="node">b</div><div class="node">c</div>
<div class="node">d</div><div class="node">e</div>
<p>""" + FILLER * 4 + """</p>
<script>requestAnimationFrame(function(){});</script>
</body>
</html>
"""
        checks = {c["name"]: c["ok"] for c in M4.static_checks(html)}
        self.assertEqual(len(checks), 12)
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
        self.assertTrue(M4._has_dark_background(html))

    def test_var_with_dark_fallback_passes(self):
        html = "<style>body { background-color: var(--missing, #111); }</style>"
        self.assertTrue(M4._has_dark_background(html))

    def test_gradient_ending_in_dark_var_passes(self):
        html = ("<style>:root { --bg: #04120f; } body { background: "
                "radial-gradient(1200px 700px at 15% -10%, rgba(116,240,203,.10), "
                "transparent 60%), var(--bg); }</style>")
        self.assertTrue(M4._has_dark_background(html))

    def test_gradient_with_dark_hex_stops_passes(self):
        html = ("<style>body { background: linear-gradient(180deg,#051310 0%, "
                "#040e0b 100%); }</style>")
        self.assertTrue(M4._has_dark_background(html))

    def test_literal_dark_background_still_passes(self):
        html = "<style>body { background: #0a1f1a; }</style>"
        self.assertTrue(M4._has_dark_background(html))

    def test_no_background_fails(self):
        html = "<html><body><p>hi</p></body></html>"
        self.assertFalse(M4._has_dark_background(html))

    def test_undefined_var_without_fallback_fails(self):
        html = "<style>body { background-color: var(--missing); }</style>"
        self.assertFalse(M4._has_dark_background(html))



if __name__ == "__main__":
    unittest.main()
