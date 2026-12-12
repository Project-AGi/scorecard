#!/usr/bin/env python3
"""Tools v4 photo_grade track — one photo at a time.

v3 asked the model to read nine photos in one tool loop and write
grades.json at the end; a model that re-read photos burned its turn
cap and produced nothing (Inkling, 2026-12-11: vision proven by
image_qa/OCR, photo_grade 0/4 on turn cap, no grades.json). v4 is a
new ruler: the harness sends ONE photo per request, the model
answers {stars, reason}, and the harness writes/checkpoints that
grade to disk before the next photo. A crash or transport error
keeps every finished grade; --resume skips checkpointed photos.

Rules carried from v3, unchanged: 1-5 stars, reason must cite a
professional criterion, grades_accurate = all but one within 1 star
of ground truth. New in v4: EXIF orientation applied, 1280px
dimension cap on every image (not only >512KiB), same-content
dedupe (identical bytes graded once, grade copied, no second model
call), transport error = invalid run (never a numeric 0), and the
harness level recorded as bare|full. Photo subscore is separate;
never blended into the 81 scenario checks.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
from pathlib import Path

MAX_EDGE = 1280
MAX_BYTES = 512 * 1024
LOCAL_NAMES = tuple(f"sample{i}.jpg" for i in range(1, 10))
CRITERION_WORDS = (
    "composition", "light", "exposure", "focus", "sharp", "colour",
    "color", "contrast", "subject", "background", "foreground",
    "depth", "noise", "blur", "detail", "framing", "balance",
    "highlight", "shadow", "saturation", "clarity",
)
CHECK_NAMES = ("all_graded", "grades_accurate", "reasons_cite_criterion",
               "checkpoint_complete")
PROMPT = (
    "Grade this one photo 1-5 stars by professional standards "
    "(composition, light, focus, subject, background). Reply with "
    'only JSON: {"stars": <1-5>, "reason": "<one sentence naming '
    'the criteria behind the grade>"}')


class TransportError(Exception):
    """Endpoint/transport failure: the run is invalid, not 0."""


def prepare_image(path: Path) -> dict:
    """EXIF-transpose, cap dimensions at MAX_EDGE, downscale large
    files. Returns payload + provenance. Always re-encodes when
    EXIF rotation or the dimension cap changes the image, so a
    small-but-huge-dimension or rotated photo cannot slip through
    the way it could in v3 (which only resized >512KiB)."""
    from PIL import Image, ImageOps
    data = Path(path).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    img = Image.open(io.BytesIO(data))
    orig_size = img.size
    exif = img.getexif()
    orientation = exif.get(274) if exif else None
    img = ImageOps.exif_transpose(img)
    exif_applied = orientation not in (None, 1)
    capped = max(img.size) > MAX_EDGE
    if capped:
        img.thumbnail((MAX_EDGE, MAX_EDGE), Image.LANCZOS)
    downscaled = capped or len(data) > MAX_BYTES
    if exif_applied or downscaled:
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=82)
        data = buf.getvalue()
        mime = "image/jpeg"
    else:
        mime = "image/png" if Path(path).suffix.lower() == ".png" \
            else "image/jpeg"
    return {"b64": base64.b64encode(data).decode(), "mime": mime,
            "bytes": len(data), "sha256": digest,
            "original_size": list(orig_size), "sent_size": list(img.size),
            "exif_applied": exif_applied, "dimension_capped": capped,
            "downscaled": downscaled}


def parse_grade(text: str) -> dict | None:
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        g = json.loads(m.group(0))
        stars = int(g["stars"])
        reason = str(g.get("reason", "")).strip()
    except Exception:
        return None
    if not (1 <= stars <= 5 and reason):
        return None
    return {"stars": stars, "reason": reason}


def _atomic_write(path: Path, payload: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2))
    os.replace(tmp, path)


def load_local_photos(photo_dir: Path):
    """(names, truth) from sample1..9.jpg + grades.json, or raise."""
    names = [n for n in LOCAL_NAMES if (photo_dir / n).is_file()]
    if len(names) != len(LOCAL_NAMES):
        raise FileNotFoundError(
            f"need {len(LOCAL_NAMES)} local photos in {photo_dir}, "
            f"found {len(names)}")
    raw = json.loads((photo_dir / "grades.json").read_text())
    truth = {}
    for n in LOCAL_NAMES:
        g = raw[n]
        truth[n] = int(g["stars"] if isinstance(g, dict) else g)
    return list(LOCAL_NAMES), truth


def score_photo(grades: dict, truth: dict, checkpointed: int) -> list:
    names = list(truth)
    graded = {n: g for n, g in grades.items()
              if n in truth and 1 <= int(g.get("stars", 0)) <= 5
              and str(g.get("reason", "")).strip()}
    cited = sum(1 for g in graded.values()
                if any(w in g["reason"].lower()
                       for w in CRITERION_WORDS))
    within = sum(1 for n, g in graded.items()
                 if abs(int(g["stars"]) - truth[n]) <= 1)
    return [
        {"name": "all_graded", "pass": len(graded) == len(names),
         "detail": f"{len(graded)}/{len(names)} graded"},
        {"name": "grades_accurate",
         "pass": within >= len(names) - 1,
         "detail": f"{within}/{len(names)} within 1 star"},
        {"name": "reasons_cite_criterion",
         "pass": cited == len(names),
         "detail": f"{cited}/{len(names)} reasons cite a criterion"},
        {"name": "checkpoint_complete",
         "pass": checkpointed == len(names),
         "detail": f"{checkpointed}/{len(names)} checkpointed"},
    ]


def run_photo_grade(photo_dir: Path, truth: dict, grade_fn,
                    out_dir: Path, harness_level: str = "bare",
                    resume: bool = True) -> dict:
    """Grade photos one by one; checkpoint after each.

    grade_fn(name, prepared_image) -> answer text. It may raise
    TransportError (or OSError/URLError, wrapped by the caller):
    the run is then invalid, finished grades stay checkpointed,
    and a later --resume continues where it stopped. Identical
    file content is graded once; later copies reuse the grade
    (deduped=True, no model call, no re-read loop possible)."""
    if harness_level not in ("bare", "full"):
        raise ValueError(f"harness_level {harness_level!r}")
    out_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = out_dir / "photo_checkpoint.json"
    grades, provenance = {}, {}
    if resume and ckpt_path.is_file():
        saved = json.loads(ckpt_path.read_text())
        grades = dict(saved.get("grades", {}))
        provenance = dict(saved.get("provenance", {}))
    by_digest = {p["sha256"]: n for n, p in provenance.items()
                 if n in grades and p.get("sha256")}
    invalid, error = False, None
    for name in truth:
        if name in grades:
            continue
        prepared = prepare_image(photo_dir / name)
        meta = {k: prepared[k] for k in
                ("bytes", "sha256", "original_size", "sent_size",
                 "exif_applied", "dimension_capped", "downscaled")}
        twin = by_digest.get(prepared["sha256"])
        if twin is not None:
            grades[name] = dict(grades[twin])
            provenance[name] = {**meta, "deduped_from": twin}
        else:
            try:
                answer = grade_fn(name, prepared)
            except TransportError as exc:
                invalid, error = True, str(exc)
                provenance[name] = {**meta, "transport_error": error}
                break
            grade = parse_grade(answer)
            if grade is None:
                provenance[name] = {**meta, "unparseable": answer[:200]}
                _checkpoint(ckpt_path, out_dir, grades, provenance)
                continue
            grades[name] = grade
            provenance[name] = meta
            by_digest[prepared["sha256"]] = name
        _checkpoint(ckpt_path, out_dir, grades, provenance)
    _checkpoint(ckpt_path, out_dir, grades, provenance)
    checks = score_photo(grades, truth, len(grades))
    result = {
        "track": "photo_grade", "harness_level": harness_level,
        "invalid": invalid, "error": error,
        "score_valid": not invalid,
        "checks": checks,
        "passed": None if invalid else
                  sum(c["pass"] for c in checks),
        "total": len(checks), "grades": grades,
        "provenance": provenance,
    }
    _atomic_write(out_dir / "photo_result.json", result)
    return result


def _checkpoint(ckpt_path: Path, out_dir: Path, grades, provenance):
    payload = {"grades": grades, "provenance": provenance}
    _atomic_write(ckpt_path, payload)
    _atomic_write(out_dir / "grades.json", grades)


def live_grade_fn(args):
    """One photo per request; transport failures -> TransportError."""
    import urllib.error
    import urllib.request

    def grade(name, prepared):
        body = {"model": args.model, "temperature": args.temperature,
                "messages": [{"role": "user", "content": [
                    {"type": "image_url", "image_url": {
                        "url": f"data:{prepared['mime']};base64,"
                               + prepared["b64"]}},
                    {"type": "text", "text": PROMPT}]}]}
        if args.backend == "rustingstrata":
            body["thinking_budget"] = 4096
        elif args.backend == "llamacpp":
            body["reasoning_budget_tokens"] = 4096
        req = urllib.request.Request(
            args.base_url.rstrip("/") + "/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=600) as resp:
                data = json.loads(resp.read())
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise TransportError(f"{type(exc).__name__}: {exc}") from exc
        return data["choices"][0]["message"]["content"] or ""
    return grade
