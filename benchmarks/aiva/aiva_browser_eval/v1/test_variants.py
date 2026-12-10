"""Unit tests for browser eval variant multiplication."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_eval import Session, run_script  # noqa: E402
from sites import CORE_IDS, SCENARIO_SET_ID, SCENARIOS  # noqa: E402
from variants import (NO_VARIANT, SPECS, VariantSession,  # noqa: E402
                      make_variant, variant_summary)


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
        # Not a version bump.
        self.assertEqual(SCENARIO_SET_ID, "aiva-browser-v1.1")

    def test_spec_tokens_present(self):
        sites_src = (Path(__file__).parent / "sites.py").read_text()
        for sc in SCENARIOS:
            corpus = (sc["task"] + json.dumps(sc["checks"])
                      + json.dumps(sc["good"])
                      + json.dumps(sc["bad"]) + sites_src)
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
            r = run_script(sc, sc["good"], variant=v)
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
                good = run_script(sc, sc["good"], variant=v)
                self.assertTrue(good["passed"],
                                f"{sc['id']} v{i} good failed")
                bad = run_script(sc, sc["bad"], variant=v)
                self.assertFalse(bad["passed"],
                                 f"{sc['id']} v{i} bad passed")

    def test_fixture_consistency_across_pages(self):
        # One bijection over every view: substituted price/name is
        # the same on the listing page and the product page, and
        # submissions/visited stay in original space (the same
        # wrapper sits above simulated and playwright sessions).
        sc = next(s for s in SCENARIOS
                  if s["id"] == "compare-contradiction")
        v = make_variant(sc["id"], 7, 0)
        sess = VariantSession(Session(), v)
        view = sess.goto(sc["start"], push=False)
        self.assertIn(v.mapping["49.99"]
                      if "49.99" in v.mapping else "49.99",
                      v.apply("49.99"))
        self.assertNotIn("Widget A", view)
        self.assertIn(v.mapping["Widget"], view)
        self.assertEqual(sess.visited, [sc["start"]])

    def test_variant_summary_gap(self):
        s = variant_summary([{"passed": True}], [{"passed": False}],
                            [{"passed": True}])
        self.assertEqual(s["core_minus_variant_gap"], 1.0)
        self.assertEqual(s["robustness"]["score"], 0.0)


if __name__ == "__main__":
    unittest.main()
