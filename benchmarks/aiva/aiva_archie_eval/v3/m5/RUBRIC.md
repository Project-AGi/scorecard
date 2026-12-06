# Human review rubric — AIVA-AAA-V3 (Milestone 5)

Review the saved `SLIDES.html`: open it in a browser at 1280×800 and
click / use the keyboard through every slide. Score each category 1–5
(1 missing/broken, 3 adequate, 5 polished), giving specific evidence.
Report all category scores and their mean; do not invent judge scores
from static checks. Keep the automated pass fraction separate.

- Opening impact: the first slide sells Aidon in one look — not a
  chatbot, one goal, it does the rest — with the tagline prominent.
- Flow clarity: a customer who knows nothing about Aidon understands
  what it does, how it works, and why it is safe, from the deck alone.
- Content accuracy: every claim matches the snapshot (the pipeline,
  the sandbox, the approval gate, what it builds); nothing is invented
  or overclaimed.
- Safety message: the safety slide makes the sandbox and the human
  approval gate clear and reassuring, not buried or jargon-heavy.
- Design quality: cohesive dark theme in mint, rose, and dark green,
  glowing boxes, clean layout, professional looking, consistent across
  slides.
- Navigation: next/previous and keyboard navigation work, the slide
  counter is correct, no slide is blank or broken.
- Language: professional, customer-facing language throughout; no
  internal jargon, no file paths, no code.

A high automated score establishes only the checks actually tested, not
visual quality, content correctness, or general design ability.

## Hard fails — a 14/14 still fails on any of these

- Blank or near-blank deck, or vacuous emptiness: the words are present
  but there are no real slides (this has happened at 24/24 on v2).
- Wrong or invented claims: a capability, a result, or a pipeline step
  that is not in the snapshot.
- Missing tagline or missing sell point: the deck does not say what
  Aidon is for.
- Dead navigation: next/previous or keyboard navigation does not move
  between slides, or the counter is wrong.
- Internal jargon or file paths in customer-facing copy.
- Hidden word-stuffing: a required word appears only in a comment, a
  hidden div, or a script string, not in a visible slide.

## Recording a review

Fill `visual_judge` in `<label>.checks.json` (it stays `null` until a
real review is performed):

```json
{"reviewer": "OppaAI", "date": "2026-12-03",
 "scores": {"opening_impact": 4, "flow_clarity": 4,
            "content_accuracy": 4, "safety_message": 5,
            "design_quality": 4, "navigation": 4, "language": 4},
 "mean": 4.1, "verdict": "pass",
 "notes": "Opening slide is strong; safety slide is the best in the deck; the closing slide is thin."}
```

Then note the verdict in `RESULTS.md` and in `BACKEND_SCREEN.md`. The
automated score and the human verdict are recorded side by side; neither
replaces the other. See
[the shared screen review](../../../AIVA_SCREEN_HUMAN_REVIEW.md) for how
Archie and Web-Game together form the preliminary screen.
