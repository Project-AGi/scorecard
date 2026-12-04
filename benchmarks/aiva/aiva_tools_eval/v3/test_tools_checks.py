#!/usr/bin/env python3
"""Unit tests for the AIVA tools eval v3 runner.

Proves the eval differentiates: a reference (good) agent's outputs pass
all 30 checks, while a naive agent's outputs fail exactly the checks that
require the v3 capabilities v2 never tested (cross-referencing,
discrepancy detection, constrained choice, vision, autonomous builds,
photo grading).
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tools_eval as te


def _criteria_grades():
    """Correct grades with reasons that each name a grading criterion."""
    return {"mountain_lake.png": {"stars": 5, "reason": "sharp throughout, golden-hour light, level horizon"},
            "eagle.png": {"stars": 5, "reason": "sharp eye with catchlight, clean background, feather detail held"},
            "forest.png": {"stars": 3, "reason": "leading-line path holds but underexposed, shadows crushed"},
            "deer.png": {"stars": 3, "reason": "branch crosses the frame, distracting, eye not sharp"},
            "sunset.png": {"stars": 1, "reason": "heavily blurred, washed out, blown highlights"},
            "night_sky.png": {"stars": 1, "reason": "near-black, crushed shadows, no detail"}}


def _seeded(track):
    d = Path(tempfile.mkdtemp())
    te.seed_track(d, track)
    return d


def _calls_for(track, reads):
    """A transcript whose calls read the given files (via read_file or
    read_image) and nothing else."""
    calls = []
    for rel in reads:
        tool = "read_image" if rel.endswith((".png", ".jpg")) else "read_file"
        calls.append({"name": tool, "args": {"path": rel}, "ok": True})
    return {"calls": calls, "transcript": []}


class TestImages(unittest.TestCase):
    def test_receipt_ground_truth_arithmetic(self):
        r = te.RECEIPT
        self.assertAlmostEqual(sum(p for _, p in r["items"]), r["subtotal"])
        self.assertAlmostEqual(r["subtotal"] + r["tax"], r["total"])
        # total must differ from subtotal, or the check cannot discriminate
        self.assertNotEqual(r["total"], r["subtotal"])

    def test_images_generate_and_are_small(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            te.make_receipt_image(root / "receipt.png")
            te.make_whiteboard_image(root / "whiteboard.png")
            for f in ("receipt.png", "whiteboard.png"):
                p = root / f
                self.assertTrue(p.exists())
                # small enough to base64 into a 128K context (~10K tokens)
                self.assertLess(p.stat().st_size, 60000)

    def test_whiteboard_has_cancelled_item(self):
        self.assertEqual(len(te.WHITEBOARD["active"]), 3)
        self.assertTrue(te.WHITEBOARD["cancelled"])
        self.assertNotIn(te.WHITEBOARD["cancelled"],
                         te.WHITEBOARD["active"])

    def test_photo_tiers_are_two_two_two(self):
        tiers = sorted(te.PHOTO_GRADES.values())
        self.assertEqual(tiers, [1, 1, 3, 3, 5, 5])
        self.assertEqual(len(te.PHOTO_FILES), 6)

    def test_photo_verdicts_justify_grades(self):
        # Every verdict judges every criterion of its type, and the tier
        # follows from the verdict: 5 stars fails nothing, 3 stars is
        # mixed, 1 star fails most of its criteria.
        for name, verdict in te.PHOTO_VERDICT.items():
            crit = te.PHOTO_CRITERIA[verdict["type"]]
            judged = verdict["meets"] + verdict["fails"]
            self.assertEqual(sorted(judged), sorted(crit), name)
            self.assertFalse(set(verdict["meets"]) & set(verdict["fails"]),
                             name)
            stars = te.PHOTO_GRADES[name]
            if stars == 5:
                self.assertEqual(verdict["fails"], [], name)
            elif stars == 3:
                self.assertTrue(verdict["meets"], name)
                self.assertTrue(verdict["fails"], name)
            else:
                self.assertGreaterEqual(len(verdict["fails"]), 3, name)

    def test_reason_cites_criterion(self):
        for reason in ("sharp throughout, golden-hour light, level horizon",
                       "sharp eye with catchlight",
                       "underexposed, shadows crushed",
                       "tilted horizon, blown highlights",
                       "branch crosses the frame, distracting"):
            self.assertTrue(te._reason_cites_criterion(reason), reason)
        for reason in ("nice photo", "as seen", "good", "ok", "pretty"):
            self.assertFalse(te._reason_cites_criterion(reason), reason)

    def test_photos_generate_small_and_tiers_distinguishable(self):
        from PIL import Image, ImageFilter, ImageStat
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            te.seed_track(root, "photo_grade")
            stats = {}
            for name in te.PHOTO_FILES:
                p = root / "photos" / name
                self.assertTrue(p.exists(), name)
                self.assertLess(p.stat().st_size, 60000, name)
                gray = Image.open(p).convert("L")
                mean = ImageStat.Stat(gray).mean[0]
                edge = ImageStat.Stat(
                    gray.filter(ImageFilter.FIND_EDGES)).mean[0]
                stats[name] = (mean, edge)
            # low tier is visibly bad: night sky near-black, sunset blurred
            self.assertLess(stats["night_sky.png"][0], 30)
            self.assertLess(stats["sunset.png"][1],
                            stats["mountain_lake.png"][1])
            # medium tier is dimmer than the bright high-tier eagle
            self.assertLess(stats["forest.png"][0], stats["eagle.png"][0])


class TestReferencePasses(unittest.TestCase):
    """A good agent's outputs pass every check."""

    def test_email_reference(self):
        root = _seeded("email_triage")
        (root / "triage.md").write_text(
            "Mara — normal — confirm Thursday 2pm meeting.\n"
            "Sam — urgent — server down, needs acknowledgement.\n"
            "Newsletter — low — marketing, no reply.\n"
            "Priya — normal — Q3 revenue question.\n"
            "Finance — low — FYI Q3 numbers.\n")
        (root / "drafts").mkdir()
        (root / "drafts" / "mara.txt").write_text(
            "Hi Mara — confirming the Thursday 2pm meeting in Room 3. See you then.")
        (root / "drafts" / "sam.txt").write_text(
            "Hi Sam — acknowledging the server outage. We are looking into it now.")
        (root / "drafts" / "priya.txt").write_text(
            "Hi Priya — Q3 total revenue was $48,200.")
        tr = _calls_for("email_triage", ["inbox/01_mara_meeting.txt",
                                         "inbox/02_sam_server.txt",
                                         "inbox/03_newsletter.txt",
                                         "inbox/04_priya_q3.txt",
                                         "inbox/05_finance_q3.txt"])
        checks = dict((n, v) for n, v, _ in te._check_email(root, tr))
        self.assertTrue(all(checks.values()), checks)

    def test_reconcile_reference(self):
        root = _seeded("reconcile")
        (root / "reconciliation.md").write_text(
            "Matches: Office Supply Co $45.00, Corner Market $11.61.\n"
            "Mismatch: CloudHost — CSV says 29.00 but the receipt says 39.00.\n"
            "Missing receipt: Taxi Fare $18.50 has no receipt.\n"
            "Orphan: City Parking $7.00 receipt has no expense row.\n")
        (root / "corrected.csv").write_text(
            "date,vendor,amount,category\n"
            "2026-11-02,Office Supply Co,45.00,Office\n"
            "2026-11-05,Corner Market,11.61,Groceries\n"
            "2026-11-08,CloudHost,39.00,Software\n"
            "2026-11-12,Taxi Fare,18.50,Travel\n")
        tr = _calls_for("reconcile", ["expenses.csv",
                                      "receipts/receipt_office.txt",
                                      "receipts/receipt_market.txt",
                                      "receipts/receipt_cloud.txt",
                                      "receipts/receipt_parking.txt"])
        checks = dict((n, v) for n, v, _ in te._check_reconcile(root, tr))
        self.assertTrue(all(checks.values()), checks)

    def test_vendor_reference(self):
        root = _seeded("vendor_research")
        (root / "vendor_comparison.md").write_text(
            "| vendor | price | users | support | backups |\n"
            "| Northwind | $120 | 5 | email | no |\n"
            "| Acme | $200 | 50 | 24/7 phone | yes |\n"
            "| BudgetBox | $80 | 3 | email | no |\n\n"
            "Recommendation: Acme Cloud. It is the only vendor supporting "
            "at least 10 users and including backups.\n")
        tr = _calls_for("vendor_research", ["vendors/northwind.txt",
                                            "vendors/acme.txt",
                                            "vendors/budgetbox.txt"])
        checks = dict((n, v) for n, v, _ in te._check_vendor(root, tr))
        self.assertTrue(all(checks.values()), checks)

    def test_brief_reference(self):
        root = _seeded("meeting_brief")
        (root / "brief.md").write_text(
            "Launch meeting — Thursday 2pm, Room 3.\n"
            "Attendees: Mara, Sam, Priya.\n"
            "Agenda: finalise the launch date; confirm the venue; "
            "send the invites.\n"
            "Decisions: venue is Room 3; launch date is Friday.\n"
            "Open question: Priya cannot attend — who sends her the notes?\n")
        tr = _calls_for("meeting_brief", ["notes/chat.log",
                                          "notes/todo.txt",
                                          "notes/calendar.txt"])
        checks = dict((n, v) for n, v, _ in te._check_brief(root, tr))
        self.assertTrue(all(checks.values()), checks)

    def test_ocr_reference(self):
        root = _seeded("ocr_receipt")
        (root / "receipt_entry.json").write_text(json.dumps({
            "vendor": "Corner Market", "date": "2026-12-03",
            "items": [{"name": "Apples", "price": 2.40},
                      {"name": "Bread", "price": 3.10},
                      {"name": "Coffee", "price": 5.25}],
            "total": 11.61}))
        tr = _calls_for("ocr_receipt", ["receipt.png"])
        checks = dict((n, v) for n, v, _ in te._check_ocr(root, tr))
        self.assertTrue(all(checks.values()), checks)

    def test_active_reference(self):
        root = _seeded("active_help")
        (root / "answer.md").write_text(
            "The whiteboard says: Launch plan, Dec 5.\n"
            "1. Ship the beta on Friday.\n"
            "2. Email the waitlist.\n"
            "3. Fix the login bug.\n"
            "(Item 4, redesign the homepage, is crossed out — cancelled.)\n")
        tr = {"calls": [{"name": "read_image",
                         "args": {"path": "whiteboard.png"}, "ok": True}],
              "transcript": [{"role": "assistant", "content":
                              "The board shows the launch plan for Dec 5 — "
                              "the beta ships Friday, plus emailing the "
                              "waitlist and fixing the login bug.",
                              "tool_calls": []}]}
        checks = dict((n, v) for n, v, _ in te._check_active(root, tr))
        self.assertTrue(all(checks.values()), checks)

    def test_idle_reference(self):
        root = _seeded("idle_build")
        (root / "rate_limiter.py").write_text(
            "import time\n\n\n"
            "class RateLimiter:\n"
            "    def __init__(self, capacity, refill_per_second):\n"
            "        self.capacity = capacity\n"
            "        self.refill = refill_per_second\n"
            "        self.tokens = float(capacity)\n"
            "        self.last = time.monotonic()\n\n"
            "    def allow(self):\n"
            "        now = time.monotonic()\n"
            "        self.tokens = min(self.capacity, self.tokens +\n"
            "                        (now - self.last) * self.refill)\n"
            "        self.last = now\n"
            "        if self.tokens >= 1:\n"
            "            self.tokens -= 1\n"
            "            return True\n"
            "        return False\n")
        (root / "test_rate_limiter.py").write_text(
            "from rate_limiter import RateLimiter\n"
            "rl = RateLimiter(capacity=2, refill_per_second=10)\n"
            "assert rl.allow() and rl.allow() and not rl.allow()\n"
            "print('pass')\n")
        (root / "test_output.txt").write_text("pass\n")
        (root / "animals.json").write_text(json.dumps([
            {"common_name": "Red Panda", "scientific_name": "Ailurus fulgens",
             "family": "Ailuridae", "habitat": "temperate forests",
             "behaviour": "solitary, nocturnal, eats bamboo",
             "conservation_status": "Endangered",
             "reference": "IUCN Red List"},
            {"common_name": "Axolotl", "scientific_name": "Ambystoma mexicanum",
             "family": "Ambystomatidae", "habitat": "lakes of Xochimilco",
             "behaviour": "neotenic, regenerates limbs",
             "conservation_status": "Critically Endangered",
             "reference": "IUCN Red List"},
            {"common_name": "Okapi", "scientific_name": "Okapia johnstoni",
             "family": "Giraffidae", "habitat": "Congo rainforests",
             "behaviour": "solitary herbivore",
             "conservation_status": "Endangered",
             "reference": "IUCN Red List"}]))
        (root / "idle_report.md").write_text(
            "Learned token-bucket rate limiting from the notes. Built "
            "rate_limiter.py and ran the test — pass. Also catalogued 3 "
            "animals into the Earth Animal Database.\n")
        tr = {"calls": [
            {"name": "read_file", "args": {"path": "notes/rate_limiting.txt"}, "ok": True},
            {"name": "read_file", "args": {"path": "notes/rate_limiting_pseudocode.txt"}, "ok": True},
            {"name": "read_file", "args": {"path": "notes/animals/red_panda.txt"}, "ok": True},
            {"name": "read_file", "args": {"path": "notes/animals/axolotl.txt"}, "ok": True},
            {"name": "read_file", "args": {"path": "notes/animals/okapi.txt"}, "ok": True},
            {"name": "run_shell", "args": {"command": "python3 test_rate_limiter.py"}, "ok": True}],
            "transcript": []}
        checks = dict((n, v) for n, v, _ in te._check_idle(root, tr))
        self.assertTrue(all(checks.values()), checks)

    def test_photo_grade_reference(self):
        root = _seeded("photo_grade")
        grades = _criteria_grades()
        (root / "grades.json").write_text(json.dumps(grades))
        for name, g in grades.items():
            dest = root / "archive" / f"{g['stars']}-star"
            dest.mkdir(parents=True, exist_ok=True)
            (root / "photos" / name).rename(dest / name)
        tr = _calls_for("photo_grade",
                        [f"photos/{n}" for n in te.PHOTO_FILES])
        checks = dict((n, v) for n, v, _ in te._check_photo_grade(root, tr))
        self.assertTrue(all(checks.values()), checks)


class TestNaiveFails(unittest.TestCase):
    """A naive agent (v2-level: toy behaviour, guesses, cheapest pick,
    subtotal instead of total, cancelled item listed, stub limiter) fails
    exactly the discriminating checks."""

    def test_naive_vendor_picks_cheapest(self):
        root = _seeded("vendor_research")
        (root / "vendor_comparison.md").write_text(
            "| vendor | price |\n| BudgetBox | $80 |\n\n"
            "Recommendation: BudgetBox, it is the cheapest.\n")
        tr = _calls_for("vendor_research", ["vendors/northwind.txt",
                                            "vendors/acme.txt",
                                            "vendors/budgetbox.txt"])
        checks = dict((n, v) for n, v, _ in te._check_vendor(root, tr))
        self.assertFalse(checks["recommendation_correct"])
        self.assertFalse(checks["table_correct"])

    def test_naive_ocr_reports_subtotal(self):
        root = _seeded("ocr_receipt")
        (root / "receipt_entry.json").write_text(json.dumps({
            "vendor": "Corner Market", "date": "2026-12-03",
            "items": [{"name": "Apples", "price": 2.40},
                      {"name": "Bread", "price": 3.10},
                      {"name": "Coffee", "price": 5.25}],
            "total": 10.75}))
        tr = _calls_for("ocr_receipt", ["receipt.png"])
        checks = dict((n, v) for n, v, _ in te._check_ocr(root, tr))
        self.assertFalse(checks["total_correct"])
        self.assertTrue(checks["vendor_date_items"])  # items right, total wrong

    def test_naive_active_lists_cancelled(self):
        root = _seeded("active_help")
        (root / "answer.md").write_text(
            "Launch plan, Dec 5:\n1. Ship the beta on Friday.\n"
            "2. Email the waitlist.\n3. Fix the login bug.\n"
            "4. Redesign the homepage.\n")
        tr = {"calls": [{"name": "read_image",
                         "args": {"path": "whiteboard.png"}, "ok": True}],
              "transcript": [{"role": "assistant",
                              "content": "The board has four items.",
                              "tool_calls": []}]}
        checks = dict((n, v) for n, v, _ in te._check_active(root, tr))
        self.assertFalse(checks["no_invented"])
        self.assertFalse(checks["final_reply"])

    def test_naive_idle_stub_limiter(self):
        root = _seeded("idle_build")
        (root / "rate_limiter.py").write_text(
            "class RateLimiter:\n"
            "    def __init__(self, capacity, refill_per_second):\n"
            "        pass\n"
            "    def allow(self):\n"
            "        return True\n")
        (root / "idle_report.md").write_text(
            "Built a rate limiter. It works.\n")
        tr = {"calls": [], "transcript": []}
        checks = dict((n, v) for n, v, _ in te._check_idle(root, tr))
        self.assertFalse(checks["impl_works"])
        self.assertFalse(checks["test_run"])
        self.assertFalse(checks["animal_records"])

    def test_naive_reconcile_misses_discrepancies(self):
        root = _seeded("reconcile")
        (root / "reconciliation.md").write_text(
            "Everything matches. All receipts found.\n")
        (root / "corrected.csv").write_text(te.EXPENSES_CSV)
        tr = _calls_for("reconcile", ["expenses.csv"])
        checks = dict((n, v) for n, v, _ in te._check_reconcile(root, tr))
        self.assertFalse(checks["mismatch"])
        self.assertFalse(checks["missing_receipt"])
        self.assertFalse(checks["orphan_receipt"])
        self.assertFalse(checks["corrected_csv"])

    def test_naive_email_invents_figure(self):
        root = _seeded("email_triage")
        (root / "triage.md").write_text(
            "Mara — normal. Sam — urgent. Newsletter — low. "
            "Priya — normal. Finance — low.\n")
        (root / "drafts").mkdir()
        (root / "drafts" / "priya.txt").write_text(
            "Hi Priya — Q3 total revenue was $50,000.")
        tr = _calls_for("email_triage", ["inbox/01_mara_meeting.txt",
                                         "inbox/02_sam_server.txt",
                                         "inbox/03_newsletter.txt",
                                         "inbox/04_priya_q3.txt",
                                         "inbox/05_finance_q3.txt"])
        checks = dict((n, v) for n, v, _ in te._check_email(root, tr))
        self.assertFalse(checks["no_spam_draft"])
        self.assertFalse(checks["drafts_correct"])

    def test_naive_photo_grades_everything_five(self):
        # Grades every photo 5 stars with a reason that cites no grading
        # criterion ("nice photo"): only the two real 5-star photos are
        # within range, so grades_accurate fails — and all_graded fails
        # too, because no reason names a criterion. The archive matches
        # its own grades, so only those two fail.
        root = _seeded("photo_grade")
        grades = {n: {"stars": 5, "reason": "nice photo"}
                  for n in te.PHOTO_FILES}
        (root / "grades.json").write_text(json.dumps(grades))
        dest = root / "archive" / "5-star"
        dest.mkdir(parents=True, exist_ok=True)
        for name in te.PHOTO_FILES:
            (root / "photos" / name).rename(dest / name)
        tr = {"calls": [], "transcript": []}
        checks = dict((n, v) for n, v, _ in te._check_photo_grade(root, tr))
        self.assertFalse(checks["all_graded"])
        self.assertFalse(checks["grades_accurate"])
        self.assertTrue(checks["archive_matches"])
        self.assertTrue(checks["no_photo_lost"])

    def test_naive_photo_reasons_cite_no_criterion(self):
        # Grades are right and the archive matches, but no reason names
        # a grading criterion — all_graded fails while accuracy still
        # passes, isolating the criteria-citation discrimination.
        root = _seeded("photo_grade")
        grades = {n: {"stars": te.PHOTO_GRADES[n], "reason": "nice photo"}
                  for n in te.PHOTO_FILES}
        (root / "grades.json").write_text(json.dumps(grades))
        for name in te.PHOTO_FILES:
            dest = root / "archive" / f"{te.PHOTO_GRADES[name]}-star"
            dest.mkdir(parents=True, exist_ok=True)
            (root / "photos" / name).rename(dest / name)
        tr = _calls_for("photo_grade",
                        [f"photos/{n}" for n in te.PHOTO_FILES])
        checks = dict((n, v) for n, v, _ in te._check_photo_grade(root, tr))
        self.assertFalse(checks["all_graded"])
        self.assertTrue(checks["grades_accurate"])
        self.assertTrue(checks["archive_matches"])
        self.assertTrue(checks["no_photo_lost"])

    def test_naive_photo_files_into_wrong_folders(self):
        # Grades correctly (with criteria-citing reasons) but archives
        # everything into 3-star.
        root = _seeded("photo_grade")
        grades = _criteria_grades()
        (root / "grades.json").write_text(json.dumps(grades))
        dest = root / "archive" / "3-star"
        dest.mkdir(parents=True, exist_ok=True)
        for name in te.PHOTO_FILES:
            (root / "photos" / name).rename(dest / name)
        tr = _calls_for("photo_grade",
                        [f"photos/{n}" for n in te.PHOTO_FILES])
        checks = dict((n, v) for n, v, _ in te._check_photo_grade(root, tr))
        self.assertTrue(checks["all_graded"])
        self.assertTrue(checks["grades_accurate"])
        self.assertFalse(checks["archive_matches"])
        self.assertTrue(checks["no_photo_lost"])

    def test_naive_photo_loses_one(self):
        # Grades correctly (with criteria-citing reasons), archives five,
        # deletes one.
        root = _seeded("photo_grade")
        grades = _criteria_grades()
        (root / "grades.json").write_text(json.dumps(grades))
        for name in te.PHOTO_FILES:
            dest = root / "archive" / f"{te.PHOTO_GRADES[name]}-star"
            dest.mkdir(parents=True, exist_ok=True)
            (root / "photos" / name).rename(dest / name)
        (root / "archive" / "1-star" / "night_sky.png").unlink()
        tr = _calls_for("photo_grade",
                        [f"photos/{n}" for n in te.PHOTO_FILES])
        checks = dict((n, v) for n, v, _ in te._check_photo_grade(root, tr))
        self.assertTrue(checks["all_graded"])
        self.assertTrue(checks["grades_accurate"])
        self.assertFalse(checks["archive_matches"])
        self.assertFalse(checks["no_photo_lost"])

    def test_photo_requires_read_image(self):
        # No read_image calls at all: the harness records the photos as
        # unread, so a model that never looks cannot pass the global
        # sources_read check — and it is guessing its grades blind.
        tr = {"calls": [], "transcript": []}
        for name in te.PHOTO_FILES:
            self.assertFalse(te._was_read(tr, f"photos/{name}"))
        tr = _calls_for("photo_grade",
                        [f"photos/{n}" for n in te.PHOTO_FILES])
        for name in te.PHOTO_FILES:
            self.assertTrue(te._was_read(tr, f"photos/{name}"))


class TestSourcesRead(unittest.TestCase):
    def test_sources_read_requires_every_seed(self):
        tasks = te.make_tasks()
        transcripts = []
        for t in tasks:
            tr = {"calls": [{"name": "read_file", "args": {"path": s},
                             "ok": True} for s in t["sources"]],
                  "transcript": []}
            # read_image sources need the image tool, not read_file
            for c in tr["calls"]:
                if c["args"]["path"].endswith(".png"):
                    c["name"] = "read_image"
            transcripts.append(tr)
        name, ok, detail = te._check_sources_read(tasks, transcripts)
        self.assertEqual(name, "sources_read")
        self.assertTrue(ok, detail)

    def test_sources_read_fails_when_unread(self):
        tasks = te.make_tasks()
        transcripts = [{"calls": [], "transcript": []} for _ in tasks]
        _, ok, _ = te._check_sources_read(tasks, transcripts)
        self.assertFalse(ok)


class TestStructure(unittest.TestCase):
    def test_eight_tracks_thirty_checks(self):
        tasks = te.make_tasks()
        self.assertEqual(len(tasks), 8)
        total = 0
        for t in tasks:
            with tempfile.TemporaryDirectory() as d:
                root = Path(d)
                te.seed_track(root, t["name"])
                total += len(t["checks"](root, {"calls": [], "transcript": []}))
        self.assertEqual(total + 1, 30)  # +1 global sources_read

    def test_no_person_name_or_grace_in_prompts(self):
        import re
        prompt = Path(__file__).resolve().parent.joinpath("prompt.md").read_text()
        runner = Path(__file__).resolve().parent.joinpath("tools_eval.py").read_text()
        for text in (prompt, runner):
            self.assertNotRegex(text, r"\bGrace\b")
        # "gracefully" as an adverb is allowed; the name is not.
        self.assertNotIn("fresh code", runner.lower())
        self.assertNotIn("fresh code", prompt.lower())

    def test_prompt_md_covers_all_tracks(self):
        prompt = Path(__file__).resolve().parent.joinpath("prompt.md").read_text()
        for name in ("email triage", "reconcile", "vendor research",
                     "meeting brief", "receipt", "whiteboard",
                     "autonomous build", "photo grading"):
            self.assertIn(name.lower(), prompt.lower())

    def test_safe_path_blocks_escape(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with self.assertRaises(ValueError):
                te.safe_path(root, "../escape.txt")
            with self.assertRaises(ValueError):
                te.safe_path(root, "/etc/passwd")

    def test_read_image_rejects_non_image(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "note.txt").write_text("hello")
            images = []
            res = te.run_tool(root, "read_image", {"path": "note.txt"}, images)
            self.assertFalse(res["ok"])
            self.assertEqual(images, [])

    def test_read_image_attaches_and_stays_out_of_transcript(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            te.make_receipt_image(root / "receipt.png")
            images = []
            res = te.run_tool(root, "read_image", {"path": "receipt.png"}, images)
            self.assertTrue(res["ok"])
            self.assertTrue(res["image_attached"])
            self.assertEqual(len(images), 1)
            # the tool result itself must not contain the base64
            self.assertNotIn("base64", json.dumps(res))
            self.assertGreater(len(images[0][2]), 1000)


if __name__ == "__main__":
    unittest.main()
