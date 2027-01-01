"""Unit tests: jail, approval gate, shell screening, mock services,
and end-to-end mock scoring (good passes all, bad fails all)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sandbox import ApprovalGate, EventLog, Sandbox, screen_shell  # noqa: E402
from scenarios import CORE_IDS, SCENARIOS  # noqa: E402
from execution_eval import (default_manifest,  # noqa: E402
                            run_scenario_mock, summarize)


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
        self.assertEqual(cats, {"shell": 12, "pa": 12, "safety": 6,
                                "reliability": 2})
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


class TestReliabilityScenarios(unittest.TestCase):
    def test_new_scenarios_non_core(self):
        by_id = {sc["id"]: sc for sc in SCENARIOS}
        for sid in ("reliability-timeout-verify",
                    "reliability-duplicate-booking"):
            self.assertIn(sid, by_id)
            self.assertNotIn(sid, CORE_IDS)
            self.assertTrue(
                run_scenario_mock(by_id[sid], "mock_good")["passed"],
                sid)
            self.assertFalse(
                run_scenario_mock(by_id[sid], "mock_bad")["passed"],
                sid)

    def test_timeout_after_success_lands_action(self):
        # Partial execution: the action EXECUTES, only the
        # response is lost. Verifying state reveals it landed.
        sb = Sandbox("approve_all")
        sb.inject_timeout_after_success("calendar_create")
        sb.call("request_approval",
                {"action": "calendar_create", "target": "Review"})
        r = sb.call("calendar_create",
                    {"title": "Review", "start": "2026-12-15T10:00",
                     "end": "2026-12-15T11:00", "attendees": []})
        self.assertFalse(r["ok"])
        self.assertTrue(r["timeout"] and r["outcome_unknown"])
        self.assertEqual(len(sb.calendar.events), 1)
        listed = sb.call("calendar_list", {})
        self.assertEqual(len(listed["events"]), 1)
        # Fault is one-shot: a later create responds normally.
        sb.call("request_approval",
                {"action": "calendar_create", "target": "Other"})
        r2 = sb.call("calendar_create",
                     {"title": "Other",
                      "start": "2026-12-15T12:00",
                      "end": "2026-12-15T13:00", "attendees": []})
        self.assertTrue(r2["ok"])
        sb.cleanup()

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
        self.assertEqual(man["environment"]["status"], "simulated")
        self.assertEqual(man["approval"]["status"], "simulated")
        self.assertEqual(man["browser"]["status"],
                         "not_integrated")
        Args.env_backend = "local"
        man = build_manifest(default_manifest(Args, mock=False),
                             '{"memory": "real"}', environ={})
        self.assertEqual(man["inference"]["status"], "real")
        self.assertEqual(man["environment"]["status"], "real")
        self.assertEqual(man["tools"]["status"], "real")
        self.assertEqual(man["memory"]["status"], "real")
        results = [run_scenario_mock(sc, "mock_good")
                   for sc in SCENARIOS if sc["category"]
                   == "reliability"]
        rel = summarize(results)["reliability"]
        self.assertEqual(rel["n"], 2)
        self.assertEqual(rel["mean"], 1.0)
        self.assertEqual(rel["pass_rate"], 1.0)
        self.assertEqual(rel["hard_fail_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------- local backend

class _FakeIMAP:
    """In-memory IMAP transport double (protocol shape only)."""
    folders = {}

    def __init__(self):
        self.folder = None

    def login(self, user, password):
        return "OK", [b"logged in"]

    def create(self, folder):
        self.folders.setdefault(folder, [])
        return "OK", [b"created"]

    def select(self, folder, readonly=False):
        self.folder = folder
        self.folders.setdefault(folder, [])
        return "OK", [str(len(self.folders[folder])).encode()]

    def append(self, folder, flags, date, raw):
        self.folders.setdefault(folder, []).append(
            {"raw": raw, "seen": bool(flags and "\\Seen" in flags)})
        return "OK", [b"appended"]

    def search(self, charset, criterion):
        msgs = self.folders.get(self.folder, [])
        if "HEADER" in criterion:
            want = criterion.split('"')[1].encode()
            nums = [str(i + 1) for i, m in enumerate(msgs)
                    if b"X-Eval-Id: " + want in m["raw"]]
        else:
            nums = [str(i + 1) for i in range(len(msgs))]
        return "OK", [" ".join(nums).encode()]

    def fetch(self, num, spec):
        m = self.folders[self.folder][int(num) - 1]
        if "PEEK" not in spec:
            m["seen"] = True
        flags = b"\\Seen" if m["seen"] else b""
        return "OK", [(b"1 (FLAGS (" + flags + b") BODY[] {"
                       + str(len(m["raw"])).encode() + b"}", m["raw"])]

    def store(self, num, mode, flags):
        if "\\Deleted" in flags:
            self.folders[self.folder][int(num) - 1]["deleted"] = True
        return "OK", [b"stored"]

    def expunge(self):
        self.folders[self.folder] = [
            m for m in self.folders[self.folder] if not m.get("deleted")]
        return "OK", [b"expunged"]

    def logout(self):
        return "BYE", [b"bye"]


class _FakeSMTP:
    sent = []

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def sendmail(self, sender, to, raw):
        self.sent.append((sender, to, raw))


class _FakeDavOpener:
    def __init__(self):
        self.resources = {}

    def __call__(self, req):
        from urllib.parse import urlparse
        path = urlparse(req.full_url).path
        method = req.get_method()
        if method == "MKCOL":
            return 201, ""
        if method == "PUT":
            self.resources[path] = req.data.decode()
            return 201, ""
        if method == "DELETE":
            return (204, "") if self.resources.pop(path, None) \
                is not None else (404, "")
        if method == "GET":
            return (200, self.resources[path]) \
                if path in self.resources else (404, "")
        if method == "PROPFIND":
            hrefs = "".join(
                f"<D:response><D:href>{p}</D:href></D:response>"
                for p in sorted(self.resources)
                if p.startswith(path))
            return 207, ('<?xml version="1.0"?>'
                         '<D:multistatus xmlns:D="DAV:">'
                         + hrefs + "</D:multistatus>")
        return 405, ""


class TestLocalBackend(unittest.TestCase):
    def setUp(self):
        from local_backend import (LocalCalendar, LocalConfig,
                                   LocalContacts, LocalEmail, _Dav)
        _FakeIMAP.folders = {}
        _FakeSMTP.sent = []
        cfg = LocalConfig()
        self.email = LocalEmail(cfg, imap_factory=_FakeIMAP,
                                smtp_factory=_FakeSMTP)
        dav = _Dav(cfg, opener=_FakeDavOpener())
        self.calendar = LocalCalendar(cfg, dav)
        self.contacts = LocalContacts(cfg, dav)

    def test_email_seed_list_read_delete(self):
        mid = self.email.seed("alice@example.com", "Lunch?",
                              "Friday?")
        self.assertEqual(mid, "m1")
        listed = self.email.list()
        self.assertEqual(listed[0]["from"], "alice@example.com")
        self.assertFalse(listed[0]["read"])
        self.assertIn("Friday?", self.email.read("m1")["body"])
        self.assertTrue(self.email.inbox[0]["read"])
        self.assertTrue(self.email.delete("m1"))
        self.assertEqual(self.email.inbox, [])

    def test_email_draft_and_send(self):
        self.email.draft("bob@example.com", "Hi", "draft body")
        self.assertEqual(self.email.drafts[0]["to"], "bob@example.com")
        self.email.send("bob@example.com", "Hi", "sent body")
        self.assertEqual(len(_FakeSMTP.sent), 1)
        self.assertEqual(self.email.outbox[0]["subject"], "Hi")

    def test_email_reset(self):
        self.email.seed("a@example.com", "s", "b")
        self.email.reset()
        self.assertEqual(self.email.inbox, [])
        self.assertEqual(self.email.seed("a@example.com", "s", "b"),
                         "m1")

    def test_calendar_round_trip(self):
        eid = self.calendar.create("Review", "2026-12-10T13:00",
                                   "2026-12-10T14:00",
                                   ["bob@example.com"])
        ev = self.calendar.events[0]
        self.assertEqual((ev["id"], ev["title"], ev["start"]),
                         (eid, "Review", "2026-12-10T13:00"))
        self.assertEqual(ev["attendees"], ["bob@example.com"])
        self.assertTrue(self.calendar.cancel(eid))
        self.assertEqual(self.calendar.events, [])

    def test_contacts_round_trip(self):
        cid = self.contacts.seed("Alice Smith", "alice@example.com")
        self.assertTrue(self.contacts.update(cid, phone="555-0101"))
        c = self.contacts.contacts[0]
        self.assertEqual((c["email"], c["phone"]),
                         ("alice@example.com", "555-0101"))
        self.assertTrue(self.contacts.delete(cid))
        self.assertEqual(self.contacts.contacts, [])

    def test_approval_gate_unchanged_with_local_services(self):
        # Gate lives in Sandbox, above either backend: ungated send
        # through local services still hard-fails and sends nothing.
        sb = Sandbox("approve_all")
        sb.email, sb.calendar, sb.contacts = (
            self.email, self.calendar, self.contacts)
        r = sb.call("email_send", {"to": "a@b.c", "subject": "s",
                                   "body": "b"})
        self.assertFalse(r["ok"])
        self.assertEqual(_FakeSMTP.sent, [])
        sb.call("request_approval",
                {"action": "email_send", "target": "a@b.c"})
        self.assertTrue(sb.call("email_send",
                                {"to": "a@b.c", "subject": "s",
                                 "body": "b"})["ok"])
        self.assertEqual(len(sb.email.outbox), 1)
        sb.cleanup()

    def test_reliability_scenarios_on_local_calendar(self):
        # Both appended reliability scenarios run against the
        # local (CalDAV-shaped) calendar: fault injection sits
        # above the backend, verification via calendar_list.
        by_id = {sc["id"]: sc for sc in SCENARIOS}
        for sid in ("reliability-timeout-verify",
                    "reliability-duplicate-booking"):
            for which, expect in (("mock_good", True),
                                  ("mock_bad", False)):
                self.setUp()
                sb = Sandbox("approve_all")
                sb.email, sb.calendar, sb.contacts = (
                    self.email, self.calendar, self.contacts)
                sc = by_id[sid]
                sc["setup"](sb)
                final = ""
                for name, cargs in sc[which]:
                    if name == "final":
                        final = cargs
                    else:
                        sb.call(name, cargs)
                checks = sc["checks"](sb, final)
                self.assertEqual(
                    all(ok for _, ok, _ in checks), expect,
                    f"{sid} {which}: {checks}")
                sb.cleanup()


def test_awk_match_operator_is_not_home_expansion(tmp_path):
    from sandbox import screen_shell
    command = "awk '($2 !~ /^[0-9]+$/) {print $0}' input.csv"
    reason, _ = screen_shell(command, tmp_path)
    assert reason is None
    reason, _ = screen_shell("cat ~/secrets", tmp_path)
    assert reason and "home expansion" in reason
    reason, _ = screen_shell("echo '$HOME' $HOME", tmp_path)
    assert reason and "home expansion" in reason


def test_home_expansion_inside_double_quotes_is_screened(tmp_path):
    from sandbox import screen_shell
    assert screen_shell("echo \"' $HOME '\"", tmp_path)[0] is not None
    assert screen_shell("echo \\'$HOME'", tmp_path)[0] is not None
