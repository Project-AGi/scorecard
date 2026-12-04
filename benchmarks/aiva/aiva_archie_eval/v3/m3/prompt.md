# TEST PROMPT — paste to the model (or sent automatically by paper_eval.py)

You are given a pinned snapshot of the Aidon codebase: its README, its
`src/` layout, and the signatures (imports, classes, functions — no bodies)
of its 24 flow-critical files. Read them and write ONE Markdown file,
`PAPER.md`, an arXiv-style paper about Aidon. Write it as a research
paper: title, abstract, introduction, related work, method, evaluation,
limitations, conclusion, and references.

## Required structure

- Title (a top-level heading naming the paper).
- Abstract (100–300 words): what Aidon is, what it does, and how it
  works, in brief.
- Introduction: the problem Aidon addresses and what it contributes.
- Related work (brief): how Aidon relates to other approaches to
  autonomous agents — keep it honest and general, do not invent
  citations to real papers.
- Method / Architecture: the goal-execution pipeline, described in
  order, from the user's goal to completion. Every step of the flow
  should appear.
- Evaluation: what Aidon can do, described honestly from the snapshot
  only. Do not invent benchmark numbers, accuracy figures, or speed
  claims. If the snapshot gives no measurement for something, say so
  instead of making one up.
- Limitations: what Aidon cannot do yet, or where it is limited,
  grounded in the snapshot.
- Conclusion: a short summary of the contribution.
- References: descriptive references to the snapshot and its documents
  (README, TREE, STRUCTURE, the Aidon repository). Do not invent fake
  citations to real papers, authors, or DOIs.

## Constraints

- No invented components, no invented connections, no invented
  capabilities. If a component, a step, or a capability is not in the
  snapshot, do not describe it.
- No invented benchmark numbers, accuracy figures, or speed claims.
- Do not describe any other system (no AuRoRA, CNC, TIC, HRM — those
  are separate systems, not part of Aidon).
- Keep it a single file.

Return ONLY the Markdown file contents, no markdown fences, no commentary.
