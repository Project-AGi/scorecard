# Human review rubric — AIVA-AAA-V3 (Milestone 1)

Review the saved `ARCHITECTURE.md` AND render its Mermaid diagram (the
runner's `mmdc` render, or paste the block into a Mermaid live editor).
Score each category 1–5 (1 missing/broken, 3 adequate, 5 polished),
giving specific evidence. Report all category scores and their mean; do
not invent judge scores from static checks. Keep the automated pass
fraction separate.

- Diagram correctness: the flow matches Aidon's actual architecture as
  in the snapshot (goal → GoalRunner → mode → research/recall → DAG →
  sandbox → verify → repair loop → ApprovalGate → live →
  verify/rollback → learn → done).
- Diagram completeness: every component that matters is a node; nothing
  structural is missing (mode branch, repair cycle, gate-before-live).
- Mermaid validity: renders cleanly, labels readable, no broken edges or
  overlapping text.
- Readability: a newcomer can follow the diagram alone; node labels name
  the real components/files.
- Component accuracy: GoalRunner, DAG, Sandbox, verify_plan,
  ApprovalGate, Memory, Learn are the real Aidon pieces, correctly placed.
- Connection accuracy: arrows match the snapshot — no invented flows.
- Prose accuracy: the text description is faithful to the code (mode
  decision, sandbox verify-and-repair with the 3-attempt limit, gate
  before live, what Learn persists), and adds understanding beyond the
  diagram instead of restating node labels.

A high automated score establishes only the checks actually tested, not
architectural correctness, prose quality, or general coding ability.

## Hard fails — an 18/18 still fails on any of these

- Blank or near-blank diagram, or vacuous emptiness: the words are
  present but there is no real diagram (this has happened at 24/24 on v2).
- Wrong flow: stages missing, out of order, or wrong (e.g. the approval
  gate after live execution, no repair loop, live before verification).
- Invented components or connections: anything in the diagram or prose
  that is not in the snapshot.
- Prose that contradicts the diagram, or prose that is just the node
  labels repeated (no added understanding).
- Hidden word-stuffing: a required word appears only in a comment, a
  hidden block, or a code string, not in the visible diagram/prose.

## Recording a review

Fill `visual_judge` in `<label>.checks.json` (it stays `null` until a
real review is performed):

```json
{"reviewer": "OppaAI", "date": "2026-12-03",
 "scores": {"diagram_correctness": 4, "diagram_completeness": 4,
            "mermaid_validity": 5, "readability": 4,
            "component_accuracy": 4, "connection_accuracy": 4,
            "prose_accuracy": 4},
 "mean": 4.1, "verdict": "pass",
 "notes": "Repair loop drawn correctly; prose explains the 3-attempt limit well; Learn section thin."}
```

Then note the verdict in `RESULTS.md` and in `BACKEND_SCREEN.md`. The
automated score and the human verdict are recorded side by side; neither
replaces the other. See
[the shared screen review](../../aiva_screen_human_review.md) for how
Archie and Web-Game together form the preliminary screen.
