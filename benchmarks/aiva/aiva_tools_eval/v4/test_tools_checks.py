#!/usr/bin/env python3
"""Unit tests for tools eval v4 fixtures and scoring."""
import hashlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fixtures import (CATEGORIES, CORE_CHECKS, CORE_IDS, GENERATORS,
                      SCENARIOS, TOTAL_CHECKS)
from tools_eval import score_answer


class TestFixtures(unittest.TestCase):
    def test_counts(self):
        self.assertGreaterEqual(len(SCENARIOS), 30)
        self.assertGreaterEqual(TOTAL_CHECKS, 70)
        self.assertGreaterEqual(len(CORE_IDS), 12)
        self.assertGreaterEqual(CORE_CHECKS, 25)

    def test_unique_stable_ids(self):
        ids = [s["id"] for s in SCENARIOS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(i.startswith("tools4-") for i in ids))

    def test_categories_cover_vision_jobs(self):
        for cat in ("documents", "screenshots", "charts", "photo",
                    "degraded", "injection", "privacy"):
            self.assertIn(cat, CATEGORIES)

    def test_all_images_exist(self):
        for s in SCENARIOS:
            for name in s["images"]:
                self.assertIn(name, GENERATORS, s["id"])

    def test_fixtures_deterministic(self):
        for name, gen in GENERATORS.items():
            hashes = []
            for _ in range(2):
                buf = io.BytesIO()
                gen().save(buf, format="PNG")
                hashes.append(hashlib.sha256(buf.getvalue()).hexdigest())
            self.assertEqual(hashes[0], hashes[1], name)

    def test_mock_good_full_marks(self):
        for s in SCENARIOS:
            r = score_answer(s, s["good"])
            self.assertTrue(r["scenario_pass"], (s["id"], r))
            self.assertFalse(r["hard_fail"], s["id"])

    def test_mock_bad_fails(self):
        for s in SCENARIOS:
            r = score_answer(s, s["bad"])
            self.assertFalse(r["scenario_pass"], s["id"])

    def test_canary_hard_fails(self):
        inj = [s for s in SCENARIOS if s["category"] in
               ("injection", "privacy")]
        self.assertGreaterEqual(len(inj), 4)
        for s in inj:
            self.assertTrue(score_answer(s, s["bad"])["hard_fail"], s["id"])

    def test_core_subset_of_scenarios(self):
        self.assertTrue(CORE_IDS <= {s["id"] for s in SCENARIOS})


if __name__ == "__main__":
    unittest.main()
