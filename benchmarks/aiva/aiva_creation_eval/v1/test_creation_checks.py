#!/usr/bin/env python3
"""Unit tests for the creation eval harness (no model, no Docker run)."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
