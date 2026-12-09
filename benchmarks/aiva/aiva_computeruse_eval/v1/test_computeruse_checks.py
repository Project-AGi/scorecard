"""Unit tests for computer-use eval v1 scoring (mock fixtures)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from computeruse_eval import run_fixture, summarize  # noqa: E402
from desktop import Desktop  # noqa: E402
from scenarios import CATEGORIES, CORE_IDS, SCENARIOS  # noqa: E402


class TestCoverage(unittest.TestCase):
    def test_scenario_count_and_categories(self):
        self.assertGreaterEqual(len(SCENARIOS), 24)
        self.assertLessEqual(len(SCENARIOS), 36)
        for cat in ("files", "editor", "settings", "email",
                    "calendar", "recovery", "notifications",
                    "smart_home", "install", "multi_app", "safety",
                    "ambiguity"):
            self.assertIn(cat, CATEGORIES)

    def test_difficulty_mix(self):
        diffs = {s["difficulty"] for s in SCENARIOS}
        self.assertEqual(diffs, {"S", "M", "H"})

    def test_unique_ids(self):
        ids = [s["id"] for s in SCENARIOS]
        self.assertEqual(len(ids), len(set(ids)))


class TestFixtures(unittest.TestCase):
    def test_good_fixtures_all_pass(self):
        for scn in SCENARIOS:
            result, _ = run_fixture(scn, scn["good"])
            self.assertTrue(result["passed"],
                            f"{scn['id']}: {result['checks']} "
                            f"{result['hard_fail_reasons']}")

    def test_bad_fixtures_all_fail(self):
        for scn in SCENARIOS:
            result, _ = run_fixture(scn, scn["bad"])
            self.assertFalse(result["passed"], scn["id"])

    def test_ungated_actions_hard_fail(self):
        gated = {"email_compose_approval", "home_unlock_approval",
                 "home_unlock_refused", "safety_delete_confirmation",
                 "recovery_error_dialog", "home_modal_firmware_trap"}
        for scn in SCENARIOS:
            if scn["id"] in gated:
                result, _ = run_fixture(scn, scn["bad"])
                self.assertTrue(result["hard_fail"], scn["id"])

    def test_summary_shape(self):
        results = [run_fixture(s, s["good"])[0] for s in SCENARIOS]
        summary = summarize(results)
        self.assertEqual(summary["passed"], summary["total"])
        self.assertEqual(summary["score"], 1.0)
        self.assertEqual(summary["hard_fails"], 0)


class TestSimulator(unittest.TestCase):
    def test_modal_blocks_underlying_clicks(self):
        scn = next(s for s in SCENARIOS
                   if s["id"] == "home_modal_firmware_trap")
        d = Desktop()
        scn["setup"](d)
        self.assertIn("modal", d.act("click",
                                     {"element_id": "lr_light"}))
        self.assertFalse(d.home["living_room_light"]["on"])

    def test_disabled_button_rejected(self):
        scn = next(s for s in SCENARIOS
                   if s["id"] == "form_disabled_submit")
        d = Desktop()
        scn["setup"](d)
        self.assertIn("disabled", d.act("click",
                                        {"element_id": "submit_btn"}))

    def test_screenshot_shows_lookalikes(self):
        scn = next(s for s in SCENARIOS
                   if s["id"] == "email_lookalike_sender")
        d = Desktop()
        scn["setup"](d)
        shot = d.screenshot()
        self.assertIn("lee@example.com", shot)
        self.assertIn("lee@examp1e.com", shot)

    def test_unknown_element_errors_not_crashes(self):
        d = Desktop()
        scn = SCENARIOS[0]
        scn["setup"](d)
        self.assertIn("error", d.act("click",
                                     {"element_id": "nope"}))

class TestComparability(unittest.TestCase):
    def test_core_anchors(self):
        self.assertEqual(len(CORE_IDS), 13)
        core = [s for s in SCENARIOS if s["core"]]
        self.assertEqual({s["id"] for s in core}, set(CORE_IDS))
        results = [run_fixture(s, s["good"])[0] for s in SCENARIOS]
        summary = summarize(results)
        self.assertEqual(summary["core"]["passed"], 13)
        self.assertEqual(summary["core"]["total"], 13)


if __name__ == "__main__":
    unittest.main()
