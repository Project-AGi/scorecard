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
