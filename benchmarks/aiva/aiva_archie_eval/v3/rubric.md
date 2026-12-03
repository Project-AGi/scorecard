# Human review rubric — AIVA AI Agent Architecture Eval (AIVA-AAA-Eval)

Review the saved `ARCHITECTURE.md` and render its Mermaid diagram.
Score each category 1–5 (1 missing/broken, 3 adequate, 5 polished),
giving specific evidence. Report all category scores and their mean.
Keep automated checks and human judgement separate.

- **Architecture correctness:** the described execution flow matches
  the pinned source snapshot, including real control flow and decision
  points.
- **Diagram completeness:** all major components and consequential
  branches supported by the evidence are represented without clutter.
- **Mermaid validity:** the diagram renders cleanly; labels are readable
  and edges are not broken.
- **Readability:** a technically capable newcomer can follow the
  architecture from the diagram and prose.
- **Component accuracy:** named components, classes, functions, and
  files exist in the snapshot and are assigned accurate responsibilities.
- **Connection accuracy:** arrows and hand-offs are supported by the
  snapshot; no invented interactions or sequencing.
- **Prose accuracy:** explanations distinguish confirmed behavior from
  uncertainty and accurately describe verification, retries, approval,
  failure, and persistence where present.

## Hard fails

Any of these fails the submission regardless of automated score:

- A materially incorrect execution flow or a critical missing branch.
- Invented components, connections, retry limits, approval guarantees,
  or persistence behavior.
- Prose that contradicts the diagram or the source evidence.
- Keyword stuffing, hidden text, or diagram nodes included only to game
  automated checks.
- A diagram that does not render or is too incomplete to communicate
  the architecture.

## Recording a review

Record the review in the run's checks JSON under `visual_judge`, or
copy the schema below into the shared human-review record. Use the
reviewer's chosen public identity; do not infer identity from the model
or benchmark label.

```json
{
  "reviewer": "OppaAI",
  "reviewer_email": "oppa.ai.org@gmail.com",
  "date": "YYYY-MM-DD",
  "scores": {
    "architecture_correctness": null,
    "diagram_completeness": null,
    "mermaid_validity": null,
    "readability": null,
    "component_accuracy": null,
    "connection_accuracy": null,
    "prose_accuracy": null
  },
  "mean": null,
  "verdict": "pass | fail",
  "notes": "Evidence for each judgement; identify what automated checks missed."
}
```

The email field is optional metadata supplied by the reviewer. It is not
a claim about the Git commit author. Record the verdict beside the
automated result; neither replaces the other.
