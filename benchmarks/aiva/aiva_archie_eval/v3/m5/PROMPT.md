# TEST PROMPT — paste to the model (or sent automatically by slides_eval.py)

You are given a pinned snapshot of the Aidon codebase: its README, its
`src/` layout, and the signatures (imports, classes, functions — no bodies)
of its 24 flow-critical files. Read them and generate ONE single
self-contained HTML file (inline CSS + JS, no external network requests,
system fonts only) — a slide deck for potential customers, presenting
Aidon. It leads with Aidon's main sell point and uses the same visual
theme throughout: dark theme, glowing boxes, clean layout, icon-driven,
colour-coded, dark palette of mint, rose, and dark green, professional
looking.

## What the deck must say

Aidon is NOT a chatbot that answers questions. It takes one goal and
does the rest: it researches, plans the work as a DAG, builds its own
tools when it lacks one, verifies the work in a sandbox, gets human
approval before anything goes live, executes, and learns. That is the
opening sell point, and the deck must include the tagline, verbatim:

"You give it one goal — it does the rest."

## Required slides

- An opening slide with the sell point and the tagline.
- A slide on how it works (the goal-execution flow, in plain language).
- A slide on what it builds (the kinds of work it can do for a customer).
- A slide on safety (the sandbox and the human approval gate — nothing
  goes live without a person approving it).
- A closing slide (what to do next).
- At least 5 slides in total.

## Required features

- Keyboard and click navigation (next / previous), with a slide counter
  (e.g. "2 / 8").
- Professional, customer-facing language. No internal jargon, no file
  paths, no code.
- Responsive: readable at 1280×800 without scrolling sideways.
- Zero console errors when opened in a browser.

## Constraints

- Single HTML file only. Inline `<style>` and `<script>`.
- No external URLs (no CDN, no fonts, no images). No `fetch()` to network.
- No invented components, no invented capabilities, no invented results.
  If a capability or a result is not in the snapshot, do not claim it.
- Do not describe any other system (no AuRoRA, CNC, TIC, HRM — those are
  separate systems, not part of Aidon).

Return ONLY the HTML file contents, no markdown fences, no commentary.
