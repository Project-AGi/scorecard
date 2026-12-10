#!/usr/bin/env python3
"""Dashboard unit + smoke tests. Run: python3 -m pytest dashboard/ or
python3 dashboard/test_dashboard.py"""
import json, sys, tempfile, threading, unittest, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import server


def fixture_root(tmp):
    root = Path(tmp)
    v = root / "benchmarks/aiva/aiva_demo_eval/v1"
    (v / "results/model-a").mkdir(parents=True)
    (v / "demo_eval.py").write_text(
        'import argparse\np=argparse.ArgumentParser()\n'
        'p.add_argument("--base-url")\np.add_argument("--model")\n'
        'p.add_argument("--backend")\np.add_argument("--label")\n')
    (v / "results/model-a/x.checks.json").write_text(json.dumps(
        {"model": "model-a", "passed": 18, "total": 20,
         "elapsed_s": 42, "hard_fails": 1}))
    (v / "results/model-a/x.meta.json").write_text(
        json.dumps({"backend": "rustingstrata"}))
    return root


class TestDiscovery(unittest.TestCase):
    def test_discover_and_parse(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture_root(tmp)
            suites = server.discover_suites(root)
            self.assertEqual(suites[0]["suite"], "aiva_demo_eval")
            self.assertIn("--model", suites[0]["versions"][0]["flags"])
            results = server.scan_results(root)
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0]["score"], 90.0)
            self.assertEqual(results[0]["backend"], "rustingstrata")
            card = server.scorecard(results)
            self.assertEqual(
                card["matrix"]["model-a"]["aiva_demo_eval/v1"]["score"], 90.0)


class TestQueueValidation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = fixture_root(self.tmp.name)
        self.suites = server.discover_suites(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def spec(self, **kw):
        base = {"suite": "aiva_demo_eval", "version": "v1",
                "model": "model-a", "endpoint": "http://127.0.0.1:8081/v1"}
        return {**base, **kw}

    def test_argv_allowlist(self):
        run = server.validate_run(self.spec(temperature=0.7), self.suites)
        argv = server.build_argv(run, self.root)
        self.assertIn("--model", argv)
        self.assertNotIn("--temperature", argv)  # runner doesn't declare it
        self.assertNotIn(";", " ".join(argv))

    def test_rejects_injection(self):
        for bad in ({"model": "x; rm -rf /"}, {"suite": "../etc"},
                    {"version": "v9"}, {"backend": "evil"},
                    {"endpoint": "file:///etc/passwd"},
                    {"temperature": 99}):
            with self.assertRaises(ValueError):
                server.validate_run(self.spec(**bad), self.suites)


class TestHttpSmoke(unittest.TestCase):
    def test_endpoints_and_auth(self):
        from http.server import ThreadingHTTPServer
        app = server.App(token="secret")
        app.queue = server.Queue(
            state_path=Path(tempfile.mkdtemp()) / "state.json")
        srv = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(app))
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status")
            self.assertEqual(cm.exception.code, 401)
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/status",
                headers={"X-Dashboard-Token": "secret"})
            data = json.loads(urllib.request.urlopen(req).read())
            self.assertIn("queue", data)
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/?token=secret")
            html = urllib.request.urlopen(req).read().decode()
            self.assertIn("Eval Dashboard", html)
        finally:
            srv.shutdown()


if __name__ == "__main__":
    unittest.main(verbosity=2)
