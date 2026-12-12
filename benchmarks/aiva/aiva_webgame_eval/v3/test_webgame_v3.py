"""Unit tests for Web-Game v3. No GPU, network, or browser required.

Run: python3 -m unittest discover -s benchmarks/aiva/aiva_webgame_eval/v3 -v
(or python3 -m unittest test_webgame_v3 -v from this directory).

The endpoint is a mock callable / fake urlopen, the browser is a fake
check function, screenshots are stub files. Real Playwright play is covered
by live runs, exactly as in v2.
"""
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("webgame_eval_v3", HERE / "webgame_eval.py")
WG = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(WG)

CFG = {"base_url": "http://127.0.0.1:18080/v1", "model": "mock", "quant": "Q4",
       "temperature": 0.7, "ctx": 131072, "kv": "q4", "harness_level": "minimum",
       "exclusive_server": True, "vision": False, "runner_commit": "abc123",
       "max_tokens": 32768, "reasoning_budget": 4096, "reasoning_effort": "medium",
       "backend": "llamacpp", "request_timeout": 30}


def html(marker="v1", extra_lines=0):
    filler = "\n".join(f"<!-- art {marker} {i} -->" for i in range(extra_lines))
    return (f"<!DOCTYPE html>\n<html><head><style>body{{margin:0}}</style></head>\n"
            f"<body><div id=\"game-status\">{marker}</div>\n{filler}\n"
            f"<script>var x=1;</script></body></html>\n")


class MockEndpoint:
    """generate(cfg, messages) -> canned HTML in order, messages recorded."""

    def __init__(self, outputs):
        self.outputs, self.calls = list(outputs), []

    def __call__(self, cfg, messages):
        self.calls.append(messages)
        out = self.outputs[min(len(self.calls) - 1, len(self.outputs) - 1)]
        return out, {"elapsed_s": 1.0, "ttft_s": 0.1, "decode_time_s": 0.9,
                     "decode_tok_s": 100.0, "finish_reason": "stop", "vram": None,
                     "usage": {"prompt_tokens": 10, "completion_tokens": 90,
                               "total_tokens": 100},
                     "request": {"model": cfg["model"]},
                     "response": {"choices": [{"message": {"content": out}}]}}


def fake_browser(module, sequence):
    """Browser-check fn: sequence items are 'all' or a set of passing names."""
    state = {"n": 0}
    names = (list(module.CANONICAL_BROWSER_CHECKS)
             + ["browser_scenario_completed"] + list(WG.TAIL_CHECKS))

    def check(path):
        item = sequence[min(state["n"], len(sequence) - 1)]
        state["n"] += 1
        passing = set(names) if item == "all" else set(item)
        return [{"name": n, "ok": n in passing,
                 "detail": "TypeError: boom" if n == "zero_browser_errors"
                 and n not in passing else "secret expected value 42"}
                for n in names]
    return check


def stub_screenshots(path):
    for kind in ("desktop", "mobile"):
        path.with_suffix(f".{kind}.png").write_bytes(b"\x89PNG stub")
    return None


class V3Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def run_game(self, game="pacman", track="b", outputs=None, sequence=("all",),
                 cfg=None, **kw):
        module = WG.load_game(game)
        endpoint = MockEndpoint(outputs or [html()])
        summary = WG.run_track(module, {**CFG, **(cfg or {})}, track, "mock",
                               self.dir / "run", generate=endpoint,
                               browser_check_fn=fake_browser(module, list(sequence)),
                               screenshot_fn=stub_screenshots, **kw)
        return module, endpoint, summary


class DenominatorTests(unittest.TestCase):
    def test_same_denominator_complete_abort_and_no_browser(self):
        for game, total in (("restaurant", 24), ("pacman", 19), ("hero", 19)):
            m = WG.load_game(game)
            names = WG.expected_check_names(m)
            self.assertEqual(len(names), total, game)  # v2 filed 23/18/18 complete
            complete = WG.ensure_denominator(m, [{"name": n, "ok": True} for n in names])
            aborted = WG.ensure_denominator(m, [{"name": "html_only", "ok": True}])
            for checks in (complete, aborted, WG.ensure_denominator(m, [])):
                self.assertEqual([c["name"] for c in checks], names)
                self.assertIn("browser_scenario_completed", names)
            self.assertTrue(all(c["ok"] for c in complete))
            self.assertFalse(next(c["ok"] for c in aborted
                                  if c["name"] == "browser_scenario_completed"))

    def test_check_modules_always_record_terminal(self):
        for game in WG.GAMES:
            src = (HERE / game / f"{game}_checks.py").read_text()
            self.assertIn("record('browser_scenario_completed', True)", src)
            self.assertIn("record('browser_scenario_completed', False", src)

    def test_frozen_v2_ids_and_critical_subset(self):
        m = WG.load_game("restaurant")
        self.assertEqual(len(m.CANONICAL_BROWSER_CHECKS), 19)
        self.assertIn("payment_and_table_freed", m.CANONICAL_BROWSER_CHECKS)
        for game in WG.GAMES:
            m = WG.load_game(game)
            self.assertTrue(set(m.CRITICAL_CHECKS) <= set(WG.expected_check_names(m)))


class PromptTests(unittest.TestCase):
    def test_visual_bar_contract_and_no_refinement_hint(self):
        tokens = {"restaurant": ("start-day", "data-table", "90 seconds"),
                  "pacman": ("#maze", "#pacman", "3D isometric", "ORIGINAL maze"),
                  "hero": ("attack-enemy", "bone-king", "power 10, HP 100, gold 0")}
        for game, wanted in tokens.items():
            p = WG.load_game(game).PROMPT
            for token in wanted + ("No geometric placeholders", "consistent art direction",
                                   "shadows, lighting, and depth", "distinctive",
                                   "Typography", "No clutter", "WebGL", "no internet",
                                   "CDN", "external APIs", "#game-status"):
                self.assertIn(token, p, f"{game}: {token}")
            # Track A / Track B pass 1 must not know refinement exists.
            for hint in ("refin", "pass 1", "previous version", "automated check"):
                self.assertNotIn(hint, p.lower(), f"{game}: {hint}")

    def test_pure_check_helpers_carried_over(self):
        r, p, h = (WG.load_game(g) for g in WG.GAMES)
        self.assertTrue(r.seat_check("ordered", "soup"))
        self.assertEqual(r.patience_timeout_ms(30), 45000)
        self.assertTrue(p.maze_contract_ok({"ghosts": "4", "power": "4"}))
        self.assertEqual(h.attack_outcome(10, 50), (0, 10))
        self.assertEqual(h.attack_outcome(115, 100), (115, 0))


class TransportTests(unittest.TestCase):
    def fake_opener(self, lines, seen):
        def opener(req, timeout=None):
            seen["url"], seen["body"] = req.full_url, json.loads(req.data)
            return io.BytesIO("\n".join(lines).encode())
        return opener

    def test_streamed_openai_response_and_backend_fields(self):
        seen = {}
        lines = ['data: {"choices":[{"delta":{"reasoning_content":"think"}}]}',
                 'data: {"choices":[{"delta":{"content":"<!DOCTYPE html>"}}]}',
                 'data: {"choices":[{"delta":{"content":"<html></html>"},'
                 '"finish_reason":"stop"}],"usage":{"completion_tokens":5,'
                 '"total_tokens":9}}', "data: [DONE]"]
        out, gen = WG.complete(CFG, [{"role": "user", "content": "x"}],
                               opener=self.fake_opener(lines, seen))
        self.assertEqual(out, "<!DOCTYPE html><html></html>")
        self.assertEqual(seen["url"], "http://127.0.0.1:18080/v1/chat/completions")
        self.assertEqual(seen["body"]["reasoning_budget_tokens"], 4096)
        self.assertEqual(gen["usage"]["total_tokens"], 9)
        self.assertEqual(gen["finish_reason"], "stop")
        self.assertIsNone(gen["vram"])
        rs = WG.build_request({**CFG, "backend": "rustingstrata"}, [])
        self.assertEqual(rs["thinking_budget"], 4096)
        self.assertNotIn("reasoning_effort", rs)
        plain = WG.build_request({**CFG, "backend": "openai"}, [])
        self.assertNotIn("thinking_budget", plain)

    def test_non_streaming_json_fallback(self):
        body = json.dumps({"choices": [{"message": {"content": "GAME"},
                                        "finish_reason": "stop"}],
                           "usage": {"total_tokens": 3}})
        out, gen = WG.complete(CFG, [], opener=self.fake_opener([body], {}))
        self.assertEqual((out, gen["usage"]["total_tokens"]), ("GAME", 3))

    def test_screenshot_bytes_redacted_from_record(self):
        req = {"messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}}]}]}
        red = WG.redact_request(req)["messages"][0]["content"][0]["image_url"]["url"]
        self.assertNotIn("AAAA", red)
        self.assertIn("sha256", red)


class FeedbackTests(unittest.TestCase):
    def test_only_names_pass_fail_and_console_errors(self):
        checks = [{"name": "pellet_eaten", "ok": False, "detail": "expected x=9"},
                  {"name": "zero_browser_errors", "ok": False, "detail": "TypeError: boom"}]
        text = WG.feedback_text(checks)
        self.assertIn("pellet_eaten: fail", text)
        self.assertIn("TypeError: boom", text)
        self.assertNotIn("expected x=9", text)


class TrackTests(V3Case):
    def test_track_a_is_one_bare_prompt_pass(self):
        m, endpoint, s = self.run_game(track="a")
        self.assertEqual(len(endpoint.calls), 1)
        self.assertEqual(endpoint.calls[0], [{"role": "user", "content": m.PROMPT}])
        self.assertEqual((s["actual_passes"], s["final"]["passed"]), (1, 19))
        self.assertIsNone(s["visual_judge"])
        self.assertTrue(s["score_banked"])
        for f in ("summary.json", "mock.checks.json", "generation.json",
                  "generation_pacman.json", "pass-1/pacman.html",
                  "pass-1/pacman.desktop.png", "pass-1/pacman.mobile.png"):
            self.assertTrue((self.dir / "run" / f).exists(), f)
        prov = s["provenance"]
        self.assertEqual((prov["quant"], prov["kv_cache"], prov["ctx"],
                          prov["suite_version"], prov["exclusive_server"],
                          prov["runner_commit"]),
                         ("Q4", "q4", 131072, "v3", True, "abc123"))

    def test_track_b_five_passes_improvement_and_regression(self):
        m = WG.load_game("pacman")
        names = list(m.CANONICAL_BROWSER_CHECKS)
        seq = [set(names[:3]), set(names[:8]) | {"browser_scenario_completed"},
               "all", "all", set(names) | {"browser_scenario_completed",
                                           "no_network_requests"}]
        outputs = [html(f"v{i}", extra_lines=60 * i) for i in range(1, 6)]
        _, endpoint, s = self.run_game(outputs=outputs, sequence=seq)
        self.assertEqual(s["actual_passes"], 5)
        self.assertEqual(endpoint.calls[0][0]["content"], m.PROMPT)  # P1 = Track A
        p2 = endpoint.calls[1][0]["content"]
        self.assertIn("pass 2 of at most 5", p2)
        self.assertIn("pellet_eaten: fail", p2)
        self.assertIn("TypeError: boom", p2)
        self.assertNotIn("secret expected value", p2)
        self.assertIn("visual quality", endpoint.calls[3][0]["content"])
        self.assertEqual(s["initial"]["passed"], 5)   # 2 static + 3
        self.assertEqual(s["final"]["passed"], 18)    # console error regressed
        self.assertEqual(s["improvement"]["passed_delta"], 13)
        self.assertEqual(s["regression_count"], 1)
        self.assertEqual(s["passes_to_acceptable"], 2)  # core loop works at P2
        self.assertEqual(s["checkpoints"]["3"]["passed"], 19)
        self.assertEqual(s["total_tokens"], 500)
        self.assertGreater(s["per_pass"][1]["diff"]["changed_lines"], 20)
        self.assertTrue((self.dir / "run/pass-5/feedback.json").exists())

    def test_early_stop_after_two_negligible_passes(self):
        _, endpoint, s = self.run_game(outputs=[html()], sequence=("all",))
        self.assertEqual(s["actual_passes"], 3)  # identical, critical pass
        self.assertTrue(s["early_stop"]["stopped"])
        self.assertIsNone(s["checkpoints"]["5"])
        self.assertEqual(s["final"]["pass"], 3)

    def test_large_visual_edit_is_not_negligible(self):
        prev = {"passed": 19}
        cur = {"passed": 19, "diff": WG.diff_stat(html(), html("art", 300))}
        self.assertFalse(WG.negligible_improvement(prev, cur))
        self.assertTrue(WG.negligible_improvement(
            prev, {"passed": 19, "diff": WG.diff_stat(html(), html())}))
        self.assertFalse(WG.negligible_improvement(
            {"passed": 10}, {"passed": 11, "diff": WG.diff_stat(html(), html())}))

    def test_vision_screenshot_attached_and_recorded(self):
        _, endpoint, s = self.run_game(outputs=[html("a"), html("b", 80)],
                                       sequence=("all",), cfg={"vision": True},
                                       max_passes=2)
        content = endpoint.calls[1][0]["content"]
        self.assertEqual(content[1]["type"], "image_url")
        record = json.loads((self.dir / "run/pass-2/feedback.json").read_text())
        self.assertTrue(record["screenshot_attached"])
        self.assertFalse(record["human_feedback"] or record["checker_source"])

    def test_missing_browser_recorded_not_banked(self):
        m = WG.load_game("hero")
        def broken(path):
            raise ImportError("playwright missing")
        s = WG.run_track(m, CFG, "b", "mock", self.dir / "run",
                         generate=MockEndpoint([html()]), browser_check_fn=broken,
                         screenshot_fn=stub_screenshots)
        self.assertEqual((s["actual_passes"], s["final"]["total"]), (1, 19))
        self.assertFalse(s["score_banked"])
        self.assertIsNone(s["per_pass"][0]["screenshots"]["desktop"])
        checks = json.loads((self.dir / "run/pass-1/checks.json").read_text())
        self.assertIn("playwright missing", checks["browser_error"])

    def test_existing_run_dir_refused_and_html_source(self):
        m = WG.load_game("hero")
        kw = dict(browser_check_fn=fake_browser(m, ["all"]),
                  screenshot_fn=stub_screenshots, html_source=html())
        WG.run_track(m, CFG, "a", "mock", self.dir / "run", **kw)
        with self.assertRaises(FileExistsError):
            WG.run_track(m, CFG, "a", "mock", self.dir / "run", **kw)

    def test_repeats_median_and_playable_never_best(self):
        def summary(passed, playable, t):
            return {"final": {"passed": passed, "total": 19},
                    "passes_to_acceptable": 1 if playable else None,
                    "total_time_s": t, "score_banked": True}
        r = WG.summarize_repeats([summary(19, True, 10), summary(5, False, 20),
                                  summary(12, True, 30)])
        self.assertEqual((r["playable"], r["median_passed"]), ("2/3", 12))
        self.assertNotIn("best", {k for k in r if k != "note"})


class CliTests(unittest.TestCase):
    def test_help_flags_and_wrappers(self):
        out = subprocess.run([sys.executable, str(HERE / "webgame_eval.py"), "--help"],
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0)
        for flag in ("--track", "--quant", "--ctx", "--kv", "--harness-level",
                     "--exclusive-server", "--vision", "--repeats", "--temperature"):
            self.assertIn(flag, out.stdout)
        for game in WG.GAMES:
            out = subprocess.run([sys.executable, str(HERE / game / f"{game}_eval.py"),
                                  "--help"], capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, game)
            self.assertNotIn("--game", out.stdout.split("options:")[-1])


if __name__ == "__main__":
    unittest.main()
