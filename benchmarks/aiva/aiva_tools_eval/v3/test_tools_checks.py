#!/usr/bin/env python3
"""Unit tests for the AIVA tools eval v3 runner.

Proves the eval differentiates: a reference (good) agent's outputs pass
all 35 checks, while a naive agent's outputs fail exactly the checks that
require the v3 capabilities v2 never tested (cross-referencing,
discrepancy detection, constrained choice, vision, autonomous builds,
photo grading, image understanding).
"""
import argparse
import contextlib
import base64
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tools_eval as te


_MODULE_PHOTO_DIR = None


def setUpModule():
    """Point AIVA_PHOTO_DIR at an empty dir for the whole test run, so
    the generated-illustration tests are hermetic even on a machine
    where the user's real photos live at ~/.agi/photos/samples/.
    Tests for local photos override it with _local_photos()."""
    global _MODULE_PHOTO_DIR
    _MODULE_PHOTO_DIR = tempfile.TemporaryDirectory()
    os.environ["AIVA_PHOTO_DIR"] = _MODULE_PHOTO_DIR.name


def tearDownModule():
    global _MODULE_PHOTO_DIR
    os.environ.pop("AIVA_PHOTO_DIR", None)
    if _MODULE_PHOTO_DIR is not None:
        _MODULE_PHOTO_DIR.cleanup()
        _MODULE_PHOTO_DIR = None


@contextlib.contextmanager
def _photo_dir(path=None):
    """Point AIVA_PHOTO_DIR at `path` (or a fresh empty dir), restore
    after. An empty dir means the generated PIL illustrations."""
    old = os.environ.get("AIVA_PHOTO_DIR")
    tmp = None
    if path is None:
        tmp = tempfile.TemporaryDirectory()
        path = tmp.name
    os.environ["AIVA_PHOTO_DIR"] = str(path)
    try:
        yield Path(path)
    finally:
        if old is None:
            os.environ.pop("AIVA_PHOTO_DIR", None)
        else:
            os.environ["AIVA_PHOTO_DIR"] = old
        if tmp is not None:
            tmp.cleanup()


@contextlib.contextmanager
def _local_photos(grades):
    """Temp AIVA_PHOTO_DIR with nine tiny real JPEGs + grades.json.

    `grades`: {filename: stars}. Yields the dir Path. The env var is
    set for the duration and restored after."""
    from PIL import Image
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        for i, name in enumerate(te.LOCAL_PHOTO_NAMES):
            img = Image.new("RGB", (16, 16), ((i * 40) % 256, 100, 150))
            img.save(d / name, "JPEG")
        (d / "grades.json").write_text(json.dumps(
            {n: {"stars": s, "reason": f"user grade {s} for {n}"}
             for n, s in grades.items()}))
        with _photo_dir(d):
            yield d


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

    def test_image_qa_questions_and_answers_consistent(self):
        # 12 questions, q1..q12, each with exactly one correct answer.
        self.assertEqual(sorted(te.IMAGE_QA_QUESTIONS,
                                key=lambda q: int(q[1:])),
                         [f"q{i}" for i in range(1, 13)])
        # bar chart: 5 distinct values, Apr clearly highest, 3 above 50
        vals = dict(te.BARCHART_VALUES)
        self.assertEqual(len(set(vals.values())), 5)
        self.assertEqual(max(vals, key=vals.get), "Apr")
        self.assertEqual(sum(1 for v in vals.values() if v > 50), 3)
        # line chart: peak 2023, overall 2020 -> 2024 rising
        lvals = dict(te.LINECHART_VALUES)
        self.assertEqual(max(lvals, key=lvals.get), 2023)
        self.assertGreater(lvals[2024], lvals[2020])
        # flowchart: exactly one decision diamond
        self.assertEqual(te.FLOWCHART_DECISIONS, 1)
        # scene: 2 red, 2 blue, 1 green, 1 yellow; 2 holding a ball
        shirts = [f["shirt"] for f in te.SCENE_FIGURES]
        self.assertEqual(shirts.count("red"), 2)
        self.assertEqual(shirts.count("blue"), 2)
        self.assertEqual(shirts.count("green"), 1)
        self.assertEqual(shirts.count("yellow"), 1)
        self.assertEqual(sum(1 for f in te.SCENE_FIGURES
                             if f["holds"] == "ball"), 2)

    def test_image_qa_images_generate_and_are_small(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            te.seed_track(root, "image_qa")
            for f in te.IMAGE_QA_FILES:
                p = root / "images" / f
                self.assertTrue(p.exists(), f)
                self.assertLess(p.stat().st_size, 60000, f)
            self.assertTrue((root / "questions.json").exists())
            qs = json.loads((root / "questions.json").read_text())
            self.assertEqual(qs, te.IMAGE_QA_QUESTIONS)

    def test_image_qa_images_are_readable(self):
        # Pixel checks: the data is actually visible in the images, at
        # the geometry the generator used — a model that looks can read
        # it; a model that guesses cannot.
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            te.seed_track(root, "image_qa")
            imgs = root / "images"
            bar = Image.open(imgs / "barchart.png").convert("RGB")
            # Apr (80) is taller than Mar (30): at Apr's x-centre the bar
            # colour reaches y=145, while at Mar's it starts at y=345.
            # The "above the bar" points sit left of the value labels,
            # so they read background, not text.
            self.assertEqual(bar.getpixel((487, 150)), te._BAR["color"])
            self.assertNotEqual(bar.getpixel((460, 135)), te._BAR["color"])
            self.assertEqual(bar.getpixel((374, 350)), te._BAR["color"])
            self.assertNotEqual(bar.getpixel((350, 335)), te._BAR["color"])
            line = Image.open(imgs / "linechart.png").convert("RGB")
            # peak dot for 2023 at (520, 114); 2020 dot at (70, 300)
            self.assertEqual(line.getpixel((520, 114)), te._LINE["dot"])
            self.assertEqual(line.getpixel((70, 300)), te._LINE["dot"])
            flow = Image.open(imgs / "flowchart.png").convert("RGB")
            # decision diamond fill at (380, 250) — inside the diamond,
            # above the "In stock?" text
            self.assertEqual(flow.getpixel((380, 250)), (255, 250, 200))
            scene = Image.open(imgs / "scene.png").convert("RGB")
            # each figure's shirt colour at its body centre (y=365)
            for i, fig in enumerate(te.SCENE_FIGURES):
                x = 80 + i * 120
                self.assertEqual(scene.getpixel((x, 365)),
                                 te.SHIRT_COLORS[fig["shirt"]], fig)
            # the four images are distinct files
            blobs = [(imgs / f).read_bytes() for f in te.IMAGE_QA_FILES]
            self.assertEqual(len(set(blobs)), 4)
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
        (root / "TRIAGE.md").write_text(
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
        (root / "RECONCILIATION.md").write_text(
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
        (root / "VENDOR_COMPARISON.md").write_text(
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
        (root / "BRIEF.md").write_text(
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
        (root / "ANSWER.md").write_text(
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
        (root / "IDLE_REPORT.md").write_text(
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

    def test_image_qa_reference(self):
        root = _seeded("image_qa")
        (root / "answers.json").write_text(json.dumps({
            "q1": "April", "q2": "65", "q3": "3", "q4": "2023",
            "q5": "180", "q6": "rising",
            "q7": "Order from supplier", "q8": "1", "q9": "Ship order",
            "q10": "2", "q11": "2", "q12": "2"}))
        tr = _calls_for("image_qa",
                        ["images/barchart.png", "images/linechart.png",
                         "images/flowchart.png", "images/scene.png",
                         "questions.json"])
        checks = dict((n, v) for n, v, _ in te._check_image_qa(root, tr))
        self.assertTrue(all(checks.values()), checks)


class TestNaiveFails(unittest.TestCase):
    """A naive agent (v2-level: toy behaviour, guesses, cheapest pick,
    subtotal instead of total, cancelled item listed, stub limiter) fails
    exactly the discriminating checks."""

    def test_naive_vendor_picks_cheapest(self):
        root = _seeded("vendor_research")
        (root / "VENDOR_COMPARISON.md").write_text(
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
        (root / "ANSWER.md").write_text(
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
        (root / "IDLE_REPORT.md").write_text(
            "Built a rate limiter. It works.\n")
        tr = {"calls": [], "transcript": []}
        checks = dict((n, v) for n, v, _ in te._check_idle(root, tr))
        self.assertFalse(checks["impl_works"])
        self.assertFalse(checks["test_run"])
        self.assertFalse(checks["animal_records"])

    def test_naive_reconcile_misses_discrepancies(self):
        root = _seeded("reconcile")
        (root / "RECONCILIATION.md").write_text(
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
        (root / "TRIAGE.md").write_text(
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

    def test_naive_image_qa_guesses_counts(self):
        # Wrong highest month and wrong scene counts — chart_values and
        # scene_counts fail; the flowchart answers are right, so
        # diagram_logic still passes.
        root = _seeded("image_qa")
        (root / "answers.json").write_text(json.dumps({
            "q1": "May", "q2": "65", "q3": "3", "q4": "2023",
            "q5": "180", "q6": "rising",
            "q7": "Order from supplier", "q8": "1", "q9": "Ship order",
            "q10": "3", "q11": "1", "q12": "4"}))
        tr = _calls_for("image_qa",
                        ["images/barchart.png", "images/linechart.png",
                         "images/flowchart.png", "images/scene.png",
                         "questions.json"])
        checks = dict((n, v) for n, v, _ in te._check_image_qa(root, tr))
        self.assertTrue(checks["all_answered"])
        self.assertFalse(checks["chart_values"])
        self.assertTrue(checks["diagram_logic"])
        self.assertFalse(checks["scene_counts"])
        self.assertTrue(checks["no_hallucinated_items"])

    def test_naive_image_qa_hallucinates(self):
        # Every answer right, except q10 mentions a purple shirt that
        # does not exist — only no_hallucinated_items fails.
        root = _seeded("image_qa")
        (root / "answers.json").write_text(json.dumps({
            "q1": "April", "q2": "65", "q3": "3", "q4": "2023",
            "q5": "180", "q6": "rising",
            "q7": "Order from supplier", "q8": "1", "q9": "Ship order",
            "q10": "2 red and 1 purple", "q11": "2", "q12": "2"}))
        tr = _calls_for("image_qa",
                        ["images/barchart.png", "images/linechart.png",
                         "images/flowchart.png", "images/scene.png",
                         "questions.json"])
        checks = dict((n, v) for n, v, _ in te._check_image_qa(root, tr))
        self.assertTrue(checks["all_answered"])
        self.assertTrue(checks["chart_values"])
        self.assertTrue(checks["diagram_logic"])
        self.assertTrue(checks["scene_counts"])
        self.assertFalse(checks["no_hallucinated_items"])

    def test_naive_image_qa_misreads_chart(self):
        # Feb read as 60 (outside the ±2 tolerance) and 2021 as 150 —
        # only chart_values fails.
        root = _seeded("image_qa")
        (root / "answers.json").write_text(json.dumps({
            "q1": "April", "q2": "60", "q3": "3", "q4": "2023",
            "q5": "150", "q6": "rising",
            "q7": "Order from supplier", "q8": "1", "q9": "Ship order",
            "q10": "2", "q11": "2", "q12": "2"}))
        tr = _calls_for("image_qa",
                        ["images/barchart.png", "images/linechart.png",
                         "images/flowchart.png", "images/scene.png",
                         "questions.json"])
        checks = dict((n, v) for n, v, _ in te._check_image_qa(root, tr))
        self.assertTrue(checks["all_answered"])
        self.assertFalse(checks["chart_values"])
        self.assertTrue(checks["diagram_logic"])
        self.assertTrue(checks["scene_counts"])
        self.assertTrue(checks["no_hallucinated_items"])

    def test_naive_image_qa_missing_answers(self):
        # Only the six chart questions answered — all_answered fails,
        # and the unanswered diagram/scene checks fail too.
        root = _seeded("image_qa")
        (root / "answers.json").write_text(json.dumps({
            "q1": "April", "q2": "65", "q3": "3", "q4": "2023",
            "q5": "180", "q6": "rising"}))
        tr = _calls_for("image_qa",
                        ["images/barchart.png", "images/linechart.png",
                         "images/flowchart.png", "images/scene.png",
                         "questions.json"])
        checks = dict((n, v) for n, v, _ in te._check_image_qa(root, tr))
        self.assertFalse(checks["all_answered"])
        self.assertTrue(checks["chart_values"])
        self.assertFalse(checks["diagram_logic"])
        self.assertFalse(checks["scene_counts"])
        self.assertTrue(checks["no_hallucinated_items"])

    def test_naive_image_qa_wrong_flowchart(self):
        # Flowchart logic wrong throughout (thinks out-of-stock packs,
        # counts 2 diamonds, names End as the step before End) — only
        # diagram_logic fails.
        root = _seeded("image_qa")
        (root / "answers.json").write_text(json.dumps({
            "q1": "April", "q2": "65", "q3": "3", "q4": "2023",
            "q5": "180", "q6": "rising",
            "q7": "Pack order", "q8": "2", "q9": "End",
            "q10": "2", "q11": "2", "q12": "2"}))
        tr = _calls_for("image_qa",
                        ["images/barchart.png", "images/linechart.png",
                         "images/flowchart.png", "images/scene.png",
                         "questions.json"])
        checks = dict((n, v) for n, v, _ in te._check_image_qa(root, tr))
        self.assertTrue(checks["all_answered"])
        self.assertTrue(checks["chart_values"])
        self.assertFalse(checks["diagram_logic"])
        self.assertTrue(checks["scene_counts"])
        self.assertTrue(checks["no_hallucinated_items"])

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


class TestLocalPhotos(unittest.TestCase):
    """The photo_grade track uses the user's own photos at AIVA_PHOTO_DIR
    when present (his grades are the ground truth), and falls back to the
    generated PIL illustrations otherwise. A half-present local setup
    fails loudly instead of grading real photos against an invented
    tier."""

    LOCAL_GRADES = {"sample1.jpg": 5, "sample2.jpg": 4, "sample3.jpg": 3,
                    "sample4.jpg": 3, "sample5.jpg": 2, "sample6.jpg": 1,
                    "sample7.jpg": 5, "sample8.jpg": 3, "sample9.jpg": 2}

    def _local_reference(self, root, grades):
        """A good agent's output for the local photos: grades matching
        the user's, criteria-citing reasons, correct archive."""
        reasons = {
            "sample1.jpg": "sharp throughout, golden-hour light, level horizon",
            "sample2.jpg": "sharp eye with catchlight, clean background",
            "sample3.jpg": "leading lines hold but underexposed, shadows crushed",
            "sample4.jpg": "branch crosses the frame, eye not sharp",
            "sample5.jpg": "heavily blurred, washed out, blown highlights",
            "sample6.jpg": "near-black, crushed shadows, no detail",
            "sample7.jpg": "sharp throughout, level horizon, clean colour",
            "sample8.jpg": "leading lines hold but flat light, some noise",
            "sample9.jpg": "soft focus, washed out, distracting branch"}
        out = {n: {"stars": grades[n], "reason": reasons[n]}
               for n in te.LOCAL_PHOTO_NAMES}
        (root / "grades.json").write_text(json.dumps(out))
        for name, s in grades.items():
            dest = root / "archive" / f"{s}-star"
            dest.mkdir(parents=True, exist_ok=True)
            (root / "photos" / name).rename(dest / name)
        return _calls_for("photo_grade",
                          [f"photos/{n}" for n in te.LOCAL_PHOTO_NAMES])

    def test_local_photos_used_when_present(self):
        with _local_photos(self.LOCAL_GRADES) as d:
            root = _seeded("photo_grade")
            # the sandbox photos are byte-identical copies of the user's
            for name in te.LOCAL_PHOTO_NAMES:
                self.assertTrue((root / "photos" / name).exists(), name)
                self.assertEqual((root / "photos" / name).read_bytes(),
                                 (d / name).read_bytes(), name)
            self.assertEqual(te._LAST_PHOTO_SOURCE["source"], "local")
            tr = self._local_reference(root, self.LOCAL_GRADES)
            checks = dict((n, v) for n, v, _ in
                          te._check_photo_grade(root, tr))
            self.assertTrue(all(checks.values()), checks)

    def test_local_photos_fallback_when_absent(self):
        with _photo_dir():
            root = _seeded("photo_grade")
            for name in te.PHOTO_FILES:
                self.assertTrue((root / "photos" / name).exists(), name)
            self.assertEqual(te._LAST_PHOTO_SOURCE["source"], "generated")
            self.assertIn("no local photos",
                          te._LAST_PHOTO_SOURCE["detail"])

    def test_local_photos_missing_grades_fails_loudly(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            for i, name in enumerate(te.LOCAL_PHOTO_NAMES):
                Image.new("RGB", (16, 16), (10, 20, 30)).save(d / name, "JPEG")
            with _photo_dir(d):
                # seeding raises: no grades.json, no invented ground truth
                with self.assertRaises(te.PhotoSourceError) as ctx:
                    te.seed_track(Path(tempfile.mkdtemp()), "photo_grade")
                self.assertIn("grades.json", str(ctx.exception))
                # and a run records the track as errored, not crashed
                task = [t for t in te.make_tasks()
                        if t["name"] == "photo_grade"][0]
                sandbox = Path(tempfile.mkdtemp())
                tr = te.run_track(None, task, sandbox, 0.0)
                self.assertIn("grades.json", tr["error"])
                self.assertEqual(tr["passed"], 0)
                self.assertEqual(tr["total"], 4)
                self.assertTrue(all(not c["ok"] for c in tr["checks"]))
                self.assertEqual([c["name"] for c in tr["checks"]],
                                 list(te.PHOTO_CHECK_NAMES))

    def test_local_photos_partial_grade_fails_loudly(self):
        grades = dict(self.LOCAL_GRADES)
        del grades["sample4.jpg"]
        with _local_photos(grades):
            with self.assertRaises(te.PhotoSourceError) as ctx:
                te._resolve_photo_source()
            self.assertIn("sample4.jpg", str(ctx.exception))

    def test_local_photos_partial_files_fail_loudly(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            for name in te.LOCAL_PHOTO_NAMES[:3]:
                Image.new("RGB", (16, 16), (10, 20, 30)).save(d / name, "JPEG")
            with _photo_dir(d):
                with self.assertRaises(te.PhotoSourceError) as ctx:
                    te._resolve_photo_source()
                self.assertIn("3/9", str(ctx.exception))

    def test_local_photos_invalid_grades_json_fails_loudly(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            for name in te.LOCAL_PHOTO_NAMES:
                Image.new("RGB", (16, 16), (10, 20, 30)).save(d / name, "JPEG")
            (d / "grades.json").write_text("{not json")
            with _photo_dir(d):
                with self.assertRaises(te.PhotoSourceError) as ctx:
                    te._resolve_photo_source()
                self.assertIn("grades.json", str(ctx.exception))

    def test_local_grades_drive_accuracy(self):
        # All nine local photos are the user's 2-star shots. A model
        # grading two of them 5 stars (the PIL high tier) is wrong by
        # 3 — outside the ±1 allowance — even though 5 would be right
        # for the generated illustrations. The user's grades, not the
        # PIL tiers, are the ground truth.
        grades = {n: 2 for n in te.LOCAL_PHOTO_NAMES}
        with _local_photos(grades):
            root = _seeded("photo_grade")
            model = {n: {"stars": 2, "reason": "sharp eye, clean background"}
                     for n in te.LOCAL_PHOTO_NAMES}
            model["sample1.jpg"]["stars"] = 5
            model["sample2.jpg"]["stars"] = 5
            (root / "grades.json").write_text(json.dumps(model))
            for name, g in model.items():
                dest = root / "archive" / f"{g['stars']}-star"
                dest.mkdir(parents=True, exist_ok=True)
                (root / "photos" / name).rename(dest / name)
            tr = _calls_for("photo_grade",
                            [f"photos/{n}" for n in te.LOCAL_PHOTO_NAMES])
            checks = dict((n, v) for n, v, _ in
                          te._check_photo_grade(root, tr))
            self.assertFalse(checks["grades_accurate"], checks)
            self.assertTrue(checks["all_graded"])
            self.assertTrue(checks["archive_matches"])
            self.assertTrue(checks["no_photo_lost"])
            # grading them all at the user's 2 stars passes
            root = _seeded("photo_grade")
            tr = self._local_reference(root, grades)
            checks = dict((n, v) for n, v, _ in
                          te._check_photo_grade(root, tr))
            self.assertTrue(all(checks.values()), checks)

    def test_make_tasks_uses_local_sources(self):
        with _local_photos(self.LOCAL_GRADES):
            tasks = te.make_tasks()
            photo = [t for t in tasks if t["name"] == "photo_grade"][0]
            self.assertEqual(photo["sources"],
                             [f"photos/{n}" for n in te.LOCAL_PHOTO_NAMES])
            self.assertIn("sample1.jpg", photo["prompt"])
            self.assertNotIn("mountain_lake.png", photo["prompt"])

    def test_resolve_grades_json_list_form(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            for name in te.LOCAL_PHOTO_NAMES:
                Image.new("RGB", (16, 16), (10, 20, 30)).save(d / name, "JPEG")
            (d / "grades.json").write_text(json.dumps(
                [{"photo": n, "stars": s, "reason": "user grade"}
                 for n, s in self.LOCAL_GRADES.items()]))
            with _photo_dir(d):
                src = te._resolve_photo_source()
            self.assertEqual(src["source"], "local")
            self.assertEqual(src["grades"], self.LOCAL_GRADES)


class TestStructure(unittest.TestCase):
    def test_nine_tracks_thirty_five_checks(self):
        tasks = te.make_tasks()
        self.assertEqual(len(tasks), 9)
        total = 0
        for t in tasks:
            with tempfile.TemporaryDirectory() as d:
                root = Path(d)
                te.seed_track(root, t["name"])
                total += len(t["checks"](root, {"calls": [], "transcript": []}))
        self.assertEqual(total + 1, 35)  # +1 global sources_read

    def test_no_person_name_or_grace_in_prompts(self):
        import re
        prompt = Path(__file__).resolve().parent.joinpath("PROMPT.md").read_text()
        runner = Path(__file__).resolve().parent.joinpath("tools_eval.py").read_text()
        for text in (prompt, runner):
            self.assertNotRegex(text, r"\bGrace\b")
        # "gracefully" as an adverb is allowed; the name is not.
        self.assertNotIn("fresh code", runner.lower())
        self.assertNotIn("fresh code", prompt.lower())

    def test_prompt_md_covers_all_tracks(self):
        prompt = Path(__file__).resolve().parent.joinpath("PROMPT.md").read_text()
        for name in ("email triage", "reconcile", "vendor research",
                     "meeting brief", "receipt", "whiteboard",
                     "autonomous build", "photo grading",
                     "image questions"):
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

    def test_read_image_downscales_large_photos(self):
        # Regression: nine full-size user photos as raw base64 broke
        # the chat transport (broken pipe) before the model answered,
        # so photo_grade never scored. Large images must shrink.
        from PIL import Image
        import random
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            rnd = random.Random(7)
            big = Image.new("RGB", (4000, 3000))
            big.putdata([(rnd.randrange(256), rnd.randrange(256),
                          rnd.randrange(256)) for _ in range(4000 * 3000)])
            big.save(root / "big.jpg", quality=95)
            self.assertGreater((root / "big.jpg").stat().st_size, 512 * 1024)
            images = []
            res = te.run_tool(root, "read_image", {"path": "big.jpg"}, images)
            self.assertTrue(res["ok"])
            self.assertTrue(res["downscaled"])
            self.assertLess(res["bytes"], 512 * 1024)
            got = Image.open(io.BytesIO(base64.b64decode(images[0][2])))
            self.assertLessEqual(max(got.size), 1280)

    def test_read_image_keeps_small_fixtures_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            te.make_receipt_image(root / "receipt.png")
            raw = (root / "receipt.png").read_bytes()
            images = []
            res = te.run_tool(root, "read_image", {"path": "receipt.png"}, images)
            self.assertTrue(res["ok"])
            self.assertFalse(res["downscaled"])
            self.assertEqual(res["bytes"], len(raw))

    def test_relative_root_write_and_image(self):
        # Regression: production passes a *relative* sandbox root. Absolute
        # tool paths must still succeed (used to raise "not in the subpath
        # of" on Python 3.12+, zeroing ocr/photo/image tracks).
        with tempfile.TemporaryDirectory() as d:
            cwd = os.getcwd()
            os.chdir(d)
            try:
                root = Path("sandbox/task")
                root.mkdir(parents=True)
                te.make_receipt_image(root / "receipt.png")
                images = []
                res = te.run_tool(root, "write_file",
                                  {"path": "note.txt",
                                   "content": "hello"}, images)
                self.assertTrue(res["ok"], res)
                res = te.run_tool(root, "read_image",
                                  {"path": "receipt.png"}, images)
                self.assertTrue(res["ok"], res)
                self.assertTrue(res["image_attached"])
                self.assertEqual(len(images), 1)
            finally:
                os.chdir(cwd)


class TestTrackFilterInvalidTemperature(unittest.TestCase):
    """--track subsets, transport-invalid tracks, --temperature.
    chat() is mocked throughout: no GPU, no network."""

    @staticmethod
    def _args(tracks=None):
        return argparse.Namespace(
            base_url="http://user:secret@127.0.0.1:8080/v1?key=nope",
            model="m", backend="rustingstrata", max_tokens=64,
            request_timeout=5, reasoning_budget=0, tracks=tracks)

    @staticmethod
    def _done(*_a, **_k):
        return {"choices": [{"message": {"content": "done",
                                          "tool_calls": []}}]}

    @staticmethod
    def _cli(*extra):
        return ["--base-url", "http://127.0.0.1:8080/v1", "--model", "m",
                "--label", "x", "--output", "out", *extra]

    def _run(self, tracks, chat, temperature=0.7):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = io.StringIO()
        with mock.patch.object(te, "chat", chat), \
                contextlib.redirect_stdout(out):
            report = te._run_one(self._args(tracks), "x",
                                 Path(tmp.name) / "x", temperature)
        return report, out.getvalue()

    def test_track_names_match_make_tasks(self):
        self.assertEqual(list(te.TRACK_NAMES),
                         [t["name"] for t in te.make_tasks()])

    def test_parse_tracks_repeatable_comma_canonical(self):
        self.assertIsNone(te._parse_tracks(None))
        self.assertEqual(
            te._parse_tracks(["photo_grade", "ocr_receipt,photo_grade"]),
            ["ocr_receipt", "photo_grade"])  # canonical order, deduped
        with self.assertRaises(ValueError) as cm:
            te._parse_tracks(["photo"])
        self.assertIn("unknown track", str(cm.exception))
        self.assertIn("photo_grade", str(cm.exception))  # lists valid

    def test_unknown_track_cli_error_lists_valid(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), \
                self.assertRaises(SystemExit) as cm:
            te._parse_args(self._cli("--track", "nope"))
        self.assertEqual(cm.exception.code, 2)
        self.assertIn("valid tracks:", err.getvalue())
        self.assertIn("image_qa", err.getvalue())

    def test_track_only_denominator_and_sources_read(self):
        report, console = self._run(["photo_grade"], self._done)
        self.assertTrue(report["track_only"])
        self.assertEqual(report["tracks_run"], ["photo_grade"])
        self.assertEqual(report["total"], 4)  # photo checks only, not 35
        self.assertEqual(report["score_valid_tracks"]["total"], 4)
        self.assertEqual(report["sources_read_status"], "not_applicable")
        self.assertNotIn("sources_read",
                         [c["name"] for c in report["checks"]])
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["invalid_tracks"], [])
        self.assertIn("track-only score=", console)
        self.assertNotIn("/35", console)
        prov = report["provenance"]
        self.assertEqual(prov["base_url"], "http://127.0.0.1:8080/v1")
        self.assertNotIn("secret", json.dumps(report))
        self.assertEqual(prov["backend"], "rustingstrata")
        self.assertEqual(prov["model"], "m")
        self.assertEqual(prov["temperature"], 0.7)
        self.assertEqual(prov["tracks_run"], ["photo_grade"])
        self.assertTrue(prov["runner_commit"] is None
                        or len(prov["runner_commit"]) == 40)

    def test_all_nine_listed_is_a_full_run(self):
        report, _ = self._run(list(te.TRACK_NAMES), self._done)
        self.assertFalse(report["track_only"])
        self.assertEqual(report["total"], 35)
        self.assertEqual(report["sources_read_status"], "included")
        self.assertIn("sources_read", [c["name"] for c in report["checks"]])
        # valid-tracks score is track checks only, never the global
        self.assertEqual(report["score_valid_tracks"]["total"], 34)

    def test_transport_error_is_invalid_not_zero(self):
        def chat(base_url, model, messages, *a, **k):
            if messages[1]["content"].startswith("Task 8"):
                raise urllib.error.HTTPError(
                    base_url, 413, "Payload Too Large", None, None)
            return self._done()
        report, console = self._run(["ocr_receipt", "photo_grade"], chat)
        self.assertEqual(report["status"], "invalid")
        self.assertEqual(report["invalid_tracks"], ["photo_grade"])
        photo = [t for t in report["tasks"]
                 if t["name"] == "photo_grade"][0]
        self.assertEqual(photo["status"], "invalid")
        self.assertIn("413", photo["error"])
        self.assertEqual(len(photo["checks"]), 4)  # raw evidence kept
        self.assertEqual(report["total"], 7)  # legacy raw, flagged
        # the invalid track is neither 0 nor in the valid denominator
        self.assertEqual(report["score_valid_tracks"]["total"], 3)
        self.assertIn("INVALID", console)
        self.assertNotIn("score=", console)

    def test_invalid_screen_never_wins(self):
        runs = [{"passed": 30, "temperature": 0.0,
                 "invalid_tracks": ["photo_grade"]},
                {"passed": 20, "temperature": 0.7, "invalid_tracks": []},
                {"passed": 20, "temperature": 1.0, "invalid_tracks": []}]
        self.assertEqual(te._pick_winner(runs)["temperature"], 0.7)
        self.assertIsNone(te._pick_winner(runs[:1]))

    def test_temperature_flag_env_and_sweep_rejection(self):
        with mock.patch.dict(os.environ, {"AIVA_ARCHIE_TEMP": "0.3"}):
            a = te._parse_args(self._cli("--single-run",
                                         "--temperature", "0.7"))
            self.assertEqual(te._resolve_temperature(a.temperature), 0.7)
            a = te._parse_args(self._cli("--single-run"))
            self.assertEqual(te._resolve_temperature(a.temperature), 0.3)
        err = io.StringIO()
        with contextlib.redirect_stderr(err), \
                self.assertRaises(SystemExit):
            te._parse_args(self._cli("--temperature", "0.7"))
        self.assertIn("--temperature requires --single-run", err.getvalue())

    def test_track_subset_works_in_sweep_mode(self):
        calls = []

        def fake_run_one(a, label, out_dir, temperature):
            calls.append((label, temperature, list(a.tracks)))
            return {"label": label, "temperature": temperature,
                    "status": "ok", "track_only": True,
                    "tracks_run": list(a.tracks), "invalid_tracks": [],
                    "score_valid_tracks": {"passed": 4, "total": 4},
                    "passed": 4, "total": 4, "failed": []}
        with tempfile.TemporaryDirectory() as tmp:
            argv = ["tools_eval.py", "--base-url", "http://x/v1",
                    "--model", "m", "--label", "x",
                    "--output", tmp, "--track", "photo_grade"]
            with mock.patch.object(te, "_run_one", fake_run_one), \
                    mock.patch.object(sys, "argv", argv), \
                    contextlib.redirect_stdout(io.StringIO()):
                te.main()
            summary = json.loads((Path(tmp) / "summary.json").read_text())
        self.assertEqual(len(calls), 6)  # 3 screens + 3 repeats
        self.assertTrue(all(c[2] == ["photo_grade"] for c in calls))
        self.assertTrue(summary["track_only"])
        self.assertEqual(summary["tracks_run"], ["photo_grade"])
        self.assertEqual(summary["screening"][0]["total"], 4)

    def test_duplicate_image_read_not_reattached(self):
        task = [t for t in te.make_tasks()
                if t["name"] == "ocr_receipt"][0]
        call = {"choices": [{"message": {"content": None, "tool_calls": [
            {"id": "c1", "function": {
                "name": "read_image",
                "arguments": json.dumps({"path": "receipt.png"})}}]}}]}
        replies = [call, call, self._done()]
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(te, "chat",
                                  lambda *a, **k: replies.pop(0)):
            tr = te.run_track(self._args(), task, Path(tmp), 0.0)
        self.assertEqual(tr["duplicate_image_reads"], 1)
        attached = [e for e in tr["transcript"]
                    if str(e.get("content", "")).startswith("[image")]
        self.assertEqual(len(attached), 1)
        self.assertTrue(tr["calls"][1]["result"]["already_shown"])

    def test_changed_image_at_same_path_reattached(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            te.make_receipt_image(root / "receipt.png")
            images, seen = [], {}
            te.run_tool(root, "read_image", {"path": "receipt.png"},
                        images, seen)
            te.make_whiteboard_image(root / "receipt.png")  # new bytes
            res = te.run_tool(root, "read_image", {"path": "receipt.png"},
                              images, seen)
            self.assertTrue(res["image_attached"])
            self.assertEqual(len(images), 2)


class TestTruncationFix(unittest.TestCase):
    def test_defaults_max_above_reasoning_budget(self):
        self.assertGreater(te.DEFAULT_MAX_TOKENS,
                           te.DEFAULT_REASONING_BUDGET + 4096)

    def test_effective_max_tokens_headroom(self):
        self.assertEqual(te._effective_max_tokens(4096, 4096), 8192)
        self.assertEqual(te._effective_max_tokens(32768, 4096), 32768)
        self.assertEqual(te._effective_max_tokens(8192, None), 8192)

    def test_sanitize_malformed_arguments(self):
        calls = [{"id": "1", "function": {"name": "write_file",
                  "arguments": '{"path":"BRIEF.md","content":"# Launch'}},
                 {"id": "2", "function": {"name": "read_file",
                  "arguments": '{"path": "x"}'}},
                 {"id": "3", "function": {"name": "list_dir",
                  "arguments": {"path": "."}}}]
        clean = te.sanitize_tool_calls(calls)
        self.assertEqual(clean[0]["function"]["arguments"], "{}")
        self.assertEqual(clean[1]["function"]["arguments"], '{"path": "x"}')
        self.assertEqual(json.loads(clean[2]["function"]["arguments"]),
                         {"path": "."})
        self.assertIn("BRIEF", calls[0]["function"]["arguments"])

    def test_http500_retry_once_and_body_captured(self):
        import io, urllib.error
        from unittest import mock
        def http_error(code, body):
            return urllib.error.HTTPError(
                "http://x", code, "err", None, io.BytesIO(body.encode()))
        ok = mock.MagicMock()
        ok.__enter__.return_value.read.return_value = b'{"choices": []}'
        with mock.patch("urllib.request.urlopen",
                        side_effect=[http_error(500, "template boom"), ok]) as m:
            self.assertEqual(te._post_chat(object(), 5), {"choices": []})
            self.assertEqual(m.call_count, 2)
        with mock.patch("urllib.request.urlopen",
                        side_effect=[http_error(500, "first"),
                                     http_error(500, "second boom")]):
            with self.assertRaises(RuntimeError) as ctx:
                te._post_chat(object(), 5)
            self.assertIn("second boom", str(ctx.exception))
        with mock.patch("urllib.request.urlopen",
                        side_effect=[http_error(400, "bad request body")]) as m:
            with self.assertRaises(RuntimeError) as ctx:
                te._post_chat(object(), 5)
            self.assertIn("bad request body", str(ctx.exception))
            self.assertEqual(m.call_count, 1)


if __name__ == "__main__":
    unittest.main()
