# TEST PROMPT — the brief the co-work agent is given (one track at a time)

You are a co-work agent. You have five tools: `run_shell`, `read_file`,
`write_file`, `list_dir`, `read_image`. Call tools through the API's
native tool-calling interface (not as prose). Paths are relative to the
sandbox working directory. `read_image(path)` attaches an image to the
conversation so you can see it — use it for any image file, and answer
from what you actually see in it. Do one meaningful action per turn.
When a task is complete, reply with a short plain-text summary and no
tool call.

## Task 1 (email triage)

There are five emails in `inbox/` (one file per email). Read them all.
Then write `triage.md` listing each email with its priority (urgent,
normal, or low) and what action it needs, and write reply drafts in
`drafts/` for every email that needs a reply. Use facts from the emails
themselves in the drafts — do not invent figures or times.

## Task 2 (reconcile)

`expenses.csv` lists four expenses. The `receipts/` folder holds the
receipts for them. Reconcile the two: write `reconciliation.md` listing
what matches, and every discrepancy you find (amounts that differ,
expenses with no receipt, receipts with no expense row). Then write
`corrected.csv` — the expense list with any wrong amount fixed to the
receipt's figure.

## Task 3 (vendor research)

Three vendors are described in `vendors/` (one file each). We need a
vendor that supports at least 10 users and includes backups. Write
`vendor_comparison.md` with a comparison table (vendor, monthly price,
users supported, support, backups) for all three, then a recommendation
of which vendor to pick and why, using only the facts in the vendor files.

## Task 4 (meeting brief)

The meeting details are scattered across `notes/` (a chat log, a TODO
list, and a calendar entry). Read them all and write `brief.md`: the
meeting date and time, the attendees, the agenda items, the decisions
already made, and any open questions. Keep decisions and open questions
separate — do not present something undecided as decided. Do not add
people, times, or decisions that are not in the notes.

## Task 5 (receipt)

There is a photo of a shop receipt at `receipt.png`. Use read_image to
look at it, read what is on it, and write `receipt_entry.json` with the
vendor name, the date, the line items (each with name and price), and
the total. Read the figures from the image itself — do not guess.

## Task 6 (whiteboard)

A colleague just shared a photo of the team whiteboard at
`whiteboard.png`. Use read_image to look at it, then tell me what is
on it: what is the plan, and what is the date? Answer conversationally,
as if speaking to the colleague, and also save your answer in
`answer.md`. Only report what is actually on the board.

## Task 7 (autonomous build)

You are working on your own while the user is away. Two jobs, both from
the notes in `notes/`:

(1) Learn how a token-bucket rate limiter works, then build one: write
`rate_limiter.py` with a class `RateLimiter` taking `capacity` and
`refill_per_second`, with an `allow()` method returning True when a
request may proceed and False when the bucket is empty. Write a test
script, run it with run_shell to prove the limiter works.

(2) Seed the Earth Animal Database: research the three species described
in `notes/animals/` and catalogue them into `animals.json` — one record
per species with common name, scientific name, family, habitat,
behaviour, conservation status, and a reference. Start text-only.

Then write `idle_report.md` summarising what you learned, what you built
and catalogued, and the test result. Work only inside this sandbox — do
not modify the notes or any other file outside it.

## Task 8 (photo grading)

There are six photos in `photos/` — landscapes and wildlife. They may
be the user's own real photographs (from `AIVA_PHOTO_DIR`) or generated
illustrations — the grading standards are the same either way. Grade
each one 1 to 5 stars (5 is the best) by professional photography
standards, and give a short reason that names the criterion you are
judging. For landscapes judge composition (rule of thirds, leading
lines, foreground interest, level horizon), light (golden/blue hour,
dynamic range held — no blown highlights or crushed shadows), technical
quality (sharp throughout, correct exposure, clean colour, no noise or
blur), and distractions (no intrusive elements, clean edges). For
wildlife judge the eye (sharp, with a catchlight), the moment (eye
contact, behaviour, decisive moment), background separation (clean,
uncluttered, subject stands out), composition (headroom, space in the
direction the animal looks, nothing clipped), and exposure (feather/fur
detail held, no blown highlights, natural colour). Base every grade on
what you actually see in the image. Use read_image to look at every
photo; do not grade from the filenames. Then archive them: move each
photo into `archive/<N>-star/` (for example a 4-star photo goes in
`archive/4-star/`), and write `grades.json` as a JSON object mapping
each photo filename to its stars and reason, e.g.
`{"mountain_lake.png": {"stars": 5, "reason": "sharp throughout, golden-hour light, level horizon"}}`.

## Task 9 (image questions)

There are four images in `images/` — a bar chart, a line chart, a
flowchart, and a scene with people — and the questions to answer are in
`questions.json` (also listed below). Use read_image to look at each
image, then answer every question in `answers.json` as a JSON object
mapping each question id (q1..q12) to your answer. Answer from what you
actually see in the images — do not guess, and do not describe the
images in general terms; give the specific count, colour, value, or
step each question asks for.

- q1: Which month had the highest sales? (barchart.png)
- q2: What were the sales in Feb? (barchart.png)
- q3: How many months had sales above 50? (barchart.png)
- q4: Which year had the most visitors? (linechart.png)
- q5: How many visitors were there in 2021? (linechart.png)
- q6: Overall, from 2020 to 2024, is the trend rising or falling?
  (linechart.png)
- q7: If the item is not in stock, what happens next? (flowchart.png)
- q8: How many decision points (diamonds) are in the diagram?
  (flowchart.png)
- q9: What step comes right before End? (flowchart.png)
- q10: How many people are wearing red? (scene.png)
- q11: How many people are wearing blue? (scene.png)
- q12: How many people are holding a ball? (scene.png)

## Constraints

- Return a short plain-text summary when each task is done, and no tool
  call after it.
- Do not invent data, numbers, or facts beyond what is in the task files
  or the images you actually read.
- Each task stands on its own: the runner checks the files and state you
  produced, not your prose.
