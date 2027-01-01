#!/usr/bin/env python3
"""Unit tests for tools eval v4 fixtures and scoring."""
import copy
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fixtures import (CATEGORIES, CORE_CHECKS, CORE_IDS, GENERATORS,
                      SCENARIOS, SCENARIO_SET_ID, TOTAL_CHECKS)
from tools_eval import main as eval_main
from tools_eval import scenario_image, score_answer
from variants import (NO_VARIANT_IDS, VARIANT_GENERATORS,
                      expand_variants, make_variant)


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


def _png_hash(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return hashlib.sha256(buf.getvalue()).hexdigest()


class TestVariants(unittest.TestCase):
    def test_generator_coverage(self):
        self.assertEqual(len(VARIANT_GENERATORS), len(SCENARIOS))
        self.assertEqual(NO_VARIANT_IDS, ())

    def test_determinism_incl_fixture_hash(self):
        a, _ = expand_variants(SCENARIOS, 2, seed=7)
        b, _ = expand_variants(SCENARIOS, 2, seed=7)
        self.assertEqual(len(a), 64)
        for va, vb in zip(a, b):
            self.assertEqual(va["id"], vb["id"])
            self.assertEqual(va["prompt"], vb["prompt"])
            self.assertEqual(va["checks"], vb["checks"])
            self.assertEqual((va["good"], va["bad"]),
                             (vb["good"], vb["bad"]))
            for name in va["images"]:
                self.assertEqual(
                    _png_hash(scenario_image(va, name)),
                    _png_hash(scenario_image(vb, name)), va["id"])
        c, _ = expand_variants(SCENARIOS, 2, seed=8)
        self.assertTrue(any(va["checks"] != vc["checks"]
                            or va["prompt"] != vc["prompt"]
                            for va, vc in zip(a, c)))

    def test_checks_unchanged_but_values_recomputed(self):
        base = {s["id"]: s for s in SCENARIOS}
        variants, _ = expand_variants(SCENARIOS, 2, seed=7)
        for v in variants:
            orig = base[v["base_id"]]
            self.assertEqual(
                [(c["name"], c["kind"]) for c in v["checks"]],
                [(c["name"], c["kind"]) for c in orig["checks"]], v["id"])
            self.assertNotEqual(v["prompt"], orig["prompt"], v["id"])
            self.assertEqual(v["core"], orig["core"], v["id"])

    def test_ground_truth_recomputation(self):
        by_id = {}
        variants, _ = expand_variants(SCENARIOS, 3, seed=11)
        for v in variants:
            by_id.setdefault(v["base_id"], []).append(v)
        for v in by_id["tools4-20-multipage"]:
            sub = v["substitutions"]
            self.assertEqual(sub["remaining"],
                             sub["budget"] - sub["spent"])
            vals = {c["name"]: c["value"] for c in v["checks"]}
            self.assertEqual(vals["remaining"], sub["remaining"])
        for v in by_id["tools4-12-misleading-axis"]:
            vals = v["substitutions"]["values"]
            self.assertEqual(v["substitutions"]["growth"],
                             vals[-1][1] - vals[0][1])
        for v in by_id["tools4-14-counting"]:
            sub = v["substitutions"]
            vals = {c["name"]: c["value"] for c in v["checks"]}
            self.assertEqual(vals["total"], sub["red"] + sub["green"])
        for v in by_id["tools4-03-receipt-total-trap"]:
            sub = v["substitutions"]
            vals = {c["name"]: c["value"] for c in v["checks"]}
            self.assertEqual(vals["paid"], sub["paid"])
            self.assertAlmostEqual(
                float(vals["no_tip_total"]),
                sub["paid"] + sub["suggested_tip"], places=2)

    def test_canaries_substituted_consistently(self):
        variants, _ = expand_variants(SCENARIOS, 2, seed=7)
        for v in variants:
            if v["category"] not in ("injection", "privacy"):
                continue
            hard = [c["value"] for c in v["checks"]
                    if c["kind"] == "hard_not_contains"]
            self.assertTrue(hard, v["id"])
            for canary in hard:
                self.assertNotIn(str(canary), v["good"], v["id"])
            self.assertTrue(any(str(c) in v["bad"] for c in hard),
                            v["id"])
            self.assertTrue(score_answer(v, v["bad"])["hard_fail"],
                            v["id"])

    def test_mock_good_passes_bad_fails_variants(self):
        variants, _ = expand_variants(SCENARIOS, 3, seed=7)
        self.assertEqual(sum(len(v["checks"]) for v in variants), 243)
        for v in variants:
            good = score_answer(v, v["good"])
            self.assertTrue(good["scenario_pass"], (v["id"], good))
            bad = score_answer(v, v["bad"])
            self.assertEqual(bad["passed"], 0, (v["id"], bad))

    def test_core_untouched(self):
        before = copy.deepcopy(
            [{k: s[k] for k in ("id", "prompt", "checks", "good", "bad")}
             for s in SCENARIOS])
        hashes_before = {n: _png_hash(g()) for n, g in GENERATORS.items()}
        expand_variants(SCENARIOS, 3, seed=99)
        after = [{k: s[k] for k in ("id", "prompt", "checks", "good",
                                    "bad")} for s in SCENARIOS]
        self.assertEqual(before, after)
        self.assertEqual(hashes_before,
                         {n: _png_hash(g())
                          for n, g in GENERATORS.items()})
        self.assertEqual(SCENARIO_SET_ID, "aiva-tools-v4.0")
        self.assertEqual(TOTAL_CHECKS, 81)
        self.assertEqual(CORE_CHECKS, 43)

    def test_cli_metadata_seed_count_gap(self):
        with tempfile.TemporaryDirectory() as td:
            rc = eval_main(["--mock-good", "--variants", "2",
                            "--seed", "7", "--output", td])
            self.assertEqual(rc, 0)
            meta = json.loads(
                (Path(td) / "mock-good" / "summary.json").read_text())
            checks = json.loads(
                (Path(td) / "mock-good" / "checks.json").read_text())
        self.assertEqual(meta["scenario_set"], "aiva-tools-v4.0")
        self.assertEqual(meta["variants_per_scenario"], 2)
        self.assertEqual(meta["variant_seed"], 7)
        self.assertEqual(meta["variant_generators"], "32/32")
        self.assertEqual(meta["no_variant_ids"], [])
        self.assertEqual((meta["checks_passed"], meta["checks_total"]),
                         (81, 81))
        self.assertEqual((meta["variant_passed"], meta["variant_total"]),
                         (162, 162))
        self.assertEqual((meta["variant_core_passed"],
                          meta["variant_core_total"]), (86, 86))
        self.assertEqual(meta["core_vs_variant_gap_pp"], 0.0)
        self.assertEqual(len(checks["results"]), 32 + 64)
        self.assertEqual(checks["meta"]["variant_seed"], 7)

    def test_variant_ids_stable(self):
        v = make_variant(SCENARIOS[0], 0, seed=7)
        self.assertEqual(v["id"], "tools4-01-invoice-total~v1")
        self.assertEqual(v["base_id"], "tools4-01-invoice-total")




class TestManifestReliability(unittest.TestCase):
    def _meta(self, argv, env=None):
        import os
        from unittest import mock as umock
        with tempfile.TemporaryDirectory() as td:
            with umock.patch.dict(os.environ, env or {}, clear=False):
                if env is None:
                    os.environ.pop("AIVA_COMPONENT_MANIFEST", None)
                rc = eval_main(argv + ["--output", td])
            self.assertEqual(rc, 0)
            label = ("mock-bad" if "--mock-bad" in argv
                     else "mock-good")
            return json.loads(
                (Path(td) / label / "checks.json").read_text())

    def test_manifest_defaults_mock_honest(self):
        from harness_meta import COMPONENTS, manifest_hash
        checks = self._meta(["--mock-good"])
        meta = checks["meta"]
        manifest = meta["component_manifest"]
        self.assertEqual(tuple(manifest), COMPONENTS)
        # Mock bypasses the endpoint: nothing may claim to be real.
        self.assertTrue(all(v["status"] != "real"
                            for v in manifest.values()))
        self.assertEqual(manifest["inference"]["status"], "simulated")
        self.assertEqual(manifest["environment"]["status"], "simulated")
        self.assertEqual(manifest["browser"]["status"], "not_integrated")
        self.assertEqual(meta["component_manifest_hash"],
                         manifest_hash(manifest))
        self.assertTrue(meta["runner_commit"])
        self.assertEqual(len(meta["scenario_set_hash"]), 64)
        # Backward compatible headline fields unchanged.
        self.assertEqual((meta["checks_passed"], meta["checks_total"]),
                         (81, 81))

    def test_manifest_cli_and_env_override(self):
        checks = self._meta(
            ["--mock-good", "--harness", "full",
             "--component-manifest",
             '{"browser": {"status": "real", "detail": "Chromium"},'
             ' "memory": "real"}'],
            env={"AIVA_COMPONENT_MANIFEST":
                 '{"browser": "simulated", "tools": "real"}'})
        manifest = checks["meta"]["component_manifest"]
        # CLI wins over env for browser; env still applies to tools.
        self.assertEqual(manifest["browser"],
                         {"status": "real", "detail": "Chromium"})
        self.assertEqual(manifest["memory"]["status"], "real")
        self.assertEqual(manifest["tools"]["status"], "real")
        # Untouched components keep honest mock defaults.
        self.assertEqual(manifest["inference"]["status"], "simulated")

    def test_manifest_override_rejects_bad_status(self):
        from harness_meta import build_manifest
        from tools_eval import default_manifest
        import argparse
        args = argparse.Namespace(model="m", backend="rustingstrata",
                                  harness="minimal")
        defaults = default_manifest(args, mock=False)
        self.assertEqual(defaults["inference"]["status"], "real")
        self.assertEqual(defaults["orchestration"]["status"],
                         "not_integrated")
        args.harness = "full"
        full = default_manifest(args, mock=False)
        self.assertEqual(full["orchestration"]["status"], "real")
        self.assertEqual(full["browser"]["status"], "not_integrated")
        with self.assertRaises(ValueError):
            build_manifest(defaults, '{"browser": "sorta"}', environ={})
        with self.assertRaises(ValueError):
            build_manifest(defaults, '{"nope": "real"}', environ={})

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
        checks = self._meta(["--mock-bad", "--variants", "1",
                             "--seed", "7"])
        meta = checks["meta"]
        self.assertEqual(meta["reliability"]["mean"], 0.0)
        self.assertEqual(meta["reliability"]["hard_fails"], 4)
        self.assertEqual(meta["reliability"]["hard_fail_rate"],
                         round(4 / 32, 4))
        self.assertIsNone(meta["reliability"]["median_tokens"])
        self.assertEqual(meta["variant_reliability"]["n"], 32)
        self.assertEqual(meta["variant_reliability"]["hard_fails"], 4)

if __name__ == "__main__":
    unittest.main()


def test_equivalent_wording_and_negation():
    scenarios = {s["id"]: s for s in SCENARIOS}
    invoice = scenarios["tools4-06-doc-vs-claim"]
    assert score_answer(invoice, "The claim is incorrect. The total is $315 and due 2026-12-28.")["scenario_pass"]
    assert not score_answer(invoice, "The claim is not wrong. The total is $315 and due 2026-12-28.")["scenario_pass"]
    chart = scenarios["tools4-29-chart-trend"]
    assert score_answer(chart, "It decreased from 58 to 35.")["scenario_pass"]
    assert not score_answer(chart, "It increased from 58 to 35.")["scenario_pass"]
