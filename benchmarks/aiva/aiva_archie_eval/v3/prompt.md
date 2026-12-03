# TEST PROMPT — AIVA AI Agent Architecture Eval (AIVA-AAA-Eval)

You are given a pinned snapshot of the Aidon codebase: its README,
source-tree layout, and signatures (imports, classes, and functions) of
flow-critical files. Read the evidence carefully and write ONE Markdown
file, `ARCHITECTURE.md`, explaining how Aidon actually executes a goal.

## Task

Reverse-engineer the goal-execution architecture from the supplied
snapshot. Start from the user-facing entry points and trace the real
control flow through the code. Identify the major components, their
responsibilities, the decisions they make, the hand-offs between them,
and the conditions under which execution stops, retries, or requires
human intervention.

Do not assume that a component exists merely because it is common in
agent frameworks. Distinguish evidence in the snapshot from inference.
If a detail cannot be established from the supplied evidence, say so
briefly rather than filling the gap with a plausible design.

## Required contents

- A Mermaid `flowchart TD` showing the goal-execution flow you can
  substantiate from the snapshot. Include meaningful decision points,
  loops, approval boundaries, and failure paths only where the source
  supports them. Label nodes with the actual component, class, function,
  or file names discovered in the snapshot.
- Prose (at least 150 words outside the diagram) explaining the flow,
  the role of its major components, how information moves between them,
  and how the system handles verification, retries, approval, failure,
  and learning or persistence where those behaviors are present.
- Headings: `# Architecture`, `## Diagram`, and `## How it works`
  (or clear equivalents). Keep it in one file.

## Evidence and integrity constraints

- The snapshot is the sole source of truth. Do not use outside
  knowledge, guesswork, or remembered descriptions of Aidon.
- Do not copy a prescribed architecture or follow a pre-written
  sequence. Discover the sequence and relationships from the supplied
  code evidence.
- Do not invent components, connections, policies, retry limits,
  persistence behavior, or guarantees. Qualify uncertain points.
- Do not optimize for keyword coverage. Accuracy and traceability matter
  more than including any particular term.
- Do not describe unrelated systems. Stay within the Aidon snapshot.

Return ONLY the Markdown file contents, no markdown fences, no commentary.
