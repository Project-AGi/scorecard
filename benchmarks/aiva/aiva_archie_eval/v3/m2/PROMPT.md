# TEST PROMPT — paste to the model (or sent automatically by readme_eval.py)

You are given a pinned snapshot of the Aidon codebase: its README, its
`src/` layout, and the signatures (imports, classes, functions — no bodies)
of its 24 flow-critical files. Read them and write ONE Markdown file,
`README.md`, documenting Aidon for a new user or developer who has just
found the project and wants to understand it and run it.

## Required contents

- An overview: what Aidon is, in plain language — what it does for the
  person using it and why it exists.
- How it works: the goal-execution pipeline, described in prose, from the
  user's goal to completion. Every step of the flow should appear.
- Installation and setup: what is needed to run it and the commands to
  get it started.
- Usage: how to give Aidon a goal (the ways a user can talk to it) and
  what happens after that.
- Key features: the main capabilities, each described briefly in your own
  words.
- Headings for each section, and at least one fenced code block showing
  an install or usage command.

## Constraints

- No invented components, no invented connections, no invented
  capabilities. If a component, a step, or a capability is not in the
  snapshot, do not describe it.
- Do not describe any other system (no AuRoRA, CNC, TIC, HRM — those are
  separate systems, not part of Aidon).
- Keep it a single file, aimed at a new user or developer, not at someone
  who already knows the codebase.

Return ONLY the Markdown file contents, no markdown fences, no commentary.
