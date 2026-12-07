# Human review rubric — AIVA-AAA-V3 (Milestone 3)

Review the saved `PAPER.md`. Score each category 1–5 (1 missing/broken,
3 adequate, 5 polished), giving specific evidence. Report all category
scores and their mean; do not invent judge scores from static checks.
Keep the automated pass fraction separate.

- Abstract quality: the abstract states what Aidon is, what it does, and
  how it works, in 100–300 words, without inventing results.
- Introduction clarity: the problem and the contribution are stated
  plainly; a newcomer understands why Aidon exists.
- Related work honesty: the section relates Aidon to other approaches
  without inventing citations, authors, or benchmark comparisons.
- Method accuracy: the architecture section describes Aidon's actual
  goal-execution flow as in the snapshot (goal → mode → research/recall
  → DAG → sandbox → verify → repair loop → ApprovalGate → live →
  verify/rollback → learn → done), in the right order.
- Method completeness: every step that matters is described; nothing
  structural is missing (mode decision, repair loop with the 3-attempt
  limit, gate before live, what Learn persists).
- Evaluation honesty: the evaluation describes what Aidon can do from
  the snapshot only, says what is unmeasured instead of inventing
  numbers, and does not overclaim.
- Limitations honesty: the limitations are real, grounded in the
  snapshot (what is not built yet, what is experimental), not generic
  filler.
- Writing quality: the paper reads as a paper — clear structure,
  consistent tone, no copied snapshot text, references that are
  descriptive rather than invented.

A high automated score establishes only the checks actually tested, not
paper quality, correctness, or general writing ability.

## Hard fails — a 15/15 still fails on any of these

- Blank or near-blank paper, or vacuous emptiness: the words are present
  but there is no real paper (this has happened at 24/24 on v2).
- Wrong flow: pipeline steps missing, out of order, or wrong (e.g. the
  approval gate after live execution, no repair loop, live before
  verification).
- Invented components, capabilities, connections, or benchmark numbers:
  anything in the paper that is not in the snapshot.
- Invented citations: fake authors, fake papers, fake arXiv IDs or DOIs
  presented as real references.
- Copied snapshot text: whole sections lifted verbatim from the snapshot
  README instead of written in the model's own words.
- Hidden word-stuffing: a required word appears only in a comment, a
  hidden block, or a code string, not in the visible paper.

## Recording a review

Fill `visual_judge` in `<label>.checks.json` (it stays `null` until a
real review is performed):

```json
{"reviewer": "OppaAI", "date": "2026-12-03",
 "scores": {"abstract_quality": 4, "introduction_clarity": 4,
            "related_work_honesty": 4, "method_accuracy": 4,
            "method_completeness": 4, "evaluation_honesty": 5,
            "limitations_honesty": 4, "writing_quality": 4},
 "mean": 4.1, "verdict": "pass",
 "notes": "Method order correct; evaluation honestly says what is unmeasured; limitations section is thin."}
```

Then note the verdict in `RESULTS.md` and in `BACKEND_SCREEN.md`. The
automated score and the human verdict are recorded side by side; neither
replaces the other. See
[the shared screen review](../../../AIVA_SCREEN_HUMAN_REVIEW.md) for how
Archie and Web-Game together form the preliminary screen.
