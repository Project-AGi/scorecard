#!/usr/bin/env python3
"""Mock tests for the v4 photo_grade track (no model, no network)."""
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from photo_grade import (TransportError, parse_grade, prepare_image,
                         run_photo_grade)


def make_photos(root: Path, n=3, size=(64, 48), dup=False):
    truth = {}
    for i in range(1, n + 1):
        name = f"sample{i}.jpg"
        colour = (200, 30, 30) if (dup and i > 1) else (i * 60, 90, 120)
        Image.new("RGB", size, colour).save(root / name, quality=90)
        truth[name] = 4
    return truth


def good(name, prepared):
    return json.dumps({"stars": 4,
                       "reason": "composition and light work, "
                                 "focus sharp"})


class PhotoGradeTests(unittest.TestCase):
    def test_one_by_one_checkpoint_and_score(self):
        with tempfile.TemporaryDirectory() as td:
            root, out = Path(td) / "p", Path(td) / "o"
            root.mkdir()
            truth = make_photos(root)
            seen = []

            def fn(name, prepared):
                seen.append(name)
                # previous grades already on disk before next photo
                if len(seen) > 1:
                    saved = json.loads(
                        (out / "grades.json").read_text())
                    self.assertEqual(len(saved), len(seen) - 1)
                return good(name, prepared)

            r = run_photo_grade(root, truth, fn, out)
            self.assertFalse(r["invalid"])
            self.assertEqual(r["passed"], 4)
            self.assertEqual(r["harness_level"], "bare")
            self.assertEqual(len(json.loads(
                (out / "photo_checkpoint.json").read_text())["grades"]), 3)

    def test_transport_invalid_then_resume(self):
        with tempfile.TemporaryDirectory() as td:
            root, out = Path(td) / "p", Path(td) / "o"
            root.mkdir()
            truth = make_photos(root)
            calls = []

            def flaky(name, prepared):
                calls.append(name)
                if name == "sample2.jpg":
                    raise TransportError("URLError: refused")
                return good(name, prepared)

            r = run_photo_grade(root, truth, flaky, out)
            self.assertTrue(r["invalid"])
            self.assertIsNone(r["passed"])  # invalid, never numeric 0
            self.assertEqual(list(r["grades"]), ["sample1.jpg"])
            calls.clear()
            r2 = run_photo_grade(root, truth, good, out)  # resume
            self.assertFalse(r2["invalid"])
            self.assertEqual(r2["passed"], 4)

    def test_same_content_deduped_no_second_call(self):
        with tempfile.TemporaryDirectory() as td:
            root, out = Path(td) / "p", Path(td) / "o"
            root.mkdir()
            truth = make_photos(root, dup=True)
            calls = []

            def fn(name, prepared):
                calls.append(name)
                return good(name, prepared)

            r = run_photo_grade(root, truth, fn, out)
            self.assertEqual(len(calls), 2)  # sample3 == sample2 bytes
            self.assertEqual(
                r["provenance"]["sample3.jpg"]["deduped_from"],
                "sample2.jpg")
            self.assertEqual(r["passed"], 4)

    def test_exif_orientation_and_dimension_cap(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "big.jpg"
            img = Image.new("RGB", (2000, 500), (10, 20, 30))
            exif = img.getexif()
            exif[274] = 6  # rotate 90 CW when displayed
            img.save(p, exif=exif, quality=80)
            prep = prepare_image(p)
            self.assertTrue(prep["exif_applied"])
            self.assertTrue(prep["dimension_capped"])
            self.assertLessEqual(max(prep["sent_size"]), 1280)
            # rotated: height becomes the long edge before capping
            self.assertGreater(prep["sent_size"][1],
                               prep["sent_size"][0])

    def test_small_image_untouched_and_parse(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "s.jpg"
            Image.new("RGB", (100, 80), (1, 2, 3)).save(p)
            prep = prepare_image(p)
            self.assertFalse(prep["downscaled"])
            self.assertFalse(prep["exif_applied"])
        self.assertEqual(parse_grade('{"stars":5,"reason":"light"}')
                         ["stars"], 5)
        self.assertIsNone(parse_grade("nice photo"))
        self.assertIsNone(parse_grade('{"stars":9,"reason":"x"}'))

    def test_full_harness_recorded_and_bad_answer(self):
        with tempfile.TemporaryDirectory() as td:
            root, out = Path(td) / "p", Path(td) / "o"
            root.mkdir()
            truth = make_photos(root, n=2)
            r = run_photo_grade(root, truth,
                                lambda n, p: "nice photo", out,
                                harness_level="full")
            self.assertEqual(r["harness_level"], "full")
            self.assertFalse(r["invalid"])  # valid failure, not invalid
            self.assertEqual(r["passed"], 0)


if __name__ == "__main__":
    unittest.main()
