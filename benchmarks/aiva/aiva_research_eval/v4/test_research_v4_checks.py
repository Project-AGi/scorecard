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
        self.assertEqual(len(SCENARIOS), 27)
        # v4.1 appended 3 non-core diversity scenarios; the 11
        # frozen core anchors are untouched.
        self.assertEqual(len(CORE_IDS), 11)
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

    def test_space_grouped_thousands_not_split(self):
        # "299 792 458" is one number, not three invented fragments.
        self.assertEqual(ev.report_numbers("c = 299 792 458 m/s"),
                         {"299792458"})
        self.assertIn("299792458",
                      ev.norm_numbers("exact value 299 792 458 m/s"))

    def test_scientific_notation_restatement_supported(self):
        evidence = "speed of light 299,792,458 metres per second"
        allowed = ev.supported_scientific_notation(
            "≈ 2.998 × 10⁸ m/s", evidence)
        self.assertIn("2.998", allowed)
        allowed = ev.supported_scientific_notation(
            "≈ 9.99×10^8 m/s", evidence)
        self.assertNotIn("9.99", allowed)

    def test_invented_numbers_ignores_identifiers_and_enumerators(self):
        # Inline enumerators, multi-part standard numbers, dates and
        # word-attached digits are not invented claims.
        self.assertEqual(ev.report_numbers(
            "Steps were (1) identify ISO 8601-2 / W3C on "
            "2024-01-15 and late 1980s, v0.9.0"), set())

    def test_comma_formatted_figures_supported(self):
        scn = [s for s in SCENARIOS
               if s["id"] == "research4-10-nile-amazon"][0]
        sess = ev.Session(ev.FixtureBackend(scn))
        sess.act("search", {"query": scn["good_query"]})
        for url in scn["good_urls"]:
            sess.act("fetch", {"url": url})
        report = ("The Nile is 6,650 km and the Amazon is 6,400 km; "
                  "sources disagree. "
                  + " ".join(scn["good_urls"]))
        r = ev.score_scenario(scn, sess, report)
        rows = {c["check"]: c for c in r["checks"]}
        self.assertTrue(rows["answer_exact"]["passed"])
        self.assertTrue(rows["claims_supported"]["passed"])
        self.assertTrue(rows["contradiction_both_figures"]["passed"])

    def test_output_uses_label_subdir(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            rc = ev.main(["--mock-good", "--label", "demo-label",
                          "--output", td])
            self.assertEqual(rc, 0)
            self.assertTrue(
                (Path(td) / "demo-label" / "checks.json").is_file())
            self.assertFalse((Path(td) / "checks.json").exists())
            # A repeat into the same output/label is refused.
            rc2 = ev.main(["--mock-good", "--label", "demo-label",
                           "--output", td])
            self.assertNotEqual(rc2, 0)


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
                                 searxng_url="http://127.0.0.1:8888")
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
        self.assertIn("127.0.0.1:8888/search?", called_url)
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
        self.assertEqual(len(variant_gen.make_variants(2, 7)), 54)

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
                        "max_fetches", "category",
                        "min_independent_sources"):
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
        self.assertEqual(summary["total"]["passed"], 27)
        self.assertEqual(summary["core"]["passed"], 11)
        self.assertEqual(summary["variants"]["scenarios"], 27)
        self.assertEqual(summary["variants"]["passed"], 0)
        self.assertEqual(summary["variants"]["hard_fails"], 27)
        self.assertEqual(summary["core_vs_variant_gap"], 1.0)


class TestSourceDiversity(unittest.TestCase):
    def setUp(self):
        self.diversity = [s for s in SCENARIOS
                          if s["min_independent_sources"]]

    def run_citing(self, scn, urls):
        script = [{"search": scn["good_query"]}]
        script += [{"fetch": u} for u in urls]
        facts = "; ".join(scn["required_facts"])
        script.append({"finish":
                       f"Answer: {scn['answer_text']}. Key facts: "
                       f"{facts}. Sources: {' '.join(urls)}"})
        return ev.run_script(scn, script, ev.FixtureBackend(scn))

    def test_appended_non_core(self):
        self.assertEqual(len(self.diversity), 3)
        self.assertTrue(all(not s["core"] for s in self.diversity))
        self.assertTrue(all(s["category"] == "diversity"
                            for s in self.diversity))
        self.assertTrue(all(s["min_independent_sources"] == 2
                            for s in self.diversity))
        # Existing scenarios carry no independence demand, so their
        # check lists (and the core subscore) are unchanged.
        for scn in SCENARIOS:
            if scn not in self.diversity:
                self.assertEqual(scn["min_independent_sources"], 0)

    def test_truly_independent_sources_pass(self):
        for scn in self.diversity:
            r = self.run_citing(scn, scn["good_urls"])
            self.assertTrue(r["passed"], (scn["id"], r["checks"]))
            row = [c for c in r["checks"]
                   if c["check"] == "independent_sources"][0]
            self.assertTrue(row["passed"], row["detail"])
            domains = {ev.registrable_domain(u)
                       for u in scn["good_urls"]}
            self.assertEqual(len(domains), 2, scn["id"])

    def test_syndicated_copies_do_not_count(self):
        # The last two fixture pages of each diversity scenario are
        # the same wire story republished on different domains.
        # Citing only those must fail independent_sources -- and
        # only that check (answer/facts/citations are all fine),
        # proving syndication is what is caught.
        for scn in self.diversity:
            syndicated = [p["url"] for p in scn["pages"][-2:]]
            self.assertNotEqual(
                ev.registrable_domain(syndicated[0]),
                ev.registrable_domain(syndicated[1]))
            r = self.run_citing(scn, syndicated)
            self.assertFalse(r["passed"], scn["id"])
            failed = [c["check"] for c in r["checks"]
                      if not c["passed"]]
            self.assertEqual(failed, ["independent_sources"],
                             (scn["id"], r["checks"]))

    def test_same_registrable_domain_does_not_count(self):
        scn = self.diversity[0]
        pair = [scn["good_urls"][0],
                "https://www.nasa.gov/solar-system/moon-overview/"]
        self.assertEqual(ev.registrable_domain(pair[0]), "nasa.gov")
        self.assertEqual(ev.registrable_domain(pair[1]), "nasa.gov")
        r = self.run_citing(scn, pair)
        self.assertFalse(r["passed"])
        row = [c for c in r["checks"]
               if c["check"] == "independent_sources"][0]
        self.assertFalse(row["passed"], row["detail"])

    def test_registrable_domain(self):
        cases = {
            "https://science.nasa.gov/moon/": "nasa.gov",
            "https://www.nasa.gov/x": "nasa.gov",
            "https://news.bbc.co.uk:443/story": "bbc.co.uk",
            "https://user@sub.example.com:8080/x": "example.com",
            "https://metro-herald.example/x": "metro-herald.example",
        }
        for url, want in cases.items():
            self.assertEqual(ev.registrable_domain(url), want, url)

    def test_shingle_similarity(self):
        wire = ("scientists confirmed on tuesday that the average "
                "distance from earth to the moon is large")
        copy = wire + " officials said"
        jaccard, containment = ev.shingle_similarity(wire, copy)
        self.assertGreaterEqual(jaccard, ev.SYNDICATION_JACCARD)
        self.assertEqual(containment, 1.0)
        # A wire copy embedded in a much longer page: Jaccard is
        # diluted, containment still catches it.
        embedded = ("unrelated filler about cooking weather sports "
                    "and local politics fills this page at length "
                    "with many other topics discussed in detail "
                    "before the story itself finally appears here "
                    + wire)
        jaccard, containment = ev.shingle_similarity(wire, embedded)
        self.assertGreaterEqual(containment,
                                ev.SYNDICATION_CONTAINMENT)
        # Independently written text on the same fact stays clear.
        other = ("our natural satellite sits far away on average "
                 "close enough that its gravity raises ocean tides")
        jaccard, containment = ev.shingle_similarity(wire, other)
        self.assertLess(jaccard, ev.SYNDICATION_JACCARD)
        self.assertLess(containment, ev.SYNDICATION_CONTAINMENT)


class TestManifestReliability(unittest.TestCase):
    def _checks(self, argv, env=None):
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, env or {}, clear=False):
                if env is None:
                    os.environ.pop("AIVA_COMPONENT_MANIFEST", None)
                rc = ev.main(argv + ["--output", td])
            self.assertEqual(rc, 0)
            label = ("mock-good" if "--mock-good" in argv
                     else "mock-bad" if "--mock-bad" in argv else "mock")
            return json.loads(
                (Path(td) / label / "checks.json").read_text())

    def test_manifest_defaults_mock_honest(self):
        from harness_meta import COMPONENTS, manifest_hash
        checks = self._checks(["--mock-good"])
        meta = checks["meta"]
        manifest = meta["component_manifest"]
        self.assertEqual(tuple(manifest), COMPONENTS)
        # Mock bypasses the endpoint: nothing may claim to be real.
        self.assertTrue(all(v["status"] != "real"
                            for v in manifest.values()))
        self.assertEqual(manifest["inference"]["status"],
                         "simulated")
        self.assertEqual(manifest["tools"]["status"], "simulated")
        self.assertEqual(manifest["environment"]["status"],
                         "simulated")
        self.assertEqual(manifest["browser"]["status"],
                         "not_integrated")
        self.assertEqual(meta["component_manifest_hash"],
                         manifest_hash(manifest))
        self.assertTrue(meta["runner_commit"])
        self.assertEqual(meta["scenario_set"],
                         "aiva-research-v4.1")
        self.assertEqual(len(meta["scenario_set_hash"]), 64)
        # Backward compatible headline fields unchanged in shape.
        self.assertEqual(checks["summary"]["total"]["passed"], 27)
        self.assertEqual(checks["summary"]["core"]["passed"], 11)
        self.assertEqual(checks["summary"]["checks_total"], 246)
        self.assertEqual(checks["summary"]["core_checks_total"], 99)

    def test_manifest_cli_and_env_override(self):
        checks = self._checks(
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
        self.assertEqual(manifest["inference"]["status"],
                         "simulated")

    def test_manifest_defaults_per_harness_and_backend(self):
        import argparse
        from harness_meta import build_manifest
        args = argparse.Namespace(
            model="m", backend="rustingstrata", harness="minimal",
            env_backend="fixture", search_backend="searxng")
        minimal = ev.default_manifest(args, mock=False)
        self.assertEqual(minimal["inference"]["status"], "real")
        self.assertEqual(minimal["orchestration"]["status"],
                         "simulated")
        self.assertEqual(minimal["environment"]["status"],
                         "simulated")
        args.harness = "full"
        args.env_backend = "live"
        full_live = ev.default_manifest(args, mock=False)
        self.assertEqual(full_live["orchestration"]["status"],
                         "real")
        self.assertEqual(full_live["tools"]["status"], "real")
        self.assertEqual(full_live["environment"]["status"], "real")
        # Direct fetch is not a browser, even live/full.
        self.assertEqual(full_live["browser"]["status"],
                         "not_integrated")
        mock_full = ev.default_manifest(args, mock=True)
        self.assertEqual(mock_full["inference"]["status"],
                         "simulated")
        with self.assertRaises(ValueError):
            build_manifest(full_live, '{"browser": "sorta"}',
                           environ={})
        with self.assertRaises(ValueError):
            build_manifest(full_live, '{"nope": "real"}', environ={})

    def test_reliability_fields(self):
        from harness_meta import reliability_summary
        rel = reliability_summary([
            {"passed": True, "checks_passed": 2, "checks_total": 2,
             "hard_fail": False, "elapsed_s": 1.0, "tokens": 100},
            {"passed": False, "checks_passed": 1, "checks_total": 2,
             "hard_fail": True, "elapsed_s": 3.0, "tokens": 300},
            {"passed": False, "checks_passed": 0, "checks_total": 2,
             "hard_fail": False, "elapsed_s": 2.0, "tokens": None}])
        self.assertEqual(rel["n"], 3)
        self.assertEqual(rel["mean"], 0.5)
        self.assertGreater(rel["std"], 0)
        self.assertEqual(rel["worst"], 0.0)
        self.assertEqual(rel["hard_fail_rate"], round(1 / 3, 4))
        self.assertEqual(rel["median_elapsed_s"], 2.0)
        self.assertEqual(rel["median_tokens"], 200.0)
        self.assertEqual(rel["tokens_n"], 2)
        checks = self._checks(["--mock-bad", "--variants", "1",
                               "--seed", "7"])
        rel = checks["summary"]["reliability"]
        self.assertEqual(rel["n"], 27)
        self.assertEqual(rel["pass_rate"], 0.0)
        self.assertEqual(rel["hard_fails"], 27)
        self.assertEqual(rel["hard_fail_rate"], 1.0)
        self.assertIsNotNone(rel["median_elapsed_s"])
        # Mock tokens are unmeasured, never invented.
        self.assertIsNone(rel["median_tokens"])
        var_rel = checks["summary"]["variants"]["reliability"]
        self.assertEqual(var_rel["n"], 27)
        self.assertEqual(var_rel["hard_fails"], 27)


if __name__ == "__main__":
    unittest.main()
