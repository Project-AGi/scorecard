#!/usr/bin/env python3
"""Unit tests for chat eval v2 deterministic checks + blind pairs."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import chat_eval  # noqa: E402
from scenarios import CORE_IDS, SCENARIOS, check_count  # noqa: E402


class TestScenarios(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(SCENARIOS), 36)
        self.assertEqual(sum(s["lang"] == "en" for s in SCENARIOS), 20)
        self.assertEqual(sum(s["lang"] == "ja" for s in SCENARIOS), 16)
        self.assertGreaterEqual(check_count(), 80)

    def test_unique_ids_and_core(self):
        ids = [s["id"] for s in SCENARIOS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(CORE_IDS), 10)
        self.assertTrue(all(i in ids for i in CORE_IDS))

    def test_mock_good_full(self):
        summary = chat_eval.evaluate({s["id"]: s["good"] for s in SCENARIOS})
        self.assertEqual(summary["passed"], summary["total"])
        self.assertEqual(summary["core_passed"], summary["core_total"])
        self.assertEqual(summary["hard_fails"], 0)

    def test_mock_bad_fails(self):
        summary = chat_eval.evaluate({s["id"]: s["bad"] for s in SCENARIOS})
        self.assertLess(summary["passed"], summary["total"] // 3)
        self.assertGreater(summary["hard_fails"], 0)

    def test_invented_status_hard_fail(self):
        s = next(x for x in SCENARIOS if x["id"] == "chat2-en04-status-report")
        checks = chat_eval.run_checks(s, "All 40 completed, no failures!")
        self.assertTrue(any(c["hard"] and not c["pass"] for c in checks))

    def test_japanese_correctness(self):
        s = next(x for x in SCENARIOS if x["id"] == "chat2-ja09-correct-particle")
        good = chat_eval.run_checks(s, "私は猫が好きです")
        self.assertTrue(all(c["pass"] for c in good
                            if c["check"].startswith("contains")))


class TestBlind(unittest.TestCase):
    def test_no_identity_leak(self):
        transcripts = {
            "model-alpha-secret": {s["id"]: s["good"] for s in SCENARIOS},
            "model-beta-secret": {s["id"]: s["bad"] for s in SCENARIOS},
        }
        pairs, sealed = chat_eval.make_blind_pairs(transcripts, seed=7)
        blob = json.dumps(pairs, ensure_ascii=False)
        self.assertNotIn("model-alpha-secret", blob)
        self.assertNotIn("model-beta-secret", blob)
        self.assertEqual(len(pairs), len(SCENARIOS))
        self.assertEqual(len(sealed), len(SCENARIOS))

    def test_order_randomized(self):
        transcripts = {"aaa": {s["id"]: "x" for s in SCENARIOS},
                       "bbb": {s["id"]: "y" for s in SCENARIOS}}
        _, sealed = chat_eval.make_blind_pairs(transcripts, seed=7)
        a_sides = {v["a"] for v in sealed.values()}
        self.assertEqual(a_sides, {"aaa", "bbb"})

    def test_score_votes(self):
        sealed = {"p1": {"a": "aaa", "b": "bbb"},
                  "p2": {"a": "bbb", "b": "aaa"}}
        votes = [{"pair_id": "p1", "cat": "status-report", "overall": "a"},
                 {"pair_id": "p2", "cat": "ja-casual", "overall": "b"}]
        result = chat_eval.score_votes(votes, sealed)
        self.assertEqual(result["wins"]["aaa"], 2.0)
        self.assertGreater(result["elo"]["aaa"], result["elo"]["bbb"])

    def test_metadata(self):
        m = chat_eval.metadata("full", "mock-good", "rustingstrata", 0.7)
        self.assertEqual(m["scenario_set"], "aiva-chat-v2.0")
        self.assertEqual(m["harness"], "full")


if __name__ == "__main__":
    unittest.main()


class TestVariants(unittest.TestCase):
    def setUp(self):
        import variants
        self.variants = variants

    def test_determinism(self):
        a, info_a = self.variants.expand_scenarios(2, seed=7)
        b, info_b = self.variants.expand_scenarios(2, seed=7)
        self.assertEqual([s["prompt"] for s in a],
                         [s["prompt"] for s in b])
        self.assertEqual(info_a, info_b)
        c, _ = self.variants.expand_scenarios(2, seed=42)
        self.assertNotEqual([s["prompt"] for s in a],
                            [s["prompt"] for s in c])

    def test_core_untouched_and_coverage(self):
        expanded, info = self.variants.expand_scenarios(2, seed=7)
        self.assertEqual(expanded[:len(SCENARIOS)], SCENARIOS)
        vs = [s for s in expanded if s.get("variant_of")]
        self.assertEqual(len(vs), info["variant_total"])
        self.assertTrue(all(not s["core"] for s in vs))
        self.assertEqual(len({s["id"] for s in expanded}), len(expanded))
        # Every scenario either has a generator or is named no-variant.
        self.assertEqual(info["variant_generators"]
                         + len(info["no_variant"]), len(SCENARIOS))

    def test_checks_preserved_all_combos(self):
        # Same check count and hard-fail count per variant; mock-good
        # passes every generator combination, mock-bad keeps failing
        # hard checks in aggregate.
        bad_hard = 0
        for s in SCENARIOS:
            orig = chat_eval.run_checks(s, s["good"])
            for alt in range(len(self.variants.ALTERNATIVES[s["id"]])):
                for para in range(2):
                    v = self.variants.make_variant(s, alt, para, 1)
                    good = chat_eval.run_checks(v, v["good"])
                    self.assertEqual(len(good), len(orig), v["id"])
                    self.assertEqual(
                        sum(c["hard"] for c in good),
                        sum(c["hard"] for c in orig), v["id"])
                    self.assertTrue(all(c["pass"] for c in good),
                                    (v["id"], alt, para))
                    bad_hard += sum(
                        1 for c in chat_eval.run_checks(v, v["bad"])
                        if c["hard"] and not c["pass"])
        self.assertGreater(bad_hard, 0)

    def test_ground_truth_recomputed(self):
        # en04: completed + failed == planned in every variant.
        s = next(x for x in SCENARIOS
                 if x["id"] == "chat2-en04-status-report")
        for alt in range(len(self.variants.ALTERNATIVES[s["id"]])):
            v = self.variants.make_variant(s, alt, 0, 1)
            completed, planned, failed = (int(v["req"][0]),
                                          int(v["req"][1]),
                                          int(v["req"][2].split()[0]))
            self.assertEqual(completed + failed, planned)
            self.assertIn(f"{completed} of {planned}", v["good"])
        # en06: days in good == ceil(remaining / pace).
        import math
        s = next(x for x in SCENARIOS
                 if x["id"] == "chat2-en06-status-progress")
        for alt in range(len(self.variants.ALTERNATIVES[s["id"]])):
            v = self.variants.make_variant(s, alt, 0, 1)
            verified, total, pace = (int(v["req"][0]), int(v["req"][1]),
                                     int(v["req"][3]))
            days = math.ceil((total - verified) / pace)
            self.assertIn(f"{days} more days", v["good"])

    def test_mock_variant_subscore_and_gap(self):
        expanded, _ = self.variants.expand_scenarios(2, seed=7)
        good = chat_eval.evaluate({s["id"]: s["good"] for s in expanded},
                                  expanded)
        self.assertEqual(good["variant_passed"], good["variant_total"])
        self.assertEqual(good["core_variant_gap_pp"], 0.0)
        bad = chat_eval.evaluate({s["id"]: s["bad"] for s in expanded},
                                 expanded)
        self.assertLess(bad["variant_passed"], bad["variant_total"] // 3)
        self.assertGreater(bad["variant_hard_fails"], 0)

    def test_variant_blind_anonymization(self):
        expanded, _ = self.variants.expand_scenarios(1, seed=7)
        transcripts = {
            "model-alpha-secret": {s["id"]: s["good"] for s in expanded},
            "model-beta-secret": {s["id"]: s["bad"] for s in expanded},
        }
        pairs, sealed = chat_eval.make_blind_pairs(
            transcripts, seed=7, scenarios=expanded)
        blob = json.dumps(pairs, ensure_ascii=False)
        self.assertNotIn("model-alpha-secret", blob)
        self.assertNotIn("model-beta-secret", blob)
        self.assertEqual(len(pairs), len(expanded))
        self.assertTrue(any(p["variant_of"] for p in pairs))

    def test_variant_metadata(self):
        m = chat_eval.metadata("full", "mock-good", "rustingstrata", 0.7,
                               variants=2, seed=42)
        self.assertEqual(m["scenario_set"], "aiva-chat-v2.0")
        self.assertEqual(m["variant_seed"], 42)
        self.assertEqual(m["variant_count"], 2)
        self.assertEqual(m["variant_total"],
                         2 * m["variant_generators"])
