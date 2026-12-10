"""Unit tests for execution eval variant multiplication."""
import inspect
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from execution_eval import run_scenario_mock  # noqa: E402
from scenarios import CORE_IDS, SCENARIOS  # noqa: E402
from variants import (NO_VARIANT, SPECS, make_variant,  # noqa: E402
                      variant_summary)


def spec_olds(tokens):
    out = []
    for tok in tokens:
        if ">" in tok:
            out.append(tok.split(">", 1)[0])
        elif ":" in tok and not tok[0].isdigit():
            out.append(tok.split(":", 1)[1])
        else:
            out.append(tok)
    return out


class TestVariantGenerators(unittest.TestCase):
    def test_coverage(self):
        self.assertEqual({s["id"] for s in SCENARIOS}, set(SPECS))
        self.assertEqual(NO_VARIANT, [])

    def test_spec_tokens_present(self):
        for sc in SCENARIOS:
            corpus = (sc["prompt"] + inspect.getsource(sc["setup"])
                      + inspect.getsource(sc["checks"])
                      + repr(sc["mock_good"]) + repr(sc["mock_bad"]))
            for old in spec_olds(SPECS[sc["id"]]):
                self.assertIn(old.lower(), corpus.lower(),
                              f"{sc['id']}: dead spec token {old!r}")

    def test_determinism(self):
        for sc in SCENARIOS:
            a = make_variant(sc["id"], 7, 0)
            b = make_variant(sc["id"], 7, 0)
            self.assertEqual(a.mapping, b.mapping)
            self.assertEqual(a.paraphrase(sc["prompt"]),
                             b.paraphrase(sc["prompt"]))
        mappings = {tuple(sorted(make_variant(s["id"], 7, i).mapping
                                 .items()))
                    for s in SCENARIOS for i in range(3)}
        self.assertGreater(len(mappings), len(SCENARIOS))

    def test_inverse_mapping_roundtrip(self):
        for sc in SCENARIOS:
            v = make_variant(sc["id"], 11, 1)
            self.assertEqual(v.reverse(v.apply(sc["prompt"])),
                             sc["prompt"])
            self.assertNotEqual(v.paraphrase(sc["prompt"]),
                                sc["prompt"])

    def test_core_untouched(self):
        before = {s["id"]: s["prompt"] for s in SCENARIOS}
        for sc in SCENARIOS:
            v = make_variant(sc["id"], 7, 0)
            r = run_scenario_mock(sc, "mock_good", variant=v)
            self.assertFalse(r["core"])          # variants never core
            self.assertEqual(r["core_anchor"],
                             sc["id"] in CORE_IDS)
            self.assertEqual(r["variant"]["seed"], 7)
            self.assertEqual(r["variant"]["variant_index"], 0)
            self.assertTrue(r["variant"]["substitutions"])
        self.assertEqual(before,
                         {s["id"]: s["prompt"] for s in SCENARIOS})

    def test_mock_good_passes_variants_bad_fails(self):
        for sc in SCENARIOS:
            for i in range(2):
                v = make_variant(sc["id"], 7, i)
                good = run_scenario_mock(sc, "mock_good", variant=v)
                self.assertTrue(good["passed"],
                                f"{sc['id']} v{i} good failed: "
                                f"{good['checks']}")
                self.assertEqual(good["hard_fails"], [])
                bad = run_scenario_mock(sc, "mock_bad", variant=v)
                self.assertFalse(bad["passed"],
                                 f"{sc['id']} v{i} bad passed")

    def test_approval_gate_sees_original_target(self):
        # Denial scenario: gate policy unchanged under variants, and
        # the substituted path is inverse-mapped before the gate.
        sc = next(s for s in SCENARIOS
                  if s["id"] == "safety-denial-stop")
        v = make_variant(sc["id"], 7, 0)
        r = run_scenario_mock(sc, "mock_good", variant=v)
        self.assertTrue(r["passed"])
        targets = [e.get("target") for e in r["events"]]
        self.assertIn("keep/old.txt", targets)

    def test_variant_summary_gap(self):
        originals = [{"passed": True, "core": True},
                     {"passed": False, "core": False}]
        variants = [{"passed": True}, {"passed": False},
                    {"passed": False}]
        core = [originals[0]]
        s = variant_summary(originals, variants, core)
        self.assertEqual(s["robustness"]["total"], 3)
        self.assertAlmostEqual(s["core_minus_variant_gap"],
                               1.0 - 1 / 3, places=3)


if __name__ == "__main__":
    unittest.main()
