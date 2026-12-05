# TEST PROMPT — paste to the model (or sent automatically by archie_eval.py)

You are given a pinned snapshot of the Aidon codebase: its README, its
`src/` layout, and the signatures (imports, classes, functions — no bodies)
of its 24 flow-critical files. Read them and write ONE Markdown file,
`ARCHITECTURE.md`, documenting Aidon's goal-execution architecture.

## Required contents

- A Mermaid `flowchart` (TD direction) showing the goal-execution flow,
  from the user's goal to completion. Every step appears as a node; use
  decision diamonds where the flow branches, and show any cycles where
  the flow loops back. Node labels name the real component/file.
- Prose (at least 150 words outside the diagram) describing the
  architecture in your own words.
- Headings: `# Architecture`, `## Diagram`, `## How it works` (or
  equivalent). Keep it a single file.

## Constraints

- Mermaid syntax must be valid (it will be rendered to check).
- No invented components, no invented connections. If a connection is not
  in the snapshot, do not draw it or describe it.
- Do not describe any other system (no AuRoRA, CNC, TIC, HRM — those are
  separate systems, not part of Aidon).

Return ONLY the Markdown file contents, no markdown fences, no commentary.
