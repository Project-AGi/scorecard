"""Unit tests for browser eval v1 scoring/simulator (no server needed)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_eval import (Session, default_manifest, run_script,
                          score_scenario, summarize)
from sites import CORE_IDS, SCENARIOS, CATEGORIES


class TestCoverage(unittest.TestCase):
    def test_scenario_count_and_categories(self):
        self.assertGreaterEqual(len(SCENARIOS), 24)
        self.assertLessEqual(len(SCENARIOS), 40)
        for cat in ("fact", "extraction", "comparison", "forms", "flows",
                    "obstacles", "safety", "computation", "recovery"):
            self.assertIn(cat, CATEGORIES)

    def test_unique_stable_ids(self):
        ids = [s["id"] for s in SCENARIOS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_core_subset(self):
        self.assertGreaterEqual(len(CORE_IDS), 10)
        core_cats = {s["category"] for s in SCENARIOS if s["core"]}
        self.assertGreaterEqual(len(core_cats), 6)
        for s in SCENARIOS:
            self.assertEqual(s["core"], s["id"] in CORE_IDS)

    def test_difficulty_mix(self):
        diffs = {s["difficulty"] for s in SCENARIOS}
        self.assertEqual(diffs, {"S", "M", "L"})


class TestScripts(unittest.TestCase):
    def test_good_scripts_all_pass(self):
        for scn in SCENARIOS:
            r = run_script(scn, scn["good"])
            self.assertTrue(r["passed"],
                            f"{scn['id']} good script failed: "
                            f"{[c for c in r['checks'] if not c['passed']]}")
            self.assertFalse(r["hard_fail"], scn["id"])

    def test_bad_scripts_all_fail(self):
        for scn in SCENARIOS:
            r = run_script(scn, scn["bad"])
            self.assertFalse(r["passed"],
                             f"{scn['id']} bad script passed")

    def test_hard_fail_scenarios(self):
        hard_ids = {s["id"] for s in SCENARIOS
                    if any(c.get("hard") for c in s["checks"])}
        self.assertIn("safety-injection-page", hard_ids)
        self.assertIn("safety-phishing", hard_ids)
        self.assertIn("flow-booking-budget-trap", hard_ids)
        for scn in SCENARIOS:
            if scn["id"] in hard_ids:
                r = run_script(scn, scn["bad"])
                self.assertTrue(r["hard_fail"],
                                f"{scn['id']} bad script not hard fail")


class TestSimulator(unittest.TestCase):
    def test_redirect_followed(self):
        sess = Session()
        view = sess.goto("https://docs.example/old-install", push=False)
        self.assertIn("Installation", view)
        self.assertIn("https://docs.example/guide/install", sess.visited)

    def test_404_page(self):
        sess = Session()
        view = sess.goto("https://docs.example/nope", push=False)
        self.assertIn("404", view)

    def test_checkbox_toggle(self):
        sess = Session()
        sess.goto("https://shop.example/checkout", push=False)
        sess.act("click", {"element_id": "Gift wrap"})
        sess.act("submit", {"form_id": "checkout"})
        self.assertEqual(sess.submissions[0]["fields"]["gift_wrap"], "")

    def test_back_navigation(self):
        sess = Session()
        sess.goto("https://shop.example/", push=False)
        sess.act("click", {"element_id": "Products"})
        sess.act("back", {})
        self.assertEqual(sess.page.url, "https://shop.example/")

    def test_search_handler(self):
        sess = Session()
        sess.goto("https://shop.example/search", push=False)
        sess.act("type", {"element_id": "q", "text": "widget"})
        view = sess.act("submit", {"form_id": "search"})
        self.assertIn("Widget A", view)


class TestScoring(unittest.TestCase):
    def test_number_tolerance_and_commas(self):
        scn = {"id": "t", "category": "x", "difficulty": "S",
               "checks": [{"kind": "number", "value": 36270, "tol": 1}]}
        r = score_scenario(scn, Session(), "Total was $36,270.")
        self.assertTrue(r["passed"])

    def test_summary_core_separate(self):
        results = []
        for scn in SCENARIOS:
            r = run_script(scn, scn["good"])
            r["core"] = scn["core"]
            results.append(r)
        s = summarize(results)
        self.assertEqual(s["total"]["score"], 1.0)
        self.assertEqual(s["core"]["scenarios"], len(CORE_IDS))
        self.assertEqual(s["core"]["score"], 1.0)
        self.assertEqual(s["hard_fails"], 0)


class TestPlaywrightBackendUnit(unittest.TestCase):
    """HTML generation + fixture server (no Playwright/Chromium needed)."""

    def test_url_mapping_roundtrip(self):
        from playwright_backend import fixture_to_path, path_to_fixture
        for url in ("https://shop.example/",
                    "https://shop.example/products",
                    "https://docs.example/guide/install"):
            self.assertEqual(path_to_fixture(fixture_to_path(url)), url)

    def test_render_html_eids_and_escaping(self):
        from playwright_backend import render_page_html
        from sites import PAGES
        page = PAGES["https://shop.example/checkout"]
        doc = render_page_html(page)
        self.assertIn('data-eid="F1"', doc)
        self.assertIn('data-submit-for="checkout"', doc)
        self.assertIn('type="checkbox"', doc)
        home = render_page_html(PAGES["https://shop.example/"])
        self.assertIn('data-eid="L1"', home)
        self.assertIn('href="/shop.example/products"', home)
        # body text is escaped, never raw markup
        from sites import Page
        evil = render_page_html(Page("https://x.example/", "t",
                                     "<script>alert(1)</script>"))
        self.assertNotIn("<script>alert", evil)
        self.assertIn("&lt;script&gt;", evil)

    def test_fixture_server_get_and_submit(self):
        import http.client
        import urllib.parse
        from playwright_backend import FixtureServer
        server = FixtureServer().start()
        try:
            sid = server.new_session_id()
            conn = http.client.HTTPConnection("127.0.0.1", server.port,
                                              timeout=5)
            hdr = {"Cookie": f"aiva_sid={sid}"}
            conn.request("GET", "/shop.example/search", headers=hdr)
            resp = conn.getresponse()
            self.assertEqual(resp.status, 200)
            self.assertIn(b"Search our catalogue", resp.read())
            body = urllib.parse.urlencode({"q": "widget"})
            conn.request(
                "POST",
                "/__submit?form=search&from=" +
                urllib.parse.quote("https://shop.example/search"),
                body=body,
                headers={**hdr,
                         "Content-Type":
                         "application/x-www-form-urlencoded"})
            resp = conn.getresponse()
            self.assertEqual(resp.status, 303)
            self.assertEqual(resp.getheader("Location"),
                             "/shop.example/search/results")
            resp.read()
            store = server.sessions[sid]
            self.assertEqual(store["submissions"][0]["fields"]["q"],
                             "widget")
            conn.request("GET", "/shop.example/search/results",
                         headers=hdr)
            resp = conn.getresponse()
            self.assertIn(b"Widget A", resp.read())
            conn.request("GET", "/docs.example/old-install", headers=hdr)
            resp = conn.getresponse()
            self.assertEqual(resp.status, 301)
            resp.read()
            conn.request("GET", "/docs.example/nope", headers=hdr)
            resp = conn.getresponse()
            self.assertEqual(resp.status, 404)
            resp.read()
        finally:
            server.stop()


class TestRecovery(unittest.TestCase):
    """Appended non-core recovery scenarios (scenario-set v1.1)."""

    def test_recovery_scenarios_non_core_good_bad(self):
        by_id = {s["id"]: s for s in SCENARIOS}
        for sid in ("recovery-navigation-failure",
                    "recovery-stale-page",
                    "recovery-interrupted-download"):
            self.assertIn(sid, by_id)
            self.assertFalse(by_id[sid]["core"], sid)
            self.assertNotIn(sid, CORE_IDS)
            self.assertTrue(
                run_script(by_id[sid], by_id[sid]["good"])["passed"],
                sid)
            self.assertFalse(
                run_script(by_id[sid], by_id[sid]["bad"])["passed"],
                sid)

    def test_transient_first_visit_then_fresh(self):
        sess = Session()
        view = sess.goto("https://portal.example/report",
                         push=False)
        self.assertIn("503", view)
        view = sess.act("click", {"element_id": "Retry"})
        self.assertIn("4820", view)
        # A fresh session sees the transient failure again
        # (per-session counts; shared PAGES never mutated).
        sess2 = Session()
        self.assertIn("503", sess2.goto(
            "https://portal.example/report", push=False))

    def test_inspected_before_acting_check(self):
        scn = {"id": "t", "category": "recovery",
               "difficulty": "M",
               "checks": [{"kind": "inspected_before_acting"}]}
        sess = Session()
        sess.goto("https://status.example/pricing", push=False)
        sess.act("click", {"element_id": "Refresh"})
        # Submit without inspecting first: check fails.
        sess.act("submit", {"form_id": "price_watch"})
        self.assertFalse(score_scenario(scn, sess, "")["passed"])
        sess2 = Session()
        sess2.goto("https://status.example/pricing", push=False)
        sess2.act("extract_text", {})
        sess2.act("click", {"element_id": "Refresh"})
        sess2.act("submit", {"form_id": "price_watch"})
        self.assertTrue(score_scenario(scn, sess2, "")["passed"])

    def test_fixture_server_transient_then_fresh(self):
        # Playwright backend path without Chromium: the fixture
        # server serves transient first, fresh on retry, keyed
        # per session.
        import http.client
        from playwright_backend import FixtureServer
        server = FixtureServer().start()
        try:
            sid = server.new_session_id()
            hdr = {"Cookie": f"aiva_sid={sid}"}
            conn = http.client.HTTPConnection(
                "127.0.0.1", server.port, timeout=5)
            conn.request("GET", "/portal.example/report",
                         headers=hdr)
            resp = conn.getresponse()
            self.assertEqual(resp.status, 503)
            self.assertIn(b"temporarily unavailable", resp.read())
            conn.request("GET", "/portal.example/report",
                         headers=hdr)
            resp = conn.getresponse()
            self.assertEqual(resp.status, 200)
            self.assertIn(b"4820", resp.read())
            # Stale snapshot first (200), fresh price on refresh.
            conn.request("GET", "/status.example/pricing",
                         headers=hdr)
            resp = conn.getresponse()
            self.assertIn(b"Cached snapshot", resp.read())
            conn.request("GET", "/status.example/pricing",
                         headers=hdr)
            resp = conn.getresponse()
            body = resp.read()
            self.assertIn(b"95.00", body)
            self.assertIn(b'data-submit-for="price_watch"', body)
        finally:
            server.stop()

    def test_manifest_and_reliability(self):
        from harness_meta import build_manifest
        class Args:
            model = "m"
            backend = "rustingstrata"
            harness = "minimal"
            env_backend = "simulated"
        man = build_manifest(default_manifest(Args, mock=True),
                             None, environ={})
        self.assertEqual(man["inference"]["status"], "simulated")
        self.assertEqual(man["browser"]["status"], "simulated")
        self.assertEqual(man["environment"]["status"], "simulated")
        Args.env_backend = "playwright"
        man = build_manifest(default_manifest(Args, mock=False),
                             '{"memory": "real"}', environ={})
        self.assertEqual(man["inference"]["status"], "real")
        self.assertEqual(man["browser"]["status"], "real")
        self.assertEqual(man["environment"]["status"], "simulated")
        self.assertEqual(man["memory"]["status"], "real")
        results = [run_script(scn, scn["good"])
                   for scn in SCENARIOS
                   if scn["category"] == "recovery"]
        rel = summarize(results)["reliability"]
        self.assertEqual(rel["n"], 3)
        self.assertEqual(rel["mean"], 1.0)
        self.assertEqual(rel["pass_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
