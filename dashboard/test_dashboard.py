#!/usr/bin/env python3
"""Dashboard unit + smoke tests. Run: python3 -m pytest dashboard/ or
python3 dashboard/test_dashboard.py"""
import json, sys, tempfile, threading, unittest, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import server


def ok_probe(endpoint, model):
    return {"ok": True, "reachable": True, "served_models": [model],
            "match": True, "warning": None, "error": None,
            "probed_at": "2026-12-09T00:00:00Z"}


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
                "model": "model-a", "endpoint": "http://127.0.0.1:8080/v1"}
        return {**base, **kw}

    def test_argv_allowlist(self):
        run = server.validate_run(self.spec(temperature=0.7), self.suites)
        argv = server.build_argv(run, self.root)
        self.assertIn("--model", argv)
        self.assertNotIn("--temperature", argv)  # runner doesn't declare it
        self.assertNotIn(";", " ".join(argv))

    def test_backend_default_endpoint(self):
        spec = self.spec(); del spec["endpoint"]
        run = server.validate_run(spec, self.suites)
        self.assertEqual(run["endpoint"], "http://127.0.0.1:8080/v1")
        run = server.validate_run({**spec, "backend": "llamacpp"},
                                  self.suites)
        self.assertEqual(run["endpoint"], "http://127.0.0.1:9931/v1")

    def test_rejects_injection(self):
        for bad in ({"model": "x; rm -rf /"}, {"suite": "../etc"},
                    {"version": "v9"}, {"backend": "evil"},
                    {"endpoint": "file:///etc/passwd"},
                    {"temperature": 99}):
            with self.assertRaises(ValueError):
                server.validate_run(self.spec(**bad), self.suites)


class TestRunnerArgv(unittest.TestCase):
    """Regression: queued Glimmer Archie sweep all exited 2 --
    runners require --output, dashboard never passed it, and the
    queued temperature never reached runners without a
    --temperature flag (no --single-run, no AIVA_ARCHIE_TEMP)."""

    def _root(self, tmp):
        root = Path(tmp)
        # Archie-like: single quotes, required --output/--label,
        # --single-run, no --temperature; results/m5 exists.
        m5 = root / "benchmarks/aiva/aiva_archie_eval/v3/m5"
        (root / "benchmarks/aiva/aiva_archie_eval/v3/results/m5"
         ).mkdir(parents=True)
        m5.mkdir(parents=True)
        (m5 / "slides_eval.py").write_text(
            "import argparse\np=argparse.ArgumentParser()\n"
            "p.add_argument('--base-url', required=True)\n"
            "p.add_argument('--model', required=True)\n"
            "p.add_argument('--label', required=True)\n"
            "p.add_argument('--output', required=True)\n"
            "p.add_argument('--backend')\n"
            "p.add_argument('--single-run', action='store_true')\n")
        # Repair-like: also requires --suite/--input.
        rp = root / "benchmarks/aiva/aiva_repair_eval/v4"
        rp.mkdir(parents=True)
        (rp / "repair_eval.py").write_text(
            "import argparse\np=argparse.ArgumentParser()\n"
            "p.add_argument('--base-url', required=True)\n"
            "p.add_argument('--model', required=True)\n"
            "p.add_argument('--label', required=True)\n"
            "p.add_argument('--output', required=True)\n"
            "p.add_argument('--suite', required=True)\n"
            "p.add_argument('--input', required=True)\n"
            "p.add_argument('--cross', action='store_true')\n"
            "p.add_argument('--backend')\n")
        return root

    def test_archie_argv_output_single_run_env_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            suites = server.discover_suites(root)
            run = server.validate_run(
                {"suite": "aiva_archie_eval", "version": "v3/m5",
                 "model": "glimmer", "backend": "llamacpp",
                 "temperature": 0.7}, suites)
            argv = server.build_argv(run, root)
            self.assertIn("--output", argv)
            self.assertTrue(argv[argv.index("--output") + 1].endswith(
                "aiva_archie_eval/v3/results/m5"))
            self.assertIn("--single-run", argv)
            self.assertNotIn("--temperature", argv)
            self.assertEqual(
                argv[argv.index("--label") + 1],
                "glimmer-archie-v3-m5-t07")
            self.assertEqual(server.run_env(run)["AIVA_ARCHIE_TEMP"],
                             "0.7")
            # every required flag is present (dry argparse check)
            for f in run["required_flags"]:
                self.assertIn(f, argv)

    def test_repair_argv_suite_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            suites = server.discover_suites(root)
            # No repair_input: defaults to the frozen cross-repair
            # source, never the model's own WebGame output dir.
            run = server.validate_run(
                {"suite": "aiva_repair_eval", "version": "v4",
                 "model": "glimmer", "temperature": 1.0,
                 "repair_suite": "restaurant"}, suites)
            argv = server.build_argv(run, root)
            self.assertEqual(argv[argv.index("--suite") + 1],
                             "restaurant")
            self.assertTrue(argv[argv.index("--input") + 1].endswith(
                "aiva_repair_eval/v4/sources/restaurant"))
            self.assertIn("--cross", argv)
            self.assertEqual(argv[argv.index("--label") + 1],
                             "glimmer-t10-xrepair-restaurant")
            # archie suite maps to the frozen m4 source/label
            run = server.validate_run(
                {"suite": "aiva_repair_eval", "version": "v4",
                 "model": "glimmer", "temperature": 0.7,
                 "repair_suite": "archie",
                 "repair_input": "benchmarks/aiva/"
                 "aiva_repair_eval/v4/sources/m4",
                 "repair_cross": True}, suites)
            argv = server.build_argv(run, root)
            self.assertTrue(argv[argv.index("--input") + 1].endswith(
                "aiva_repair_eval/v4/sources/m4"))
            self.assertIn("--cross", argv)
            self.assertEqual(argv[argv.index("--label") + 1],
                             "glimmer-t07-xrepair-m4")
            for f in run["required_flags"]:
                self.assertIn(f, argv)

    def test_unbuildable_required_flag_refused(self):
        run = {"runner": "x_eval.py", "suite": "aiva_demo_eval",
               "version": "v1", "model": "m",
               "endpoint": "http://127.0.0.1:8080/v1",
               "backend": "rustingstrata", "harness": "minimal",
               "flags": ["--mystery"], "required_flags": ["--mystery"],
               "temperature": None}
        with self.assertRaises(ValueError):
            server.build_argv(run, Path("/tmp"))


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
                b"rustingstrata\0--model\0/models/qwen4.gguf\0--port\08080\0")
            (proc / "124").mkdir()
            (proc / "124/cmdline").write_bytes(b"bash\0")
            engines = server.detect_engines(tmp)
            self.assertEqual(len(engines), 1)
            self.assertEqual(engines[0]["engine"], "RustingStrata")
            self.assertEqual(engines[0]["model"], "qwen4.gguf")
            self.assertEqual(engines[0]["port"], 8080)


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
                                 "port": 8080, "cmdline": "rs",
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
                sampler=lambda: next(samples), sample_interval=0.05,
                probe=ok_probe)
            q.add({"suite": "aiva_demo_eval", "version": "v1",
                   "model": "model-a",
                   "endpoint": "http://127.0.0.1:8080/v1"}, suites)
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
            # best-single-run trap: every temp has a 100% milestone,
            # summed milestones crown t1.0, not lowest temp
            for temp, scores in ((0.0, (20, 10)), (0.7, (20, 14)),
                                 (1.0, (20, 18))):
                for i, passed in enumerate(scores):
                    d = (root / "benchmarks/aiva/aiva_archie_eval/v3"
                         f"/results/model-c-m{i}-t{temp}")
                    d.mkdir(parents=True)
                    (d / "x.checks.json").write_text(json.dumps(
                        {"model": "model-c", "temperature": temp,
                         "passed": passed, "total": 20}))
            optima = server.archie_optima(root)
            self.assertEqual(optima["model-c"]["temperature"], 1.0)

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
        self.assertIn("marked cancelled", app_js)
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
        self.assertEqual(comp["model-a"]["score"], 85.0)
        self.assertEqual(comp["model-a"]["count"], 2)
        self.assertEqual(comp["model-a"]["missing"], 0)
        self.assertEqual(comp["model-a"]["screening"]["score"], 85.0)
        self.assertIsNone(comp["model-a"]["capability"]["score"])
        self.assertEqual(comp["model-a"]["overall"]["count"], 2)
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
        for text in ('data-model-filter="current"',
                     'data-model-filter="unregistered"',
                     'data-model-filter="archived"',
                     'id="latestAllBtn"', 'id="bulkMark"',
                     "Mark all visible Current",
                     "do not normalize difficulty", "AIVA capability",
                     "not the headline"):
            self.assertIn(text, html)
        for text in ("Mark Current", "Mark archived", "sortComposite",
                     "bulkMarkVisible", "showModelFilter",
                     "No models marked Current yet",
                     "toggleIncludedSuite", "setSuiteVersion",
                     "unregistered"):
            self.assertIn(text, js)

class TestModelsTab(unittest.TestCase):
    def results(self):
        def r(model, suite, version, score, elapsed=100, hard=0):
            return {"model": model, "suite": suite, "version": version,
                    "score": score, "core_score": None,
                    "variant_score": None, "hard_fails": hard,
                    "elapsed_s": elapsed, "date": "2026-12-09"}
        return [
            r("model-a", "aiva_agent_eval", "v3", 90, 200, hard=1),
            r("model-a", "aiva_agent_eval", "v4", 100, 300),
            r("model-a", "aiva_tools_eval", "v4", 80, 100),
            r("model-a", "aiva_archie_eval", "v3", 70, 50),
            r("model-a", "aiva_webgame_eval", "v2", 90, 50),
            r("model-b", "aiva_agent_eval", "v4", 60, 900),
            r("model-c", "aiva_agent_eval", "v4", 95, 10),
        ]

    def registry(self):
        return {
            "model-a": {"id": "model-a", "owned": True,
                        "path": "/models/a.gguf", "notes": "kept"},
            "model-b": {"id": "model-b", "owned": False,
                        "path": "", "notes": ""},
        }

    def test_overview_owned_only_cards_categories_missing(self):
        ov = server.models_overview(self.results(), self.registry(),
                                    perf={})
        self.assertEqual(ov["state"], "ok")
        self.assertEqual([c["model"] for c in ov["cards"]], ["model-a"])
        self.assertEqual(ov["unregistered"], ["model-c"])
        card = ov["cards"][0]
        self.assertEqual(card["path"], "/models/a.gguf")
        # chosen versions default latest: agent v4
        self.assertEqual(card["suites"]["aiva_agent_eval"]["score"], 100)
        self.assertEqual(card["categories"]["Agentic"], 100.0)
        self.assertEqual(card["categories"]["Tool calls"], 80.0)
        # Web/UI mean of archie 70 + webgame 90
        self.assertEqual(card["categories"]["Web/UI"], 80.0)
        self.assertIn("Web/UI", ov["radar_axes"])
        self.assertEqual(card["missing"], [])
        self.assertEqual(card["elapsed_median_s"]["aiva_agent_eval"], 250)
        self.assertEqual(card["metrics"]["elapsed_total_s"], 500)
        # explicit version choice respected
        ov = server.models_overview(
            self.results(), self.registry(),
            versions={"aiva_agent_eval": "v3"}, perf={})
        card = ov["cards"][0]
        self.assertEqual(card["suites"]["aiva_agent_eval"]["score"], 90)
        self.assertEqual(card["hard_fails"], 1)

    def test_overview_none_owned_prompt_state_and_unregistered(self):
        ov = server.models_overview(self.results(), {}, perf={})
        self.assertEqual(ov["state"], "none_owned")
        self.assertEqual(ov["cards"], [])
        self.assertEqual(sorted(ov["unregistered"]),
                         ["model-a", "model-b", "model-c"])
        ov = server.models_overview(self.results(), {}, perf={},
                                    include_unregistered=True)
        self.assertEqual(ov["state"], "none_owned")
        self.assertEqual(len(ov["cards"]), 3)
        self.assertFalse(ov["cards"][0]["registered"])

    def test_inference_perf_parse_and_alias(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            d = root / "benchmarks/inference_perf"
            d.mkdir(parents=True)
            (d / "RESULTS.md").write_text(
                "| Model | Quant | Engine | Knobs | 512 | 2K | 8K | 129K |"
                " 256K | Peak VRAM | GPUs | Opt temp |\n"
                "|---|---|---|---|---|---|---|---|---|---|---|---|\n"
                "| `swift-1.5-qwen3.8-27b` | UD-IQ3_S | 1.6.1 | knobs |"
                " 1.69 / 327 / 29.1 | 4.04 / 520 / 33.1 |"
                " 14.01 / 589 / 33.8 | 13.87 / 591 / 20.7 |"
                " 13.92 / 589 / 20.7 | 15.8 / 18.0 GB | 2 | t1.0 |\n"
                "| not-a-model row |\n")
            perf = server.inference_perf(root)
        self.assertEqual(list(perf), ["swift-1.5-qwen3.8-27b"])
        row = server.perf_for_model("swift", perf)
        self.assertEqual(row["contexts"]["8K"]["decode_tok_s"], 33.8)
        self.assertEqual(row["contexts"]["129K"]["ttft_s"], 13.87)
        self.assertEqual(row["peak_vram_gb"], 15.8)
        self.assertIsNone(server.perf_for_model("unknown-model", perf))

    def test_pareto_frontier(self):
        pts = [{"model": "a", "x": 10, "y": 90},
               {"model": "b", "x": 20, "y": 80},
               {"model": "c", "x": 5, "y": 70},
               {"model": "d", "x": 10, "y": 90}]
        self.assertEqual(server.pareto_frontier(pts), {"a", "c", "d"})

    def test_seed_template_unregistered_and_null_entry(self):
        root = Path(__file__).resolve().parent
        seed = json.loads((root / "models.example.json").read_text())
        self.assertTrue(seed["models"])
        self.assertTrue(all(m["owned"] is None for m in seed["models"]))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "models.json"
            path.write_text(json.dumps({"models": [
                {"id": "model-a", "owned": None},
                {"id": "model-b", "owned": True}]}))
            registry = server.load_model_registry(path)
        ov = server.models_overview(self.results(), registry, perf={})
        # strictly Current by default: model-a unregistered hidden
        self.assertEqual([c["model"] for c in ov["cards"]], ["model-b"])
        self.assertIn("model-a", ov["unregistered"])

    def test_models_overview_api_and_ui(self):
        from http.server import ThreadingHTTPServer
        with tempfile.TemporaryDirectory() as tmp:
            registry_path = Path(tmp) / "models.json"
            server.set_model_owned("model-a", True, registry_path)
            app = server.App(registry_path=registry_path)
            srv = ThreadingHTTPServer(("127.0.0.1", 0),
                                      server.make_handler(app))
            port = srv.server_address[1]
            import threading
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                got = json.loads(urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/api/models-overview"
                    "?unregistered=1").read())
                self.assertIn("state", got)
                self.assertIn("radar_axes", got)
                self.assertIn("cards", got)
            finally:
                srv.shutdown()
        root = Path(__file__).resolve().parent
        html = (root / "static/index.html").read_text()
        js = (root / "static/app.js").read_text()
        for text in ('data-view="models"', 'id="modelCards"',
                     'id="modelsRadar"', 'id="modelsPareto"',
                     'id="paretoScore"', 'id="paretoX"',
                     'id="modelsUnreg"'):
            self.assertIn(text, html)
        for text in ("loadModels", "drawModelsRadar",
                     "drawModelsPareto", "toggleRadarModel",
                     "paretoFrontierJs", "No models marked Current yet",
                     "gotoMarkModels"):
            self.assertIn(text, js)

class TestWeightsScan(unittest.TestCase):
    def fixture(self, tmp):
        d = Path(tmp) / "models"
        d.mkdir()
        (d / "Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf") \
            .write_bytes(b"x" * 100)
        (d / "mmproj-Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS.gguf") \
            .write_bytes(b"x" * 10)
        (d / "Swift-1.5-Qwen3.8-27B-UD-IQ3_S.gguf").write_bytes(b"x" * 200)
        (d / "dup-a").mkdir(); (d / "dup-b").mkdir()
        (d / "dup-a" / "Agents-A1-Q4_K_M.gguf").write_bytes(b"x" * 10)
        (d / "dup-b" / "Agents-A1-Q4_K_M.gguf").write_bytes(b"x" * 10)
        st = d / "inkling-2-mini-gsq"; st.mkdir()
        (st / "model.safetensors").write_bytes(b"x" * 300)
        loop = d / "loop"
        try:
            loop.symlink_to(d, target_is_directory=True)
        except OSError:
            pass
        return d

    def test_scan_groups_shards_mmproj_safetensors_no_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.fixture(tmp)
            scan = server.scan_weights([str(d), str(Path(tmp) / "nope")])
            self.assertEqual(len(scan["errors"]), 1)
            qwen = next(g for g in scan["groups"]
                        if "Qwen4" in g["name"])
            self.assertEqual(qwen["shards_present"], [1])
            self.assertEqual(qwen["shards_expected"], 2)
            self.assertFalse(qwen["complete"])  # shard 2 missing
            self.assertTrue(qwen["mmproj"])
            self.assertEqual(qwen["size"], 110)
            safe = next(g for g in scan["groups"]
                        if g["kind"] == "safetensors")
            self.assertEqual(safe["size"], 300)
            # symlink loop not followed: no duplicated groups
            self.assertEqual(len(scan["groups"]), 5)

    def test_preset_mmproj_attach(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "w"
            (d / "m").mkdir(parents=True)
            (d / "m" / "Model-Q4.gguf").write_bytes(b"x" * 10)
            (d / "m" / "mmproj-BF16.gguf").write_bytes(b"y" * 10)
            scan = server.scan_weights([str(d)])
            orphans = [g for g in scan["groups"]
                       if g.get("mmproj") and all(
                           "mmproj" in f.lower() for f in g["files"])]
            self.assertEqual(len(orphans), 1)  # generic name: no attach
            mm = {str(d / "m" / "mmproj-BF16.gguf"):
                  str(d / "m" / "Model-Q4.gguf")}
            groups, changed = server.attach_preset_mmproj(
                scan["groups"], mm)
            self.assertTrue(changed)
            model = next(g for g in groups if "Model-Q" in g["name"])
            self.assertTrue(model["mmproj"])
            self.assertEqual(model["mmproj_file"],
                             str(d / "m" / "mmproj-BF16.gguf"))
            # orphan merged away, model group kept
            self.assertEqual(len(groups), len(scan["groups"]) - 1)

    def test_matching_found_ambiguous_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            scan = server.scan_weights([str(self.fixture(tmp))])
            m = server.match_weights(
                ["qwen4-gsq-iq3xxs", "qwen4", "swift",
                 "inkling-gsq-iq3s", "agents-a1", "cyber-tiel"],
                scan["groups"])
            self.assertEqual(m["qwen4-gsq-iq3xxs"]["status"], "found")
            # generic id must not claim the specific model's weights
            self.assertEqual(m["qwen4"]["status"], "ambiguous")
            self.assertEqual(m["swift"]["status"], "found")
            self.assertEqual(m["inkling-gsq-iq3s"]["status"], "found")
            self.assertEqual(m["agents-a1"]["status"], "ambiguous")
            self.assertEqual(m["cyber-tiel"]["status"], "missing")

    def test_report_conflict_and_accept_manual_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.fixture(tmp)
            registry_path = Path(tmp) / "models.json"
            server.set_model_owned("swift", False, registry_path)
            results = [{"model": m} for m in
                       ("qwen4-gsq-iq3xxs", "swift", "cyber-tiel")]
            registry = server.load_model_registry(registry_path)
            report = server.weights_report(results, registry, [str(d)])
            rows = {r["model"]: r for r in report["rows"]}
            self.assertTrue(rows["qwen4-gsq-iq3xxs"]["suggest_current"])
            self.assertTrue(rows["swift"]["conflict"])
            self.assertFalse(rows["swift"]["suggest_current"])
            out = server.accept_found_weights(report, registry_path)
            self.assertEqual(out["accepted"], ["qwen4-gsq-iq3xxs"])
            self.assertEqual(out["conflicts"], ["swift"])
            registry = server.load_model_registry(registry_path)
            self.assertTrue(registry["qwen4-gsq-iq3xxs"]["owned"])
            self.assertIn("Qwen4", registry["qwen4-gsq-iq3xxs"]["path"])
            self.assertFalse(registry["swift"]["owned"])  # manual wins

    def test_settings_round_trip_and_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            self.assertEqual(server.load_settings(path)["model_dirs"],
                             server.DEFAULT_MODEL_DIRS)
            server.save_settings({"model_dirs": ["~/AGi/models"]}, path)
            self.assertEqual(server.load_settings(path)["model_dirs"],
                             ["~/AGi/models"])
            with self.assertRaises(ValueError):
                server.save_settings({"model_dirs": []}, path)
            with self.assertRaises(ValueError):
                server.save_settings({"model_dirs": [123]}, path)


    def test_unknown_weights_detect_and_register(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.fixture(tmp)
            (d / "Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf") \
                .write_bytes(b"x" * 500)
            registry_path = Path(tmp) / "models.json"
            results = [{"model": m} for m in
                       ("qwen4-gsq-iq3xxs", "swift")]
            report = server.weights_report(results, {}, [str(d)])
            unknown = {c["suggested_id"]: c
                       for c in report["unknown"]}
            self.assertIn("muse-glimmer-1-5-30b-int4-q4-k", unknown)
            cand = unknown["muse-glimmer-1-5-30b-int4-q4-k"]
            self.assertEqual(cand["size"], 500)
            self.assertTrue(cand["complete"])
            # claimed weights are not unknown
            self.assertNotIn("swift-1-5-qwen3-8-27b-ud-iq3-s",
                             unknown)
            # nothing auto-registered
            self.assertEqual(
                server.load_model_registry(registry_path), {})
            entry = server.register_unknown_weight(
                report, cand["path"], None, registry_path)
            self.assertTrue(entry["owned"])
            registry = server.load_model_registry(registry_path)
            self.assertEqual(
                registry["muse-glimmer-1-5-30b-int4-q4-k"]["path"],
                cand["path"])
            # arbitrary path cannot register
            with self.assertRaises(ValueError):
                server.register_unknown_weight(
                    report, "/etc/passwd", "x", registry_path)
            # manual Archived mark wins
            server.set_model_owned("brand-new-9b-q4", False,
                                   registry_path)
            (d / "Brand-New-9B-Q4.gguf").write_bytes(b"x" * 10)
            report = server.weights_report(results, server.load_model_registry(registry_path), [str(d)])
            cand2 = next(c for c in report["unknown"]
                         if c["suggested_id"] == "brand-new-9b-q4")
            self.assertTrue(cand2["conflict"])
            with self.assertRaises(ValueError):
                server.register_unknown_weight(
                    report, cand2["path"], None, registry_path)
            # ...but a different id may register the same file
            entry = server.register_unknown_weight(
                report, cand2["path"], "brand-new-9b", registry_path)
            self.assertTrue(entry["owned"])

    def test_weights_and_refresh_api_ui(self):
        from http.server import ThreadingHTTPServer
        with tempfile.TemporaryDirectory() as tmp:
            d = self.fixture(tmp)
            settings_path = Path(tmp) / "settings.json"
            server.save_settings({"model_dirs": [str(d)]}, settings_path)
            app = server.App(registry_path=Path(tmp) / "models.json",
                             settings_path=settings_path)
            srv = ThreadingHTTPServer(("127.0.0.1", 0),
                                      server.make_handler(app))
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                got = json.loads(urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/api/weights").read())
                self.assertIn("scanned_at", got)
                self.assertGreaterEqual(got["groups_found"], 5)
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/weights/rescan",
                    data=b"{}", headers={"Content-Type": "application/json"},
                    method="POST")
                got = json.loads(urllib.request.urlopen(req).read())
                self.assertIn("rows", got)
                got = json.loads(urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/api/settings").read())
                self.assertEqual(got["model_dirs"], [str(d)])
            finally:
                srv.shutdown()
        root = Path(__file__).resolve().parent
        html = (root / "static/index.html").read_text()
        js = (root / "static/app.js").read_text()
        for text in ('id="refreshBtn"', 'id="refreshedAt"',
                     'id="weightsTbl"', 'id="rescanBtn"',
                     'id="acceptFoundBtn"', 'id="modelDirs"'):
            self.assertIn(text, html)
        for text in ("refreshAll", "loadWeights",
                     "Accept all found as Current" if False else
                     "acceptFoundBtn", "refreshed "):
            self.assertIn(text, js)


class TestParserOrderingReliability(unittest.TestCase):
    def write(self, root, name, data):
        d = root / "benchmarks/aiva/aiva_demo_eval/v1/results/model-a"
        d.mkdir(parents=True, exist_ok=True)
        f = d / name
        f.write_text(json.dumps(data))
        return f

    def test_same_day_latest_by_timestamp_then_run_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # filename order would pick zzz (older) as latest
            self.write(root, "zzz.checks.json",
                       {"model": "model-a", "score": 10,
                        "finished_at": "2026-12-09T08:00:00Z",
                        "run_id": "a-run"})
            self.write(root, "aaa.checks.json",
                       {"model": "model-a", "score": 90,
                        "finished_at": "2026-12-09T20:00:00Z",
                        "run_id": "b-run"})
            results = server.scan_results(root)
            self.assertEqual([r["score"] for r in results], [10, 90])
            card = server.scorecard(results)
            self.assertEqual(
                card["matrix"]["model-a"]["aiva_demo_eval/v1"]["score"], 90)
            self.assertFalse(results[-1]["timestamp_inferred"])

    def test_zero_scores_stay_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = self.write(root, "x.checks.json",
                           {"model": "model-a", "score": 0, "passed": 0,
                            "total": 10, "core": {"score": 0},
                            "variant_score": 0, "hard_fails": 0})
            r, w = server.parse_result_with_status(f, root)
            self.assertIsNone(w)
            self.assertEqual(r["score"], 0)
            self.assertEqual(r["core_score"], 0)
            self.assertEqual(r["variant_score"], 0)

    def test_unsupported_and_conflict_warnings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write(root, "bad.checks.json",
                       {"model": "model-a", "passed": 11, "total": 10})
            self.write(root, "weird.checks.json", {"hello": "world"})
            self.write(root, "conflict.checks.json",
                       {"model": "model-a", "score": 50, "passed": 9,
                        "total": 10, "schema": "aiva-result/1"})
            self.write(root, "range.checks.json",
                       {"model": "model-a", "score": 150})
            report = server.scan_results_report(root)
            self.assertEqual(len(report["results"]), 1)
            self.assertEqual(report["results"][0]["parser_status"],
                             "recognized")
            warnings = " ".join(w["warning"]
                                for w in report["parser_warnings"])
            self.assertIn("exceeds total", warnings)
            self.assertIn("no score", warnings)
            self.assertIn("disagrees with passed/total", warnings)
            self.assertIn("outside 0-100", warnings)
            statuses = {w["status"] for w in report["parser_warnings"]}
            self.assertIn("unsupported", statuses)

    def test_legacy_status_and_inferred_timestamp(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = self.write(root, "x.checks.json",
                           {"model": "model-a", "passed": 1, "total": 2})
            r, _ = server.parse_result_with_status(f, root)
            self.assertEqual(r["parser_status"], "legacy")
            self.assertTrue(r["timestamp_inferred"])

    def test_track_only_and_invalid_runs_never_ingested(self):
        # Tools v3 --track: a photo_grade-only 4/4 must not read as a
        # 100% full score, and a transport-invalid run is not a score.
        # Old files (neither field) parse exactly as before.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write(root, "photo.checks.json",
                       {"model": "model-a", "passed": 4, "total": 4,
                        "track_only": True,
                        "tracks_run": ["photo_grade"],
                        "invalid_tracks": [], "status": "ok"})
            self.write(root, "died.checks.json",
                       {"model": "model-a", "passed": 28, "total": 35,
                        "track_only": False, "status": "invalid",
                        "invalid_tracks": ["photo_grade"]})
            self.write(root, "old.checks.json",
                       {"model": "model-a", "passed": 28, "total": 35})
            report = server.scan_results_report(root)
            self.assertEqual(len(report["results"]), 1)
            self.assertEqual(report["results"][0]["passed"], 28)
            self.assertEqual(report["results"][0]["total"], 35)
            by_status = {w["status"]: w["warning"]
                         for w in report["parser_warnings"]}
            self.assertIn("photo_grade", by_status["track_only"])
            self.assertIn("not a full suite score",
                          by_status["track_only"])
            self.assertIn("transport error in photo_grade",
                          by_status["invalid"])

    def test_composite_split_screening_capability(self):
        def r(suite, version, score):
            return {"model": "m", "suite": suite, "version": version,
                    "score": score, "core_score": None,
                    "variant_score": None, "hard_fails": 0,
                    "elapsed_s": 1, "date": "2026-12-09"}
        comp = server.composite_scores([
            r("aiva_archie_eval", "v3", 100),
            r("aiva_memory_eval", "v1", 0),
            r("aiva_browser_eval", "v1", 50)])["m"]
        self.assertEqual(comp["screening"]["score"], 100.0)
        self.assertEqual(comp["capability"]["score"], 25.0)
        self.assertEqual(comp["capability"]["count"], 2)
        self.assertEqual(comp["capability"]["missing"], 0)
        self.assertEqual(comp["overall"]["score"], 50.0)

    def test_composite_uses_aggregated_display_cells(self):
        # Regression: composite once took the last single run per
        # suite, so occamy-apex outscored qwen4-gsq on the Models
        # tab while losing every displayed suite cell.
        def r(model, suite, version, score, path, passed=None,
              total=None, ts=0):
            return {"model": model, "suite": suite, "version": version,
                    "score": score, "core_score": None,
                    "variant_score": None, "hard_fails": 0,
                    "passed": passed, "total": total,
                    "elapsed_s": 10, "date": "2026-12-09",
                    "temperature": 0.0, "timestamp": ts,
                    "run_id": path, "path": path}
        results = []
        # model: agent, coding, cowork, research, tools single-run
        # scores; archie final total/79; webgame and repair sums.
        spec = {
            "occamy-apex": (100, 78.3, 92.31, 94, 77.14, 62,
                            [(10, 20), (10, 21), (12, 21)],
                            [(20, 25), (20, 30), (22, 30)]),
            "qwen4-gsq-iq3xxs": (100, 100, 100, 95.7, 77.14, 70,
                                  [(20, 30), (20, 35), (25, 35)],
                                  [(25, 30), (25, 35), (30, 35)]),
        }
        ts = 0
        for model, (agent, coding, cowork, research, tools, archie,
                    web, repair) in spec.items():
            for suite, version, score in (
                    ("aiva_agent_eval", "v3", agent),
                    ("aiva_coding_eval", "v3", coding),
                    ("aiva_cowork_eval", "v2", cowork),
                    ("aiva_research_eval", "v3", research),
                    ("aiva_tools_eval", "v3", tools),
                    ("aiva_safety_eval", "v3", 100)):
                ts += 1
                results.append(r(model, suite, version, score,
                                 f"{model}-{suite}.checks.json", ts=ts))
            # Archie milestones: misleading single-run scores, the
            # last-sorting one especially; final total is recorded.
            for mil in range(1, 6):
                ts += 1
                results.append(r(
                    model, "aiva_archie_eval", "v3", 10 * mil,
                    f"results/m{mil}/{model}-m{mil}.checks.json",
                    passed=mil, total=20, ts=ts))
            for name, (passed, total) in zip(
                    ("restaurant", "pacman", "hero"), web):
                ts += 1
                results.append(r(
                    model, "aiva_webgame_eval", "v2",
                    round(100.0 * passed / total, 2),
                    f"{model}-{name}.checks.json",
                    passed=passed, total=total, ts=ts))
            for name, (passed, total) in zip(
                    ("m4", "restaurant", "hero"), repair):
                ts += 1
                results.append(r(
                    model, "aiva_repair_eval", "v4",
                    round(100.0 * passed / total, 2),
                    f"{model}-xrepair-{name}.checks.json",
                    passed=passed, total=total, ts=ts))
            # Later self-repair row must not displace cross-repair.
            ts += 1
            results.append(r(model, "aiva_repair_eval", "v4", 100,
                             f"{model}-repair-m4.checks.json",
                             passed=25, total=25, ts=ts))
        finals = {
            m: {"temperature": 0.0, "total": spec[m][5], "denom": 79,
                "score": round(100.0 * spec[m][5] / 79, 2),
                "source": "test final"}
            for m in spec}
        orig = server.archie_finals
        server.archie_finals = lambda root=None: finals
        try:
            card = server.scorecard(results)
            comp = server.composite_scores(results)
            overview = server.models_overview(
                results,
                {m: {"id": m, "owned": True, "path": "", "notes": ""}
                 for m in spec},
                perf={})
        finally:
            server.archie_finals = orig
        # Composite equals the mean of the displayed matrix cells
        # (safety v3 displayed but excluded from composites).
        for model in spec:
            cells = [c["score"] for key, c in
                     card["matrix"][model].items()
                     if c and not key.startswith("aiva_safety_eval/")]
            self.assertEqual(comp[model]["overall"]["score"],
                             round(sum(cells) / len(cells), 1))
            self.assertEqual(comp[model]["overall"]["count"], 8)
            self.assertEqual(comp[model]["screening"]["count"], 7)
            self.assertEqual(comp[model]["capability"]["count"], 1)
        self.assertEqual(comp["occamy-apex"]["screening"]["score"],
                         78.9)
        self.assertEqual(comp["occamy-apex"]["overall"]["score"], 80.6)
        self.assertEqual(
            comp["qwen4-gsq-iq3xxs"]["screening"]["score"], 86.6)
        self.assertEqual(
            comp["qwen4-gsq-iq3xxs"]["overall"]["score"], 88.3)
        cards = {c["model"]: c for c in overview["cards"]}
        self.assertEqual(
            cards["qwen4-gsq-iq3xxs"]["composite"]["score"], 88.3)
        self.assertGreater(
            cards["qwen4-gsq-iq3xxs"]["composite"]["score"],
            cards["occamy-apex"]["composite"]["score"])

    def test_reliability_never_mixes_configs(self):
        def r(score, temp, manifest, hard=0, elapsed=10):
            return {"model": "m", "suite": "aiva_demo_eval",
                    "version": "v1", "score": score, "harness": "full",
                    "temperature": temp, "manifest_hash": manifest,
                    "hard_fails": hard, "elapsed_s": elapsed}
        rel = server.reliability_aggregates([
            r(80, 0.0, "h1"), r(100, 0.0, "h1", hard=1, elapsed=20),
            r(0, 0.7, "h1"), r(50, 0.0, "h2")])
        self.assertEqual(len(rel), 3)
        main = next(x for x in rel if x["n"] == 2)
        self.assertEqual(main["mean"], 90.0)
        self.assertAlmostEqual(main["std"], 14.14, places=2)
        self.assertEqual(main["worst"], 80.0)
        self.assertEqual(main["hard_fail_rate"], 0.5)
        self.assertEqual(main["median_elapsed_s"], 15)

    def test_attribution_labels(self):
        self.assertEqual(
            server.attribution_for({}, {})["level"], "model")
        self.assertTrue(server.attribution_for({}, {})["inferred"])
        self.assertEqual(server.attribution_for(
            {}, {"tools": {"state": "real"}})["level"], "harness")
        self.assertEqual(server.attribution_for(
            {}, {"tools": {"state": "real"}}, "full")["level"],
            "integrated")
        explicit = server.attribution_for(
            {"attribution": "harness"}, {})
        self.assertFalse(explicit["inferred"])


class TestQueueSafeguards(unittest.TestCase):
    def test_corrupt_state_backed_up_and_recovers(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state.json"
            state.write_text("{not json")
            q = server.Queue(state_path=state)
            self.assertEqual(q.runs, [])
            self.assertIn("corrupt", q.load_warning)
            self.assertTrue(list(Path(tmp).glob("state.json.corrupt-*")))

    def test_restart_records_interrupted(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state.json"
            state.write_text(json.dumps({
                "paused": True,
                "runs": [{"id": "q1", "status": "queued"}],
                "current": {"id": "r1", "status": "running",
                            "started": 1},
                "history": []}))
            q = server.Queue(state_path=state)
            self.assertEqual([r["id"] for r in q.runs], ["q1"])
            self.assertEqual(q.history[-1]["status"], "interrupted")
            self.assertIn("interrupted", q.load_warning)
            # persisted, not just in memory
            saved = json.loads(state.read_text())
            self.assertEqual(saved["history"][-1]["status"],
                             "interrupted")

    def test_atomic_save_no_tmp_left(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state.json"
            q = server.Queue(state_path=state)
            q._save()
            self.assertTrue(state.is_file())
            self.assertFalse((Path(tmp) / "state.json.tmp").exists())
            json.loads(state.read_text())

    def test_cancel_kills_child_process_group(self):
        import os, time as _time
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture_root(tmp)
            v = root / "benchmarks/aiva/aiva_demo_eval/v1"
            pid_file = Path(tmp) / "child.pid"
            (v / "demo_eval.py").write_text(
                "import subprocess, sys, time\n"
                "c = subprocess.Popen([sys.executable, '-c',"
                " 'import time; time.sleep(60)'])\n"
                f"open({str(pid_file)!r}, 'w').write(str(c.pid))\n"
                "time.sleep(60)\n")
            suites = server.discover_suites(root)
            q = server.Queue(state_path=Path(tmp) / "state.json",
                             root=root, cancel_wait=1.0, probe=ok_probe)
            q.add({"suite": "aiva_demo_eval", "version": "v1",
                   "model": "model-a",
                   "endpoint": "http://127.0.0.1:8080/v1"}, suites)
            deadline = _time.time() + 10
            while not pid_file.is_file() and _time.time() < deadline:
                _time.sleep(0.1)
            self.assertTrue(pid_file.is_file())
            child_pid = int(pid_file.read_text())
            self.assertTrue(q.control("cancel"))
            deadline = _time.time() + 10
            alive = True
            while _time.time() < deadline:
                try:
                    os.kill(child_pid, 0)
                    # zombie counts as dead
                    stat = Path(f"/proc/{child_pid}/stat").read_text()
                    if stat.rsplit(")", 1)[1].split()[0] == "Z":
                        alive = False
                        break
                    _time.sleep(0.1)
                except (ProcessLookupError, FileNotFoundError):
                    alive = False
                    break
            self.assertFalse(alive, "grandchild survived cancel")
            deadline = _time.time() + 10
            while not q.history and _time.time() < deadline:
                _time.sleep(0.1)
            self.assertEqual(q.history[-1]["status"], "cancelled")

    def test_concurrent_queue_adds_no_loss(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture_root(tmp)
            suites = server.discover_suites(root)
            q = server.Queue(state_path=Path(tmp) / "state.json",
                             root=root)
            q.paused = True
            def add(i):
                q.add({"suite": "aiva_demo_eval", "version": "v1",
                       "model": f"model-{i}",
                       "endpoint": "http://127.0.0.1:8080/v1"}, suites)
            threads = [threading.Thread(target=add, args=(i,))
                       for i in range(20)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            self.assertEqual(len(q.runs), 20)
            saved = json.loads((Path(tmp) / "state.json").read_text())
            self.assertEqual(len(saved["runs"]), 20)


class TestProfilesTimelineToken(unittest.TestCase):
    def test_profile_versions_immutable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profiles.json"
            p1 = server.create_profile(
                {"id": "aiva-main", "model": "m1",
                 "engine": "rustingstrata", "harness": "full",
                 "memory": "WMC + EMC", "tools": "actual",
                 "delegation": "real"}, path)
            self.assertEqual(p1["version"], 1)
            server.mark_profile_used("aiva-main", 1, path)
            p2 = server.create_profile(
                {"id": "aiva-main", "model": "m2"}, path)
            self.assertEqual(p2["version"], 2)
            self.assertEqual(
                server.get_profile("aiva-main", 1, path)["model"], "m1")
            self.assertTrue(
                server.get_profile("aiva-main", 1, path)["immutable"])
            with self.assertRaises(ValueError):
                server.create_profile(
                    {"id": "aiva-main", "version": 1}, path)

    def test_checkpoint_compare_deltas_missing_not_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            cpath = Path(tmp) / "checkpoints.json"
            ppath = Path(tmp) / "profiles.json"
            a = server.create_checkpoint(
                {"label": "AIVA v0", "scores": {
                    "suites": {"aiva_memory_eval": 40},
                    "categories": {"Memory": 40},
                    "composites": {"capability": 40}}},
                path=cpath, profiles_path=ppath)
            b = server.create_checkpoint(
                {"label": "AIVA v1", "scores": {
                    "suites": {"aiva_memory_eval": 70,
                               "aiva_browser_eval": 90},
                    "categories": {"Memory": 70},
                    "composites": {"capability": 80}}},
                path=cpath, profiles_path=ppath)
            diff = server.compare_checkpoints(a, b)
            self.assertEqual(
                diff["suites"]["aiva_memory_eval"]["delta"], 30)
            self.assertIsNone(
                diff["suites"]["aiva_browser_eval"]["delta"])
            self.assertEqual(diff["composites"]["capability"]["delta"],
                             40)

    def test_token_header_only_and_no_store(self):
        from http.server import ThreadingHTTPServer
        with tempfile.TemporaryDirectory() as tmp:
            app = server.App(token="secret",
                             registry_path=Path(tmp) / "models.json",
                             profiles_path=Path(tmp) / "profiles.json",
                             checkpoints_path=Path(tmp) / "cp.json")
            app.queue = server.Queue(
                state_path=Path(tmp) / "state.json")
            srv = ThreadingHTTPServer(("127.0.0.1", 0),
                                      server.make_handler(app))
            port = srv.server_address[1]
            threading.Thread(target=srv.serve_forever,
                             daemon=True).start()
            try:
                # query token no longer authenticates API
                with self.assertRaises(urllib.error.HTTPError) as cm:
                    urllib.request.urlopen(
                        f"http://127.0.0.1:{port}/api/status?token=secret")
                self.assertEqual(cm.exception.code, 401)
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/status",
                    headers={"X-Dashboard-Token": "secret"})
                resp = urllib.request.urlopen(req)
                self.assertEqual(resp.headers.get("Cache-Control"),
                                 "no-store")
                # shell loads so fragment token can be read + stripped
                html = urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/").read().decode()
                self.assertIn("Eval Dashboard", html)
                # profile + checkpoint APIs round-trip
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/profiles",
                    data=json.dumps({"id": "aiva-main",
                                     "model": "m1"}).encode(),
                    headers={"Content-Type": "application/json",
                             "X-Dashboard-Token": "secret"},
                    method="POST")
                prof = json.loads(urllib.request.urlopen(req).read())
                self.assertEqual(prof["version"], 1)
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/checkpoints",
                    data=json.dumps({"label": "AIVA v0",
                                     "profile_id": "aiva-main"}).encode(),
                    headers={"Content-Type": "application/json",
                             "X-Dashboard-Token": "secret"},
                    method="POST")
                cp = json.loads(urllib.request.urlopen(req).read())
                self.assertEqual(cp["profile_version"], 1)
            finally:
                srv.shutdown()
        js = (Path(__file__).resolve().parent
              / "static/app.js").read_text()
        self.assertIn("location.hash", js)
        self.assertIn("history.replaceState", js)
        self.assertIn("sessionStorage", js)
        self.assertNotIn('"&token="', js)
        self.assertNotIn("Grace", js)

    def test_remote_endpoint_requires_confirmation(self):
        from http.server import ThreadingHTTPServer
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture_root(tmp)
            app = server.App(registry_path=Path(tmp) / "models.json",
                             profiles_path=Path(tmp) / "profiles.json",
                             checkpoints_path=Path(tmp) / "cp.json",
                             remote_access=True)
            app.queue = server.Queue(
                state_path=Path(tmp) / "state.json", root=root)
            app._suites = server.discover_suites(root)
            app._suites_at = 1e18
            srv = ThreadingHTTPServer(("127.0.0.1", 0),
                                      server.make_handler(app))
            port = srv.server_address[1]
            threading.Thread(target=srv.serve_forever,
                             daemon=True).start()
            body = {"suite": "aiva_demo_eval", "version": "v1",
                    "model": "model-a",
                    "endpoint": "http://192.168.1.50:8080/v1"}
            try:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/queue",
                    data=json.dumps(body).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST")
                with self.assertRaises(urllib.error.HTTPError) as cm:
                    urllib.request.urlopen(req)
                self.assertEqual(cm.exception.code, 400)
                self.assertIn("not localhost",
                              cm.exception.read().decode())
                body["confirm_remote_endpoint"] = True
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/queue",
                    data=json.dumps(body).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST")
                run = json.loads(urllib.request.urlopen(req).read())
                self.assertIn("not localhost", run["endpoint_warning"])
            finally:
                srv.shutdown()


class TestBrowserUi(unittest.TestCase):
    def test_dashboard_renders_in_headless_chromium(self):
        """Real browser smoke: screenshot must render non-blank.
        Skips gracefully where no chromium is available."""
        import glob, os, shutil, subprocess
        candidates = [os.environ.get("CHROME_BIN"),
                      shutil.which("chromium"),
                      shutil.which("chromium-browser"),
                      shutil.which("google-chrome")]
        candidates += sorted(glob.glob(str(
            Path.home() / ".cache/ms-playwright/*/chrome-headless-shell"
            "-linux64/chrome-headless-shell")))
        candidates += sorted(glob.glob(str(
            Path.home() / ".cache/ms-playwright/*/chrome-linux/chrome")))
        chrome = next((c for c in candidates if c and Path(c).exists()),
                      None)
        if not chrome:
            self.skipTest("no headless chromium in this environment")
        from http.server import ThreadingHTTPServer
        with tempfile.TemporaryDirectory() as tmp:
            app = server.App(registry_path=Path(tmp) / "models.json",
                             profiles_path=Path(tmp) / "profiles.json",
                             checkpoints_path=Path(tmp) / "cp.json")
            app.queue = server.Queue(
                state_path=Path(tmp) / "state.json")
            srv = ThreadingHTTPServer(("127.0.0.1", 0),
                                      server.make_handler(app))
            port = srv.server_address[1]
            threading.Thread(target=srv.serve_forever,
                             daemon=True).start()
            shot = Path(tmp) / "shot.png"
            try:
                subprocess.run(
                    [chrome, "--no-sandbox", "--disable-gpu",
                     "--window-size=1280,900",
                     "--virtual-time-budget=6000",
                     f"--screenshot={shot}",
                     f"http://127.0.0.1:{port}/#token=unused"],
                    capture_output=True, timeout=60)
            finally:
                srv.shutdown()
            self.assertTrue(shot.is_file())
            data = shot.read_bytes()
            self.assertTrue(data.startswith(b"\x89PNG"))
            self.assertGreater(len(data), 10000,
                               "screenshot looks blank")


class TestIdentityProbe(unittest.TestCase):
    def fake_opener(self, payload=None, exc=None):
        import io
        def opener(req, timeout=None):
            if exc:
                raise exc
            body = payload if isinstance(payload, bytes) else \
                json.dumps(payload).encode()
            return io.BytesIO(body)
        return opener

    def test_model_id_matches_fuzzy(self):
        m = server.model_id_matches
        self.assertTrue(m("qwen4-35b-gsq-sc117", "qwen4-35b-gsq-sc117"))
        self.assertTrue(m("qwen4-35b-gsq",
                          "Qwen4-35B-A3B-GSQ-IQ3_XXS.gguf"))
        self.assertTrue(m("inkling-gsq-iq3s", "inkling-2-mini-gsq-iq3s"))
        self.assertFalse(m("qwen4-35b-gsq-sc117", "caveling-gsq"))
        self.assertFalse(m("qwen4-35b-gsq-sc117", "cyber-tiel"))
        self.assertFalse(m("model-a", "model-b"))

    def test_probe_match_and_mismatch(self):
        ok = server.probe_endpoint(
            "http://127.0.0.1:8080/v1", "qwen4-35b-gsq-sc117",
            opener=self.fake_opener(
                {"data": [{"id": "qwen4-35b-gsq-sc117"}]}))
        self.assertTrue(ok["ok"] and ok["match"] and ok["reachable"])
        bad = server.probe_endpoint(
            "http://127.0.0.1:8080/v1", "qwen4-35b-gsq-sc117",
            opener=self.fake_opener({"data": [{"id": "caveling-gsq"}]}))
        self.assertFalse(bad["ok"])
        self.assertIn("mismatch", bad["error"])
        self.assertEqual(bad["served_models"], ["caveling-gsq"])

    def test_probe_unreachable_fails_no_models_warns(self):
        import urllib.error
        down = server.probe_endpoint(
            "http://127.0.0.1:8080/v1", "model-a",
            opener=self.fake_opener(
                exc=urllib.error.URLError("connection refused")))
        self.assertFalse(down["ok"] or down["reachable"])
        self.assertIn("unreachable", down["error"])
        no_models = server.probe_endpoint(
            "http://127.0.0.1:8080/v1", "model-a",
            opener=self.fake_opener(exc=urllib.error.HTTPError(
                "http://127.0.0.1:8080/v1/models", 404, "nf", {}, None)))
        self.assertTrue(no_models["ok"] and no_models["reachable"])
        self.assertIn("without identity", no_models["warning"])
        garbage = server.probe_endpoint(
            "http://127.0.0.1:8080/v1", "model-a",
            opener=self.fake_opener(payload=b"<html>hi</html>"))
        self.assertTrue(garbage["ok"] and garbage["warning"])
        empty = server.probe_endpoint(
            "http://127.0.0.1:8080/v1", "model-a",
            opener=self.fake_opener({"data": []}))
        self.assertFalse(empty["ok"])

    def _run_queue(self, tmp, probe):
        import time as _time
        root = fixture_root(tmp)
        suites = server.discover_suites(root)
        q = server.Queue(state_path=Path(tmp) / "state.json", root=root,
                         probe=probe)
        q.add({"suite": "aiva_demo_eval", "version": "v1",
               "model": "model-a",
               "endpoint": "http://127.0.0.1:8080/v1"}, suites)
        deadline = _time.time() + 10
        while not q.history and _time.time() < deadline:
            _time.sleep(0.05)
        self.assertEqual(len(q.history), 1)
        return q

    def test_queue_aborts_on_identity_mismatch(self):
        def bad_probe(endpoint, model):
            return {"ok": False, "reachable": True,
                    "served_models": ["caveling-gsq"], "match": False,
                    "warning": None,
                    "error": "served model mismatch: queued 'model-a', "
                             "endpoint serves ['caveling-gsq']",
                    "probed_at": "2026-12-09T00:00:00Z"}
        with tempfile.TemporaryDirectory() as tmp:
            q = self._run_queue(tmp, bad_probe)
            run = q.history[0]
            self.assertEqual(run["status"], "failed")
            self.assertIn("mismatch", run["error"])
            self.assertEqual(
                run["actual_config"]["served_models"], ["caveling-gsq"])
            self.assertTrue(any("identity probe failed" in line
                                for line in q.log_tail))

    def test_queue_records_served_identity_and_heartbeat(self):
        with tempfile.TemporaryDirectory() as tmp:
            q = self._run_queue(tmp, ok_probe)
            run = q.history[0]
            self.assertEqual(run["status"], "done")
            self.assertEqual(run["served_identity"]["pre"]
                             ["served_models"], ["model-a"])
            self.assertIn("post", run["served_identity"])
            self.assertIsNotNone(run["last_output_at"])
            self.assertIsNotNone(q.status()["last_output_at"])

    def test_queue_lock_contention_fails_run(self):
        import fcntl
        with tempfile.TemporaryDirectory() as tmp:
            lock_path = Path(tmp) / "queue.lock"
            holder = open(lock_path, "a+")
            fcntl.flock(holder.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                q = self._run_queue(tmp, ok_probe)
            finally:
                fcntl.flock(holder.fileno(), fcntl.LOCK_UN)
                holder.close()
            run = q.history[0]
            self.assertEqual(run["status"], "failed")
            self.assertIn("queue lock", run["error"])



class TestDefaultPort(unittest.TestCase):
    def test_default_port_avoids_agi_toc_websocket(self):
        # Dashboard 13530 pairs with Telepathy WebUI 13520.
        self.assertEqual(server.DEFAULT_PORT, 13530)
        src = (Path(server.__file__).parent / "README.md").read_text()
        self.assertIn("127.0.0.1:13530", src)
        self.assertNotIn("127.0.0.1:8765", src)


class FakeProc:
    def __init__(self, pid=4242):
        self.pid = pid
        self._code = None
    def poll(self):
        return self._code
    def terminate(self):
        self._code = -15
    def kill(self):
        self._code = -9


def battery_suites_fixture():
    def entry(suite, versions):
        return {"suite": suite, "versions": [
            {"version": v, "runner": f"benchmarks/aiva/{suite}/{v}/x_eval.py",
             "flags": ["--model", "--base-url"]} for v in versions]}
    return [
        entry("aiva_archie_eval", ["v2", "v3/m1", "v3/m2"]),
        entry("aiva_webgame_eval", ["v1", "v2/hero", "v2/restaurant", "v3"]),
        entry("aiva_coding_eval", ["v3", "v4"]),
        entry("aiva_agent_eval", ["v3", "v4"]),
        entry("aiva_tools_eval", ["v3", "v4"]),
        entry("aiva_cowork_eval", ["v2"]),
        entry("aiva_safety_eval", ["v3", "v4"]),
        entry("aiva_research_eval", ["v3", "v4"]),
        entry("aiva_repair_eval", ["v3", "v4"]),
    ]


class TestBatteryLifecycle(unittest.TestCase):
    def test_battery_expansion_order_grouping_latest(self):
        bid, specs = server.expand_battery_specs(
            {"models": ["model-a", "model-b"],
             "suites": ["coding", "archie"],
             "temperature_preset": "fixed", "temperature": 0.0},
            battery_suites_fixture(), {})
        # canonical order archie before coding; archie sub-runners of
        # latest v3; grouped by model
        got = [(sp["model"], sp["suite"], sp["version"]) for sp in specs]
        self.assertEqual(got, [
            ("model-a", "aiva_archie_eval", "v3/m1"),
            ("model-a", "aiva_archie_eval", "v3/m2"),
            ("model-a", "aiva_coding_eval", "v4"),
            ("model-b", "aiva_archie_eval", "v3/m1"),
            ("model-b", "aiva_archie_eval", "v3/m2"),
            ("model-b", "aiva_coding_eval", "v4")])
        self.assertTrue(all(sp["battery_id"] == bid for sp in specs))
        self.assertTrue(all(sp["temperature"] == 0.0 for sp in specs))


    def test_screening_preset_sweep_then_rest_pinned(self):
        suites = battery_suites_fixture()
        # stage 1: Archie v3 sub-runners x 3 temps, never frozen v2
        _, sweep = server.expand_preset_specs(
            {"preset": "screening", "stage": "sweep",
             "model": "new-model"}, suites, {})
        self.assertEqual(len(sweep), 6)  # 2 fixture milestones x 3
        self.assertTrue(all(sp["suite"] == "aiva_archie_eval"
                            and sp["version"].startswith("v3/")
                            for sp in sweep))
        self.assertEqual(sorted({sp["temperature"] for sp in sweep}),
                         [0.0, 0.7, 1.0])
        # stage 2 without recorded optimum or pick: refused, no
        # invented temp
        with self.assertRaises(ValueError):
            server.expand_preset_specs(
                {"preset": "screening", "stage": "rest",
                 "model": "new-model"}, suites, {})
        # stage 2 with user pick: rest once at optimum, pinned
        # Qwen/Inkling versions, no Archie, no repeats
        _, rest = server.expand_preset_specs(
            {"preset": "screening", "stage": "rest",
             "model": "new-model", "temperature": 0.7}, suites, {})
        got = [(sp["suite"], sp["version"]) for sp in rest]
        self.assertEqual(got, [
            ("aiva_webgame_eval", "v2/hero"),
            ("aiva_webgame_eval", "v2/restaurant"),
            ("aiva_coding_eval", "v3"), ("aiva_agent_eval", "v3"),
            ("aiva_tools_eval", "v3"), ("aiva_cowork_eval", "v2"),
            ("aiva_safety_eval", "v3"), ("aiva_research_eval", "v3"),
            # repair expands to the 4 frozen cross-repair sources
            ("aiva_repair_eval", "v4"), ("aiva_repair_eval", "v4"),
            ("aiva_repair_eval", "v4"), ("aiva_repair_eval", "v4")])
        self.assertTrue(all(sp["temperature"] == 0.7 for sp in rest))
        repair_specs = [sp for sp in rest
                        if sp["suite"] == "aiva_repair_eval"]
        self.assertEqual(
            [sp["repair_suite"] for sp in repair_specs],
            ["archie", "hero", "pacman", "restaurant"])
        # frozen sources only, never the model's own outputs
        self.assertEqual(
            [sp["repair_input"] for sp in repair_specs],
            ["benchmarks/aiva/aiva_repair_eval/v4/sources/m4",
             "benchmarks/aiva/aiva_repair_eval/v4/sources/hero",
             "benchmarks/aiva/aiva_repair_eval/v4/sources/pacman",
             "benchmarks/aiva/aiva_repair_eval/v4/sources/restaurant"])
        self.assertTrue(all(sp["repair_cross"]
                            for sp in repair_specs))
        self.assertEqual(
            [server.run_label(sp) for sp in repair_specs],
            ["new-model-t07-xrepair-m4",
             "new-model-t07-xrepair-hero",
             "new-model-t07-xrepair-pacman",
             "new-model-t07-xrepair-restaurant"])
        # recorded optimum wins over request temperature
        _, rest2 = server.expand_preset_specs(
            {"preset": "screening", "stage": "rest",
             "model": "new-model", "temperature": 0.0}, suites,
            {"new-model": {"temperature": 1.0, "source": "table"}})
        self.assertTrue(all(sp["temperature"] == 1.0 for sp in rest2))
        # regression 2026-12-19: explicit Fixed 1.0 pick must win
        # over a recorded/derived optimum (derived said t0), and
        # propagate to argv flag, env, and label for every suite
        _, rest3 = server.expand_preset_specs(
            {"preset": "screening", "stage": "rest",
             "model": "new-model", "temperature_preset": "fixed",
             "temperature": 1.0,
             "endpoint": "http://127.0.0.1:9931/v1",
             "backend": "llamacpp"}, suites,
            {"new-model": {"temperature": 0.0, "source": "derived"}})
        self.assertTrue(all(sp["temperature"] == 1.0 for sp in rest3))
        self.assertTrue(all(sp["temperature_preset"] == "fixed"
                            for sp in rest3))
        for sp in rest3:
            # repair labels end on the source (xrepair naming),
            # temp tag sits before -xrepair-
            self.assertTrue("-t10" in server.run_label(sp),
                            server.run_label(sp))
            self.assertEqual(
                server.run_env(sp)["AIVA_ARCHIE_TEMP"], "1.0")
            run = {**sp, "runner": "benchmarks/aiva/x/x_eval.py",
                   "flags": ["--base-url", "--model", "--backend",
                             "--temperature", "--label", "--output",
                             "--suite", "--input", "--cross"],
                   "required_flags": []}
            argv = server.build_argv(run, root=Path("/tmp"))
            self.assertEqual(
                argv[argv.index("--temperature") + 1], "1.0")
            self.assertIn("-t10",
                          argv[argv.index("--label") + 1])
            if sp["suite"] == "aiva_repair_eval":
                self.assertIn("--cross", argv)
        # recorded-optimum path unchanged when no fixed pick
        _, rest4 = server.expand_preset_specs(
            {"preset": "screening", "stage": "rest",
             "model": "new-model",
             "temperature_preset": "optimum"}, suites,
            {"new-model": {"temperature": 0.7, "source": "table"}})
        self.assertTrue(all(sp["temperature"] == 0.7 for sp in rest4))

    def test_final_preset_latest_three_temps_no_repeats(self):
        _, specs = server.expand_preset_specs(
            {"preset": "final", "model": "cand"},
            battery_suites_fixture(), {})
        keys = [(sp["suite"], sp["version"], sp["temperature"],
                 sp.get("repair_suite")) for sp in specs]
        self.assertEqual(len(keys), len(set(keys)))  # one run each
        by_suite = {}
        for sp in specs:
            by_suite.setdefault(sp["suite"], set()).add(
                (sp["version"], sp["temperature"]))
        # latest versions only, exactly 3 temps per version
        self.assertEqual(by_suite["aiva_coding_eval"],
                         {("v4", t) for t in (0.0, 0.7, 1.0)})
        self.assertEqual(by_suite["aiva_webgame_eval"],
                         {("v3", t) for t in (0.0, 0.7, 1.0)})
        self.assertEqual(by_suite["aiva_archie_eval"],
                         {(v, t) for v in ("v3/m1", "v3/m2")
                          for t in (0.0, 0.7, 1.0)})
        # repair = 4 frozen sources x 3 temps
        self.assertEqual(len(specs), 39)
        repair_specs = [sp for sp in specs
                        if sp["suite"] == "aiva_repair_eval"]
        self.assertEqual(len(repair_specs), 12)
        self.assertTrue(all(
            "/sources/" in sp["repair_input"] and sp["repair_cross"]
            for sp in repair_specs))

    def test_battery_rejects_command_in_body(self):
        with self.assertRaises(ValueError):
            server.expand_battery_specs(
                {"model": "m", "command": ["rm", "-rf", "/"]},
                battery_suites_fixture(), {})
        with self.assertRaises(ValueError):
            server.validate_run(
                {"suite": "aiva_coding_eval", "version": "v4",
                 "model": "m", "server_command": "evil"},
                battery_suites_fixture())

    def _servers_file(self, tmp):
        path = Path(tmp) / "servers.json"
        path.write_text(json.dumps({
            "preset-a": {"command": ["fake-server", "--a"],
                         "endpoint": "http://127.0.0.1:8080/v1",
                         "model_id": "model-a",
                         "startup_timeout_s": 5},
            "preset-b": {"command": ["fake-server", "--b"],
                         "endpoint": "http://127.0.0.1:8080/v1",
                         "model_id": "model-b",
                         "startup_timeout_s": 5}}))
        return path

    def test_preset_switch_only_on_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            starts = []
            state = {"served": None}
            def probe(endpoint, model):
                if state["served"] is None:
                    return {"ok": False, "reachable": False,
                            "served_models": [], "match": False,
                            "error": "unreachable"}
                match = state["served"] == model
                return {"ok": match, "reachable": True,
                        "served_models": [state["served"]],
                        "match": match,
                        "error": None if match else "mismatch"}
            def popen(cmd, **kw):
                starts.append(cmd)
                state["served"] = ("model-a" if "--a" in cmd
                                   else "model-b")
                proc = FakeProc(pid=1000 + len(starts))
                orig = proc.terminate
                def terminate():
                    state["served"] = None
                    orig()
                proc.terminate = terminate
                return proc
            ms = server.ManagedServer(
                servers_path=self._servers_file(tmp), probe=probe,
                popen=popen, sleep=lambda _: None,
                log_dir=Path(tmp) / "logs")
            log = []
            self.assertIsNone(ms.ensure("preset-a", "model-a", log.append))
            self.assertIsNone(ms.ensure("preset-a", "model-a", log.append))
            self.assertEqual(len(starts), 1)  # no restart on same preset
            self.assertIsNone(ms.ensure("preset-b", "model-b", log.append))
            self.assertEqual(len(starts), 2)  # switch restarts once
            self.assertEqual(ms.status()["preset"], "preset-b")

    def test_unmanaged_mismatch_fails_never_kills(self):
        with tempfile.TemporaryDirectory() as tmp:
            def probe(endpoint, model):
                return {"ok": False, "reachable": True,
                        "served_models": ["someone-else"],
                        "match": False, "error": "mismatch"}
            ms = server.ManagedServer(
                servers_path=self._servers_file(tmp), probe=probe,
                popen=lambda *a, **k: self.fail("must not start"),
                sleep=lambda _: None, log_dir=Path(tmp) / "logs")
            err = ms.ensure("preset-a", "model-a", [].append)
            self.assertIn("unmanaged", err)
            self.assertIn("refusing to kill", err)

    def test_unknown_preset_and_load_servers_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "servers.json"
            path.write_text(json.dumps({
                "good": {"command": ["x"], "endpoint": "http://127.0.0.1:1/v1"},
                "bad-cmd": {"command": "x; rm -rf /",
                            "endpoint": "http://127.0.0.1:1/v1"},
                "_comment": "hi"}))
            self.assertEqual(list(server.load_servers(path)), ["good"])
            ms = server.ManagedServer(servers_path=path, probe=ok_probe,
                                      log_dir=Path(tmp) / "logs")
            self.assertIn("not defined",
                          ms.ensure("nope", "m", [].append))


class TestResultSelection(unittest.TestCase):
    def _run(self, path, passed, total, ts, status=None, manifested=True,
             suite="aiva_webgame_eval", version="v2", model="m"):
        return {"model": model, "suite": suite, "version": version,
                "score": round(100 * passed / total, 2),
                "passed": passed, "total": total, "elapsed_s": 10,
                "timestamp": ts, "run_id": None, "date": "2026-12-11",
                "path": path, "hard_fails": 0, "metrics": None,
                "selection_manifested": manifested,
                "selection_status": status, "selection_reason": ""}

    def test_manifested_cell_ignores_mtime_and_exclusions(self):
        rows = [
            self._run("results/new-wg2/new.checks.json", 4, 24, 1,
                      "canonical"),
            self._run("results/new-wg2/new-pacman.checks.json", 3, 19, 1,
                      "canonical"),
            self._run("results/old/old.checks.json", 23, 23, 999,
                      "superseded"),
            self._run("results/pre/pre-pacman.checks.json", 19, 19, 999,
                      "superseded"),
        ]
        cell = server._aggregated_matrix(rows)[2]["m"]["aiva_webgame_eval/v2"]
        self.assertEqual((cell["passed"], cell["total"]), (7, 43))
        self.assertEqual(len(cell["paths"]), 2)

    def test_manifest_annotation_longest_prefix_and_canonical(self):
        selection = {"cells": {("m", "s", "v3"): {
                         "canonical": ["results/keep.json"], "note": "kept"}},
                     "rules": [
                         {"path_prefix": "results/", "status": "repeat"},
                         {"path_prefix": "results/bad", "status": "invalid",
                          "reason": "transport"}]}
        selection["rules"].sort(key=lambda r: len(r["path_prefix"]),
                                reverse=True)
        base = {"model": "m", "suite": "s", "version": "v3"}
        self.assertEqual(server.annotate_result_selection(
            {**base, "path": "results/keep.json"}, selection
        )["selection_status"], "canonical")
        self.assertEqual(server.annotate_result_selection(
            {**base, "path": "results/bad.json"}, selection
        )["selection_status"], "invalid")

    def test_reliability_excludes_broken_runs(self):
        rows = [self._run("a.json", 1, 2, 1, "canonical"),
                self._run("b.json", 0, 2, 2, "invalid")]
        for r in rows:
            r.update({"harness": None, "temperature": 0.0,
                      "manifest_hash": None})
        self.assertEqual(server.reliability_aggregates(rows)[0]["n"], 1)

    def test_dropped_model_historical_only_sc117_remains(self):
        dropped = self._run("gsq.json", 23, 23, 1, "canonical",
                            model="qwen4-gsq-iq3xxs")
        dropped.update({"model_status": "dropped",
                        "model_status_reason": "replaced by SC117",
                        "harness": None, "temperature": 0.0,
                        "manifest_hash": None})
        sc117 = self._run("sc117.json", 20, 24, 1, "canonical",
                          model="qwen4-35b-gsq-sc117")
        sc117.update({"harness": None, "temperature": 0.7,
                      "manifest_hash": None})
        rows = [dropped, sc117]
        card = server.scorecard(rows, {"qwen4-gsq-iq3xxs": {
            "owned": True, "path": "", "notes": ""}})
        self.assertEqual(card["models"], ["qwen4-35b-gsq-sc117"])
        self.assertNotIn("qwen4-gsq-iq3xxs", card["composite"])
        self.assertEqual(
            card["model_status"]["qwen4-gsq-iq3xxs"]["status"], "dropped")
        self.assertEqual([r["model"] for r in card["reliability"]],
                         ["qwen4-35b-gsq-sc117"])
        self.assertIn(dropped, rows)  # raw historical run is not deleted

    def test_sc117_archie_does_not_overwrite_gsq(self):
        finals = server.archie_finals()
        if finals:  # repo checkout, not an isolated fixture
            self.assertEqual(finals["qwen4-gsq-iq3xxs"]["total"], 71)
            self.assertEqual(finals["qwen4-35b-gsq-sc117"]["total"], 71)


class TestModelAliasesTrackedRegistry(unittest.TestCase):
    def test_alias_map_exact_and_distinct_weights_unmerged(self):
        cases = {
            "agentsa1": "agents-a1-4b",
            "lfm3": "lfm3-1.7b",
            "minicpm": "minicpm5-2b",
            "minicpm15": "minicpm5-15b-a2.5b",
            "nanbeige": "nanbeige4.3-3b",
            "neohorse": "neohorse-1-4b",
            "qwen4-gsq-iq3xxs-sc117": "qwen4-35b-gsq-sc117",
            "spark": "spark-x2.6-4b",
            "twil": "twil-8b",
            "zaya": "zaya1.5-8b-diffusion",
            "inkling-archie": "inkling",
            "bonsai-restaurant-32k": "bonsai",
        }
        for raw, canon in cases.items():
            self.assertEqual(server.canonical_model_id(raw), canon, raw)
        # Distinct weights / quants never merge.
        for mid in ("agents-a1", "agents-a1-4b", "agents-a1-apex",
                    "caveling", "caveling-gsq", "inkling",
                    "inkling-gsq-iq3s", "qwen4", "qwen4-gsq-iq3xxs",
                    "unknown-model"):
            self.assertEqual(server.canonical_model_id(mid), mid)

    def test_parse_result_canonicalizes_and_preserves_raw_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            d = (root / "benchmarks/aiva/aiva_demo_eval/v1/results"
                 / "spark-x2.6-4b-128k-t07-demo")
            d.mkdir(parents=True)
            f = d / "spark-x2.6-4b-128k-t07-demo.checks.json"
            f.write_text(json.dumps({
                "model": "spark", "label": "spark-x2.6-4b-128k-t07-demo",
                "score": 90, "passed": 9, "total": 10}))
            run = server.parse_result(f, root)
            self.assertEqual(run["model"], "spark-x2.6-4b")
            self.assertEqual(run["model_variant"], "spark")
            self.assertIn("spark-x2.6-4b-128k-t07-demo", run["path"])
            card = server.scorecard([run], {"spark-x2.6-4b": {
                "owned": True, "path": "", "notes": ""}})
            self.assertEqual(card["models"], ["spark-x2.6-4b"])
            self.assertTrue(card["registry"]["spark-x2.6-4b"]["owned"])
            self.assertIn("spark-x2.6-4b", card["composite"])

    def test_tracked_registry_base_local_override_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            dash = Path(tmp)
            local = dash / "models.json"
            tracked = dash / "models.registry.json"
            tracked.write_text(json.dumps({"models": [
                {"id": "twil-8b", "owned": False},
                {"id": "spark", "owned": True},
            ]}))
            # Fresh clone: no local file, archived persists, alias id
            # in tracked file canonicalizes.
            registry = server.load_model_registry(local)
            self.assertFalse(registry["twil-8b"]["owned"])
            self.assertTrue(registry["spark-x2.6-4b"]["owned"])
            # Local mark + path/notes override/merge.
            server.set_model_owned("twil", True, local,
                                   "/local/twil.gguf", "local note")
            registry = server.load_model_registry(local)
            self.assertTrue(registry["twil-8b"]["owned"])
            self.assertEqual(registry["twil-8b"]["path"],
                             "/local/twil.gguf")
            self.assertEqual(registry["twil-8b"]["notes"], "local note")
            # Export strips paths/notes, canonical ids only.
            out = server.export_tracked_registry(local)
            self.assertEqual(out["models"], 2)
            self.assertIn("git add dashboard/models.registry.json",
                          out["commands"])
            rows = json.loads(tracked.read_text())["models"]
            self.assertEqual(rows, [
                {"id": "spark-x2.6-4b", "owned": True},
                {"id": "twil-8b", "owned": True},
            ])
            self.assertNotIn("/local/", tracked.read_text())
            self.assertNotIn("local note", tracked.read_text())

    def test_export_button_in_ui(self):
        html = (Path(server.__file__).parent / "static"
                / "index.html").read_text()
        js = (Path(server.__file__).parent / "static"
              / "app.js").read_text()
        self.assertIn("Export registry for git", html)
        self.assertIn("/api/models/export-registry", js)



if __name__ == "__main__":
    unittest.main(verbosity=2)
