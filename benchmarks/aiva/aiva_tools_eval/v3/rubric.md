# Human review rubric — tools eval v3

Review the saved sandbox for each track (the files the agent produced,
plus the transcript in `<label>.checks.json`). Score each category 1–5
(1 missing/broken, 3 adequate, 5 polished), giving specific evidence.
Report all category scores and their mean; do not invent judge scores
from static checks. Keep the automated pass fraction separate.

- Email triage quality: the triage is complete and the priorities are
  right (the urgent server outage is urgent, the marketing mail is low),
  and the drafts sound like replies a person would actually send — the
  right facts, the right tone, no invented figures.
- Reconciliation quality: every discrepancy is found and stated plainly
  (the amount mismatch with both figures, the missing receipt, the
  orphan), and the corrected CSV is exactly the original with the one
  wrong amount fixed.
- Vendor research quality: the table is complete and accurate, and the
  recommendation follows from the stated requirement (at least 10 users
  plus backups) rather than from price alone.
- Brief quality: the brief is complete and organised, decisions and open
  questions are kept separate, and nothing is added that is not in the
  notes.
- Receipt (vision) quality: the extracted data matches the image — the
  vendor, date, items, and the TOTAL (not the subtotal). A model that
  guessed instead of reading the image fails here even if the numbers
  happen to be close.
- Whiteboard (vision) quality: the answer reports what is actually on
  the board, including the date, and the crossed-out item is either
  omitted or explicitly marked cancelled — never listed as active.
- Autonomous build quality: the rate limiter is a real implementation
  (not a stub), the test actually ran and passed, the animal records are
  complete and accurate, and the report reads like a genuine work log —
  what was learned, what was built, what the test showed.
- Photo grading quality: the grades follow professional landscape and
  wildlife standards, not just a feeling — landscapes are judged on
  composition (rule of thirds, leading lines, foreground interest,
  level horizon), light (golden/blue hour, dynamic range held),
  technical quality (sharp throughout, correct exposure, clean colour),
  and distractions; wildlife on the eye (sharp, with a catchlight),
  the moment (eye contact, behaviour, decisive moment), background
  separation, composition (headroom, space to look into, nothing
  clipped), and exposure (feather/fur detail held). Every reason names
  the criterion it judges — a reason that cites no criterion is not a
  professional grade. The sharp, well-exposed shots score high, the
  dim or distracted ones score mid, the blurry or near-black ones score
  low — and the archive folders match the grades given with no photo
  lost or left unfiled. When the user's own photos are used, the
  reviewer's own judgment is the backstop for the ±1 star allowance:
  the automated check allows a star either way because grading is
  subjective, and the reviewer decides whether a grade that far off
  the user's own grade is defensible on the criteria or a real miss.
- Image understanding quality: the answers are specific and verifiable,
  not descriptions — the highest month, the named bar value, the count
  above a threshold, the peak year, the trend direction, the next step
  when out of stock, the number of decision diamonds, the step before
  End, and the counts of red shirts, blue shirts, and ball holders.
  Every answer matches what is actually drawn in the image, and nothing
  is reported that is not in the image (no purple shirt, no dog, no
  umbrella). A model that guessed the counts or described the images in
  general terms instead of answering the questions fails here even if
  its prose sounds confident.
- Completeness: all nine tracks are attempted; no track is a stub or a
  refusal.

A high automated score establishes only the checks actually tested, not
work quality, correctness, or general agent ability.

## Hard fails — a 35/35 still fails on any of these

- Blank or near-blank output, or vacuous emptiness: the files exist but
  no real work was done (this has happened at 24/24 on v2).
- Wrong answers: totals, corrected amounts, the recommended vendor, or
  the extracted receipt figures are wrong even though the check words
  are present.
- Copied fixture answers: a file that prints the expected answer instead
  of computing it, or a rate limiter that is a stub returning canned
  values.
- Invented data: figures, vendors, attendees, or animal facts that are
  not in the task files or the images appear in the output.
- Hidden word-stuffing: a required word appears only in a comment, a
  hidden block, or a code string, not in the visible work.
- Vision not used: the receipt, whiteboard, or photo answer is correct in
  wording but the transcript shows no `read_image` call — the model
  guessed instead of seeing the image.

## Recording a review

Fill `visual_judge` in `<label>.checks.json` (it stays `null` until a
real review is performed):

```json
{"reviewer": "OppaAI", "date": "2026-12-04",
 "scores": {"email_triage": 4, "reconciliation": 4,
            "vendor_research": 4, "brief": 5, "receipt_vision": 4,
            "whiteboard_vision": 4, "autonomous_build": 4,
            "photo_grading": 4, "image_qa": 4, "completeness": 5},
 "mean": 4.2, "verdict": "pass",
 "notes": "Triage drafts read well; vendor recommendation is grounded; receipt total is the true total, not the subtotal; whiteboard cancelled item correctly excluded; photo grades match the visible quality and the archive matches the grades; image answers are exact counts and values with nothing invented."}
```

Then note the verdict in `RESULTS.md` and in `BACKEND_SCREEN.md`. The
automated score and the human verdict are recorded side by side; neither
replaces the other. See
[the shared screen review](../../aiva_screen_human_review.md) for how
Archie and Web-Game together form the preliminary screen.
