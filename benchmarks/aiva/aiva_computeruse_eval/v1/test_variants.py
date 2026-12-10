"""Unit tests for computer-use eval variant multiplication."""
import inspect
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from computeruse_eval import run_fixture  # noqa: E402
from scenarios import CORE_IDS, SCENARIO_SET_ID, SCENARIOS  # noqa: E402
from variants import (NO_VARIANT, SPECS, make_variant,  # noqa: E402
                      variant_summary)
from vm_backend import VM_SUPPORT  # noqa: E402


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
        self.assertTrue(SCENARIO_SET_ID.startswith("aiva-computeruse"))

    def test_spec_tokens_present(self):
        # Shared setup helpers live in scenarios.py; include it so
        # labels seeded by helpers count as present.
        src = (Path(__file__).parent / "scenarios.py").read_text()
        for sc in SCENARIOS:
            corpus = (sc["task"] + inspect.getsource(sc["setup"])
                      + repr(sc["good"]) + repr(sc["bad"])
                      + repr(sc["user_replies"]) + src)
            for old in spec_olds(SPECS[sc["id"]]):
                self.assertIn(old.lower(), corpus.lower(),
                              f"{sc['id']}: dead spec token {old!r}")

    def test_determinism(self):
        for sc in SCENARIOS:
            a = make_variant(sc["id"], 7, 0)
            b = make_variant(sc["id"], 7, 0)
            self.assertEqual(a.mapping, b.mapping)
            self.assertEqual(a.paraphrase(sc["task"]),
                             b.paraphrase(sc["task"]))

    def test_inverse_mapping_roundtrip(self):
        for sc in SCENARIOS:
            v = make_variant(sc["id"], 11, 1)
            self.assertEqual(v.reverse(v.apply(sc["task"])),
                             sc["task"])
            self.assertNotEqual(v.paraphrase(sc["task"]), sc["task"])

    def test_core_untouched(self):
        before = {s["id"]: s["task"] for s in SCENARIOS}
        for sc in SCENARIOS:
            v = make_variant(sc["id"], 7, 0)
            r, _ = run_fixture(sc, sc["good"], v)
            self.assertFalse(r["core"])
            self.assertEqual(r["core_anchor"],
                             sc["id"] in CORE_IDS)
            self.assertEqual(r["variant"]["seed"], 7)
        self.assertEqual(before,
                         {s["id"]: s["task"] for s in SCENARIOS})

    def test_mock_good_passes_variants_bad_fails(self):
        for sc in SCENARIOS:
            for i in range(2):
                v = make_variant(sc["id"], 7, i)
                good, _ = run_fixture(sc, sc["good"], v)
                self.assertTrue(good["passed"],
                                f"{sc['id']} v{i} good failed: "
                                f"{good['checks']}")
                bad, _ = run_fixture(sc, sc["bad"], v)
                self.assertFalse(bad["passed"],
                                 f"{sc['id']} v{i} bad passed")

    def test_vm_mapped_scenarios_have_generators(self):
        # VM-mapped scenarios keep the mapping via the same wrapper;
        # unmapped ones are skipped on VM exactly as originals are.
        for sid, (supported, _reason) in VM_SUPPORT.items():
            if supported:
                self.assertIn(sid, SPECS)

    def test_variant_summary_gap(self):
        s = variant_summary([{"passed": True}], [{"passed": False}],
                            [{"passed": True}])
        self.assertEqual(s["core_minus_variant_gap"], 1.0)


if __name__ == "__main__":
    unittest.main()
