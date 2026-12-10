"""Unit tests for memory eval variant multiplication."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from memory_eval import score_scenario, summarize  # noqa: E402
from scenarios import build_track_a, build_track_b, fixture_transcripts  # noqa: E402
from variants import (NO_VARIANT, SPECS, make_variant,  # noqa: E402
                      reverse_transcript, transform_scenario,
                      transform_transcript, variant_summary)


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
    @classmethod
    def setUpClass(cls):
        cls.a = build_track_a(20261209, 8192)
        cls.b = build_track_b()
        cls.scenarios = cls.a + cls.b

    def test_coverage(self):
        self.assertEqual({s["id"] for s in self.scenarios},
                         set(SPECS))
        self.assertEqual(NO_VARIANT, [])

    def test_spec_tokens_present(self):
        for sc in self.scenarios:
            corpus = json.dumps(
                {k: sc.get(k) for k in
                 ("pack", "question", "sessions", "seed_store",
                  "checks", "good", "bad", "good_reply",
                  "bad_reply")}, default=str)
            for old in spec_olds(SPECS[sc["id"]]):
                self.assertIn(old.lower(), corpus.lower(),
                              f"{sc['id']}: dead spec token {old!r}")

    def test_determinism(self):
        for sc in self.scenarios:
            a = make_variant(sc["id"], 7, 0)
            b = make_variant(sc["id"], 7, 0)
            self.assertEqual(a.mapping, b.mapping)

    def test_ground_truth_recomputed(self):
        # Needle substitution: variant pack/question carry the new
        # code, the old code is gone, and inverse-mapping a variant
        # answer restores the original ground truth.
        sc = next(s for s in self.a if s["id"] == "a-needle-0")
        v = make_variant(sc["id"], 7, 0)
        variant_sc = transform_scenario(sc, v)
        self.assertNotIn("KX-4821", variant_sc["pack"])
        self.assertIn(v.mapping["KX-4821"], variant_sc["pack"])
        self.assertEqual(
            v.reverse(f"code {v.mapping['KX-4821']}"), "code KX-4821")
        # Original scenario untouched.
        self.assertIn("KX-4821", sc["pack"])

    def test_core_untouched_and_tracks_separate(self):
        before = {s["id"]: json.dumps(
            {k: s.get(k) for k in ("pack", "question", "sessions")},
            default=str) for s in self.scenarios}
        rows, variant_rows = [], []
        fixture = fixture_transcripts("good", 20261209, 8192)
        for sc in self.scenarios:
            row = score_scenario(sc, fixture[sc["id"]])
            row["core_anchor"] = bool(sc.get("core"))
            rows.append(row)
            v = make_variant(sc["id"], 7, 0)
            transform_scenario(sc, v)
            vrow = score_scenario(
                sc, reverse_transcript(
                    transform_transcript(fixture[sc["id"]], v), v))
            vrow["core"] = False
            variant_rows.append(vrow)
        after = {s["id"]: json.dumps(
            {k: s.get(k) for k in ("pack", "question", "sessions")},
            default=str) for s in self.scenarios}
        self.assertEqual(before, after)
        summary = summarize(rows)
        self.assertIn("track_a", summary)
        self.assertIn("track_b", summary)
        self.assertNotIn("combined", summary)
        for track in ("A", "B"):
            vs = variant_summary(
                [r for r in rows if r["track"] == track],
                [r for r in variant_rows if r["track"] == track],
                [r for r in rows if r["track"] == track
                 and r["core"]], pass_key="pass")
            self.assertEqual(vs["robustness"]["score"], 1.0)
            self.assertEqual(vs["core_minus_variant_gap"], 0.0)

    def test_mock_good_passes_variants_bad_fails(self):
        for kind, expect in (("good", True), ("bad", False)):
            fixture = fixture_transcripts(kind, 20261209, 8192)
            for sc in self.scenarios:
                for i in range(2):
                    v = make_variant(sc["id"], 7, i)
                    row = score_scenario(
                        sc, reverse_transcript(
                            transform_transcript(
                                fixture[sc["id"]], v), v))
                    self.assertEqual(
                        row["pass"], expect,
                        f"{sc['id']} v{i} {kind}: {row['failures']}")


if __name__ == "__main__":
    unittest.main()
