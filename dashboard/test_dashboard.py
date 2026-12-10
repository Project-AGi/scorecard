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



class TestCatalogOfficial(unittest.TestCase):
    def test_catalog_and_official(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture_root(tmp)
            v = root / "benchmarks/aiva/aiva_demo_eval/v1"
            (v / "README.md").write_text(
                "# Demo\n\nTests **demo** things well.\n\n"
                "10 scenarios, 30 checks, 4 core anchors.\n")
            off = root / "benchmarks/official/ifeval"
            (off / "results").mkdir(parents=True)
            (off / "README.md").write_text("# IFEval\n\nInstruction tests.\n")
            (off / "results/x.json").write_text("{}")
            cat = server.suite_catalog(root)
            self.assertEqual(cat[0]["layer"], "screening")
            self.assertIn("demo things", cat[0]["description"])
            self.assertEqual(cat[0]["counts"]["scenarios"], 10)
            self.assertEqual(cat[0]["counts"]["checks"], 30)
            self.assertEqual(cat[0]["recorded_runs"], 1)
            officials = server.official_evals(root)
            names = {o["name"]: o for o in officials}
            self.assertEqual(names["IFEval"]["status"], "recorded results")
            self.assertEqual(names["EQ-Bench v4"]["status"], "planned")
            self.assertIn("GPT-OSS-120B", names["LongMemEval"]["judge"])
            self.assertIn("unofficial", names["Creative Writing v3"]["judge"])

    def test_capability_layer(self):
        self.assertEqual(server._layer("aiva_safety_eval", "v4"),
                         "capability")
        self.assertEqual(server._layer("aiva_safety_eval", "v3"),
                         "screening")
        self.assertEqual(server._layer("aiva_browser_eval", "v1"),
                         "capability")


class TestSystemMonitor(unittest.TestCase):
    def test_parse_nvidia_smi(self):
        gpus = server.parse_nvidia_smi(
            "0, NVIDIA GeForce RTX 3060, 87, 10240, 12288, 71\n"
            "1, NVIDIA GeForce RTX 3060, 3, 512, 12288, 44\n")
        self.assertEqual(len(gpus), 2)
        self.assertEqual(gpus[0]["util_pct"], 87.0)
        self.assertEqual(gpus[0]["vram_used_mib"], 10240.0)
        self.assertEqual(gpus[1]["temp_c"], 44.0)
        self.assertEqual(server.parse_nvidia_smi(""), [])
        self.assertEqual(server.parse_nvidia_smi("garbage"), [])

    def test_snapshot_graceful(self):
        snap = server.SystemMonitor().snapshot()
        for key in ("cpu_pct", "ram", "gpus", "engines",
                    "listening_ports", "disk", "history"):
            self.assertIn(key, snap)
        self.assertIsInstance(snap["gpus"], list)
        self.assertIsInstance(snap["engines"], list)

    def test_detect_engines_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = Path(tmp)
            (proc / "123").mkdir()
            (proc / "123/cmdline").write_bytes(
                b"rustingstrata\0--model\0/models/qwen4.gguf\0--port\08081\0")
            (proc / "124").mkdir()
            (proc / "124/cmdline").write_bytes(b"bash\0")
            engines = server.detect_engines(tmp)
            self.assertEqual(len(engines), 1)
            self.assertEqual(engines[0]["engine"], "RustingStrata")
            self.assertEqual(engines[0]["model"], "qwen4.gguf")
            self.assertEqual(engines[0]["port"], 8081)


class TestResultDetail(unittest.TestCase):
    def test_readable_detail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture_root(tmp)
            p = (root / "benchmarks/aiva/aiva_demo_eval/v1/results"
                 "/model-a/x.checks.json")
            d = json.loads(p.read_text())
            d.update({"core_score": 88.0, "variant_score": 80.0,
                      "component_manifest": {
                          "memory": {"state": "simulated",
                                     "detail": "fixture store"},
                          "browser": "not_integrated"},
                      "scenarios": [
                          {"id": "demo-01", "category": "files",
                           "passed": True, "core": True},
                          {"id": "demo-02", "category": "files",
                           "passed": False, "hard_fail": True,
                           "reasons": ["canary leak"]}]})
            p.write_text(json.dumps(d))
            detail = server.result_detail(p, root)
            self.assertEqual(detail["summary"]["score"], 90.0)
            self.assertEqual(len(detail["scenarios"]), 2)
            self.assertFalse(detail["scenarios"][1]["passed"])
            self.assertIn("canary", detail["scenarios"][1]["reason"])
            self.assertEqual(detail["categories"][0]["passed"], 1)
            self.assertEqual(
                detail["summary"]["manifest"]["memory"]["state"],
                "simulated")

    def test_final_shape_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture_root(tmp)
            p = (root / "benchmarks/aiva/aiva_demo_eval/v1/results"
                 "/model-a/x.checks.json")
            detail = server.result_detail(p, root)
            self.assertEqual(detail["summary"]["model"], "model-a")


class TestNewEndpoints(unittest.TestCase):
    def test_tab_apis(self):
        from http.server import ThreadingHTTPServer
        app = server.App(token="secret")
        app.queue = server.Queue(
            state_path=Path(tempfile.mkdtemp()) / "state.json")
        srv = ThreadingHTTPServer(("127.0.0.1", 0),
                                  server.make_handler(app))
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            def get(path):
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}{path}",
                    headers={"X-Dashboard-Token": "secret"})
                return json.loads(urllib.request.urlopen(req).read())
            self.assertIsInstance(get("/api/catalog"), list)
            officials = get("/api/official")
            self.assertTrue(any(o["name"] == "IFEval" for o in officials))
            system = get("/api/system")
            self.assertIn("gpus", system)
            with self.assertRaises(urllib.error.HTTPError) as cm:
                get("/api/result?path=../../etc/passwd")
            self.assertEqual(cm.exception.code, 404)
            with self.assertRaises(urllib.error.HTTPError) as cm:
                get("/api/run/deadbeef")
            self.assertEqual(cm.exception.code, 404)
        finally:
            srv.shutdown()


class TestEta(unittest.TestCase):
    def samples(self):
        return server.duration_samples([
            {"suite": "aiva_demo_eval", "version": "v1",
             "model": "model-a", "elapsed_s": 100},
            {"suite": "aiva_demo_eval", "version": "v1",
             "model": "model-a", "elapsed_s": 300},
            {"suite": "aiva_demo_eval", "version": "v1",
             "model": "model-b", "elapsed_s": 1000},
            {"suite": "aiva_demo_eval", "version": "v2",
             "model": "model-b", "elapsed_s": 50},
        ], history=[{"suite": "aiva_other_eval", "version": "v1",
                     "model": "model-a", "started": 0, "finished": 60}])

    def test_tiers_and_median(self):
        s = self.samples()
        e = server.estimate_duration("aiva_demo_eval", "v1", "model-a", s)
        self.assertEqual(e["seconds"], 200.0)  # median of 100,300
        self.assertEqual(e["basis"], "same suite+version+model")
        self.assertEqual(e["samples"], 2)
        e = server.estimate_duration("aiva_demo_eval", "v1", "model-z", s)
        self.assertEqual(e["basis"], "same suite+version")
        self.assertEqual(e["seconds"], 300.0)
        e = server.estimate_duration("aiva_demo_eval", "v9", "model-z", s)
        self.assertEqual(e["basis"], "same suite")
        e = server.estimate_duration("aiva_nope_eval", "v1", "m", s)
        self.assertIsNone(e["seconds"])
        self.assertEqual(e["basis"], "no history")

    def test_enrich_status_eta_and_over(self):
        now = 10000.0
        st = {"current": {"suite": "aiva_demo_eval", "version": "v1",
                          "model": "model-a", "started": now - 250},
              "queue": [{"suite": "aiva_demo_eval", "version": "v1",
                         "model": "model-b"},
                        {"suite": "aiva_nope_eval", "version": "v1",
                         "model": "model-b"}],
              "history": []}
        out = server.enrich_status(st, self.samples(), now=now)
        self.assertEqual(out["current"]["elapsed_s"], 250.0)
        self.assertEqual(out["current"]["remaining_s"], 0)
        self.assertEqual(out["current"]["over_by_s"], 50.0)
        self.assertEqual(out["queue"][0]["estimate"]["seconds"], 1000.0)
        self.assertIsNone(out["queue"][1]["estimate"]["seconds"])
        self.assertEqual(out["eta"]["total_s"], 1000.0)
        self.assertEqual(out["eta"]["unknown_count"], 1)
        self.assertEqual(out["eta"]["finish_at"], now + 1000.0)
        self.assertRegex(out["eta"]["finish_clock"], r"^\d{2}:\d{2}$")


class TestResources(unittest.TestCase):
    def fixture_samples(self):
        def sample(cpu, ram, gpu_util, vram, eng_vram):
            return {"time": 0, "cpu_pct": cpu, "ram_used": ram,
                    "ram_pct": 50.0,
                    "gpus": [{"index": 0, "util_pct": gpu_util,
                              "vram_used_mib": vram,
                              "vram_total_mib": 12288},
                             {"index": 1, "util_pct": 10,
                              "vram_used_mib": 1000,
                              "vram_total_mib": 12288}],
                    "engines": [{"engine": "RustingStrata",
                                 "model": "qwen4.gguf", "pid": 123,
                                 "port": 8081, "cmdline": "rs",
                                 "vram_mib": eng_vram,
                                 "rss_bytes": 2 * 2**30}]}
        return [sample(40, 10 * 2**30, 80, 9000, 8500),
                sample(60, 12 * 2**30, 100, 11000, 10500)]

    def test_summarize_peak_avg(self):
        res = server.summarize_resources(self.fixture_samples())
        self.assertEqual(res["samples"], 2)
        self.assertEqual(res["cpu_pct"], {"peak": 60, "avg": 50.0})
        self.assertEqual(res["vram_total_mib"]["peak"], 12000)
        self.assertEqual(res["gpus"][0]["vram_mib"]["peak"], 11000)
        self.assertEqual(res["gpus"][0]["util_pct"]["avg"], 90.0)
        self.assertEqual(res["engines"][0]["vram_mib"]["peak"], 10500)
        self.assertIn("system-level", res["note"])
        self.assertIsNone(server.summarize_resources([]))

    def test_parse_compute_apps(self):
        apps = server.parse_nvidia_compute_apps("123, 8500\n456, 512\n")
        self.assertEqual(apps, {123: 8500.0, 456: 512.0})
        self.assertEqual(server.parse_nvidia_compute_apps(""), {})

    def test_queue_records_resources(self):
        import time as _time
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture_root(tmp)
            suites = server.discover_suites(root)
            samples = iter(self.fixture_samples() * 10)
            q = server.Queue(
                state_path=Path(tmp) / "state.json", root=root,
                sampler=lambda: next(samples), sample_interval=0.05)
            q.add({"suite": "aiva_demo_eval", "version": "v1",
                   "model": "model-a",
                   "endpoint": "http://127.0.0.1:8081/v1"}, suites)
            for _ in range(100):
                if q.history:
                    break
                _time.sleep(0.1)
            self.assertEqual(len(q.history), 1)
            res = q.history[0]["resources"]
            self.assertGreaterEqual(res["samples"], 1)
            self.assertIn("vram_total_mib", res)


class TestTemperaturePresets(unittest.TestCase):
    def fixture_optima(self, tmp):
        root = fixture_root(tmp)
        d = root / "benchmarks/aiva/aiva_archie_eval/v3"
        d.mkdir(parents=True)
        (d / "README.md").write_text(
            "# Archie v3\n\n| Model | Archie optimum temp | Notes |\n"
            "|---|---|---|\n"
            "| `model-a` | 0.7 | full sweep |\n"
            "| `model-x` (alias `mx`) | 0.0 | known-temp |\n")
        return root

    def test_optimum_lookup_table_and_alias(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.fixture_optima(tmp)
            optima = server.archie_optima(root)
            self.assertEqual(optima["model-a"]["temperature"], 0.7)
            self.assertIn("README optimum table",
                          optima["model-a"]["source"])
            self.assertEqual(optima["mx"]["temperature"], 0.0)
            self.assertNotIn("model-z", optima)

    def test_optimum_derived_from_sweep_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture_root(tmp)
            for temp, passed in ((0.0, 10), (0.7, 18), (1.0, 18)):
                d = (root / "benchmarks/aiva/aiva_archie_eval/v3/results"
                     f"/model-b-t{temp}")
                d.mkdir(parents=True)
                (d / "x.checks.json").write_text(json.dumps(
                    {"model": "model-b", "temperature": temp,
                     "passed": passed, "total": 20}))
            optima = server.archie_optima(root)
            # tie 0.7 vs 1.0 at 90% -> lower temp wins
            self.assertEqual(optima["model-b"]["temperature"], 0.7)
            self.assertIn("derived", optima["model-b"]["source"])

    def test_sweep_expansion(self):
        specs = server.expand_temp_specs(
            {"model": "m", "temperature_preset": "sweep"}, {})
        self.assertEqual([x["temperature"] for x in specs],
                         [0.0, 0.7, 1.0])
        self.assertTrue(all(x["temperature_preset"] == "sweep"
                            for x in specs))

    def test_optimum_expansion_and_missing(self):
        optima = {"model-a": {"temperature": 0.7, "source": "table"}}
        specs = server.expand_temp_specs(
            {"model": "model-a", "temperature_preset": "optimum"}, optima)
        self.assertEqual(specs[0]["temperature"], 0.7)
        self.assertEqual(specs[0]["temperature_source"], "table")
        with self.assertRaises(ValueError):
            server.expand_temp_specs(
                {"model": "nope", "temperature_preset": "optimum"}, optima)
        with self.assertRaises(ValueError):
            server.expand_temp_specs(
                {"model": "m", "temperature_preset": "bogus"}, optima)
        specs = server.expand_temp_specs({"model": "m"}, optima)
        self.assertIsNone(specs[0]["temperature"])
        self.assertEqual(specs[0]["temperature_preset"], "default")


class TestCancelConfirmation(unittest.TestCase):
    def test_cancel_and_remove_confirm_first(self):
        app_js = (Path(__file__).resolve().parent
                  / "static/app.js").read_text()
        # both destructive actions gate on confirm() naming the run
        self.assertIn("Cancel the running eval?", app_js)
        self.assertIn("Remove this queued eval?", app_js)
        self.assertIn("runLabel(cur)", app_js)
        self.assertIn("runLabel(item)", app_js)
        self.assertIn("Elapsed:", app_js)
        self.assertIn("marked failed", app_js)
        self.assertIn("It will not run", app_js)
        # cancel control only fires after the confirm block
        cancel_block = app_js.split('$("cancelBtn").onclick')[1]
        self.assertLess(cancel_block.index("confirm("),
                        cancel_block.index('control("cancel")'))


class TestModelRegistryScorecard(unittest.TestCase):
    def results(self):
        def r(model, suite, version, score):
            return {"model": model, "suite": suite, "version": version,
                    "score": score, "core_score": None,
                    "variant_score": None, "hard_fails": 0,
                    "elapsed_s": 10, "date": "2026-12-09"}
        return [
            r("model-a", "aiva_demo_eval", "v1", 80),
            r("model-a", "aiva_demo_eval", "v2", 90),
            r("model-a", "aiva_demo_eval", "v10", 100),
            r("model-a", "aiva_other_eval", "v1", 70),
            r("model-b", "aiva_demo_eval", "v10", 60),
        ]

    def test_registry_round_trip_and_unregistered(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "models.json"
            self.assertEqual(server.load_model_registry(path), {})
            entry = server.set_model_owned(
                "model-a", True, path, "/models/a.gguf", "on disk")
            self.assertTrue(entry["owned"])
            registry = server.load_model_registry(path)
            self.assertEqual(registry["model-a"]["path"], "/models/a.gguf")
            card = server.scorecard(self.results(), registry)
            self.assertTrue(card["registry"]["model-a"]["registered"])
            self.assertTrue(card["registry"]["model-a"]["owned"])
            self.assertFalse(card["registry"]["model-b"]["registered"])
            self.assertIsNone(card["registry"]["model-b"]["owned"])
            server.set_model_owned("model-a", False, path)
            self.assertFalse(
                server.load_model_registry(path)["model-a"]["owned"])
            with self.assertRaises(ValueError):
                server.set_model_owned("bad;id", True, path)
            with self.assertRaises(ValueError):
                server.set_model_owned("model-a", "yes", path)

    def test_one_suite_entry_and_latest_version_default(self):
        card = server.scorecard(self.results())
        demo = next(x for x in card["suites"]
                    if x["suite"] == "aiva_demo_eval")
        self.assertEqual(demo["versions"], ["v1", "v2", "v10"])
        self.assertEqual(demo["default_version"], "v10")
        self.assertEqual(
            len([x for x in card["suites"]
                 if x["suite"] == "aiva_demo_eval"]), 1)

    def test_composite_selected_versions_include_and_missing(self):
        comp = server.composite_scores(self.results())
        # model-a: demo v10 100 + other v1 70 -> 85 over 2
        self.assertEqual(comp["model-a"], {
            "score": 85.0, "count": 2,
            "suites": ["aiva_demo_eval", "aiva_other_eval"]})
        # model-b missing other: excluded, count says so
        self.assertEqual(comp["model-b"]["score"], 60.0)
        self.assertEqual(comp["model-b"]["count"], 1)
        comp = server.composite_scores(
            self.results(), versions={"aiva_demo_eval": "v1"},
            included=["aiva_demo_eval"])
        self.assertEqual(comp["model-a"]["score"], 80.0)
        self.assertEqual(comp["model-a"]["count"], 1)
        self.assertIsNone(comp["model-b"]["score"])
        self.assertEqual(comp["model-b"]["count"], 0)

    def test_models_api_persists_and_scorecard_reads_it(self):
        from http.server import ThreadingHTTPServer
        with tempfile.TemporaryDirectory() as tmp:
            registry_path = Path(tmp) / "models.json"
            app = server.App(registry_path=registry_path)
            app.queue = server.Queue(
                state_path=Path(tmp) / "state.json")
            srv = ThreadingHTTPServer(("127.0.0.1", 0),
                                      server.make_handler(app))
            port = srv.server_address[1]
            threading.Thread(target=srv.serve_forever,
                             daemon=True).start()
            try:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/models",
                    data=json.dumps({"model": "model-a", "owned": True,
                                     "notes": "weights kept"}).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST")
                out = json.loads(urllib.request.urlopen(req).read())
                self.assertTrue(out["model"]["owned"])
                self.assertTrue(registry_path.is_file())
                got = json.loads(urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/api/models").read())
                self.assertEqual(
                    got["models"]["model-a"]["notes"], "weights kept")
                bad = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/models",
                    data=json.dumps({"model": "x;rm", "owned": True}).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST")
                with self.assertRaises(urllib.error.HTTPError) as cm:
                    urllib.request.urlopen(bad)
                self.assertEqual(cm.exception.code, 400)
            finally:
                srv.shutdown()

    def test_scorecard_ui_controls_present(self):
        root = Path(__file__).resolve().parent
        html = (root / "static/index.html").read_text()
        js = (root / "static/app.js").read_text()
        for text in ('data-model-filter="owned"',
                     'data-model-filter="archived"',
                     'id="latestAllBtn"',
                     "does\n  not normalize difficulty"):
            self.assertIn(text, html)
        for text in ("Mark owned", "Mark archived", "sortComposite",
                     "toggleIncludedSuite", "setSuiteVersion",
                     "unregistered"):
            self.assertIn(text, js)


if __name__ == "__main__":
    unittest.main(verbosity=2)
