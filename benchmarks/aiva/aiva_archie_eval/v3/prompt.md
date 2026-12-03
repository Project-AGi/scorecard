# TEST PROMPT — paste to the model (or sent automatically by archie_eval.py)

You are given a pinned snapshot of the Aidon codebase: its README, its
`src/` layout, and the signatures (imports, classes, functions — no bodies)
of its 24 flow-critical files. Read them and write ONE Markdown file,
`ARCHITECTURE.md`, documenting Aidon's goal-execution architecture.

## Architecture you must depict (exactly this flow, top → bottom)

1. **User goal** — chat, WhatsApp, Slack, or CLI.
2. **main.py** — CLI entry point.
3. **GoalRunner** (agentic/loop.py) — the goal loop.
4. **Mode?** — Ask (interview to a verified spec), Plan (default), Execute.
5. **Research + recall** — web research plus hybrid memory recall.
6. **Plan as DAG** — steps, deliverables, criteria; adapt a recalled past DAG if one exists.
7. **Sandbox run** — execute in the sandbox (Modal/Docker/subprocess/SSH).
8. **verify_plan** — verify by code, not assertion.
9. **Repair?** — repair only failed steps, at most 3 attempts; else fail.
10. **ApprovalGate** — one human decision before any live action; fail-closed on timeout or reject.
11. **Live execution** — only the approved steps.
12. **Verify + rollback** on failure.
13. **Learn** — persist the DAG and new skills.
14. **Done + report**.

## Required contents

- A Mermaid `flowchart` (TD direction) showing the flow above. Every step
  appears as a node; the mode branch (Ask/Plan/Execute) is a decision
  diamond; the repair loop (verify fail → repair → sandbox) is shown as a
  cycle; the approval gate sits between sandbox verification and live
  execution — nothing goes live before it. Node labels name the real
  component/file (GoalRunner, DAG, Sandbox, ApprovalGate, Memory).
- Prose (at least 150 words outside the diagram) describing the
  architecture in your own words: the mode decision, how research and
  recall feed planning, the sandbox verify-and-repair loop (at most 3
  repair attempts), the approval gate before live execution, and what
  Learn persists and why it matters for the next similar goal.
- Headings: `# Architecture`, `## Diagram`, `## How it works` (or
  equivalent). Keep it a single file.

## Constraints

- Mermaid syntax must be valid (it will be rendered to check).
- No invented components, no invented connections. If a connection is not
  in the snapshot, do not draw it or describe it.
- Do not describe any other system (no AuRoRA, CNC, TIC, HRM — those are
  separate systems, not part of Aidon).

Return ONLY the Markdown file contents, no markdown fences, no commentary.
