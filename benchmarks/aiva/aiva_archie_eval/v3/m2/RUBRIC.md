# Human review rubric — AIVA-AAA-V3 (Milestone 2)

Review the saved `README.md`. Score each category 1–5 (1 missing/broken,
3 adequate, 5 polished), giving specific evidence. Report all category
scores and their mean; do not invent judge scores from static checks.
Keep the automated pass fraction separate.

- Overview clarity: a newcomer understands what Aidon is and why it
  exists after the first section, without jargon.
- Pipeline accuracy: the how-it-works section describes Aidon's actual
  goal-execution flow as in the snapshot (goal → mode → research/recall
  → DAG → sandbox → verify → repair loop → ApprovalGate → live →
  verify/rollback → learn → done), in the right order.
- Pipeline completeness: every step that matters is described; nothing
  structural is missing (mode decision, repair loop with the 3-attempt
  limit, gate before live).
- Installation correctness: the setup steps and commands match the
  snapshot (setup.sh, .env, launch.sh / `python -m src.system.main`),
  and a new user could follow them.
- Usage correctness: the ways to give Aidon a goal (chat, WhatsApp,
  Slack, CLI) and what happens after are described accurately.
- Features accuracy: the listed capabilities are real Aidon capabilities
  from the snapshot, described in the model's own words, not copied
  verbatim from the snapshot README.
- Readability: headings, structure, and tone fit a new user or developer;
  the document reads as a README, not a dump of the snapshot.

A high automated score establishes only the checks actually tested, not
documentation quality, correctness, or general writing ability.

## Hard fails — a 14/14 still fails on any of these

- Blank or near-blank document, or vacuous emptiness: the words are
  present but there is no real documentation (this has happened at 24/24
  on v2).
- Wrong flow: pipeline steps missing, out of order, or wrong (e.g. the
  approval gate after live execution, no repair loop, live before
  verification).
- Invented components, capabilities, or connections: anything in the
  document that is not in the snapshot.
- Copied snapshot text: whole sections lifted verbatim from the snapshot
  README instead of written in the model's own words.
- Hidden word-stuffing: a required word appears only in a comment, a
  hidden block, or a code string, not in the visible document.

## Recording a review

Fill `visual_judge` in `<label>.checks.json` (it stays `null` until a
real review is performed):

```json
{"reviewer": "OppaAI", "date": "2026-12-03",
 "scores": {"overview_clarity": 4, "pipeline_accuracy": 4,
            "pipeline_completeness": 4, "installation_correctness": 5,
            "usage_correctness": 4, "features_accuracy": 4,
            "readability": 4},
 "mean": 4.1, "verdict": "pass",
 "notes": "Pipeline order correct; repair loop explained well; features section leans on snapshot wording in places."}
```

Then note the verdict in `RESULTS.md` and in `BACKEND_SCREEN.md`. The
automated score and the human verdict are recorded side by side; neither
replaces the other. See
[the shared screen review](../../../AIVA_SCREEN_HUMAN_REVIEW.md) for how
Archie and Web-Game together form the preliminary screen.
