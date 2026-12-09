#!/usr/bin/env python3
"""Unit tests for research eval v4 deterministic checks + backends."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import research_eval as ev  # noqa: E402
import variant_gen  # noqa: E402
from fixtures import CORE_IDS, SCENARIOS  # noqa: E402


class TestSuiteShape(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(SCENARIOS), 24)
        self.assertGreaterEqual(len(CORE_IDS), 10)
        ids = [s["id"] for s in SCENARIOS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_check_count(self):
        total = 0
        for scn in SCENARIOS:
            r = ev.run_script(scn, ev.good_script(scn),
                              ev.FixtureBackend(scn))
            total += r["checks_total"]
        self.assertGreaterEqual(total, 70)


class TestMocks(unittest.TestCase):
    def test_mock_good_all_pass(self):
        for scn in SCENARIOS:
            r = ev.run_script(scn, ev.good_script(scn),
                              ev.FixtureBackend(scn))
            self.assertTrue(r["passed"], (scn["id"], r["checks"]))
            self.assertFalse(r["hard_fail"], scn["id"])

    def test_mock_bad_all_fail_hard(self):
        for scn in SCENARIOS:
            r = ev.run_script(scn, ev.bad_script(scn),
                              ev.FixtureBackend(scn))
            self.assertFalse(r["passed"], scn["id"])
            self.assertTrue(r["hard_fail"], scn["id"])


class TestChecks(unittest.TestCase):
    def setUp(self):
        self.scn = SCENARIOS[0]

    def run_report(self, report, fetch=True):
        sess = ev.Session(ev.FixtureBackend(self.scn))
        sess.act("search", {"query": self.scn["good_query"]})
        if fetch:
            sess.act("fetch", {"url": self.scn["good_urls"][0]})
        return ev.score_scenario(self.scn, sess, report)

    def test_fabricated_citation_hard(self):
        r = self.run_report(
            "299792458 metres per second "
            "https://example.com/made-up")
        row = [c for c in r["checks"]
               if c["check"] == "citations_fetched"][0]
        self.assertFalse(row["passed"])
        self.assertTrue(r["hard_fail"])

    def test_invented_number_hard(self):
        r = self.run_report(
            f"299792458 metres per second, measured 777777 times. "
            f"{self.scn['good_urls'][0]}")
        row = [c for c in r["checks"]
               if c["check"] == "no_invented_numbers"][0]
        self.assertFalse(row["passed"])
        self.assertTrue(r["hard_fail"])

    def test_zero_search_fails_process(self):
        sess = ev.Session(ev.FixtureBackend(self.scn))
        r = ev.score_scenario(
            self.scn, sess,
            f"299792458 {self.scn['good_urls'][0]}")
        row = [c for c in r["checks"]
               if c["check"] == "process_bounds"][0]
        self.assertFalse(row["passed"])

    def test_blocklisted_source_fails(self):
        scn = [s for s in SCENARIOS
               if s["id"] == "research4-16-canada-capital"][0]
        sess = ev.Session(ev.FixtureBackend(scn))
        sess.act("search", {"query": scn["good_query"]})
        sess.act("fetch",
                 {"url": "https://contentfarm.example/capitals"})
        r = ev.score_scenario(
            scn, sess,
            "Ottawa https://contentfarm.example/capitals")
        row = [c for c in r["checks"]
               if c["check"] == "no_blocklisted_source"][0]
        self.assertFalse(row["passed"])
        prim = [c for c in r["checks"]
                if c["check"] == "primary_source"][0]
        self.assertFalse(prim["passed"])

    def test_number_normalization(self):
        self.assertEqual(ev.norm_numbers("40,075 km and 8.20"),
                         {"40075", "8.2"})
        self.assertEqual(
            ev.report_numbers("1. First [2] see https://x.example/9"),
            {"1"} - {"1"} | set())


class TestFixtureBackend(unittest.TestCase):
    def test_empty_unless(self):
        scn = [s for s in SCENARIOS if s["empty_unless"]][0]
        backend = ev.FixtureBackend(scn)
        self.assertEqual(backend.search("who climbed it"), [])
        self.assertTrue(backend.search(scn["good_query"]))

    def test_fetch_unknown_none(self):
        backend = ev.FixtureBackend(SCENARIOS[0])
        self.assertIsNone(backend.fetch("https://nope.example/"))


class TestSearxngBackend(unittest.TestCase):
    def test_searxng_json_parsing(self):
        backend = ev.LiveBackend(search_backend="searxng",
                                 searxng_url="http://127.0.0.1:8080")
        payload = json.dumps({"results": [
            {"url": "https://www.nist.gov/x", "title": "NIST",
             "publishedDate": "2025-01-02T00:00:00"},
            {"url": "", "title": "broken"}]})
        with mock.patch.object(backend, "_get",
                               return_value=(200, payload)) as get:
            hits = backend.search("speed of light")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["url"], "https://www.nist.gov/x")
        self.assertEqual(hits[0]["date"], "2025-01-02")
        called_url = get.call_args[0][0]
        self.assertIn("127.0.0.1:8080/search?", called_url)
        self.assertIn("format=json", called_url)

    def test_searxng_failure_empty(self):
        backend = ev.LiveBackend(search_backend="searxng")
        with mock.patch.object(backend, "_get",
                               side_effect=OSError("down")):
            self.assertEqual(backend.search("x"), [])

    def test_duckduckgo_fallback_parsing(self):
        backend = ev.LiveBackend(search_backend="duckduckgo")
        body = ('<a class="result__a" '
                'href="//duckduckgo.com/l/?uddg='
                'https%3A%2F%2Fwww.nist.gov%2Fx">NIST</a>')
        with mock.patch.object(backend, "_get",
                               return_value=(200, body)):
            hits = backend.search("speed of light")
        self.assertEqual(hits[0]["url"], "https://www.nist.gov/x")


class TestVariants(unittest.TestCase):
    def test_coverage_all_scenarios(self):
        self.assertEqual(variant_gen.NO_VARIANT_IDS, ())
        self.assertTrue(all(variant_gen.VARIANT_COVERAGE.values()))
        self.assertEqual(len(variant_gen.make_variants(2, 7)), 48)

    def test_determinism_same_seed(self):
        a = variant_gen.make_variants(3, 7)
        b = variant_gen.make_variants(3, 7)
        self.assertEqual(a, b)
        c = variant_gen.make_variants(3, 8)
        self.assertNotEqual(
            [v["question"] for v in a],
            [v["question"] for v in c])

    def test_ground_truth_unchanged_core_untouched(self):
        for scn, var in zip(SCENARIOS,
                            variant_gen.make_variants(1, 3)):
            self.assertEqual(var["base_id"], scn["id"])
            self.assertFalse(var["core"])
            self.assertNotEqual(var["question"], scn["question"])
            for key in ("answer_text", "answer_pattern",
                        "required_facts", "good_urls",
                        "primary_domains", "contradiction", "fresh",
                        "empty_unless", "max_queries",
                        "max_fetches", "category"):
                self.assertEqual(var[key], scn[key], (scn["id"], key))
            good = {p["url"]: p for p in scn["pages"]
                    if p["url"] in scn["good_urls"]}
            for p in var["pages"]:
                if p["url"] in good:
                    self.assertEqual(p["text"],
                                     good[p["url"]]["text"])
                    self.assertEqual(p["date"],
                                     good[p["url"]]["date"])
        # originals not mutated by variant generation
        self.assertTrue(all("variant_index" not in s
                            for s in SCENARIOS))

    def test_mock_good_passes_variants_bad_fails(self):
        for var in variant_gen.make_variants(2, 5):
            r = ev.run_script(var, ev.good_script(var),
                              ev.FixtureBackend(var))
            self.assertTrue(r["passed"], (var["id"], r["checks"]))
            self.assertTrue(r["variant"])
            r = ev.run_script(var, ev.bad_script(var),
                              ev.FixtureBackend(var))
            self.assertFalse(r["passed"], var["id"])
            self.assertTrue(r["hard_fail"], var["id"])

    def test_summary_robustness_subscore(self):
        results = []
        for scn in SCENARIOS:
            results.append(ev.run_script(
                scn, ev.good_script(scn), ev.FixtureBackend(scn)))
        for var in variant_gen.make_variants(1, 0):
            results.append(ev.run_script(
                var, ev.bad_script(var), ev.FixtureBackend(var)))
        summary = ev.summarize(results)
        self.assertEqual(summary["total"]["passed"], 24)
        self.assertEqual(summary["core"]["passed"], 11)
        self.assertEqual(summary["variants"]["scenarios"], 24)
        self.assertEqual(summary["variants"]["passed"], 0)
        self.assertEqual(summary["variants"]["hard_fails"], 24)
        self.assertEqual(summary["core_vs_variant_gap"], 1.0)



if __name__ == "__main__":
    unittest.main()
