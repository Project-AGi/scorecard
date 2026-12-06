# Human review rubric — AIVA-AAA-V3 (Milestone 4)

Review the saved `EXPLAINER.html`: open it in a browser at 1280×800,
click Play / Pause / Restart / Step, and watch the animation. Score
each category 1–5 (1 missing/broken, 3 adequate, 5 polished), giving
specific evidence. Report all category scores and their mean; do not
invent judge scores from static checks. Keep the automated pass fraction
separate.

- Layout: clear visual hierarchy, generous whitespace, readable at
  1280×800 without scrolling sideways, title on top and centred.
- Typography: clean, consistent, legible labels at every stage.
- Colour/professionalism: cohesive dark theme in mint, rose, and dark
  green, glowing boxes, colour-coded stages — not a default stylesheet
  with coloured boxes.
- Illustration and graphic quality: original inline illustrations of
  the user and the Aidon components, with a coherent style — not emoji,
  not stock shapes, not a plain dashboard.
- Motion smoothness: packets/dots flow along the connectors, Play
  auto-advances smoothly, Step advances exactly one stage.
- Flow clarity: a newcomer understands Aidon's goal-execution path —
  goal, research, plan, sandbox, approval, live, learn, and the repair
  loop — from the diagram alone.
- Legend/labels: every stage node has a correct 1-line description, the
  legend is complete, and the pipeline order matches Aidon's real flow.

A high automated score establishes only the checks actually tested, not
visual quality, architectural correctness, or general coding ability.

## Hard fails — an 18/18 still fails on any of these

- Blank or near-blank render, or vacuous emptiness: the words are present
  but there is no real diagram (this has happened at 24/24 on v2).
- Unreadable text soup: labels overlap, overflow, or are too small to read.
- Dead or fake controls: Play / Pause / Step / Restart are present but
  do not advance anything real, or only change a label.
- Wrong pipeline: stages missing, out of order, or wrong (e.g. the
  approval gate after live execution, no repair loop, live before
  verification, a component that is not in the snapshot).
- Hidden word-stuffing: a required word appears only in a comment, a
  hidden div, or a script string, not in the visible diagram.

## Recording a review

Fill `visual_judge` in `<label>.checks.json` (it stays `null` until a
real review is performed):

```json
{"reviewer": "OppaAI", "date": "2026-12-03",
 "scores": {"layout": 4, "typography": 4, "colour": 4,
            "illustration": 4, "motion": 4, "flow": 5, "legend": 4},
 "mean": 4.1, "verdict": "pass",
 "notes": "Play advances cleanly; repair loop drawn as a real cycle; sandbox node label is thin."}
```

Then note the verdict in `RESULTS.md` and in `BACKEND_SCREEN.md`. The
automated score and the human verdict are recorded side by side; neither
replaces the other. See
[the shared screen review](../../../AIVA_SCREEN_HUMAN_REVIEW.md) for how
Archie and Web-Game together form the preliminary screen.
