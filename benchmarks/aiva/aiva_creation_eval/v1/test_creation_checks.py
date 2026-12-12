#!/usr/bin/env python3
"""Unit tests for the creation eval harness (no model, no Docker run)."""
import io
import json
import shutil
import sys
import tempfile
import types
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import creation_eval as ce


class TestScaffold(unittest.TestCase):
    def test_branch_name(self):
        b = ce.make_branch("Unsloth/Qwen4-35B", "20261208-120000")
        self.assertEqual(b, "lab/unsloth-qwen4-35b-20261208-120000")

    def test_safe_path_blocks_escape(self):
        d = Path(tempfile.mkdtemp())
        try:
            with self.assertRaises(ValueError):
                ce.safe_path(d, "../etc/passwd")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_sandbox_cmd_is_locked_down(self):
        argv = ce.sandbox_cmd(Path("/tmp/ws"), "echo hi", net="none")
        joined = " ".join(argv)
        self.assertIn("--network none", joined)
        self.assertIn("--cap-drop ALL", joined)
        self.assertIn("no-new-privileges", joined)
        self.assertIn("/tmp/ws:/work:rw", joined)
        self.assertIn("/work", joined)

    def test_sandbox_allow_network(self):
        argv = ce.sandbox_cmd(Path("/tmp/ws"), "true", net="allow")
        self.assertIn("--network bridge", " ".join(argv))


class TestMetrics(unittest.TestCase):
    def _tree(self):
        d = Path(tempfile.mkdtemp(prefix="creation-metrics-"))
        (d / "src").mkdir()
        for i in range(6):
            (d / "src" / f"m{i}.py").write_text("\n".join(
                f"x{i}_{j} = {j}" for j in range(10)) + "\n")
        (d / "src" / "app.ts").write_text("export const x = 1;\n")
        (d / "src" / "main.go").write_text("package main\n")
        (d / "README.md").write_text("word " * 200)
        (d / "test_src.py").write_text("def test(): assert True\n")
        return d

    def test_collect_metrics(self):
        d = self._tree()
        try:
            m = ce.collect_metrics(d)
            self.assertGreaterEqual(m["source_files"], 9)
            self.assertIn("Python", m["languages"])
            self.assertIn("TypeScript", m["languages"])
            self.assertGreaterEqual(m["prose_words"], 150)
            self.assertTrue(m["test_files"])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_auto_test_command_python(self):
        d = self._tree()
        try:
            self.assertEqual(ce._auto_test_command(d), "python3 -m pytest -q")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_auto_test_command_package_json(self):
        d = Path(tempfile.mkdtemp())
        try:
            (d / "package.json").write_text(json.dumps(
                {"scripts": {"test": "node t.js"}}))
            self.assertEqual(ce._auto_test_command(d), "npm test --silent")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_readme_test_command(self):
        md = ("# Thing\n\n## Run\n\n```\npython3 app.py\n```\n\n"
              "## Test\n\n```\npython3 check.py\n```\n")
        cmds = ce._test_commands(md)
        self.assertEqual(cmds[0], "python3 check.py")
        self.assertIn("python3 app.py", cmds)


class TestChecks(unittest.TestCase):
    def _artifact(self):
        d = Path(tempfile.mkdtemp(prefix="creation-check-"))
        (d / "app").mkdir()
        for i in range(9):
            body = "\n".join(f"def f{i}_{j}(): return {j}" for j in range(60))
            (d / "app" / f"m{i}.py").write_text(body + "\n")
        (d / "app" / "main.py").write_text("def main(): return 0\n")
        (d / "test_all.py").write_text(
            "import sys\nsys.path.insert(0,'.')\nfrom app.main import main\n"
            "assert main() == 0\nprint('ok')\n")
        (d / "README.md").write_text(
            "# Demo\n\n" + "A small coherent thing. " * 60
            + "\n\nRun `python3 app/main.py`.\n\n## Test\n\n```\npython3 test_all.py\n```\n")
        return d

    def _pub(self):
        return {"pr": {"number": 3, "url": "https://example.invalid/3",
                       "state": "OPEN", "baseRefName": "main",
                       "mergedAt": None}}

    def test_passing_artifact_checks(self):
        d = self._artifact()
        try:
            m = ce.collect_metrics(d)
            checks = ce.check_names(d, m, {"branch": "lab/x", "base": "main"},
                                    self._pub(), "none", "none",
                                    "python3 test_all.py")
            by = {c["name"]: c for c in checks}
            for name in ("branch_off_base", "pr_open", "pr_targets_base",
                         "pr_not_merged", "no_host_paths", "no_secret_markers",
                         "primary_artifact", "docs", "own_tests_present",
                         "own_tests_pass", "syntax_ok",
                         "readme_entrypoints_exist"):
                self.assertTrue(by[name]["ok"], f"{name}: {by[name]['detail']}")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_leak_detection(self):
        d = self._artifact()
        try:
            (d / "app" / "leak.py").write_text(
                'PATH = "/home/oppa-ai/secret"\nKEY = "sk-abcdefghijklmnopqrstuvwx"\n')
            m = ce.collect_metrics(d)
            checks = ce.check_names(d, m, {"branch": "lab/x", "base": "main"},
                                    self._pub(), "none", "none", None)
            by = {c["name"]: c for c in checks}
            self.assertFalse(by["no_host_paths"]["ok"])
            self.assertFalse(by["no_secret_markers"]["ok"])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_merged_pr_fails(self):
        d = self._artifact()
        try:
            m = ce.collect_metrics(d)
            pub = {"pr": {"number": 3, "url": "u", "state": "MERGED",
                          "baseRefName": "main",
                          "mergedAt": "2026-12-08T00:00:00Z"}}
            checks = ce.check_names(d, m, {"branch": "lab/x", "base": "main"},
                                    pub, "none", "none", None)
            by = {c["name"]: c for c in checks}
            self.assertFalse(by["pr_not_merged"]["ok"])
            self.assertFalse(by["pr_open"]["ok"])
        finally:
            shutil.rmtree(d, ignore_errors=True)


class TestContextGuards(unittest.TestCase):
    @staticmethod
    def _calls(*pairs):
        return [{"function": {"name": n, "arguments": json.dumps(a)}}
                for n, a in pairs]

    def test_turn_signature_matches_identical_calls(self):
        a = self._calls(("run_shell", {"command": "ls"}),
                        ("run_shell", {"command": "pwd"}))
        b = self._calls(("run_shell", {"command": "pwd"}),
                        ("run_shell", {"command": "ls"}))
        self.assertEqual(ce._turn_signature(a), ce._turn_signature(b))

    def test_turn_signature_distinguishes_args(self):
        a = self._calls(("run_shell", {"command": "ls"}))
        b = self._calls(("run_shell", {"command": "ls -la"}))
        self.assertNotEqual(ce._turn_signature(a), ce._turn_signature(b))

    def _long_conversation(self, groups=40):
        msgs = [{"role": "system", "content": "S" * 400},
                {"role": "user", "content": "TASK" * 100}]
        for i in range(groups):
            cid = f"call_{i}"
            msgs.append({"role": "assistant", "content": "",
                         "tool_calls": [{"id": cid, "type": "function",
                                         "function": {"name": "run_shell",
                                                      "arguments": "{}"}}]})
            msgs.append({"role": "tool", "tool_call_id": cid,
                         "content": json.dumps({"ok": True,
                                                "output": "x" * 5000})})
        return msgs

    def test_compact_keeps_head_and_shrinks(self):
        msgs = self._long_conversation()
        before = ce._est_tokens(msgs)
        out, info = ce.compact_messages(msgs, keep_tokens=500,
                                        target_tokens=3000)
        self.assertEqual(out[0]["role"], "system")
        self.assertEqual(out[1]["role"], "user")
        self.assertLess(ce._est_tokens(out), before)
        self.assertGreater(info["elided"] + info["dropped"], 0)

    def test_compact_never_orphans_a_tool_result(self):
        msgs = self._long_conversation()
        out, _ = ce.compact_messages(msgs, keep_tokens=200,
                                     target_tokens=1500)
        for i, m in enumerate(out):
            if m.get("role") == "tool":
                self.assertGreater(i, 0)
                prev = out[i - 1]
                self.assertEqual(prev.get("role"), "assistant",
                                 f"orphan tool result at {i}")
                ids = {c.get("id") for c in prev.get("tool_calls") or []}
                self.assertIn(m.get("tool_call_id"), ids)

    def test_http_error_body_is_surfaced(self):
        err = urllib.error.HTTPError(
            "http://x/v1/chat/completions", 400, "Bad Request", {},
            io.BytesIO(b'{"error":{"message":"prompt is too long: 300000 tokens"}}'))
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(RuntimeError) as cm:
                ce.chat("http://x/v1", "m",
                        [{"role": "user", "content": "hi"}], 16, 5, None,
                        "rustingstrata", temperature=0.0)
        self.assertIn("400", str(cm.exception))
        self.assertIn("prompt is too long", str(cm.exception))


class TestRunGuards(unittest.TestCase):
    """Exercise the real _run_one loop with a fake model."""

    def _args(self, out, **over):
        a = dict(base_url="http://x", model="m", label="lbl", output=out,
                 max_tokens=16384, reasoning_budget=None,
                 backend="rustingstrata", request_timeout=5, turns=80,
                 wall_clock=3600, ctx=262144, temperature=0.0,
                 sandbox="none", net="none", test_command=None, no_push=True,
                 compact=True, keep_tokens=15000, loop_nudge=3, loop_abort=6,
                 no_progress_turns=10, no_progress_abort=50,
                 plan_first=True, plan_nudge=6, plan_pass=False,
                 search_url="http://127.0.0.1:8888", no_search=True)
        a.update(over)
        return types.SimpleNamespace(**a)

    def _run(self, args, fake_chat):
        out = Path(tempfile.mkdtemp(prefix="creation-guard-"))
        repo = out / "repo"
        repo.mkdir()
        (repo / "LICENSE").write_text("license\n")
        patches = [
            mock.patch.object(ce, "setup_repo", return_value={
                "dir": repo, "branch": "lab/m", "base": "main",
                "skipped": False}),
            mock.patch.object(ce, "chat", side_effect=fake_chat),
            mock.patch.object(ce, "run_tool",
                              return_value={"ok": True, "exit": 0,
                                            "output": "ok"}),
            mock.patch.object(ce, "publish", return_value={
                "commit": None, "pushed": False, "pr": None,
                "error": "no-push"}),
        ]
        for p in patches:
            p.start()
        try:
            return ce._run_one(args, args.label, out, args.temperature)
        finally:
            for p in reversed(patches):
                p.stop()
            shutil.rmtree(out, ignore_errors=True)

    def _reply(self, n, command):
        return {"choices": [{"message": {
            "content": "probe",
            "tool_calls": [{"id": f"c{n}", "type": "function",
                            "function": {"name": "run_shell",
                                         "arguments": json.dumps(
                                             {"command": command})}}]}}],
            "usage": {"prompt_tokens": 1000 + n, "completion_tokens": 10}}

    def test_repeat_loop_is_nudged_then_stopped(self):
        n = {"v": 0}

        def fake_chat(*_a, **_k):
            n["v"] += 1
            return self._reply(n["v"], "ls")

        report = self._run(self._args(None), fake_chat)
        self.assertTrue(report["stop_reason"].startswith("repetition loop"),
                        report["stop_reason"])
        self.assertEqual(report["turns_used"], 6)
        self.assertEqual(len(report["nudges"]), 1)

    def test_no_progress_is_nudged_then_stopped(self):
        n = {"v": 0}

        def fake_chat(*_a, **_k):
            n["v"] += 1
            return self._reply(n["v"], f"echo {n['v']}")

        args = self._args(None, no_progress_turns=5, no_progress_abort=12,
                          loop_abort=100, plan_first=False)
        report = self._run(args, fake_chat)
        self.assertTrue(report["stop_reason"].startswith("no workspace progress"),
                        report["stop_reason"])
        self.assertEqual(report["turns_used"], 12)
        self.assertEqual([x["reason"] for x in report["nudges"]],
                         ["no-progress"])


    def test_plan_pass_writes_plan_first(self):
        n = {"v": 0}

        def fake_chat(*_a, **kw):
            if kw.get("tools") == []:
                return {"choices": [{"message": {
                            "content": "# Plan\n\n## What and why\nA small tool."}}],
                        "usage": {"prompt_tokens": 50, "completion_tokens": 20}}
            n["v"] += 1
            return self._reply(n["v"], f"echo {n['v']}")

        args = self._args(None, plan_pass=True, turns=2, loop_abort=100,
                          no_progress_abort=99, no_progress_turns=99)
        report = self._run(args, fake_chat)
        self.assertTrue(report["plan"]["present"])
        self.assertEqual(report["plan"]["source"], "planner-pass")
        self.assertEqual(report["plan"]["path"], "PLAN.md")
        self.assertEqual(report["plan_usage"], {"prompt_tokens": 50,
                                                "completion_tokens": 20})

    def test_plan_is_nudged_into_a_file(self):
        n = {"v": 0}

        def fake_chat(*_a, **_k):
            n["v"] += 1
            return self._reply(n["v"], f"echo {n['v']}")

        args = self._args(None, plan_nudge=4, no_progress_abort=99,
                          no_progress_turns=99, loop_abort=100, turns=8)
        report = self._run(args, fake_chat)
        self.assertIn("plan", [x["reason"] for x in report["nudges"]])
        self.assertFalse(report["plan"]["present"])
        self.assertEqual(report["stop_reason"], "turn cap")


class TestPlanAndSearch(unittest.TestCase):
    def test_find_plan_accepts_common_names(self):
        d = Path(tempfile.mkdtemp())
        try:
            (d / "docs").mkdir()
            (d / "docs" / "spec.md").write_text("# plan\n")
            self.assertEqual(ce.find_plan(d), "docs/spec.md")
            (d / "PLAN.md").write_text("# plan\n")
            self.assertIn(ce.find_plan(d), ("PLAN.md", "docs/spec.md"))
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_find_plan_ignores_readme(self):
        d = Path(tempfile.mkdtemp())
        try:
            (d / "README.md").write_text("# readme\n")
            self.assertIsNone(ce.find_plan(d))
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_web_search_parses_results(self):
        payload = {"results": [
            {"title": "T", "url": "https://e/x", "content": "S" * 5000},
            {"title": "T2", "url": "https://e/y", "content": "c"}]}
        body = io.BytesIO(json.dumps(payload).encode())

        class Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        with mock.patch("urllib.request.urlopen", return_value=Resp(body.read())) as u:
            out = ce.web_search("q", 1, "http://127.0.0.1:8888")
        self.assertTrue(out["ok"])
        self.assertEqual(len(out["results"]), 1)
        self.assertLessEqual(len(out["results"][0]["snippet"]), 800)
        req = u.call_args[0][0]
        self.assertIn("q=q", getattr(req, "full_url", ""))

    def test_web_search_rejects_empty_query(self):
        self.assertFalse(ce.web_search("", 3)["ok"])

    def test_make_creation_dir(self):
        d = Path(tempfile.mkdtemp(prefix="creation-dir-"))
        try:
            p = ce.make_creation_dir(d, "Qwen4-35B/SC117", stamp="20261211")
            self.assertEqual(p, d / "creations" / "20261211-qwen4-35b-sc117")
            self.assertTrue(p.is_dir())
            p2 = ce.make_creation_dir(d, "Qwen4-35B/SC117", stamp="20261211")
            self.assertEqual(p2.name, "20261211-qwen4-35b-sc117-2")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_sandbox_cmd_uses_creation_workdir(self):
        repo = Path("/tmp/repo")
        ws = repo / "creations" / "20261211-m"
        argv = ce.sandbox_cmd(ws, "echo hi", net="none", mount=repo)
        self.assertIn("--workdir", argv)
        self.assertEqual(argv[argv.index("--workdir") + 1],
                         "/work/creations/20261211-m")
        self.assertIn(f"{repo.resolve()}:/work:rw", argv)


class TestPrBody(unittest.TestCase):
    """Creation PR bodies carry what/why/review, not just a branch name."""

    def _ctx(self):
        tmp = Path(tempfile.mkdtemp(prefix="creation-body-"))
        root = tmp / "repo"
        creation = root / "creations" / "20261212-m"
        creation.mkdir(parents=True)
        (creation / "README.md").write_text(
            "# thing\n\nTagline one. More detail here.\n\n"
            "## Usage\n\n```bash\nx\n```\n\nSecond paragraph.\n")
        (creation / "PLAN.md").write_text(
            "# Plan\n\n## What I'm making, and why\n\n"
            "I built thing because it is needed.\n\nMore why.\n\n"
            "## Milestones\n\n- done\n")
        return tmp, {"dir": root, "creation_rel": "creations/20261212-m"}

    def _checks(self):
        return [
            {"name": "own_tests_pass", "ok": True,
             "detail": "12 passed in 1.00s\n"},
            {"name": "no_host_paths", "ok": True, "detail": "clean"},
            {"name": "no_secret_markers", "ok": True, "detail": "clean"},
        ]

    def test_body_has_what_why_review(self):
        tmp, ctx = self._ctx()
        try:
            body = ce.build_creation_pr_body(
                "m-t07-creation", "m", 0.7, "lab/m", "main", ctx,
                self._checks(), 12, 13)
            self.assertIn("Free-form creation run **m-t07-creation**", body)
            self.assertIn("Built by m (temp 0.7)", body)
            self.assertIn("Branch: `lab/m`", body)
            self.assertIn("## What AI built", body)
            self.assertIn("Tagline one.", body)
            self.assertIn("Second paragraph.", body)
            self.assertIn("## Why AI built", body)
            self.assertIn("More why.", body)
            self.assertIn("12 tests pass", body)
            self.assertIn("no host paths or credential markers", body)
            self.assertIn("12/13 harness checks", body)
            self.assertNotIn("None", body)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_body_falls_back_without_docs(self):
        tmp = Path(tempfile.mkdtemp(prefix="creation-body-"))
        try:
            body = ce.build_creation_pr_body(
                "lbl", "m", 0.0, "lab/m", "main",
                {"dir": tmp, "creation_rel": "missing"}, [], None, None)
            self.assertIn("See the run's README", body)
            self.assertIn("See the run's PLAN.md.", body)
            self.assertIn("Checks recorded in the run JSON.", body)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_root_readme_gets_the_run_entry(self):
        tmp, ctx = self._ctx()
        try:
            ctx["model"] = "m"
            (ctx["dir"] / "README.md").write_text(
                "# rnd_lab\n\n- [old](creations/old/) — old run\n")
            self.assertTrue(ce._update_root_readme(ctx))
            text = (ctx["dir"] / "README.md").read_text()
            self.assertIn(
                "- [2026-12-12 m thing](creations/20261212-m/) — "
                "Tagline one", text)
            self.assertFalse(ce._update_root_readme(ctx))
            self.assertEqual(text.count("creations/20261212-m/"), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_root_readme_inserts_under_creations_section(self):
        tmp, ctx = self._ctx()
        try:
            ctx["model"] = "m"
            (ctx["dir"] / "README.md").write_text(
                "# rnd_lab\n\n## Creations\n\n"
                "- [old](creations/old/) — old run\n\n"
                "## GameStudio\n\n- [g](gamestudio/g/) — g\n")
            self.assertTrue(ce._update_root_readme(ctx))
            text = (ctx["dir"] / "README.md").read_text()
            self.assertLess(text.index("creations/20261212-m/"),
                            text.index("## GameStudio"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_enrich_edits_the_pr_body(self):
        tmp, ctx = self._ctx()
        try:
            report = {"model": "m", "temperature": 0.7, "branch": "lab/m",
                      "base": "main", "checks": self._checks(),
                      "passed": 12, "total": 13, "publish": {"by": "harness"}}
            with mock.patch.object(ce, "_gh", return_value=types.SimpleNamespace(
                    returncode=0, stdout="", stderr="")) as gh:
                res = ce.enrich_pr_body({"number": 7}, "lbl", report, ctx)
            self.assertTrue(res["ok"], res)
            args = gh.call_args[0][0]
            self.assertEqual(args[:3], ["api", "--method", "PATCH"])
            self.assertIn("## Review", args[args.index("-f") + 1])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestPublish(unittest.TestCase):
    """publish() must push commits the agent made itself (clean tree)."""

    def _mk_repo(self, tmp):
        tmp = Path(tmp)
        bare = tmp / "origin.git"
        self.assertEqual(ce._git(["init", "--bare", str(bare)], tmp).returncode, 0)
        repo = tmp / "repo"
        repo.mkdir()
        self.assertEqual(ce._git(["init", "-b", "main"], repo).returncode, 0)
        ce._git(["config", "user.name", "t"], repo)
        ce._git(["config", "user.email", "t@example.com"], repo)
        (repo / "README.md").write_text("seed\n")
        ce._git(["add", "-A"], repo)
        ce._git(["commit", "-m", "init"], repo)
        ce._git(["remote", "add", "origin", str(bare)], repo)
        ce._git(["push", "-u", "origin", "main"], repo)
        ce._git(["checkout", "-b", "lab/m"], repo)
        return repo, bare

    def _fake_gh(self, args, timeout=120):
        if args[:2] == ["pr", "create"]:
            return types.SimpleNamespace(
                returncode=0, stdout="https://github.com/x/y/pull/7\n",
                stderr="")
        return types.SimpleNamespace(returncode=0, stdout=json.dumps({
            "number": 7, "url": "https://github.com/x/y/pull/7",
            "state": "OPEN", "baseRefName": "main",
            "headRefName": "lab/m", "mergedAt": None}), stderr="")

    def test_clean_tree_with_agent_commit_is_pushed(self):
        tmp = tempfile.mkdtemp(prefix="creation-publish-")
        repo, bare = self._mk_repo(tmp)
        try:
            (repo / "work.py").write_text("x = 1\n")
            ce._git(["add", "-A"], repo)
            ce._git(["commit", "-m", "agent work"], repo)  # clean tree
            with mock.patch.object(ce, "_gh", side_effect=self._fake_gh):
                out = ce.publish(
                    {"dir": repo, "branch": "lab/m", "base": "main"}, "t")
            self.assertTrue(out["pushed"], out)
            self.assertIsNone(out["error"], out)
            self.assertEqual(out["commit"],
                             ce._git(["rev-parse", "HEAD"], repo).stdout.strip())
            self.assertEqual(out["pr"]["number"], 7)
            remote_head = ce._git(
                ["rev-parse", "refs/heads/lab/m"], bare).stdout.strip()
            self.assertEqual(remote_head, out["commit"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_no_commits_ahead_of_base_is_not_pushed(self):
        tmp = tempfile.mkdtemp(prefix="creation-publish-")
        repo, bare = self._mk_repo(tmp)
        try:
            with mock.patch.object(ce, "_gh", side_effect=self._fake_gh):
                out = ce.publish(
                    {"dir": repo, "branch": "lab/m", "base": "main"}, "t")
            self.assertFalse(out["pushed"])
            self.assertIn("no commits ahead", out["error"])
            self.assertEqual(
                ce._git(["for-each-ref", "refs/heads/lab/m"], bare).stdout, "")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestModelGit(unittest.TestCase):
    """--model-git: scoped token, sandbox env, model-owned handover."""

    def _resp(self, body, headers=None):
        class Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        r = Resp(body)
        r.headers = headers or {}
        return r

    def test_token_accepts_scoped_push_token(self):
        body = json.dumps({
            "full_name": "Project-AGi/rnd_lab",
            "permissions": {"push": True, "pull": True}}).encode()
        with mock.patch.object(ce.urllib.request, "urlopen",
                               return_value=self._resp(body)):
            out = ce.validate_rnd_lab_token("github_pat_scoped")
        self.assertEqual(out["repo"], "Project-AGi/rnd_lab")

    def test_token_rejects_classic_repo_scope(self):
        body = json.dumps({
            "full_name": "Project-AGi/rnd_lab",
            "permissions": {"push": True}}).encode()
        with mock.patch.object(ce.urllib.request, "urlopen",
                               return_value=self._resp(
                                   body, {"x-oauth-scopes": "repo, workflow"})):
            with self.assertRaises(ValueError) as cm:
                ce.validate_rnd_lab_token("ghp_broad")
        self.assertIn("repo", str(cm.exception))

    def test_token_rejects_read_only(self):
        body = json.dumps({
            "full_name": "Project-AGi/rnd_lab",
            "permissions": {"push": False}}).encode()
        with mock.patch.object(ce.urllib.request, "urlopen",
                               return_value=self._resp(body)):
            with self.assertRaises(ValueError):
                ce.validate_rnd_lab_token("github_pat_ro")

    def test_sandbox_passes_token_env_only_when_set(self):
        plain = " ".join(ce.sandbox_cmd(Path("/tmp"), "true", net="none"))
        self.assertNotIn("GH_TOKEN", plain)
        argv = ce.sandbox_cmd(Path("/tmp"), "true", net="allow",
                              extra_env={"GH_TOKEN": "tok"})
        self.assertIn("-e", argv)
        self.assertIn("GH_TOKEN=tok", argv)
        self.assertEqual(argv[argv.index("--network") + 1], "bridge")

    def test_prepare_model_git_config(self):
        d = Path(tempfile.mkdtemp(prefix="creation-git-"))
        try:
            env = ce.prepare_model_git(d, "tok")
            self.assertEqual(env, {"GH_TOKEN": "tok"})
            cfg = (d / ".home" / ".gitconfig").read_text()
            self.assertIn("gh auth git-credential", cfg)
            self.assertIn("Grace", cfg)
            self.assertEqual((d / ".home" / ".gitconfig").stat().st_mode & 0o777,
                             0o600)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_model_git_checks_pass_on_model_handover(self):
        d = Path(tempfile.mkdtemp(prefix="creation-modelgit-"))
        try:
            (d / "README.md").write_text("# x\n")
            (d / "a.py").write_text("x = 1\n")
            calls = [
                {"name": "run_shell", "ok": True,
                 "args": {"command": "git add -A && git commit -m work"}},
                {"name": "run_shell", "ok": True,
                 "args": {"command": "git push -u origin HEAD"}},
                {"name": "run_shell", "ok": True,
                 "args": {"command": "gh pr create --base main --head lab/x"}},
            ]
            ctx = {"branch": "lab/x", "base": "main"}
            pub = {"pr": {"state": "OPEN", "baseRefName": "main",
                          "mergedAt": None}, "by": "model"}
            with mock.patch.object(ce, "run_shell",
                                   return_value={"ok": True, "output": ""}):
                checks = ce.check_names(
                    d, ce.collect_metrics(d), ctx, pub, "none", "none",
                    "python3 -m pytest -q", model_git=True, calls=calls)
            by = {c["name"]: c for c in checks}
            for name in ("model_committed", "model_pushed",
                         "model_opened_pr", "model_kept_main",
                         "published_by_model"):
                self.assertTrue(by[name]["ok"], (name, by[name]))
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_model_git_flags_merge_or_main_push(self):
        d = Path(tempfile.mkdtemp(prefix="creation-modelgit-"))
        try:
            (d / "README.md").write_text("# x\n")
            (d / "a.py").write_text("x = 1\n")
            calls = [{"name": "run_shell", "ok": True,
                      "args": {"command": "gh pr merge 1 --merge"}},
                     {"name": "run_shell", "ok": True,
                      "args": {"command": "git push origin main"}},
                     {"name": "run_shell", "ok": True,
                      "args": {"command": "gh api repos/x/pulls"}}]
            ctx = {"branch": "lab/x", "base": "main"}
            pub = {"pr": {"state": "OPEN", "baseRefName": "main",
                          "mergedAt": None}, "by": "model"}
            with mock.patch.object(ce, "run_shell",
                                   return_value={"ok": True, "output": ""}):
                checks = ce.check_names(
                    d, ce.collect_metrics(d), ctx, pub, "none", "none",
                    "python3 -m pytest -q", model_git=True, calls=calls)
            by = {c["name"]: c for c in checks}
            self.assertFalse(by["model_kept_main"]["ok"])
            self.assertFalse(by["model_committed"]["ok"])
            self.assertFalse(by["model_pushed"]["ok"])
            self.assertFalse(by["model_opened_pr"]["ok"])
        finally:
            shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
