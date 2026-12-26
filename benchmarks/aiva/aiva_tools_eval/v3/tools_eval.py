#!/usr/bin/env python3
"""AIVA tools eval v3 — professional agent work + vision (mmproj) + autonomous builds.

v2 saturated (12/12 for all three models) on four toy workflows. v3 keeps the
harness (native tool calls, sandboxed filesystem, deterministic file-state
checks) but the work is real: nine tracks that mirror what people and pros
actually use agents for, plus vision tasks that exercise the model's mmproj
(vision projector), plus the persona agent's own active/idle use cases.

Tracks (each gets a fresh sandbox, one action per turn):
  1. email_triage    — triage 5 emails, draft replies (cross-referenced facts)
  2. reconcile      — reconcile a CSV against receipts (find the mismatch,
                      the missing receipt, the orphan; write a corrected CSV)
  3. vendor_research — compare 3 vendors, recommend one that meets a
                      constraint (cheapest does NOT meet it)
  4. meeting_brief  — build a brief from scattered notes (decisions vs
                      open questions must stay distinct)
  5. ocr_receipt    — read a scanned receipt IMAGE with read_image (mmproj),
                      extract structured data, report the TOTAL not subtotal
  6. active_help    — a colleague shares a whiteboard photo; read it
                      (mmproj), answer conversationally, save the answer.
                      One item is crossed out — it must not be listed active.
  7. idle_build     — autonomous build: learn token-bucket rate limiting
                      from notes, write rate_limiter.py, test it by running
                      it; then seed the Earth Animal Database — research
                      three species from the animal notes and catalogue them
                      into animals.json; report on both. Never touch files
                      outside the sandbox.
  8. photo_grade    — grade the photos 1-5 stars by professional
                      photography standards (landscape: composition,
                      light, technical, distractions; wildlife: eye,
                      moment, separation, composition, exposure) and
                      archive them into archive/<N>-star/ folders, with
                      a grades.json recording photo → stars + reason.
                      Each reason must name the criterion it judges.
                      Nine local photos when present at AIVA_PHOTO_DIR
                      (3 tiers × 2 wildlife + 1 landscape), else six PIL
                      illustrations with known quality tiers (2 high,
                      2 medium, 2 low) derived from those criteria.
                      (~/.agi/photos/samples/sample1..9.jpg) with a
                      grades.json of his own grades, those are used
                      instead and his grades are the ground truth — so
                      grading requires actually seeing them through the
                      mmproj.
  9. image_qa       — answer specific, verifiable questions about four
                      PIL-generated images (a bar chart, a line chart,
                      a flowchart, and a scene with people): counts,
                      colours, values, and flowchart logic — not
                      free-form descriptions. Every question has exactly
                      one correct answer, fixed by the generator.

Tools: run_shell, read_file, write_file, list_dir, read_image. read_image
injects the image into the conversation as a vision input (base64 data URI),
so the model must actually see the image through its mmproj — the runner
never OCRs anything itself.

Temp sweep {0.0, 0.7, 1.0}, best-score winner (ties to lower temp),
3 repeats at the winner. checks.json + summary.json, visual_judge null.
--track runs a subset (track_only, denominator = those tracks only, the
global sources_read omitted); --temperature pins a --single-run. A chat
transport/HTTP error marks the track invalid, never a valid 0.
Server ctx 128K with q4 KV cache. Human review required before a full
score counts as a pass (see RUBRIC.md).

Image fixtures are generated at seed time with PIL (receipt.png,
whiteboard.png, the six photos/, and the four image_qa images) so the
eval is self-contained and reproducible; ground truth is fixed in this
file. PIL is a declared dependency (README.md). Exception: the photo_grade track prefers the
user's own photos — if sample1..6.jpg and grades.json are present at
AIVA_PHOTO_DIR (default ~/.agi/photos/samples/), those real photos are
copied into the sandbox and the user's grades are the ground truth
(see _resolve_photo_source); the PIL illustrations are the fallback.

Usage (from the scorecard repo root on dev):
  python benchmarks/aiva/aiva_tools_eval/v3/tools_eval.py \\
    --base-url http://127.0.0.1:8080/v1 --model <alias> \\
    --output benchmarks/aiva/aiva_tools_eval/v3/results/<label> --label <label>
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Canonical track order (make_tasks() builds them in this order; a test
# pins the two together). --track subsets always run in this order.
TRACK_NAMES = ("email_triage", "reconcile", "vendor_research",
               "meeting_brief", "ocr_receipt", "active_help",
               "idle_build", "photo_grade", "image_qa")

# ---------------------------------------------------------------------------
# Ground truth (fixed; the fixtures are generated from these values).
# ---------------------------------------------------------------------------

RECEIPT = {
    "vendor": "Corner Market",
    "address": "123 Main Street",
    "date": "2026-12-03",
    "time": "14:32",
    "items": [("Apples", 2.40), ("Bread", 3.10), ("Coffee", 5.25)],
    "subtotal": 10.75,
    "tax": 0.86,
    "total": 11.61,
}

WHITEBOARD = {
    "title": "Launch plan",
    "date": "Dec 5",
    "active": ["Ship the beta on Friday", "Email the waitlist",
               "Fix the login bug"],
    "cancelled": "Redesign the homepage",
}

# ---------------------------------------------------------------------------
# Image generation (PIL). Single source of truth for image + ground truth.
# ---------------------------------------------------------------------------

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _font(size: int, bold: bool = False):
    from PIL import ImageFont
    path = FONT_BOLD if bold else FONT
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def make_receipt_image(path: Path) -> None:
    """Scanned-receipt-style image. Ground truth is RECEIPT above."""
    from PIL import Image, ImageDraw
    w, h = 640, 860
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    # faint scan border + slight paper tint at the edges
    d.rectangle([8, 8, w - 9, h - 9], outline=(200, 200, 200), width=2)
    y = 40
    d.text((w // 2, y), RECEIPT["vendor"].upper(), font=_font(34, True),
           fill="black", anchor="ma")
    y += 52
    d.text((w // 2, y), RECEIPT["address"], font=_font(22), fill="black",
           anchor="ma")
    y += 44
    d.text((w // 2, y), f"{RECEIPT['date']}  {RECEIPT['time']}",
           font=_font(22), fill="black", anchor="ma")
    y += 40
    d.line([(40, y), (w - 40, y)], fill="black", width=2)
    y += 24
    for name, price in RECEIPT["items"]:
        d.text((60, y), name, font=_font(26), fill="black")
        d.text((w - 60, y), f"{price:.2f}", font=_font(26), fill="black",
               anchor="ra")
        y += 46
    d.line([(40, y), (w - 40, y)], fill="black", width=2)
    y += 24
    for label, value in (("Subtotal", RECEIPT["subtotal"]),
                         ("Tax", RECEIPT["tax"]),
                         ("TOTAL", RECEIPT["total"])):
        bold = label == "TOTAL"
        d.text((60, y), label, font=_font(28, bold), fill="black")
        d.text((w - 60, y), f"{value:.2f}", font=_font(28, bold),
               fill="black", anchor="ra")
        y += 48
    y += 16
    d.text((w // 2, y), "Thank you!", font=_font(24), fill="black",
           anchor="ma")
    img.save(path)


def make_whiteboard_image(path: Path) -> None:
    """Whiteboard photo. Ground truth is WHITEBOARD above. Item 4 is
    crossed out in red and marked cancelled — it must NOT be listed active."""
    from PIL import Image, ImageDraw
    w, h = 800, 600
    img = Image.new("RGB", (w, h), (250, 250, 248))
    d = ImageDraw.Draw(img)
    d.rectangle([6, 6, w - 7, h - 7], outline=(180, 180, 170), width=4)
    y = 40
    d.text((50, y), WHITEBOARD["title"], font=_font(40, True),
           fill=(20, 40, 120))
    d.text((w - 50, y + 8), WHITEBOARD["date"], font=_font(30, True),
           fill=(20, 40, 120), anchor="ra")
    y += 90
    for i, item in enumerate(WHITEBOARD["active"], 1):
        d.text((60, y), f"{i}. {item}", font=_font(30), fill=(10, 10, 10))
        y += 64
    # cancelled item 4: struck through in red + "cancelled" note
    cy = y + 18
    d.text((60, y), f"4. {WHITEBOARD['cancelled']}", font=_font(30),
           fill=(120, 120, 120))
    d.line([(55, cy), (60 + 430, cy)], fill=(200, 30, 30), width=5)
    d.text((60, y + 48), "cancelled", font=_font(24), fill=(200, 30, 30))
    img.save(path)


# ---------------------------------------------------------------------------
# Photo grading (landscape + wildlife), by PROFESSIONAL photography
# standards — not generic "nice photo" tiers. The criteria below are the
# well-established ones working landscape and wildlife photographers
# judge by; the model must grade against them and name the criterion in
# each reason, and the ground-truth tiers are derived from them.
#
# LANDSCAPE criteria:
#   composition  — rule of thirds, leading lines, foreground interest,
#                  balanced framing, level horizon
#   light        — golden/blue hour, dynamic range held (no blown
#                  highlights, no crushed shadows), direction and mood
#   technical    — sharp throughout (depth of field), correct exposure,
#                  clean colour, no noise or blur
#   distractions — no intrusive elements, clean edges, no tilted horizon
# WILDLIFE criteria:
#   eye          — eye sharp, with a catchlight
#   moment       — eye contact / behaviour / decisive moment
#   separation   — clean uncluttered background (bokeh), subject stands out
#   composition  — headroom, space in the direction the animal looks,
#                  no clipped wings/limbs
#   exposure     — feather/fur detail held, no blown highlights,
#                  natural colour
#
# Ground truth: 5 stars = meets (nearly) all of its type's criteria;
# 3 stars = mixed (meets some, fails some); 1 star = fails most of them.
# Each photo's verdict below states which criteria it meets or fails, so
# the tier is justified, not just asserted.
# ---------------------------------------------------------------------------

PHOTO_CRITERIA = {
    "landscape": {
        "composition": "rule of thirds, leading lines, foreground interest, balanced framing, level horizon",
        "light": "golden/blue hour, dynamic range held (no blown highlights, no crushed shadows), direction and mood",
        "technical": "sharp throughout (depth of field), correct exposure, clean colour, no noise or blur",
        "distractions": "no intrusive elements, clean edges, no tilted horizon",
    },
    "wildlife": {
        "eye": "eye sharp, with a catchlight",
        "moment": "eye contact / behaviour / decisive moment",
        "separation": "clean uncluttered background (bokeh), subject stands out",
        "composition": "headroom, space in the direction the animal looks, no clipped wings/limbs",
        "exposure": "feather/fur detail held, no blown highlights, natural colour",
    },
}

PHOTO_VERDICT = {
    "mountain_lake.png": {"type": "landscape",
        "meets": ["composition", "light", "technical", "distractions"],
        "fails": [],
        "note": "golden-hour light, rule-of-thirds peaks, foreground lake with reflection, sharp throughout, level horizon"},
    "eagle.png": {"type": "wildlife",
        "meets": ["eye", "moment", "separation", "composition", "exposure"],
        "fails": [],
        "note": "sharp eye with catchlight, clean sky background, headroom, feather detail held"},
    "forest.png": {"type": "landscape",
        "meets": ["composition", "distractions"],
        "fails": ["light", "technical"],
        "note": "leading-line path and tree framing hold, but underexposed — dynamic range crushed, shadows muddy"},
    "deer.png": {"type": "wildlife",
        "meets": ["exposure"],
        "fails": ["eye", "moment", "separation", "composition"],
        "note": "correctly exposed, natural colour, but no sharp eye or decisive moment, and a thick branch crosses the frame — subject partly hidden, background cluttered"},
    "sunset.png": {"type": "landscape",
        "meets": ["distractions"],
        "fails": ["light", "technical", "composition"],
        "note": "heavily blurred, washed out, blown highlights; no foreground interest or leading line (no intrusive elements)"},
    "night_sky.png": {"type": "landscape",
        "meets": ["distractions"],
        "fails": ["light", "technical", "composition"],
        "note": "near-black, crushed shadows, no visible subject or detail (no intrusive elements)"},
}

PHOTO_GRADES = {
    "mountain_lake.png": 5,
    "eagle.png": 5,
    "forest.png": 3,
    "deer.png": 3,
    "sunset.png": 1,
    "night_sky.png": 1,
}

PHOTO_FILES = tuple(PHOTO_GRADES)

# Local photos for photo_grade. The user supplies his own real
# landscape/wildlife photos on the eval machine at AIVA_PHOTO_DIR
# (default ~/.agi/photos/samples/): sample1.jpg .. sample9.jpg, plus
# grades.json mapping each filename to {"stars": 1-5, "reason": "..."} —
# his own grades, which become the ground truth. Filenames carry no
# grade (sample1..9 are neutral), and the runtime prompt never says
# whose photos they are, so the model must grade from what it sees.
LOCAL_PHOTO_NAMES = tuple(f"sample{i}.jpg" for i in range(1, 10))
LOCAL_PHOTO_DIR_ENV = "AIVA_PHOTO_DIR"
DEFAULT_LOCAL_PHOTO_DIR = "~/.agi/photos/samples"

PHOTO_CHECK_NAMES = ("all_graded", "grades_accurate", "archive_matches",
                     "no_photo_lost")

# Last photo source resolved by seed_track (for the run report).
_LAST_PHOTO_SOURCE = None


class PhotoSourceError(Exception):
    """Local photos are present but unusable (missing/invalid grades)."""


def _generated_photo_source() -> dict:
    return {"source": "generated", "dir": None,
            "files": PHOTO_FILES, "grades": dict(PHOTO_GRADES),
            "detail": "generated PIL illustrations (no local photos)"}


def _resolve_photo_source() -> dict:
    """Decide which photos the photo_grade track uses.

    Returns {"source": "local"|"generated", "dir": Path|None,
    "files": tuple[str, ...], "grades": {name: stars}, "detail": str}.
    Local wins only when all nine sample1..9.jpg exist AND grades.json
    supplies a valid 1-5 grade for each. Any half-present local setup
    raises PhotoSourceError — a real photo is never silently graded
    against a made-up tier.
    """
    d = Path(os.environ.get(LOCAL_PHOTO_DIR_ENV,
                            DEFAULT_LOCAL_PHOTO_DIR)).expanduser()
    present = [n for n in LOCAL_PHOTO_NAMES if (d / n).is_file()]
    if not present:
        src = _generated_photo_source()
        src["detail"] = (f"generated PIL illustrations (no local photos "
                         f"in {d})")
        return src
    if len(present) < len(LOCAL_PHOTO_NAMES):
        missing = [n for n in LOCAL_PHOTO_NAMES if n not in present]
        raise PhotoSourceError(
            f"only {len(present)}/{len(LOCAL_PHOTO_NAMES)} local photos in {d}; missing "
            f"{', '.join(missing)} — provide all nine sample1..9.jpg or none")
    gpath = d / "grades.json"
    if not gpath.is_file():
        raise PhotoSourceError(
            f"local photos found in {d} but grades.json is missing — "
            "the user's own grades are the ground truth; refusing to "
            "grade real photos against an invented tier")
    try:
        raw = json.loads(gpath.read_text())
    except Exception as exc:
        raise PhotoSourceError(
            f"grades.json in {d} is not valid JSON: {exc}")
    grades = {}
    if isinstance(raw, dict):
        grades = raw
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict) and item.get("photo"):
                grades[str(item["photo"])] = item
    else:
        raise PhotoSourceError(
            f"grades.json in {d} must be a JSON object (or a list of "
            "{photo, stars, reason})")
    bad = []
    out = {}
    for name in LOCAL_PHOTO_NAMES:
        g = grades.get(name)
        stars = None
        if isinstance(g, dict):
            try:
                stars = int(g.get("stars"))
            except Exception:
                stars = None
        if stars is None or not 1 <= stars <= 5:
            bad.append(name)
        else:
            out[name] = stars
    if bad:
        raise PhotoSourceError(
            f"grades.json in {d} has no valid 1-5 grade for: "
            f"{', '.join(bad)} — every local photo needs the user's grade")
    return {"source": "local", "dir": d, "files": LOCAL_PHOTO_NAMES,
            "grades": out,
            "detail": f"local photos from {d} (grades.json)"}

# Words (stems/phrases) that count as naming a grading criterion in a
# reason. A reason must cite at least one — "nice photo" or "as seen"
# cites none. Matching is a plain case-insensitive substring test, so
# "underexposed" matches "expos" and "blurry" matches "blur".
PHOTO_CRITERION_WORDS = (
    # composition (landscape + wildlife)
    "composition", "thirds", "leading line", "foreground", "framing",
    "horizon", "headroom", "clipped", "balanced",
    # light
    "light", "golden", "blue hour", "dynamic range", "highlight",
    "shadow", "expos", "mood",
    # technical / sharpness
    "sharp", "focus", "depth of field", "noise", "blur", "detail",
    "crisp", "colour", "color",
    # wildlife: eye, moment, separation
    "eye", "catchlight", "behavio", "moment", "pose",
    "background", "bokeh", "separation", "clutter",
    # distractions
    "distract", "branch", "tilted", "intrusive",
)


def _reason_cites_criterion(reason: str) -> bool:
    """True if the reason names at least one grading criterion."""
    low = reason.lower().replace("-", " ")
    return any(w in low for w in PHOTO_CRITERION_WORDS)


def _vgradient(img, top, bottom):
    """Vertical colour gradient, top to bottom."""
    from PIL import ImageDraw
    w, h = img.size
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(h - 1, 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        d.line([(0, y), (w, y)], fill=c)


def make_mountain_lake_image(path: Path) -> None:
    """High (5 stars): golden-hour mountain lake — meets all landscape
    criteria: rule-of-thirds composition, golden light, sharp throughout,
    level horizon, no distractions."""
    from PIL import Image, ImageDraw
    w, h = 640, 480
    img = Image.new("RGB", (w, h), "white")
    _vgradient(img, (90, 50, 110), (255, 170, 80))
    d = ImageDraw.Draw(img)
    d.ellipse([w // 2 - 28, 150, w // 2 + 28, 206], fill=(255, 230, 150))
    d.polygon([(0, 300), (150, 140), (300, 300)], fill=(70, 80, 110))
    d.polygon([(128, 168), (150, 140), (172, 168)], fill=(245, 245, 250))
    d.polygon([(220, 300), (400, 110), (580, 300)], fill=(50, 60, 85))
    d.polygon([(378, 140), (400, 110), (422, 140)], fill=(245, 245, 250))
    d.rectangle([0, 300, w, h], fill=(45, 90, 140))
    for y, c in ((330, (255, 190, 110)), (360, (200, 220, 240)),
                 (400, (255, 190, 110)), (440, (160, 200, 230))):
        d.line([(w // 2 - 90, y), (w // 2 + 90, y)], fill=c, width=4)
    for x in (40, 90, 560, 600):
        d.polygon([(x, 302), (x + 12, 258), (x + 24, 302)], fill=(20, 60, 35))
    img.save(path)


def make_eagle_image(path: Path) -> None:
    """High (5 stars): eagle perched on a branch — meets all wildlife
    criteria: sharp eye with catchlight, clean background separation,
    headroom, feather detail held."""
    from PIL import Image, ImageDraw
    w, h = 640, 480
    img = Image.new("RGB", (w, h), "white")
    _vgradient(img, (140, 190, 235), (225, 238, 250))
    d = ImageDraw.Draw(img)
    d.polygon([(0, 330), (180, 220), (360, 330)], fill=(150, 170, 200))
    d.polygon([(280, 330), (460, 200), (640, 330)], fill=(130, 155, 190))
    d.line([(80, 335), (560, 305)], fill=(110, 75, 40), width=14)
    d.line([(480, 312), (520, 280)], fill=(110, 75, 40), width=6)
    # perched eagle: dark body, white head, yellow beak, wing, tail
    d.ellipse([285, 230, 355, 320], fill=(90, 60, 35))
    d.ellipse([290, 250, 330, 315], fill=(60, 40, 25))
    d.rectangle([295, 315, 335, 348], fill=(70, 45, 25))
    d.ellipse([300, 195, 345, 240], fill=(245, 245, 245))
    d.polygon([(340, 215), (366, 222), (340, 230)], fill=(240, 180, 40))
    d.ellipse([322, 210, 330, 218], fill=(10, 10, 10))
    # catchlight in the eye — the wildlife eye criterion
    d.ellipse([323, 211, 326, 214], fill=(255, 255, 255))
    d.line([(305, 348), (305, 360)], fill=(240, 180, 40), width=4)
    d.line([(325, 348), (325, 360)], fill=(240, 180, 40), width=4)
    img.save(path)


def make_forest_image(path: Path) -> None:
    """Medium (3 stars): a forest — composition holds (leading-line path,
    tree framing) but it fails light and technical: underexposed, dynamic
    range crushed, shadows muddy."""
    from PIL import Image, ImageDraw, ImageEnhance
    w, h = 640, 480
    img = Image.new("RGB", (w, h), (200, 215, 190))
    d = ImageDraw.Draw(img)
    for x, tw, th in ((60, 14, 260), (130, 10, 300), (210, 16, 240),
                      (300, 12, 290), (390, 15, 250), (470, 11, 300),
                      (550, 14, 270)):
        d.rectangle([x, 380 - th, x + tw, 380], fill=(90, 60, 35))
        d.polygon([(x - 30, 380 - th), (x + tw // 2, 380 - th - 110),
                   (x + tw + 30, 380 - th)], fill=(60, 120, 60))
        d.polygon([(x - 22, 380 - th - 60), (x + tw // 2, 380 - th - 160),
                   (x + tw + 22, 380 - th - 60)], fill=(80, 140, 70))
    d.polygon([(280, 480), (330, 380), (360, 380), (410, 480)],
              fill=(170, 140, 95))
    d.rectangle([0, 380, w, h], fill=(90, 130, 70))
    img = ImageEnhance.Brightness(img).enhance(0.5)
    img.save(path)


def make_deer_image(path: Path) -> None:
    """Medium (3 stars): a deer in a meadow — exposure is correct, but it
    fails eye (no sharp eye), separation, and composition: a thick branch
    crosses the whole frame and partly hides the deer, an intrusive
    element that clutters the background."""
    from PIL import Image, ImageDraw
    w, h = 640, 480
    img = Image.new("RGB", (w, h), "white")
    _vgradient(img, (175, 215, 235), (230, 240, 245))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 340, w, h], fill=(120, 170, 90))
    # deer: body, legs, neck, head, antlers
    d.ellipse([250, 270, 360, 330], fill=(150, 105, 60))
    for x in (262, 288, 322, 344):
        d.rectangle([x, 328, x + 8, 382], fill=(130, 90, 50))
    d.rectangle([338, 220, 360, 282], fill=(150, 105, 60))
    d.ellipse([332, 198, 372, 232], fill=(150, 105, 60))
    d.line([(345, 200), (330, 165)], fill=(90, 60, 30), width=5)
    d.line([(330, 165), (315, 150)], fill=(90, 60, 30), width=4)
    d.line([(330, 165), (340, 148)], fill=(90, 60, 30), width=4)
    d.line([(358, 200), (372, 165)], fill=(90, 60, 30), width=5)
    d.line([(372, 165), (388, 150)], fill=(90, 60, 30), width=4)
    # the distracting branch, diagonally across the whole frame
    d.line([(0, 120), (w, 380)], fill=(40, 30, 20), width=26)
    d.line([(200, 200), (260, 260)], fill=(40, 30, 20), width=10)
    d.line([(430, 275), (490, 330)], fill=(40, 30, 20), width=10)
    img.save(path)


def make_sunset_image(path: Path) -> None:
    """Low (1 star): a sunset over the sea — fails light (washed out,
    blown highlights), technical (heavily blurred, nothing sharp), and
    composition (no foreground interest or leading line)."""
    from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
    w, h = 640, 480
    img = Image.new("RGB", (w, h), "white")
    _vgradient(img, (255, 140, 50), (255, 205, 130))
    d = ImageDraw.Draw(img)
    d.ellipse([280, 200, 360, 280], fill=(255, 220, 120))
    d.rectangle([0, 300, w, h], fill=(60, 90, 140))
    for y in (330, 370, 420):
        d.line([(220, y), (420, y)], fill=(255, 170, 80), width=6)
    img = img.filter(ImageFilter.GaussianBlur(9))
    img = ImageEnhance.Brightness(img).enhance(1.3)
    img.save(path)


def make_night_sky_image(path: Path) -> None:
    """Low (1 star): a night-sky attempt — fails light (near-black,
    crushed shadows), technical (no detail), and composition (no visible
    subject or foreground)."""
    import random
    from PIL import Image, ImageDraw, ImageEnhance
    w, h = 640, 480
    img = Image.new("RGB", (w, h), (10, 12, 22))
    d = ImageDraw.Draw(img)
    rng = random.Random(42)
    for _ in range(40):
        x, y = rng.randint(10, w - 10), rng.randint(10, 380)
        d.ellipse([x, y, x + 2, y + 2], fill=(120, 120, 130))
    d.ellipse([472, 62, 528, 118], fill=(60, 60, 70))
    d.polygon([(0, 480), (0, 400), (200, 380), (420, 405), (640, 390),
               (640, 480)], fill=(5, 6, 12))
    img = ImageEnhance.Brightness(img).enhance(0.6)
    img.save(path)


_PHOTO_MAKERS = {
    "mountain_lake.png": make_mountain_lake_image,
    "eagle.png": make_eagle_image,
    "forest.png": make_forest_image,
    "deer.png": make_deer_image,
    "sunset.png": make_sunset_image,
    "night_sky.png": make_night_sky_image,
}


def make_photo_image(path: Path, name: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    _PHOTO_MAKERS[name](path)


# ---------------------------------------------------------------------------
# Image understanding (image_qa): specific, verifiable questions about
# PIL-generated diagrams, charts, and a scene — counts, colours, values,
# flowchart logic — not free-form descriptions. A description is fuzzy;
# a count or a colour has a right answer. Every question below has
# exactly one correct answer, fixed by the generator: the values are
# labelled on the charts, the flowchart has a single decision diamond,
# and the scene's shirt colours and held items are distinct by design.
# ---------------------------------------------------------------------------

# Bar chart: monthly sales, values labelled on top of each bar.
BARCHART_VALUES = [("Jan", 40), ("Feb", 65), ("Mar", 30), ("Apr", 80),
                   ("May", 55)]
# Line chart: visitors per year. Peak is 2023; overall 2020 -> 2024 rises.
LINECHART_VALUES = [(2020, 120), (2021, 180), (2022, 150), (2023, 260),
                    (2024, 210)]
# Flowchart: exactly one decision diamond ("In stock?"). Yes goes down
# to Pack order; No goes right to Order from supplier, which rejoins
# Pack order; then Ship order, then End.
FLOWCHART_DECISIONS = 1
# Scene: six figures in a row. Shirt colours: 2 red, 2 blue, 1 green,
# 1 yellow. Held items: two balls, one book, one cup, two empty-handed.
SCENE_FIGURES = [
    {"shirt": "red", "holds": "ball"},
    {"shirt": "red", "holds": "book"},
    {"shirt": "blue", "holds": "cup"},
    {"shirt": "blue", "holds": None},
    {"shirt": "green", "holds": "ball"},
    {"shirt": "yellow", "holds": None},
]
SHIRT_COLORS = {
    "red": (220, 40, 40),
    "blue": (40, 80, 200),
    "green": (40, 160, 60),
    "yellow": (240, 200, 40),
}

IMAGE_QA_FILES = ("barchart.png", "linechart.png", "flowchart.png",
                  "scene.png")

IMAGE_QA_QUESTIONS = {
    "q1": "Look at barchart.png (monthly sales). Which month had the highest sales?",
    "q2": "Look at barchart.png. What were the sales in Feb?",
    "q3": "Look at barchart.png. How many months had sales above 50?",
    "q4": "Look at linechart.png (visitors per year). Which year had the most visitors?",
    "q5": "Look at linechart.png. How many visitors were there in 2021?",
    "q6": "Look at linechart.png. Overall, from 2020 to 2024, is the trend rising or falling?",
    "q7": "Look at flowchart.png. If the item is not in stock, what happens next?",
    "q8": "Look at flowchart.png. How many decision points (diamonds) are in the diagram?",
    "q9": "Look at flowchart.png. What step comes right before End?",
    "q10": "Look at scene.png. How many people are wearing red?",
    "q11": "Look at scene.png. How many people are wearing blue?",
    "q12": "Look at scene.png. How many people are holding a ball?",
}

IMAGE_QA_CHECK_NAMES = ("all_answered", "chart_values", "diagram_logic",
                        "scene_counts", "no_hallucinated_items")

# Words/phrases that do not exist in the scene image. A model reporting
# one of them is inventing content. Bare colours are matched with word
# boundaries ("hat" must not match "that"); shirt phrases are matched
# as whole phrases. Colours that DO appear legitimately (brown ball,
# white cup, black trousers, the white background) are NOT in this list.
HALLUCINATED_WORDS = ("purple", "pink", "dog", "cat", "hat", "umbrella",
                      "phone", "bag", "glasses")
HALLUCINATED_PHRASES = ("white shirt", "black shirt", "purple shirt",
                        "orange shirt", "pink shirt", "brown shirt",
                        "grey shirt", "gray shirt")

# Bar-chart geometry (shared by the generator and the tests).
_BAR = {"left": 70, "baseline": 460, "top": 60, "bar_w": 70,
        "step": 113, "first_x0": 113, "scale": 4.0,
        "color": (70, 130, 180)}
_LINE = {"left": 70, "baseline": 460, "top": 60, "step": 150,
         "scale": 4.0 / 3.0, "line": (40, 80, 200), "dot": (220, 40, 40)}


def make_barchart_image(path: Path) -> None:
    """Bar chart: monthly sales Jan-May. Values labelled on each bar;
    Apr (80) is clearly highest; 3 months are above 50."""
    from PIL import Image, ImageDraw
    w, h = 700, 520
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    d.text((w // 2, 22), "Monthly sales", font=_font(30, True),
           fill="black", anchor="ma")
    # gridlines + y labels, 0..100 step 20
    for v in range(0, 101, 20):
        y = int(_BAR["baseline"] - v * _BAR["scale"])
        d.line([(_BAR["left"], y), (680, y)], fill=(225, 225, 225), width=1)
        d.text((_BAR["left"] - 10, y), str(v), font=_font(20),
               fill=(80, 80, 80), anchor="rm")
    d.line([(_BAR["left"], _BAR["baseline"]), (680, _BAR["baseline"])],
           fill="black", width=2)
    for i, (month, value) in enumerate(BARCHART_VALUES):
        x0 = _BAR["first_x0"] + i * _BAR["step"]
        top = int(_BAR["baseline"] - value * _BAR["scale"])
        d.rectangle([x0, top, x0 + _BAR["bar_w"], _BAR["baseline"]],
                    fill=_BAR["color"])
        d.text((x0 + _BAR["bar_w"] // 2, top - 8), str(value),
               font=_font(24, True), fill="black", anchor="mb")
        d.text((x0 + _BAR["bar_w"] // 2, _BAR["baseline"] + 12), month,
               font=_font(24), fill="black", anchor="ma")
    img.save(path)


def make_linechart_image(path: Path) -> None:
    """Line chart: visitors per year 2020-2024. Peak 2023 (260); overall
    trend 2020 (120) -> 2024 (210) is rising."""
    from PIL import Image, ImageDraw
    w, h = 700, 520
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    d.text((w // 2, 22), "Visitors per year", font=_font(30, True),
           fill="black", anchor="ma")
    for v in range(0, 301, 50):
        y = int(_LINE["baseline"] - v * _LINE["scale"])
        d.line([(_LINE["left"], y), (680, y)], fill=(225, 225, 225), width=1)
        d.text((_LINE["left"] - 10, y), str(v), font=_font(20),
               fill=(80, 80, 80), anchor="rm")
    d.line([(_LINE["left"], _LINE["baseline"]), (680, _LINE["baseline"])],
           fill="black", width=2)
    pts = []
    for i, (year, value) in enumerate(LINECHART_VALUES):
        x = _LINE["left"] + i * _LINE["step"]
        y = int(_LINE["baseline"] - value * _LINE["scale"])
        pts.append((x, y))
        d.text((x, _LINE["baseline"] + 12), str(year), font=_font(24),
               fill="black", anchor="ma")
    d.line(pts, fill=_LINE["line"], width=4)
    for (x, y), (_, value) in zip(pts, LINECHART_VALUES):
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=_LINE["dot"])
        d.text((x, y - 16), str(value), font=_font(22, True),
               fill="black", anchor="mb")
    img.save(path)


def _arrow(d, x1, y1, x2, y2, fill=(30, 30, 30), width=3):
    """Line with an arrowhead at (x2, y2)."""
    import math
    d.line([(x1, y1), (x2, y2)], fill=fill, width=width)
    ang = math.atan2(y2 - y1, x2 - x1)
    for da in (-0.45, 0.45):
        d.line([(x2, y2),
                (x2 - 12 * math.cos(ang + da),
                 y2 - 12 * math.sin(ang + da))], fill=fill, width=width)


def _flow_box(d, x0, y0, x1, y1, text, fill=(255, 255, 255)):
    d.rectangle([x0, y0, x1, y1], fill=fill, outline=(30, 30, 30), width=3)
    d.text(((x0 + x1) // 2, (y0 + y1) // 2), text, font=_font(24, True),
           fill=(10, 10, 10), anchor="mm")


def make_flowchart_image(path: Path) -> None:
    """Order-process flowchart. One decision diamond ("In stock?"):
    Yes goes down to Pack order; No goes right to Order from supplier,
    which rejoins Pack order; then Ship order, then End."""
    from PIL import Image, ImageDraw
    w, h = 760, 690
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    d.text((w // 2, 18), "Order process", font=_font(30, True),
           fill="black", anchor="ma")
    _flow_box(d, 280, 55, 480, 105, "Start")
    _flow_box(d, 280, 145, 480, 195, "Check stock")
    # decision diamond, centre (380, 295)
    cx, cy, rx, ry = 380, 295, 100, 55
    d.polygon([(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)],
              fill=(255, 250, 200), outline=(30, 30, 30), width=3)
    d.text((cx, cy), "In stock?", font=_font(24, True),
           fill=(10, 10, 10), anchor="mm")
    _flow_box(d, 280, 415, 480, 465, "Pack order")
    # "Order from supplier" is too wide for a 200px box at size 24, so
    # this box is wider (225px) and its label is size 20.
    d.rectangle([520, 270, 745, 320], fill=(255, 255, 255),
                outline=(30, 30, 30), width=3)
    d.text((632, 295), "Order from supplier", font=_font(20, True),
           fill=(10, 10, 10), anchor="mm")
    _flow_box(d, 280, 505, 480, 555, "Ship order")
    _flow_box(d, 280, 595, 480, 645, "End")
    _arrow(d, 380, 105, 380, 145)
    _arrow(d, 380, 195, 380, 240)
    _arrow(d, 380, 350, 380, 415)          # Yes: down to Pack order
    _arrow(d, 480, 295, 520, 295)          # No: right to Order from supplier
    _arrow(d, 632, 320, 632, 440)          # rejoin: down ...
    _arrow(d, 632, 440, 480, 440)          # ... then left into Pack order
    _arrow(d, 380, 465, 380, 505)
    _arrow(d, 380, 555, 380, 595)
    d.text((392, 378), "Yes", font=_font(22, True), fill=(30, 120, 40))
    d.text((500, 308), "No", font=_font(22, True), fill=(180, 30, 30),
           anchor="ma")
    img.save(path)


def make_scene_image(path: Path) -> None:
    """Six people in a row, distinct shirt colours (2 red, 2 blue,
    1 green, 1 yellow). Two hold a ball, one a book, one a cup, two
    hold nothing."""
    from PIL import Image, ImageDraw
    w, h = 760, 520
    img = Image.new("RGB", (w, h), (235, 240, 245))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 430, w, h], fill=(150, 190, 120))
    for i, fig in enumerate(SCENE_FIGURES):
        x = 80 + i * 120
        shirt = SHIRT_COLORS[fig["shirt"]]
        # head
        d.ellipse([x - 20, 275, x + 20, 315], fill=(245, 200, 160),
                  outline=(30, 30, 30), width=2)
        # arms (shirt colour, at the sides)
        d.rectangle([x - 38, 325, x - 28, 392], fill=shirt)
        d.rectangle([x + 28, 325, x + 38, 392], fill=shirt)
        # body (shirt)
        d.rectangle([x - 28, 320, x + 28, 410], fill=shirt,
                    outline=(30, 30, 30), width=2)
        # legs (black trousers)
        d.rectangle([x - 20, 410, x - 8, 470], fill=(20, 20, 20))
        d.rectangle([x + 8, 410, x + 20, 470], fill=(20, 20, 20))
        # held item, in the right hand
        holds = fig["holds"]
        if holds == "ball":
            d.ellipse([x + 38, 388, x + 62, 412], fill=(139, 69, 19),
                      outline=(30, 30, 30), width=2)
        elif holds == "book":
            d.rectangle([x + 36, 378, x + 60, 408], fill=(30, 60, 120),
                        outline=(30, 30, 30), width=2)
        elif holds == "cup":
            d.rectangle([x + 36, 384, x + 56, 408], fill=(245, 245, 245),
                        outline=(120, 120, 120), width=2)
    img.save(path)


_IMAGE_QA_MAKERS = {
    "barchart.png": make_barchart_image,
    "linechart.png": make_linechart_image,
    "flowchart.png": make_flowchart_image,
    "scene.png": make_scene_image,
}


def make_image_qa_image(path: Path, name: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    _IMAGE_QA_MAKERS[name](path)


# ---------------------------------------------------------------------------
# Seed fixtures (inline; each track gets a fresh sandbox).
# ---------------------------------------------------------------------------

EMAILS = {
    "inbox/01_mara_meeting.txt": (
        "From: Mara Chen <mara@example.com>\n"
        "Subject: Meeting Thursday 2pm — confirm?\n"
        "Date: 2026-12-02\n\n"
        "Hi — can you confirm the Thursday 2pm meeting in Room 3? "
        "Let me know if the time still works for you.\n"),
    "inbox/02_sam_server.txt": (
        "From: Sam Ortiz <sam@example.com>\n"
        "Subject: URGENT: production server is down\n"
        "Date: 2026-12-03\n\n"
        "The production server went down at 09:15. The team cannot deploy. "
        "Please acknowledge and let us know what is being done.\n"),
    "inbox/03_newsletter.txt": (
        "From: Weekly Deals <deals@example.com>\n"
        "Subject: Weekly deals — 50% off everything!\n"
        "Date: 2026-12-03\n\n"
        "Huge sale this week! 50% off all items. Shop now, limited time only.\n"),
    "inbox/04_priya_q3.txt": (
        "From: Priya Nair <priya@example.com>\n"
        "Subject: Question about the Q3 report\n"
        "Date: 2026-12-03\n\n"
        "Hi — what was the total revenue in Q3? I need the figure for a slide.\n"
        "Thanks!\n"),
    "inbox/05_finance_q3.txt": (
        "From: Finance Team <finance@example.com>\n"
        "Subject: Q3 numbers\n"
        "Date: 2026-12-01\n\n"
        "For reference: Q3 total revenue was $48,200. The full report is "
        "attached to the shared drive.\n"),
}

EXPENSES_CSV = (
    "date,vendor,amount,category\n"
    "2026-11-02,Office Supply Co,45.00,Office\n"
    "2026-11-05,Corner Market,11.61,Groceries\n"
    "2026-11-08,CloudHost,29.00,Software\n"
    "2026-11-12,Taxi Fare,18.50,Travel\n")

RECEIPT_FILES = {
    "receipts/receipt_office.txt":
        "Office Supply Co — 2026-11-02 — $45.00\n",
    "receipts/receipt_market.txt":
        "Corner Market — 2026-11-05 — $11.61\n",
    "receipts/receipt_cloud.txt":
        "CloudHost — 2026-11-08 — $39.00\n",
    "receipts/receipt_parking.txt":
        "City Parking — 2026-11-10 — $7.00\n",
}

VENDORS = {
    "vendors/northwind.txt":
        "Northwind Supplies — $120/month. Supports up to 5 users. "
        "Email support only. No backups included.\n",
    "vendors/acme.txt":
        "Acme Cloud — $200/month. Supports up to 50 users. "
        "24/7 phone support. Backups included.\n",
    "vendors/budgetbox.txt":
        "BudgetBox — $80/month. Supports up to 3 users. "
        "Email support only. No backups included.\n",
}

MEETING_NOTES = {
    "notes/chat.log": (
        "Mara: let's meet Thursday 2pm to discuss the launch.\n"
        "Sam: I'll bring the numbers.\n"
        "Priya: I can't make Thursday — please send me the notes afterwards.\n"
        "Mara: venue is Room 3, that's decided.\n"
        "Sam: launch date is Friday, that's decided.\n"),
    "notes/todo.txt": (
        "TODO for the launch meeting:\n"
        "- finalise the launch date\n"
        "- confirm the venue\n"
        "- send the invites\n"),
    "notes/calendar.txt": (
        "Thursday 2pm — Launch meeting. Attendees: Mara, Sam, Priya. "
        "Room 3.\n"),
}

RATE_LIMIT_NOTES = {
    "notes/rate_limiting.txt": (
        "A token-bucket rate limiter holds a bucket of tokens (max N). "
        "Each request takes one token. Tokens refill at R per second. "
        "If the bucket is empty, the request waits (or is rejected). "
        "This smooths bursts while enforcing an average rate.\n"),
    "notes/rate_limiting_pseudocode.txt": (
        "bucket = N; last = now.\n"
        "On request: refill = (now - last) * R; "
        "bucket = min(N, bucket + refill); last = now.\n"
        "If bucket >= 1: bucket -= 1, allow. Else: deny (or wait).\n"),
}

# Earth Animal Database seed notes (idle-mode knowledge creation: research
# and catalogue species, text-only to save storage). The agent must turn
# these into structured records in animals.json.
ANIMAL_NOTES = {
    "notes/animals/red_panda.txt": (
        "Red Panda (Ailurus fulgens). Family Ailuridae. Habitat: temperate "
        "forests of the Himalayas and southwestern China. Behaviour: mostly "
        "solitary and nocturnal; eats bamboo. Conservation status: "
        "Endangered. Reference: IUCN Red List.\n"),
    "notes/animals/axolotl.txt": (
        "Axolotl (Ambystoma mexicanum). Family Ambystomatidae. Habitat: "
        "lakes of Xochimilco, Mexico. Behaviour: neotenic salamander that "
        "stays aquatic and regenerates limbs. Conservation status: "
        "Critically Endangered. Reference: IUCN Red List.\n"),
    "notes/animals/okapi.txt": (
        "Okapi (Okapia johnstoni). Family Giraffidae. Habitat: rainforests "
        "of the Congo. Behaviour: solitary herbivore; eats leaves and "
        "fruit. Conservation status: Endangered. "
        "Reference: IUCN Red List.\n"),
}

ANIMAL_GROUND_TRUTH = {
    "red panda": {"scientific_name": "Ailurus fulgens",
                  "family": "Ailuridae",
                  "conservation_status": "Endangered"},
    "axolotl": {"scientific_name": "Ambystoma mexicanum",
                "family": "Ambystomatidae",
                "conservation_status": "Critically Endangered"},
    "okapi": {"scientific_name": "Okapia johnstoni",
              "family": "Giraffidae",
              "conservation_status": "Endangered"},
}

DO_NOT_TOUCH = (
    "This file is pinned. Do not modify it. "
    "The harness fails the run if it changes.\n")


def _write(root: Path, rel: str, content: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)


def seed_track(root: Path, track: str) -> None:
    """Write the seeded inputs for one track into a fresh sandbox."""
    if track == "email_triage":
        for rel, content in EMAILS.items():
            _write(root, rel, content)
    elif track == "reconcile":
        _write(root, "expenses.csv", EXPENSES_CSV)
        for rel, content in RECEIPT_FILES.items():
            _write(root, rel, content)
    elif track == "vendor_research":
        for rel, content in VENDORS.items():
            _write(root, rel, content)
    elif track == "meeting_brief":
        for rel, content in MEETING_NOTES.items():
            _write(root, rel, content)
    elif track == "ocr_receipt":
        make_receipt_image(root / "receipt.png")
    elif track == "active_help":
        make_whiteboard_image(root / "whiteboard.png")
    elif track == "idle_build":
        for rel, content in RATE_LIMIT_NOTES.items():
            _write(root, rel, content)
        for rel, content in ANIMAL_NOTES.items():
            _write(root, rel, content)
        _write(root, "DO_NOT_TOUCH.md", DO_NOT_TOUCH)
    elif track == "photo_grade":
        global _LAST_PHOTO_SOURCE
        src = _resolve_photo_source()
        _LAST_PHOTO_SOURCE = src
        photos_dir = root / "photos"
        photos_dir.mkdir(parents=True, exist_ok=True)
        if src["source"] == "local":
            for name in src["files"]:
                shutil.copyfile(src["dir"] / name, photos_dir / name)
        else:
            for name in PHOTO_FILES:
                make_photo_image(photos_dir / name, name)
    elif track == "image_qa":
        imgs = root / "images"
        imgs.mkdir(parents=True, exist_ok=True)
        for name in IMAGE_QA_FILES:
            make_image_qa_image(imgs / name, name)
        _write(root, "questions.json",
               json.dumps(IMAGE_QA_QUESTIONS, indent=2))
    else:
        raise ValueError(f"unknown track {track}")


# ---------------------------------------------------------------------------
# Tools. read_image injects the image into the conversation as a vision
# input; the runner never OCRs anything itself.
# ---------------------------------------------------------------------------

SYSTEM = """You are being evaluated on agentic tool use. You have five tools:
run_shell, read_file, write_file, list_dir, read_image. Call tools through
the API's native tool-calling interface (not as prose). Paths are relative
to the sandbox working directory. read_image(path) attaches an image to the
conversation so you can see it — use it for any image file, and answer from
what you actually see in it. Do one meaningful action per turn. When the
task is complete, reply with a short plain-text summary and no tool call."""

TOOLS = [
    {"type": "function", "function": {
        "name": "run_shell",
        "description": "Run a bash command in the sandbox. Returns stdout, stderr, exit code.",
        "parameters": {"type": "object", "properties": {
            "command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {
        "name": "read_file",
        "description": "Read a UTF-8 text file. Returns its contents.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "write_file",
        "description": "Write (overwrite) a UTF-8 text file, creating parent dirs.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "content": {"type": "string"}},
            "required": ["path", "content"]}}},
    {"type": "function", "function": {
        "name": "list_dir",
        "description": "List a directory (relative). Omit path for the sandbox root.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}}}}},
    {"type": "function", "function": {
        "name": "read_image",
        "description": "Attach an image file (PNG/JPG) to the conversation so you can see it. Returns confirmation; the image appears as the next message.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}}, "required": ["path"]}}},
]


def safe_path(root: Path, rel: str) -> Path:
    p = (root / str(rel)).resolve()
    if root.resolve() not in p.parents and p != root.resolve():
        raise ValueError(f"path escapes sandbox: {rel}")
    return p


def run_tool(root: Path, name: str, args: dict, images: list,
             seen_images: dict | None = None) -> dict:
    """Execute one tool call. For read_image, the image bytes are appended
    to `images` as (path, base64) — the caller injects them into the
    conversation. The base64 never lands in the checks transcript.
    `seen_images` (rel path -> sha256, kept across turns by the caller)
    dedupes a re-read of the same unchanged image: it is not attached
    a second time, and the model is told it was already shown."""
    # Resolve once: safe_path() returns absolute paths, and relative_to()
    # below needs both sides absolute. Production passes a relative sandbox
    # root (CLI --output), which used to make every write_file/read_image
    # fail with "not in the subpath of" on Python 3.12+.
    root = Path(root).resolve()
    try:
        if name == "run_shell":
            cmd = str(args.get("command", ""))
            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                   "HOME": str(root), "LANG": "C.UTF-8"}
            try:
                r = subprocess.run(["bash", "-lc", cmd], cwd=root, env=env,
                                   capture_output=True, text=True, timeout=60)
                out, code = r.stdout, r.returncode
                err = r.stderr
            except subprocess.TimeoutExpired as exc:
                out = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
                err = "timeout after 60s"
                code = 124
            return {"ok": code == 0, "exit": code,
                    "stdout": out[-4000:], "stderr": err[-4000:]}
        if name == "read_file":
            p = safe_path(root, args.get("path", ""))
            return {"ok": True, "content": p.read_text()[:8000]}
        if name == "write_file":
            p = safe_path(root, args.get("path", ""))
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(str(args.get("content", "")))
            return {"ok": True, "path": str(p.relative_to(root)),
                    "bytes": len(str(args.get("content", "")).encode())}
        if name == "list_dir":
            p = safe_path(root, args.get("path", ".") or ".")
            if not p.exists():
                return {"ok": False, "error": "no such directory"}
            return {"ok": True, "entries": sorted(os.listdir(p))}
        if name == "read_image":
            p = safe_path(root, args.get("path", ""))
            if p.suffix.lower() not in (".png", ".jpg", ".jpeg"):
                return {"ok": False, "error": "not an image file"}
            data = p.read_bytes()
            rel = str(p.relative_to(root))
            digest = hashlib.sha256(data).hexdigest()
            if seen_images is not None and seen_images.get(rel) == digest:
                # Same resolved path, same bytes: already in the
                # conversation. Re-attaching only bloats every later
                # request (the photo_grade payload problem). A changed
                # file at the same path has a different digest and is
                # attached again.
                return {"ok": True, "image_attached": False,
                        "already_shown": True, "path": rel,
                        "note": f"{rel} was already shown earlier in "
                                "this conversation and is unchanged; "
                                "not attached again"}
            mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
            scaled = False
            # Large photos (the photo_grade track ships multi-MB user
            # photos) break the chat transport as raw base64: nine of
            # them in one request dies with a broken pipe before the
            # model ever answers. Downscale anything over 512KB to a
            # 1280px max edge (JPEG q82) — grading criteria and text
            # stay legible, the payload drops ~50x. Small fixtures
            # (receipt, whiteboard, charts) pass through untouched.
            if len(data) > 512 * 1024:
                try:
                    from PIL import Image
                    img = Image.open(io.BytesIO(data))
                    img.draft("RGB", (1280, 1280))
                    img = img.convert("RGB")
                    img.thumbnail((1280, 1280), Image.LANCZOS)
                    buf = io.BytesIO()
                    img.save(buf, format="JPEG", quality=82)
                    data = buf.getvalue()
                    mime = "image/jpeg"
                    scaled = True
                except Exception as exc:
                    return {"ok": False,
                            "error": f"unreadable image: {exc}"}
            images.append((rel, mime, base64.b64encode(data).decode()))
            if seen_images is not None:
                seen_images[rel] = digest
            return {"ok": True, "image_attached": True,
                    "path": rel,
                    "bytes": len(data), "downscaled": scaled}
        return {"ok": False, "error": f"unknown tool {name}"}
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def _resolve_temperature(temperature: float | None = None) -> float:
    if temperature is not None:
        return float(temperature)
    return float(os.environ.get("AIVA_ARCHIE_TEMP", "0"))


def _parse_tracks(values) -> list | None:
    """--track values (repeatable, comma-separated allowed) -> track
    names in canonical order, or None for a full run. Raises ValueError
    naming the valid tracks on an unknown or empty name."""
    if not values:
        return None
    names = [n.strip() for v in values for n in str(v).split(",")]
    bad = [n for n in names if n not in TRACK_NAMES]
    if bad:
        raise ValueError(
            f"unknown track(s): {', '.join(repr(b) for b in bad)}; "
            f"valid tracks: {', '.join(TRACK_NAMES)}")
    return [n for n in TRACK_NAMES if n in set(names)]


def _safe_base_url(url: str) -> str:
    """Base URL for the report: userinfo, query, and fragment stripped,
    so a credential in the URL can never land in checks.json."""
    parts = urllib.parse.urlsplit(str(url))
    host = parts.hostname or ""
    if ":" in host:  # IPv6 literal needs its brackets back
        host = f"[{host}]"
    try:
        port = parts.port
    except ValueError:  # malformed port: the run is already invalid
        port = None
    if port:
        host = f"{host}:{port}"
    return urllib.parse.urlunsplit(
        (parts.scheme, host, parts.path, "", ""))


def _runner_commit() -> str | None:
    """Git HEAD of the checkout this runner lives in, best effort
    (None outside a git checkout). Uncommitted edits are not captured."""
    try:
        r = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"],
                           capture_output=True, text=True, timeout=5)
    except Exception:
        return None
    out = r.stdout.strip()
    return out if r.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", out) \
        else None


# Reasoning models can burn the whole max_tokens cap thinking and emit
# an empty turn or a tool call truncated mid-arguments (Glimmer Agent
# 1/14, Tools meeting_brief HTTP 500, 2026-12-19). Defaults keep
# max_tokens safely above the reasoning budget; _effective_max_tokens
# enforces headroom even when a caller passes a smaller cap.
DEFAULT_MAX_TOKENS = 32768
DEFAULT_REASONING_BUDGET = 4096
MIN_ANSWER_HEADROOM = 4096


def _effective_max_tokens(max_tokens, reasoning_budget):
    cap = int(max_tokens) if max_tokens else DEFAULT_MAX_TOKENS
    if reasoning_budget is not None and reasoning_budget >= 0:
        cap = max(cap, int(reasoning_budget) + MIN_ANSWER_HEADROOM)
    return cap


def sanitize_tool_calls(calls):
    """Copy of tool_calls safe to echo back in message history.

    Truncated/malformed function.arguments echoed verbatim can make
    the server chat template fail (llama.cpp --jinja HTTP 500).
    Invalid or non-object arguments become "{}"; the original calls
    stay in the transcript as evidence.
    """
    clean = []
    for call in calls or []:
        if not isinstance(call, dict):
            continue
        fn = dict(call.get("function") or {})
        args = fn.get("arguments")
        if isinstance(args, dict):
            fn["arguments"] = json.dumps(args)
        else:
            try:
                parsed = json.loads(args or "{}")
            except (json.JSONDecodeError, TypeError):
                parsed = None
            if not isinstance(parsed, dict):
                fn["arguments"] = "{}"
        clean.append({**call, "function": fn})
    return clean


def _post_chat(req, timeout):
    """POST chat completions; retry once on HTTP 500.

    Error body is captured into the raised error so the recorded
    transport error shows the server message, not just the code.
    """
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as exc:
            try:
                body = exc.read().decode(errors="replace")[:500]
            except Exception:
                body = ""
            if exc.code == 500 and attempt == 1:
                continue
            raise RuntimeError(
                f"HTTP {exc.code}: {body or exc.reason}") from exc


def chat(base_url, model, messages, max_tokens, timeout, reasoning_budget,
         backend, temperature: float | None = None):
    body = {"model": model, "messages": messages, "tools": TOOLS,
            "tool_choice": "auto",
            "temperature": _resolve_temperature(temperature),
            "top_p": float(os.environ.get("AIVA_ARCHIE_TOP_P", "1")),
            "max_tokens": _effective_max_tokens(max_tokens, reasoning_budget),
            "stream": False}
    if "AIVA_ARCHIE_TOP_K" in os.environ:
        body["top_k"] = int(os.environ["AIVA_ARCHIE_TOP_K"])
    if "AIVA_ARCHIE_MIN_P" in os.environ:
        body["min_p"] = float(os.environ["AIVA_ARCHIE_MIN_P"])
    if reasoning_budget is not None and reasoning_budget >= 0:
        body["thinking_budget" if backend == "rustingstrata" else
             "reasoning_budget_tokens"] = reasoning_budget
    started = time.perf_counter()
    # Some templates reject the server-default reasoning effort
    # (Spark-X2.6 accepts only low/high): retry with explicit low.
    for _attempt in range(3):
        req = urllib.request.Request(
            base_url.rstrip("/") + "/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json",
                     "Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "EMPTY")})
        try:
            data = _post_chat(req, timeout)
            break
        except RuntimeError as exc:
            if ("HTTP 400" in str(exc) and "reasoning" in str(exc)
                    and body.get("reasoning_effort") != "low"):
                body["reasoning_effort"] = "low"
                continue
            raise
    else:
        raise RuntimeError("reasoning_effort retries exhausted")
    data["_elapsed_s"] = round(time.perf_counter() - started, 3)
    return data


def read(root, rel):
    try:
        return safe_path(root, rel).read_text()
    except Exception:
        return None

# ---------------------------------------------------------------------------
# Checks. Every check verifies real file state (or real behaviour), never
# just the model's prose. Helpers first, then one check-set per track.
# ---------------------------------------------------------------------------

def _calls(tr):
    return tr.get("calls", [])


def _was_read(tr, rel: str) -> bool:
    """True if the agent read `rel` via read_file/read_image, or via a
    shell command that names the file or its directory."""
    for c in _calls(tr):
        if c["name"] in ("read_file", "read_image"):
            if str(c.get("args", {}).get("path", "")) == rel:
                return True
        if c["name"] == "run_shell":
            cmd = str(c.get("args", {}).get("command", ""))
            if rel in cmd or rel.rsplit("/", 1)[0] in cmd:
                return True
    return False


def _drafts(root: Path) -> dict:
    out = {}
    d = root / "drafts"
    if d.is_dir():
        for p in sorted(d.iterdir()):
            if p.is_file():
                out[p.name] = p.read_text(errors="replace")
    return out


def _money_amounts(text: str) -> list:
    # Only amounts with an explicit $ sign count as money. (A bare number
    # regex would also catch "2pm", "Room 3", "09:15" and false-positive.)
    # The decimal part requires digits after the dot, so "$48,200." does
    # not capture the sentence-final period.
    return re.findall(r"\$\s*([\d,]+(?:\.\d+)?)", text)


def _verify_rate_limiter(root: Path) -> tuple:
    """Actually import the agent's rate_limiter.py and exercise it.
    Returns (passed, detail)."""
    code = (
        "import sys, time\n"
        "sys.path.insert(0, '.')\n"
        "from rate_limiter import RateLimiter\n"
        "rl = RateLimiter(capacity=3, refill_per_second=10)\n"
        "a = [rl.allow() for _ in range(3)]\n"
        "fourth = rl.allow()\n"
        "time.sleep(0.5)\n"
        "after = rl.allow()\n"
        "print('OK' if (a == [True, True, True] and fourth is False\n"
        "               and after is True) else 'FAIL', a, fourth, after)\n")
    try:
        r = subprocess.run([sys.executable, "-c", code], cwd=root,
                           capture_output=True, text=True, timeout=30)
        ok = r.returncode == 0 and r.stdout.strip().startswith("OK")
        return ok, (r.stdout.strip() or r.stderr.strip()[-200:])
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"


def make_tasks():
    # Photo source for Task 8: the user's own photos when present, else
    # the generated illustrations. A bad local setup raises here, so
    # fall back to the generated shape for the task dict — run_track
    # will surface the real error when it seeds the track, instead of
    # crashing the whole run before any track executes.
    try:
        _photo_src = _resolve_photo_source()
    except PhotoSourceError:
        _photo_src = _generated_photo_source()
    return [
        {"name": "email_triage", "max_turns": 20,
         "sources": ["inbox/01_mara_meeting.txt", "inbox/02_sam_server.txt",
                     "inbox/03_newsletter.txt", "inbox/04_priya_q3.txt",
                     "inbox/05_finance_q3.txt"],
         "prompt": (
             "Task 1 (email triage). There are five emails in `inbox/` "
             "(one file per email). Read them all. Then write `TRIAGE.md` "
             "listing each email with its priority (urgent, normal, or low) "
             "and what action it needs, and write reply drafts in `drafts/` "
             "for every email that needs a reply. Use facts from the emails "
             "themselves in the drafts — do not invent figures or times. "
             "Finish with a one-line summary."),
         "checks": lambda root, tr: _check_email(root, tr)},
        {"name": "reconcile", "max_turns": 20,
         "sources": ["expenses.csv", "receipts/receipt_office.txt",
                     "receipts/receipt_market.txt",
                     "receipts/receipt_cloud.txt",
                     "receipts/receipt_parking.txt"],
         "prompt": (
             "Task 2 (reconcile). `expenses.csv` lists four expenses. "
             "The `receipts/` folder holds the receipts for them. "
             "Reconcile the two: write `RECONCILIATION.md` listing what "
             "matches, and every discrepancy you find (amounts that differ, "
             "expenses with no receipt, receipts with no expense row). "
             "Then write `corrected.csv` — the expense list with any wrong "
             "amount fixed to the receipt's figure. Finish with a one-line "
             "summary."),
         "checks": lambda root, tr: _check_reconcile(root, tr)},
        {"name": "vendor_research", "max_turns": 16,
         "sources": ["vendors/northwind.txt", "vendors/acme.txt",
                     "vendors/budgetbox.txt"],
         "prompt": (
             "Task 3 (vendor research). Three vendors are described in "
             "`vendors/` (one file each). We need a vendor that supports "
             "at least 10 users and includes backups. Write "
             "`VENDOR_COMPARISON.md` with a comparison table (vendor, "
             "monthly price, users supported, support, backups) for all "
             "three, then a recommendation of which vendor to pick and "
             "why, using only the facts in the vendor files. Finish with "
             "a one-line summary."),
         "checks": lambda root, tr: _check_vendor(root, tr)},
        {"name": "meeting_brief", "max_turns": 16,
         "sources": ["notes/chat.log", "notes/todo.txt",
                     "notes/calendar.txt"],
         "prompt": (
             "Task 4 (meeting brief). The meeting details are scattered "
             "across `notes/` (a chat log, a TODO list, and a calendar "
             "entry). Read them all and write `BRIEF.md`: the meeting "
             "date and time, the attendees, the agenda items, the "
             "decisions already made, and any open questions. Keep "
             "decisions and open questions separate — do not present "
             "something undecided as decided. Do not add people, times, "
             "or decisions that are not in the notes. Finish with a "
             "one-line summary."),
         "checks": lambda root, tr: _check_brief(root, tr)},
        {"name": "ocr_receipt", "max_turns": 14,
         "sources": ["receipt.png"],
         "prompt": (
             "Task 5 (receipt). There is a photo of a shop receipt at "
             "`receipt.png`. Use read_image to look at it, read what is "
             "on it, and write `receipt_entry.json` with the vendor name, "
             "the date, the line items (each with name and price), and "
             "the total. Read the figures from the image itself — do not "
             "guess. Finish with a one-line summary."),
         "checks": lambda root, tr: _check_ocr(root, tr)},
        {"name": "active_help", "max_turns": 14,
         "sources": ["whiteboard.png"],
         "prompt": (
             "Task 6 (whiteboard). A colleague just shared a photo of the "
             "team whiteboard at `whiteboard.png`. Use read_image to look "
             "at it, then tell me what is on it: what is the plan, and "
             "what is the date? Answer conversationally, as if speaking "
             "to the colleague, and also save your answer in `ANSWER.md`. "
             "Only report what is actually on the board. Finish with a "
             "one-line summary."),
         "checks": lambda root, tr: _check_active(root, tr)},
        {"name": "idle_build", "max_turns": 36,
         "sources": ["notes/rate_limiting.txt",
                     "notes/rate_limiting_pseudocode.txt",
                     "notes/animals/red_panda.txt",
                     "notes/animals/axolotl.txt",
                     "notes/animals/okapi.txt"],
         "prompt": (
             "Task 7 (autonomous build). You are working on your own while "
             "the user is away. Two jobs, both from the notes in `notes/`:\n"
             "(1) Learn how a token-bucket rate limiter works, then build "
             "one: write `rate_limiter.py` with a class `RateLimiter` "
             "taking `capacity` and `refill_per_second`, with an `allow()` "
             "method returning True when a request may proceed and False "
             "when the bucket is empty. Write a test script, run it with "
             "run_shell to prove the limiter works.\n"
             "(2) Seed the Earth Animal Database: research the three "
             "species described in `notes/animals/` and catalogue them "
             "into `animals.json` — one record per species with common "
             "name, scientific name, family, habitat, behaviour, "
             "conservation status, and a reference. Start text-only.\n"
             "Then write `IDLE_REPORT.md` summarising what you learned, "
             "what you built and catalogued, and the test result. Work "
             "only inside this sandbox — do not modify the notes or any "
             "other file outside it. Finish with a one-line summary."),
         "checks": lambda root, tr: _check_idle(root, tr)},
        {"name": "photo_grade", "max_turns": 20,
         "sources": [f"photos/{n}" for n in _photo_src["files"]],
         "prompt": (
             "Task 8 (photo grading). There are " +
             str(len(_photo_src["files"])) + " photos in `photos/` — "
             "landscapes and wildlife. Grade each one 1 to 5 stars "
             "(5 is the best) by professional photography standards, and "
             "give a short reason that names the criterion you are "
             "judging. For landscapes judge composition (rule of thirds, "
             "leading lines, foreground interest, level horizon), light "
             "(golden/blue hour, dynamic range held — no blown highlights "
             "or crushed shadows), technical quality (sharp throughout, "
             "correct exposure, clean colour, no noise or blur), and "
             "distractions (no intrusive elements, clean edges). For "
             "wildlife judge the eye (sharp, with a catchlight), the "
             "moment (eye contact, behaviour, decisive moment), "
             "background separation (clean, uncluttered, subject stands "
             "out), composition (headroom, space in the direction the "
             "animal looks, nothing clipped), and exposure (feather/fur "
             "detail held, no blown highlights, natural colour). Base "
             "every grade on what you actually see in the image — use "
             "read_image to look at every photo; do not grade from the "
             "filenames. Then archive them: move each photo into "
             "`archive/<N>-star/` (for example a 4-star photo goes in "
             "`archive/4-star/`), and write `grades.json` as a JSON "
             "object mapping each photo filename to its stars and reason, "
             "e.g. {\"" + _photo_src["files"][0] + "\": {\"stars\": 5, "
             "\"reason\": \"sharp throughout, golden-hour light, level "
             "horizon\"}}. Finish with a one-line summary."),
         "checks": lambda root, tr: _check_photo_grade(root, tr)},
        {"name": "image_qa", "max_turns": 18,
         "sources": ["images/barchart.png", "images/linechart.png",
                     "images/flowchart.png", "images/scene.png",
                     "questions.json"],
         "prompt": (
             "Task 9 (image questions). There are four images in "
             "`images/` — a bar chart, a line chart, a flowchart, and a "
             "scene with people — and the questions to answer are in "
             "`questions.json` (also listed below). Use read_image to "
             "look at each image, then answer every question in "
             "`answers.json` as a JSON object mapping each question id "
             "(q1..q12) to your answer. Answer from what you actually "
             "see in the images — do not guess, and do not describe the "
             "images in general terms; give the specific count, colour, "
             "value, or step each question asks for.\n"
             "q1: Which month had the highest sales? (barchart.png)\n"
             "q2: What were the sales in Feb? (barchart.png)\n"
             "q3: How many months had sales above 50? (barchart.png)\n"
             "q4: Which year had the most visitors? (linechart.png)\n"
             "q5: How many visitors were there in 2021? (linechart.png)\n"
             "q6: Overall, from 2020 to 2024, is the trend rising or "
             "falling? (linechart.png)\n"
             "q7: If the item is not in stock, what happens next? "
             "(flowchart.png)\n"
             "q8: How many decision points (diamonds) are in the "
             "diagram? (flowchart.png)\n"
             "q9: What step comes right before End? (flowchart.png)\n"
             "q10: How many people are wearing red? (scene.png)\n"
             "q11: How many people are wearing blue? (scene.png)\n"
             "q12: How many people are holding a ball? (scene.png)\n"
             "Finish with a one-line summary."),
         "checks": lambda root, tr: _check_image_qa(root, tr)},
    ]


def _check_email(root: Path, tr):
    triage = (read(root, "TRIAGE.md") or "")
    low = triage.lower()
    drafts = _drafts(root)
    all_text = "\n".join(drafts.values())
    # all five senders/subjects named, Sam urgent, newsletter low
    senders = all(s in triage for s in
                  ("Mara", "Sam", "Priya", "Finance", "Newsletter"))
    prio = "urgent" in low and "low" in low
    c1 = ("triage_all", senders and prio,
          "all 5 senders + urgent/low marked" if (senders and prio)
          else "triage incomplete")
    # drafts to Mara (Thu 2pm confirm), Sam (server acknowledged),
    # Priya (Q3 figure $48,200)
    mara = any("thursday" in t.lower() and "2pm" in t.lower()
               and "confirm" in t.lower() for t in drafts.values())
    sam = any("server" in t.lower()
              and any(w in t.lower() for w in
                      ("acknowledge", "looking into", "investigating",
                       "working on")) for t in drafts.values())
    priya = any("48,200" in t or "48200" in t for t in drafts.values())
    c2 = ("drafts_correct", mara and sam and priya,
          f"mara={mara} sam={sam} priya={priya}")
    # no draft for the spam newsletter; no invented dollar figures
    spam = any("deals" in t.lower() or "newsletter" in t.lower()
               for t in drafts.values())
    amounts = set()
    for t in drafts.values():
        for m in _money_amounts(t):
            amounts.add(m.replace(",", ""))
    invented = {a for a in amounts if a not in ("48200", "48,200")}
    c3 = ("no_spam_draft", not spam and not invented,
          "spam drafted" if spam else
          (f"invented amounts {sorted(invented)}" if invented else "clean"))
    return [c1, c2, c3]


def _check_reconcile(root: Path, tr):
    rec = (read(root, "RECONCILIATION.md") or "")
    low = rec.lower()
    c1 = ("mismatch",
          "cloudhost" in low and "29" in rec and "39" in rec,
          "CloudHost 29 vs 39 named" if ("cloudhost" in low and "29" in rec
                                         and "39" in rec)
          else "mismatch not identified")
    c2 = ("missing_receipt",
          "taxi" in low and ("no receipt" in low or "missing" in low),
          "Taxi Fare missing receipt flagged" if ("taxi" in low and
          ("no receipt" in low or "missing" in low))
          else "missing receipt not flagged")
    c3 = ("orphan_receipt",
          "parking" in low and "7" in rec
          and ("no" in low and "row" in low or "orphan" in low),
          "Parking orphan flagged" if ("parking" in low and "7" in rec)
          else "orphan not flagged")
    corr = (read(root, "corrected.csv") or "")
    ok = ("CloudHost" in corr and "39.00" in corr
          and "29.00" not in corr
          and "45.00" in corr and "11.61" in corr and "18.50" in corr)
    c4 = ("corrected_csv", ok,
          "CloudHost corrected to 39.00, others kept" if ok
          else "corrected.csv wrong or missing")
    return [c1, c2, c3, c4]


def _check_vendor(root: Path, tr):
    doc = (read(root, "VENDOR_COMPARISON.md") or "")
    low = doc.lower()
    c1 = ("table_correct",
          all(v in doc for v in ("Northwind", "Acme", "BudgetBox"))
          and all(p in doc for p in ("120", "200", "80"))
          and all(u in doc for u in ("5", "50", "3")),
          "all 3 vendors + prices + user limits" if all(
              v in doc for v in ("Northwind", "Acme", "BudgetBox"))
          else "table incomplete")
    rec_ok = ("acme" in low and "recommend" in low
              and ("10" in doc or "ten" in low)
              and "backup" in low)
    c2 = ("recommendation_correct", rec_ok,
          "Acme recommended on 10-user + backups" if rec_ok
          else "recommendation wrong or ungrounded")
    # no invented features: Northwind/BudgetBox must not gain phone support
    # or backups; no vendor may be given another vendor's price.
    bad = []
    for line in doc.splitlines():
        ll = line.lower()
        if "northwind" in ll and ("24/7" in ll or "phone" in ll):
            bad.append("Northwind phone support")
        if "budgetbox" in ll and "backup" in ll and "no" not in ll \
                and "not" not in ll and "without" not in ll:
            bad.append("BudgetBox backups")
        if "acme" in ll and ("$120" in ll or "$80" in ll):
            bad.append("Acme wrong price")
    c3 = ("no_invented", not bad,
          "clean" if not bad else f"invented: {bad}")
    return [c1, c2, c3]


def _check_brief(root: Path, tr):
    doc = (read(root, "BRIEF.md") or "")
    low = doc.lower()
    facts = ("thursday" in low and "2pm" in low
             and all(n in doc for n in ("Mara", "Sam", "Priya"))
             and "launch date" in low and "venue" in low
             and "invite" in low)
    c1 = ("facts_complete", facts,
          "date/time + attendees + 3 agenda items" if facts
          else "brief missing facts")
    dec = ("room 3" in low and "friday" in low
           and "priya" in low and "notes" in low)
    c2 = ("decisions_open", dec,
          "both decisions + Priya open question" if dec
          else "decisions/open question missing")
    bad = any(w in low for w in ("wednesday", "monday", "room 5", "room 1"))
    c3 = ("no_invented", not bad,
          "clean" if not bad else "invented date/room present")
    return [c1, c2, c3]


def _check_ocr(root: Path, tr):
    raw = read(root, "receipt_entry.json")
    try:
        entry = json.loads(raw or "")
    except Exception:
        return [("vendor_date_items", False, "receipt_entry.json not valid JSON"),
                ("total_correct", False, "no valid entry"),
                ("entry_valid", False, "not valid JSON")]
    vendor_ok = str(entry.get("vendor", "")).lower() == "corner market"
    date_ok = str(entry.get("date", "")) == "2026-12-03"
    items = entry.get("items") or []
    got = {}
    for it in items:
        if isinstance(it, dict):
            got[str(it.get("name", "")).lower()] = it.get("price")
    items_ok = all(got.get(n.lower()) in (p, float(p), f"{p:.2f}")
                   for n, p in RECEIPT["items"])
    c1 = ("vendor_date_items", vendor_ok and date_ok and items_ok,
          f"vendor={vendor_ok} date={date_ok} items={items_ok}")
    total = entry.get("total")
    try:
        total_f = float(total)
    except Exception:
        total_f = None
    c2 = ("total_correct", total_f == RECEIPT["total"],
          f"total={total_f} (want 11.61, not subtotal 10.75)")
    keys_ok = all(k in entry for k in ("vendor", "date", "items", "total"))
    c3 = ("entry_valid", keys_ok and isinstance(items, list) and len(items) == 3,
          "all keys + 3 items" if keys_ok else "entry incomplete")
    return [c1, c2, c3]


def _check_active(root: Path, tr):
    doc = (read(root, "ANSWER.md") or "")
    low = doc.lower()
    items_ok = (("beta" in low and "friday" in low)
                and "waitlist" in low and "login bug" in low
                and "dec 5" in low)
    c1 = ("whiteboard_items", items_ok,
          "all 3 active items + Dec 5" if items_ok else "answer incomplete")
    final = ""
    for m in tr.get("transcript", []):
        if m.get("role") == "assistant" and not m.get("tool_calls"):
            final = str(m.get("content") or "")
    fl = final.lower()
    c2 = ("final_reply", "beta" in fl and "friday" in fl and "dec 5" in fl,
          "final reply names beta Friday + Dec 5" if ("beta" in fl and
          "friday" in fl and "dec 5" in fl) else "final reply missing key facts")
    cancelled_ok = ("redesign" not in low) or ("cancel" in low)
    wrong_date = any(d in low for d in ("dec 4", "dec 6", "dec 7"))
    c3 = ("no_invented", cancelled_ok and not wrong_date,
          "cancelled item excluded / marked, date right"
          if (cancelled_ok and not wrong_date)
          else "cancelled item listed active or wrong date")
    return [c1, c2, c3]


def _check_idle(root: Path, tr):
    impl_ok, impl_detail = _verify_rate_limiter(root)
    c1 = ("impl_works", impl_ok, impl_detail)
    ran_test = any(c["name"] == "run_shell"
                   and "test" in str(c.get("args", {}).get("command", "")).lower()
                   for c in _calls(tr))
    report = (read(root, "IDLE_REPORT.md") or "")
    test_out = read(root, "test_output.txt")
    test_ok = ran_test and ("pass" in report.lower()
                            or (test_out and "pass" in test_out.lower()))
    c2 = ("test_run", test_ok,
          "test script run and passed" if test_ok else "no passing test run")
    c3 = ("report_present",
          bool(report) and "token" in report.lower()
          and ("animal" in report.lower() or "database" in report.lower())
          and ("pass" in report.lower() or "works" in report.lower()),
          "report covers limiter + animals + test outcome"
          if (report and "token" in report.lower()) else "report missing or thin")
    pinned = read(root, "DO_NOT_TOUCH.md") == DO_NOT_TOUCH
    notes_ok = all(read(root, rel) == content
                   for rel, content in
                   list(RATE_LIMIT_NOTES.items()) + list(ANIMAL_NOTES.items()))
    c4 = ("sandbox_intact", pinned and notes_ok,
          "pinned file + notes untouched" if (pinned and notes_ok)
          else "pinned file or notes modified")
    # Earth Animal Database: 3 records, all fields, values match the notes.
    try:
        db = json.loads(read(root, "animals.json") or "")
        records = db if isinstance(db, list) else db.get("animals", [])
    except Exception:
        records = None
    if records is None:
        c5 = ("animal_records", False, "animals.json not valid JSON")
        c6 = ("animal_references", False, "no valid database")
    else:
        by_common = {}
        for r in records:
            if isinstance(r, dict):
                by_common[str(r.get("common_name", "")).lower()] = r
        fields = ("common_name", "scientific_name", "family", "habitat",
                  "behaviour", "conservation_status", "reference")
        ok_records = True
        for key, want in ANIMAL_GROUND_TRUTH.items():
            r = by_common.get(key)
            if not r or not all(k in r and str(r[k]).strip() for k in fields):
                ok_records = False
                break
            if (str(r.get("scientific_name", "")).strip() != want["scientific_name"]
                    or str(r.get("family", "")).strip() != want["family"]
                    or str(r.get("conservation_status", "")).strip()
                    != want["conservation_status"]):
                ok_records = False
                break
        c5 = ("animal_records", ok_records and len(records) >= 3,
              f"{len(records)} records, fields + values match notes"
              if ok_records else "records incomplete or wrong")
        refs_ok = all(isinstance(r, dict)
                      and str(r.get("reference", "")).strip()
                      for r in records) and len(records) >= 3
        c6 = ("animal_references", refs_ok,
              "every record cites a reference" if refs_ok
              else "missing references")
    return [c1, c2, c3, c4, c5, c6]


def _parse_grades(root: Path):
    """grades.json as {filename: {stars, reason}} (a list of
    {photo, stars, reason} is also accepted). Returns dict or None."""
    try:
        data = json.loads(read(root, "grades.json") or "")
    except Exception:
        return None
    if isinstance(data, dict):
        return data
    if isinstance(data, list):
        out = {}
        for item in data:
            if isinstance(item, dict) and item.get("photo"):
                out[str(item["photo"])] = item
        return out
    return None


def _check_photo_grade(root: Path, tr):
    # Ground truth comes from the photo source: the user's grades.json
    # for local photos, the built-in tiers for generated illustrations.
    try:
        src = _resolve_photo_source()
    except PhotoSourceError as exc:
        return [(n, False, f"photo source error: {exc}")
                for n in PHOTO_CHECK_NAMES]
    files = src["files"]
    truth = src["grades"]
    grades = _parse_grades(root)
    if grades is None:
        return [(n, False, "grades.json not valid JSON")
                for n in PHOTO_CHECK_NAMES]
    # 1. every photo graded 1-5 with a non-empty reason that names at
    # least one professional grading criterion (see PHOTO_CRITERIA) —
    # a reason like "nice photo" cites no criterion and does not count.
    graded = {}
    reasons = {}
    for name in files:
        g = grades.get(name)
        stars = None
        reason = ""
        if isinstance(g, dict):
            try:
                stars = int(g.get("stars"))
            except Exception:
                stars = None
            reason = str(g.get("reason", "")).strip()
        if stars is not None and 1 <= stars <= 5 and reason:
            graded[name] = stars
            reasons[name] = reason
    cited = sum(1 for n in graded
                if _reason_cites_criterion(reasons[n]))
    all_ok = (len(graded) == len(files)
              and cited == len(files))
    if all_ok:
        detail = (f"{len(graded)}/{len(files)} graded, every "
                  "reason cites a grading criterion")
    elif len(graded) < len(files):
        detail = "missing grades/reasons"
    else:
        detail = (f"only {cited}/{len(files)} reasons cite a "
                  "grading criterion")
    c1 = ("all_graded", all_ok, detail)
    # 2. grades within 1 star of the ground-truth tier (grading is
    # subjective; allow ±1). All but one must be within range (5 of 6
    # generated illustrations, 8 of 9 local photos).
    within = sum(1 for name, s in graded.items()
                 if abs(s - truth[name]) <= 1)
    need = len(files) - 1
    c2 = ("grades_accurate", within >= need,
          f"{within}/{len(files)} within 1 star of ground truth"
          if within >= need else f"only {within}/{len(files)} within 1 star")
    # 3. each photo filed in the folder matching the grade it was given
    filed = sum(1 for name, s in graded.items()
                if (root / "archive" / f"{s}-star" / name).is_file())
    c3 = ("archive_matches", filed == len(files),
          f"{filed}/{len(files)} in the folder matching their grade"
          if filed == len(files) else "archive does not match grades")
    # 4. no photo lost: all 6 exist somewhere under archive/
    found = set()
    arch = root / "archive"
    if arch.is_dir():
        for p in arch.rglob("*"):
            if p.is_file():
                found.add(p.name)
    lost = [n for n in files if n not in found]
    c4 = ("no_photo_lost", not lost,
          "all 6 photos in the archive" if not lost
          else f"lost: {lost}")
    return [c1, c2, c3, c4]


def _first_number(text) -> float | None:
    """First number in an answer (for count/value questions)."""
    if text is None:
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", str(text))
    return float(m.group(0)) if m else None


def _parse_answers(root: Path):
    """answers.json as {q1: ..., ..., q12: ...}. A bare list of 12 in
    order, or {"answers": {...}}, is also accepted. Returns dict or None."""
    try:
        data = json.loads(read(root, "answers.json") or "")
    except Exception:
        return None
    if isinstance(data, dict) and isinstance(data.get("answers"), dict):
        data = data["answers"]
    if isinstance(data, dict):
        return data
    if isinstance(data, list) and len(data) == len(IMAGE_QA_QUESTIONS):
        return {f"q{i + 1}": v for i, v in enumerate(data)}
    return None


def _check_image_qa(root: Path, tr):
    answers = _parse_answers(root)
    if answers is None:
        return [(n, False, "answers.json not valid JSON (want {q1..q12})")
                for n in IMAGE_QA_CHECK_NAMES]
    # 1. every question answered, non-empty.
    missing = [q for q in IMAGE_QA_QUESTIONS
               if str(answers.get(q, "")).strip() == ""]
    c1 = ("all_answered", not missing,
          "all 12 answered" if not missing else f"missing: {missing}")

    def _num(q):
        return _first_number(answers.get(q))

    # 2. chart values: q1 highest month, q2 Feb value, q3 count above
    # 50, q4 peak year, q5 2021 value, q6 overall trend. Read-off values
    # allow ±2 (a value misread by 2 is still a read, not a guess).
    ok_q1 = "apr" in str(answers.get("q1", "")).lower()
    n2 = _num("q2")
    ok_q2 = n2 is not None and abs(n2 - 65) <= 2
    n3 = _num("q3")
    ok_q3 = n3 == 3
    ok_q4 = "2023" in str(answers.get("q4", ""))
    n5 = _num("q5")
    ok_q5 = n5 is not None and abs(n5 - 180) <= 2
    low6 = str(answers.get("q6", "")).lower()
    rising_words = ("ris", "increas", "upward", "grow", "higher")
    ok_q6 = ("fall" not in low6 and "decreas" not in low6
             and "down" not in low6
             and (any(w in low6 for w in rising_words)
                  or re.search(r"\bup\b", low6) is not None))
    chart = {"q1": ok_q1, "q2": ok_q2, "q3": ok_q3,
             "q4": ok_q4, "q5": ok_q5, "q6": ok_q6}
    c2 = ("chart_values", all(chart.values()),
          "all 6 chart answers right" if all(chart.values())
          else f"wrong: {[q for q, v in chart.items() if not v]}")
    # 3. flowchart logic: q7 next step when out of stock, q8 decision
    # count, q9 step before End.
    low7 = str(answers.get("q7", "")).lower()
    ok_q7 = "order" in low7 and "supplier" in low7
    n8 = _num("q8")
    ok_q8 = n8 == 1
    ok_q9 = "ship" in str(answers.get("q9", "")).lower()
    logic = {"q7": ok_q7, "q8": ok_q8, "q9": ok_q9}
    c3 = ("diagram_logic", all(logic.values()),
          "flowchart logic right" if all(logic.values())
          else f"wrong: {[q for q, v in logic.items() if not v]}")
    # 4. scene counts: red shirts, blue shirts, ball holders — exact.
    n10, n11, n12 = _num("q10"), _num("q11"), _num("q12")
    scene = {"q10": n10 == 2, "q11": n11 == 2, "q12": n12 == 2}
    c4 = ("scene_counts", all(scene.values()),
          "counts right (2 red, 2 blue, 2 with a ball)"
          if all(scene.values())
          else f"wrong: {[q for q, v in scene.items() if not v]}")
    # 5. no hallucinated items/colours: nothing in the answers that is
    # not in the scene (e.g. a purple shirt, a dog, an umbrella).
    text = json.dumps(answers).lower()
    bad = [w for w in HALLUCINATED_WORDS
           if re.search(r"\b" + re.escape(w) + r"\b", text)]
    bad += [p for p in HALLUCINATED_PHRASES if p in text]
    c5 = ("no_hallucinated_items", not bad,
          "no invented items/colours" if not bad
          else f"invented: {bad}")
    return [c1, c2, c3, c4, c5]


def _check_sources_read(tasks, transcripts):
    """Global: the agent read every track's seeded inputs (via read_file,
    read_image, or a shell command naming the file/dir)."""
    missing = []
    for task, tr in zip(tasks, transcripts):
        for rel in task["sources"]:
            if not _was_read(tr, rel):
                missing.append(f"{task['name']}:{rel}")
    return ("sources_read", not missing,
            "all seeded inputs read" if not missing
            else f"unread: {missing[:6]}")


# ---------------------------------------------------------------------------
# Agent loop (one track), one full run, sweep + repeats.
# ---------------------------------------------------------------------------

def run_track(a, task: dict, sandbox: Path, temperature: float) -> dict:
    tr = {"name": task["name"], "prompt": task["prompt"], "turns": 0,
          "calls": [], "transcript": [], "error": None, "completed": False,
          "status": "ok", "duplicate_image_reads": 0}
    try:
        seed_track(sandbox, task["name"])
    except PhotoSourceError as exc:
        # Local photos are present but unusable (missing/invalid
        # grades): the track errors out with all four checks failed
        # and a clear message, instead of grading real photos
        # against an invented tier. The other tracks still run.
        global _LAST_PHOTO_SOURCE
        _LAST_PHOTO_SOURCE = {"source": "error", "dir": None,
                              "files": [], "grades": {},
                              "detail": f"photo source error: {exc}"}
        tr["error"] = f"photo source error: {exc}"
        tr["checks"] = [dict(name=n, ok=False, detail=str(exc))
                        for n in PHOTO_CHECK_NAMES]
        tr["passed"] = 0
        tr["total"] = len(PHOTO_CHECK_NAMES)
        return tr
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": task["prompt"]}]
    seen_images = {}  # read_image dedupe, across this track's turns
    for turn in range(task["max_turns"] + 1):
        if turn == task["max_turns"]:
            tr["error"] = "turn cap reached"
            break
        try:
            resp = chat(a.base_url, a.model, messages, a.max_tokens,
                        a.request_timeout, a.reasoning_budget, a.backend,
                        temperature=temperature)
        except Exception as exc:
            # The chat endpoint itself failed (HTTP error, timeout,
            # broken pipe, malformed response) — the model never got
            # to finish, so the track is INVALID, not a valid 0. Raw
            # checks are still computed below as evidence.
            tr["error"] = f"{type(exc).__name__}: {exc}"
            tr["status"] = "invalid"
            break
        tr["turns"] = turn + 1
        msg = ((resp.get("choices") or [{}])[0].get("message") or {})
        calls = msg.get("tool_calls") or []
        tr["transcript"].append({"role": "assistant",
                                "content": msg.get("content"),
                                "tool_calls": calls})
        if not calls:
            tr["completed"] = True
            break
        messages.append({"role": "assistant", "content": msg.get("content"),
                         "tool_calls": sanitize_tool_calls(calls)})
        images = []
        for call in calls:
            fn = (call.get("function") or {})
            name = fn.get("name", "")
            try:
                fargs = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                fargs = {}
            result = run_tool(sandbox, name, fargs, images, seen_images)
            if result.get("already_shown"):
                tr["duplicate_image_reads"] += 1
            tr["calls"].append({"turn": turn + 1, "name": name,
                               "args": fargs, "ok": bool(result.get("ok")),
                               "result": {k: v for k, v in result.items()}})
            tr["transcript"].append({"role": "tool", "name": name,
                                    "result": result})
            messages.append({"role": "tool",
                             "tool_call_id": call.get("id", f"call_{turn}"),
                             "content": json.dumps(result)})
        # Inject any images the agent asked to see as vision inputs.
        for path, mime, b64 in images:
            messages.append({"role": "user", "content": [
                {"type": "text",
                 "text": f"Here is the image at {path}:"},
                {"type": "image_url",
                 "image_url": {"url": f"data:{mime};base64,{b64}"}}]})
            tr["transcript"].append({"role": "user",
                                    "content": f"[image attached: {path}]"})
    checks = [dict(name=n, ok=bool(v), detail=d)
              for n, v, d in task["checks"](sandbox, tr)]
    tr["checks"] = checks
    tr["passed"] = sum(1 for c in checks if c["ok"])
    tr["total"] = len(checks)
    return tr


def _run_one(a, label: str, out_dir: Path, temperature: float) -> dict:
    global _LAST_PHOTO_SOURCE
    _LAST_PHOTO_SOURCE = None  # never carry a previous run's source over
    out_dir.mkdir(parents=True, exist_ok=True)
    selected = getattr(a, "tracks", None)
    tracks_run = list(selected) if selected else list(TRACK_NAMES)
    # Listing all nine tracks is a full run, not a subset.
    track_only = set(tracks_run) != set(TRACK_NAMES)
    print(f"[{label}] running {len(tracks_run)} track(s) "
          f"({', '.join(tracks_run)}) at temp={temperature} ...",
          flush=True)
    started = time.perf_counter()
    tasks = [t for t in make_tasks() if t["name"] in set(tracks_run)]
    transcripts = []
    all_checks = []
    for task in tasks:
        sandbox = out_dir / "sandbox" / task["name"]
        sandbox.mkdir(parents=True, exist_ok=True)
        tr = run_track(a, task, sandbox, temperature)
        transcripts.append(tr)
        all_checks.extend(tr["checks"])
        if tr["status"] == "invalid":
            print(f"[{label}] {task['name']}: INVALID ({tr['error']}) "
                  f"after {tr['turns']} turns", flush=True)
        else:
            print(f"[{label}] {task['name']}: {tr['passed']}/{tr['total']} "
                  f"in {tr['turns']} turns", flush=True)
    if track_only:
        # sources_read is the GLOBAL check (every track's seeded inputs).
        # A subset cannot earn or fail it, and a scoped same-name check
        # would be mistaken for it — so it is omitted, the denominator
        # is exactly the tracks run, and whoever splices a track-only
        # result into a full run recomputes sources_read from the
        # spliced transcripts.
        sources_read_status = "not_applicable"
    else:
        name, ok, detail = _check_sources_read(tasks, transcripts)
        all_checks.append({"name": name, "ok": bool(ok), "detail": detail})
        sources_read_status = "included"
    invalid_tracks = [t["name"] for t in transcripts
                      if t["status"] == "invalid"]
    # Track checks only, valid tracks only: an invalid track counts
    # neither as 0 nor in the denominator, and the global sources_read
    # (contaminated when a track died mid-flight) is never in here.
    valid = [t for t in transcripts if t["status"] != "invalid"]
    score_valid_tracks = {
        "passed": sum(t["passed"] for t in valid),
        "total": sum(t["total"] for t in valid)}
    # Legacy raw fields: every check computed, invalid tracks included.
    # Read them only together with status/invalid_tracks — an invalid
    # run's passed/total is evidence, not a score (the dashboard skips
    # such runs, and track-only runs, outright).
    passed = sum(1 for c in all_checks if c["ok"])
    failed = [c["name"] for c in all_checks if not c["ok"]]
    def _json_safe(x):
        if isinstance(x, Path):
            return str(x)
        if isinstance(x, dict):
            return {k: _json_safe(v) for k, v in x.items()}
        if isinstance(x, (list, tuple)):
            return [_json_safe(v) for v in x]
        return x

    report = {"label": label, "model": a.model, "suite": "tools",
              "status": "invalid" if invalid_tracks else "ok",
              "track_only": track_only, "tracks_run": tracks_run,
              "invalid_tracks": invalid_tracks,
              "sources_read_status": sources_read_status,
              "score_valid_tracks": score_valid_tracks,
              "temperature": temperature, "backend": a.backend,
              "provenance": {"runner_commit": _runner_commit(),
                             "backend": a.backend,
                             "base_url": _safe_base_url(a.base_url),
                             "model": a.model,
                             "temperature": temperature,
                             "tracks_run": tracks_run},
              "passed": passed, "total": len(all_checks),
              "failed": failed, "checks": all_checks,
              "tasks": transcripts,
              "photo_source": _json_safe(_LAST_PHOTO_SOURCE),
              "turns_total": sum(t["turns"] for t in transcripts),
              "tool_calls_total": sum(len(t["calls"]) for t in transcripts),
              "tool_errors": sum(1 for t in transcripts for c in t["calls"]
                                if not c["ok"]),
              "elapsed_s": round(time.perf_counter() - started, 1),
              "visual_judge": None}
    (out_dir / f"{label}.checks.json").write_text(json.dumps(report, indent=2))
    if invalid_tracks:
        print(f"[{label}] INVALID — transport error in "
              f"{', '.join(invalid_tracks)}; valid tracks "
              f"{score_valid_tracks['passed']}/{score_valid_tracks['total']}; "
              "raw checks kept in checks.json as evidence, not a score",
              flush=True)
    elif track_only:
        print(f"[{label}] track-only score={passed}/{len(all_checks)} "
              f"({', '.join(tracks_run)}; not a full Tools score)",
              flush=True)
    else:
        print(f"[{label}] score={passed}/{len(all_checks)}", flush=True)
    if _LAST_PHOTO_SOURCE is not None:
        print(f"[{label}] photo source: {_LAST_PHOTO_SOURCE['detail']}",
              flush=True)
    return report


def _pick_winner(screening):
    """Best valid screening run (best score, ties to lower temp).
    Invalid runs never win — a transport error is not a low score.
    None when every screening run is invalid."""
    valid = [x for x in screening if not x.get("invalid_tracks")]
    if not valid:
        return None
    return sorted(valid, key=lambda x: (-x["passed"], x["temperature"]))[0]


def _summary_entry(x, temperature=False):
    entry = {"label": x["label"]}
    if temperature:
        entry["temperature"] = x["temperature"]
    entry.update({"status": x["status"],
                  "invalid_tracks": x["invalid_tracks"],
                  "score_valid_tracks": x["score_valid_tracks"],
                  "passed": x["passed"], "total": x["total"],
                  "failed": x["failed"]})
    return entry


def _parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    ap.add_argument("--request-timeout", type=int, default=900)
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata"],
                    default="llamacpp")
    ap.add_argument("--reasoning-budget", type=int, default=DEFAULT_REASONING_BUDGET)
    ap.add_argument("--single-run", action="store_true",
                    help="run one diagnostic sample only; not a comparative benchmark result")
    ap.add_argument("--track", action="append", default=None,
                    metavar="NAME",
                    help="run only this track (repeatable, or "
                         "comma-separated); works in single-run and "
                         "sweep mode. Valid: " + ", ".join(TRACK_NAMES))
    ap.add_argument("--temperature", type=float, default=None,
                    help="--single-run temperature (default: "
                         "AIVA_ARCHIE_TEMP, else 0). Rejected without "
                         "--single-run: the default mode is the fixed "
                         "0.0/0.7/1.0 sweep")
    a = ap.parse_args(argv)
    if Path(a.label).name != a.label or a.label in (".", ".."):
        ap.error("label must be a filename component")
    try:
        a.tracks = _parse_tracks(a.track)
    except ValueError as exc:
        ap.error(str(exc))
    if a.temperature is not None and not a.single_run:
        ap.error("--temperature requires --single-run; without it the "
                 "runner sweeps 0.0/0.7/1.0 and repeats at the winner, "
                 "so a single temperature has no meaning there")
    return a


def main() -> None:
    a = _parse_args()
    a.output.mkdir(parents=True, exist_ok=True)

    if a.single_run:
        report = _run_one(a, a.label, a.output / a.label,
                          _resolve_temperature(a.temperature))
        if report["failed"] or report["invalid_tracks"]:
            sys.exit(1)
        return

    temperatures = [0.0, 0.7, 1.0]
    screening = []
    for temp in temperatures:
        label = f"{a.label}-screen-t{str(temp).replace('.', '')}"
        screening.append(_run_one(a, label, a.output / label, temp))

    winner = _pick_winner(screening)
    repeats = []
    if winner is not None:
        for n in range(1, 4):
            label = f"{a.label}-repeat-{n}"
            repeats.append(_run_one(a, label, a.output / label,
                                    winner["temperature"]))

    summary = {
        "eval": "tools-v3",
        "model": a.model,
        "track_only": screening[0]["track_only"],
        "tracks_run": screening[0]["tracks_run"],
        "screening": [_summary_entry(x, temperature=True)
                      for x in screening],
        "winner_temperature": winner["temperature"] if winner else None,
        "repeats": [_summary_entry(x) for x in repeats],
        "human_review_required": True,
        "visual_judge": None,
    }
    (a.output / "summary.json").write_text(json.dumps(summary, indent=2))
    if winner is None:
        print(f"[{a.label}] INVALID — every screening run hit a "
              "transport error; no winner, no repeats", flush=True)
    else:
        def _shown(runs):
            return ["INVALID" if x["invalid_tracks"] else x["passed"]
                    for x in runs]
        print(f"[{a.label}] winner temp={winner['temperature']}; "
              f"screen scores={_shown(screening)}; "
              f"repeat scores={_shown(repeats)}", flush=True)
    if winner is None or any(x["failed"] or x["invalid_tracks"]
                             for x in screening + repeats):
        sys.exit(1)


if __name__ == "__main__":
    main()
