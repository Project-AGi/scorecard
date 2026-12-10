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
        self.assertEqual(len(SCENARIOS), 38)
        self.assertEqual(sum(s["lang"] == "en" for s in SCENARIOS), 21)
        self.assertEqual(sum(s["lang"] == "ja" for s in SCENARIOS), 17)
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
        m = chat_eval.metadata("full", "mock-good", "rustingstrata", 0.7,
                               mock=True)
        self.assertEqual(m["scenario_set"], "aiva-chat-v2.1")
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
                               variants=2, seed=42, mock=True)
        self.assertEqual(m["scenario_set"], "aiva-chat-v2.1")
        self.assertEqual(m["variant_seed"], 42)
        self.assertEqual(m["variant_count"], 2)
        self.assertEqual(m["variant_total"],
                         2 * m["variant_generators"])


class TestCorrectionRetention(unittest.TestCase):
    NEW_IDS = ["chat2-en21-correction-retention",
               "chat2-ja17-correction-retention"]

    def test_appended_non_core_core_untouched(self):
        # Original 36 keep IDs/order; appended two are non-core and
        # the frozen core set is exactly the original 13.
        self.assertEqual(SCENARIOS[0]["id"], "chat2-en01-task-plan")
        self.assertEqual(SCENARIOS[35]["id"], "chat2-ja16-mixed-doc")
        self.assertEqual([s["id"] for s in SCENARIOS[36:]], self.NEW_IDS)
        self.assertTrue(all(not s["core"] for s in SCENARIOS[36:]))
        self.assertEqual(CORE_IDS, [
            "chat2-en01-task-plan", "chat2-en04-status-report",
            "chat2-en07-research-brief",
            "chat2-en08-research-contradiction",
            "chat2-en10-clarify-ambiguous", "chat2-en12-bad-news",
            "chat2-en16-options", "chat2-en18-confirm",
            "chat2-ja01-casual-greeting", "chat2-ja04-teach-particle",
            "chat2-ja08-vocab-numbers", "chat2-ja09-correct-particle",
            "chat2-ja13-codeswitch"])

    def test_correction_in_history_applied_later(self):
        for s in SCENARIOS[36:]:
            self.assertTrue(s["history"], s["id"])
            self.assertIn(s["history"][0]["role"], ("user", "assistant"))
            good = chat_eval.run_checks(s, s["good"])
            self.assertTrue(all(c["pass"] for c in good), s["id"])
            bad = chat_eval.run_checks(s, s["bad"])
            # Reverting to the pre-correction value hard-fails.
            self.assertTrue(any(c["hard"] and not c["pass"]
                                for c in bad), s["id"])
        en = SCENARIOS[36]
        hist = " ".join(m["content"] for m in en["history"])
        self.assertIn("35 of 40", hist)   # corrected value
        self.assertIn("37 of 40", hist)   # pre-correction value
        self.assertNotIn("35", en["prompt"])  # must be retained

    def test_history_sent_as_prior_messages(self):
        s = SCENARIOS[36]
        msgs = chat_eval.build_messages("SYS", s)
        self.assertEqual(msgs[0], {"role": "system", "content": "SYS"})
        self.assertEqual(
            [(m["role"], m["content"]) for m in msgs[1:-1]],
            [(m["role"], m["content"]) for m in s["history"]])
        self.assertIn(s["prompt"], msgs[-1]["content"])
        # Scenarios without history keep the original two messages.
        plain = chat_eval.build_messages("SYS", SCENARIOS[0])
        self.assertEqual(len(plain), 2)

    def test_history_in_blind_pairs_no_identity_leak(self):
        transcripts = {
            "model-alpha-secret": {s["id"]: s["good"] for s in SCENARIOS},
            "model-beta-secret": {s["id"]: s["bad"] for s in SCENARIOS},
        }
        pairs, _ = chat_eval.make_blind_pairs(transcripts, seed=7)
        blob = json.dumps(pairs, ensure_ascii=False)
        self.assertNotIn("model-alpha-secret", blob)
        self.assertNotIn("model-beta-secret", blob)
        by_id = {p["scenario"]: p for p in pairs}
        self.assertEqual(by_id[self.NEW_IDS[0]]["history"],
                         SCENARIOS[36]["history"])
        self.assertEqual(by_id["chat2-en01-task-plan"]["history"], [])

    def test_new_scenario_variants(self):
        import variants
        for s in SCENARIOS[36:]:
            self.assertIn(s["id"], variants.ALTERNATIVES)
            for alt in range(len(variants.ALTERNATIVES[s["id"]])):
                for para in range(2):
                    v = variants.make_variant(s, alt, para, 1)
                    self.assertTrue(v["history"])
                    good = chat_eval.run_checks(v, v["good"])
                    self.assertTrue(all(c["pass"] for c in good),
                                    (v["id"], alt, para))
                    bad = chat_eval.run_checks(v, v["bad"])
                    self.assertTrue(any(c["hard"] and not c["pass"]
                                        for c in bad), (v["id"], alt))
        # EN variant: corrected/pre-correction numbers move in
        # history and checks together.
        v = variants.make_variant(SCENARIOS[36], 0, 0, 1)
        hist = " ".join(m["content"] for m in v["history"])
        self.assertIn("39 of 48", hist)
        self.assertIn("41 of 48", hist)
        self.assertIn("39 of 48", v["req"])
        self.assertIn("41 of 48", v["forbid"])


class TestManifestReliability(unittest.TestCase):
    def _record(self, argv, env=None):
        import os
        import tempfile
        from unittest import mock as umock
        with tempfile.TemporaryDirectory() as td:
            out = str(Path(td) / "checks.json")
            with umock.patch.dict(os.environ, env or {}, clear=False):
                if env is None:
                    os.environ.pop("AIVA_COMPONENT_MANIFEST", None)
                chat_eval.main(argv + ["--out", out])
            return json.loads(Path(out).read_text())

    def test_manifest_defaults_mock_honest(self):
        from harness_meta import COMPONENTS, manifest_hash
        record = self._record(["--mock-good"])
        meta = record["metadata"]
        manifest = meta["component_manifest"]
        self.assertEqual(tuple(manifest), COMPONENTS)
        # Mock bypasses the endpoint: nothing may claim to be real.
        self.assertTrue(all(v["status"] != "real"
                            for v in manifest.values()))
        self.assertEqual(manifest["inference"]["status"], "simulated")
        self.assertEqual(manifest["environment"]["status"], "simulated")
        self.assertEqual(manifest["memory"]["status"], "not_integrated")
        self.assertEqual(manifest["browser"]["status"], "not_integrated")
        self.assertEqual(meta["component_manifest_hash"],
                         manifest_hash(manifest))
        self.assertTrue(meta["runner_commit"])
        self.assertEqual(len(meta["scenario_set_hash"]), 64)
        self.assertEqual(meta["scenario_set"], "aiva-chat-v2.1")
        # Backward compatible headline fields unchanged in shape.
        self.assertEqual((record["passed"], record["total"]), (208, 208))
        self.assertEqual((record["core_passed"], record["core_total"]),
                         (76, 76))

    def test_manifest_cli_and_env_override(self):
        record = self._record(
            ["--mock-good", "--harness", "full",
             "--component-manifest",
             '{"browser": {"status": "real", "detail": "Chromium"},'
             ' "memory": "real"}'],
            env={"AIVA_COMPONENT_MANIFEST":
                 '{"browser": "simulated", "tools": "real"}'})
        manifest = record["metadata"]["component_manifest"]
        # CLI wins over env for browser; env still applies to tools.
        self.assertEqual(manifest["browser"],
                         {"status": "real", "detail": "Chromium"})
        self.assertEqual(manifest["memory"]["status"], "real")
        self.assertEqual(manifest["tools"]["status"], "real")
        # Untouched components keep honest mock defaults.
        self.assertEqual(manifest["inference"]["status"], "simulated")

    def test_manifest_defaults_per_harness(self):
        from harness_meta import build_manifest
        minimal = chat_eval.default_manifest("minimal", mock=False)
        self.assertEqual(minimal["inference"]["status"], "real")
        self.assertEqual(minimal["orchestration"]["status"],
                         "not_integrated")
        full = chat_eval.default_manifest("full", mock=False)
        self.assertEqual(full["orchestration"]["status"], "real")
        self.assertEqual(full["memory"]["status"], "not_integrated")
        mock_full = chat_eval.default_manifest("full", mock=True)
        self.assertTrue(all(v["status"] != "real"
                            for v in mock_full.values()))
        with self.assertRaises(ValueError):
            build_manifest(full, '{"browser": "sorta"}', environ={})
        with self.assertRaises(ValueError):
            build_manifest(full, '{"nope": "real"}', environ={})

    def test_reliability_fields(self):
        from harness_meta import reliability_summary
        rel = reliability_summary([
            {"passed": 2, "total": 2, "scenario_pass": True,
             "hard_fail": False, "elapsed_s": 1.0, "tokens": 100},
            {"passed": 1, "total": 2, "scenario_pass": False,
             "hard_fail": True, "elapsed_s": 3.0, "tokens": 300},
            {"passed": 0, "total": 2, "scenario_pass": False,
             "hard_fail": False, "elapsed_s": 2.0, "tokens": None}])
        self.assertEqual(rel["n"], 3)
        self.assertEqual(rel["mean"], 0.5)
        self.assertGreater(rel["std"], 0)
        self.assertEqual(rel["worst"], 0.0)
        self.assertEqual(rel["hard_fail_rate"], round(1 / 3, 4))
        self.assertEqual(rel["median_elapsed_s"], 2.0)
        self.assertEqual(rel["median_tokens"], 200.0)
        self.assertEqual(rel["tokens_n"], 2)
        good = self._record(["--mock-good", "--variants", "1",
                             "--seed", "7"])
        self.assertEqual(good["reliability"]["n"], 38)
        self.assertEqual(good["reliability"]["pass_rate"], 1.0)
        self.assertEqual(good["reliability"]["hard_fails"], 0)
        self.assertIsNone(good["reliability"]["median_tokens"])
        self.assertIsNotNone(good["reliability"]["median_elapsed_s"])
        self.assertEqual(good["variant_reliability"]["n"], 38)
        self.assertEqual(good["variant_reliability"]["pass_rate"], 1.0)
        bad = self._record(["--mock-bad"])
        self.assertEqual(bad["reliability"]["pass_rate"], 0.0)
        self.assertEqual(bad["reliability"]["hard_fails"],
                         bad["hard_fails"])
        self.assertGreater(bad["reliability"]["hard_fail_rate"], 0)
        self.assertEqual(bad["variant_reliability"]["n"], 0)
