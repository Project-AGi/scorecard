# Human review rubric — AIVA Archie eval

Review the saved screenshot AND open the generated HTML and click through
it. Score each category 1–5 (1 missing/broken, 3 adequate, 5 polished),
giving specific evidence. Report all category scores and their mean; do not
invent judge scores from static checks. Keep the automated pass fraction
separate.

- Layout: clear visual hierarchy, generous whitespace, readable at 1280×800
  without scrolling sideways.
- Typography: clean, consistent, legible labels at every stage.
- Colour/professionalism: cohesive dark professional theme, not a default
  stylesheet with coloured boxes.
- Cartoon illustration and graphic quality: original inline illustrations
  of the user, Grace, and the system components, with a coherent style —
  not emoji, not stock shapes, not a plain dashboard.
- Motion smoothness: packets/dots flow along the connectors, Play
  auto-advances smoothly, Step advances exactly one stage.
- Flow clarity: a newcomer understands the request path and the response
  path from the diagram alone.
- Legend/labels: every stage node has a correct 1-line description, the
  legend is complete, and the pipeline order matches the prompt
  (User → WebUI → rosbridge → telepathy_receptor → interactive engine →
  llama.cpp router → Ministral, with side branches to Memory and Canvas,
  then back).

A high automated score establishes only the checks actually tested, not
visual quality, architectural correctness, or general coding ability.

## Hard fails — a 25/25 still fails on any of these

- Blank or near-blank render, or vacuous emptiness: the words are present
  but there is no real diagram (this has happened at 24/24).
- Unreadable text soup: labels overlap, overflow, or are too small to read.
- Dead or fake controls: Play / Pause / Step / Restart are present but do
  not advance anything real, or only change a label.
- Wrong pipeline: stages missing, out of order, or wrong (e.g. the router
  shown with the wrong models, the wrong port, or AuRoRA/CNC/TIC/HRM shown
  as part of this pipeline instead of as a separate system).
- Hidden word-stuffing: a required word appears only in a comment, a hidden
  div, or a script string, not in the visible diagram.

## Recording a review

Fill `visual_judge` in `<label>.checks.json` (it stays `null` until a real
review is performed):

```json
{"reviewer": "OppaAI", "date": "2026-12-02",
 "scores": {"layout": 4, "typography": 4, "colour": 3,
            "illustration": 4, "motion": 4, "flow": 5, "legend": 4},
 "mean": 4.0, "verdict": "pass",
 "notes": "Play advances cleanly; router labels correct; side branch to Canvas is thin."}
```

Then note the verdict in `RESULTS.md` and in `BACKEND_SCREEN.md`. The
automated score and the human verdict are recorded side by side; neither
replaces the other. See
[the shared screen review](../../AIVA_SCREEN_HUMAN_REVIEW.md) for how Archie
and Web-Game together form the preliminary screen.
