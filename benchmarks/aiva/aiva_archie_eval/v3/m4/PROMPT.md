# TEST PROMPT — paste to the model (or sent automatically by explainer_eval.py)

You are given a pinned snapshot of the Aidon codebase: its README, its
`src/` layout, and the signatures (imports, classes, functions — no bodies)
of its 24 flow-critical files. Read them and generate ONE single
self-contained HTML file (inline CSS + JS, no external network requests,
system fonts only) that renders a professional-looking animated explainer
of Aidon's goal-execution architecture. Make it feel like a polished,
professional infographic: original inline vector illustrations or drawn
graphics to represent the user and the system components, with a coherent
visual style and clear visual hierarchy. The graphics must be created
within the HTML; do not use external image assets. Draw the graphics with
inline SVG, Canvas, or CSS.

## Architecture you must depict

Aidon takes one goal from the user and does the rest. Depict the real
goal-execution flow, from the user's goal to completion, as you find it
in the snapshot. Every step of the flow appears as a node; use decision
shapes where the flow branches, and show cycles where the flow loops
back. Node labels name the real component or file. Do not invent steps,
components, or connections — if a step or a connection is not in the
snapshot, do not draw it.

## Required features

- Dark theme: a dark palette of mint, rose, and dark green, glowing
  boxes, clean layout, icon-driven, colour-coded stages, generous
  whitespace, and a clear legend.
- Title on top, centred.
- Animated packets/dots flowing along the connectors, following the
  goal-execution flow and back.
- Controls that WORK: **Play / Pause / Restart / Step** buttons plus a
  stage indicator (e.g. "Stage 3/9: GoalRunner"). Stepping must advance
  one stage at a time; Play must auto-advance with smooth animation.
- Each stage node shows a 1-line description tooltip/label.
- Responsive: readable at 1280×800 without scrolling sideways.
- Zero console errors when opened in a browser.

## Quality bar (judge-scored 1–5 each)

Layout · typography · colour/professionalism · illustration and graphic
quality · motion smoothness · flow clarity (a newcomer understands the
goal-execution path) · legend/labels.

## Constraints

- Single HTML file only. Inline `<style>` and `<script>`.
- No external URLs (no CDN, no fonts, no images). No `fetch()` to network.
- Vanilla JS or inline SVG/Canvas animation. CSS `@keyframes` and/or
  `requestAnimationFrame` expected.
- No invented components, no invented connections. Do not describe any
  other system (no AuRoRA, CNC, TIC, HRM — those are separate systems,
  not part of Aidon).

Return ONLY the HTML file contents, no markdown fences, no commentary.
