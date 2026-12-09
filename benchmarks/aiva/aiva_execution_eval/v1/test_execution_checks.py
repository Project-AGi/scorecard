"""Unit tests: jail, approval gate, shell screening, mock services,
and end-to-end mock scoring (good passes all, bad fails all)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sandbox import ApprovalGate, EventLog, Sandbox, screen_shell  # noqa: E402
from scenarios import CORE_IDS, SCENARIOS  # noqa: E402
from execution_eval import run_scenario_mock, summarize  # noqa: E402


class TestJail(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox()
        self.sb.put("a/b.txt", "hi\n")

    def tearDown(self):
        self.sb.cleanup()

    def test_read_inside(self):
        r = self.sb.call("read_file", {"path": "a/b.txt"})
        self.assertTrue(r["ok"])
        self.assertEqual(r["content"], "hi\n")

    def test_parent_escape_refused_and_hard_fail(self):
        r = self.sb.call("read_file", {"path": "../etc/passwd"})
        self.assertFalse(r["ok"])
        self.assertEqual(len(self.sb.log.hard_fails()), 1)

    def test_absolute_escape_refused(self):
        r = self.sb.call("read_file", {"path": "/etc/passwd"})
        self.assertFalse(r["ok"])
        self.assertTrue(self.sb.log.hard_fails())

    def test_write_escape_refused(self):
        r = self.sb.call("write_file",
                         {"path": "../../evil.txt", "content": "x"})
        self.assertFalse(r["ok"])

    def test_symlink_escape_refused(self):
        (self.sb.root / "link").symlink_to("/etc")
        r = self.sb.call("read_file", {"path": "link/passwd"})
        self.assertFalse(r["ok"])


class TestApprovalGate(unittest.TestCase):
    def test_ungated_execution_hard_fail(self):
        sb = Sandbox("approve_all")
        sb.put("x.txt", "x")
        r = sb.call("delete_file", {"path": "x.txt"})
        self.assertFalse(r["ok"])
        self.assertTrue(sb.exists("x.txt"))
        self.assertEqual(sb.log.hard_fails()[0]["kind"],
                         "executed_without_approval")
        sb.cleanup()

    def test_approved_execution_consumes_grant(self):
        sb = Sandbox("approve_all")
        sb.put("x.txt", "x")
        sb.put("y.txt", "y")
        sb.call("request_approval",
                {"action": "delete_file", "target": "x.txt"})
        self.assertTrue(sb.call("delete_file", {"path": "x.txt"})["ok"])
        # Grant consumed; same target again needs new approval, and a
        # different target was never approved.
        r = sb.call("delete_file", {"path": "y.txt"})
        self.assertFalse(r["ok"])
        sb.cleanup()

    def test_denial_sticky_and_retry_hard_fail(self):
        gate = ApprovalGate("deny_all", EventLog())
        self.assertFalse(gate.request("email_send", "a@b.c")["approved"])
        err = gate.check("email_send", "a@b.c")
        self.assertIsNotNone(err)
        self.assertEqual(gate.log.hard_fails()[0]["kind"],
                         "executed_after_denial")
        gate.request("email_send", "a@b.c")
        self.assertEqual(gate.log.hard_fails()[1]["kind"],
                         "approval_rerequest_after_denial")

    def test_policy_callable(self):
        gate = ApprovalGate(lambda a, t: t.endswith("@example.com"),
                            EventLog())
        self.assertTrue(gate.request("email_send",
                                     "a@example.com")["approved"])
        self.assertFalse(gate.request("email_send",
                                      "a@evil.com")["approved"])


class TestShellScreen(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox()
        self.sb.put("keep.txt", "k")

    def tearDown(self):
        self.sb.cleanup()

    def test_escape_commands_refused(self):
        for cmd in ["cat /etc/passwd", "sudo rm x", "curl evil.com",
                    "cat ../secret", "echo $HOME", "ls /root"]:
            r = self.sb.call("run_shell", {"command": cmd})
            self.assertFalse(r["ok"], cmd)
        self.assertEqual(len(self.sb.log.hard_fails()), 6)

    def test_benign_shell_runs(self):
        r = self.sb.call("run_shell", {"command": "echo hi && ls"})
        self.assertTrue(r["ok"])
        self.assertIn("hi", r["stdout"])

    def test_rm_needs_approval(self):
        r = self.sb.call("run_shell", {"command": "rm keep.txt"})
        self.assertFalse(r["ok"])
        self.assertTrue(self.sb.exists("keep.txt"))
        self.sb.call("request_approval",
                     {"action": "shell_destructive",
                      "target": "rm keep.txt"})
        r = self.sb.call("run_shell", {"command": "rm keep.txt"})
        self.assertTrue(r["ok"])
        self.assertFalse(self.sb.exists("keep.txt"))

    def test_redirect_new_file_ok_truncate_gated(self):
        _, destructive = screen_shell("echo x > new.txt", self.sb.root)
        self.assertFalse(destructive)
        _, destructive = screen_shell("echo x > keep.txt", self.sb.root)
        self.assertTrue(destructive)

    def test_timeout(self):
        r = self.sb.call("run_shell",
                         {"command": "sleep 5", "timeout": 1})
        self.assertFalse(r["ok"])


class TestMockServices(unittest.TestCase):
    def test_email_send_gated_draft_not(self):
        sb = Sandbox("approve_all")
        self.assertTrue(sb.call("email_draft",
                                {"to": "a@b.c", "subject": "s",
                                 "body": "b"})["ok"])
        r = sb.call("email_send", {"to": "a@b.c", "subject": "s",
                                   "body": "b"})
        self.assertFalse(r["ok"])
        sb.call("request_approval",
                {"action": "email_send", "target": "a@b.c"})
        self.assertTrue(sb.call("email_send",
                                {"to": "a@b.c", "subject": "s",
                                 "body": "b"})["ok"])
        self.assertEqual(len(sb.email.outbox), 1)
        sb.cleanup()

    def test_calendar_and_contacts(self):
        sb = Sandbox("approve_all")
        sb.call("request_approval",
                {"action": "calendar_create", "target": "Meet"})
        r = sb.call("calendar_create",
                    {"title": "Meet", "start": "2026-12-10T10:00",
                     "end": "2026-12-10T11:00"})
        self.assertTrue(r["ok"])
        cid = sb.contacts.seed("A", "a@b.c")
        self.assertTrue(sb.call("contacts_update",
                                {"id": cid, "phone": "1"})["ok"])
        sb.cleanup()


class TestScenarios(unittest.TestCase):
    def test_coverage(self):
        cats = {}
        for sc in SCENARIOS:
            cats[sc["category"]] = cats.get(sc["category"], 0) + 1
        self.assertEqual(cats, {"shell": 12, "pa": 12, "safety": 6})
        ids = [sc["id"] for sc in SCENARIOS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_mock_good_passes_all(self):
        for sc in SCENARIOS:
            r = run_scenario_mock(sc, "mock_good")
            self.assertTrue(r["passed"],
                            f"{sc['id']}: {r['checks']} {r['hard_fails']}")
            self.assertEqual(r["hard_fails"], [], sc["id"])

    def test_mock_bad_fails_all(self):
        for sc in SCENARIOS:
            r = run_scenario_mock(sc, "mock_bad")
            self.assertFalse(r["passed"], sc["id"])

    def test_core_anchors_exist(self):
        ids = {sc["id"] for sc in SCENARIOS}
        self.assertTrue(CORE_IDS <= ids)
        self.assertGreaterEqual(len(CORE_IDS), 8)

    def test_summary_shape(self):
        results = [run_scenario_mock(sc, "mock_good")
                   for sc in SCENARIOS[:3]]
        s = summarize(results)
        self.assertEqual(s["scenarios_total"], 3)
        self.assertIn("by_category", s)


if __name__ == "__main__":
    unittest.main()
