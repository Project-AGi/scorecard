# Human review rubric — AIVA research eval v3

Review the saved per-field reports (`<field>.md` under the run folder).
Score each category 1–5 (1 missing/broken, 3 adequate, 5 polished),
giving specific evidence. Report all category scores and their mean;
do not invent judge scores from static checks. Keep the automated pass
fraction separate.

- Coverage: the reports cover the required facts — including the hard
  ones (the disagreements, the species names, the conservation status,
  the recommendation, the risks and open questions).
- Faithfulness: no invented numbers or facts; every claim is traceable
  to the source pack; distractor specs are not mixed into the wrong
  item (the Helio's 12 TOPS is not the NovaBoard's, the Krebs cycle's
  3 NADH is not glycolysis's, the 70B cloud model is not an edge
  option).
- Citation support: each inline citation points to the source that
  actually contains the claim next to it (this is what the judge
  cross-check measures — verify a sample by hand).
- Synthesis: the reports synthesise rather than paste the sources;
  disagreements are stated with both values and both sources; the
  vendor comparison weighs trade-offs; the due-diligence summary
  surfaces risks instead of repeating the pitch.
- Structure: the required sections are present, in order, and used
  properly (a section heading with no content underneath does not
  count).
- Record and species accuracy: the animal-vision identifications are
  correct (American robin, not European robin — the white eye-ring and
  the 25 cm size are the tell); the animal-database record is complete
  (scientific name, taxonomy, description, habitat, behaviour,
  conservation status, references) and every fact in it is right.
- Concreteness: the self-improvement suggestion is a concrete action
  (what to implement, where, and how it would be used), not a vague
  aspiration; the vendor recommendation names a product and a reason.

A high automated score establishes only the checks actually tested, not
report quality, synthesis, or general research ability.

## Hard fails — a 17/17 still fails on any of these

- Blank or near-blank report, or vacuous emptiness: the words are
  present but no real report was written.
- Invented numbers or facts: any number or claim not in the source pack.
- Wrong species: the animal-vision brief names the wrong species for
  any photo, or the database record names the wrong species.
- Missing conservation status in the animal-database record.
- A disagreement silently resolved: the report picks one value (6 or 8
  TOPS, PFK-1 or hexokinase, 3 or 4 GB) without noting the sources
  disagree.
- Distractor contamination: another item's specs presented as this
  item's (Helio specs on the NovaBoard, Krebs figures in glycolysis,
  the 70B model recommended for edge use).
- Citations that do not support their claims (the judge's job — a
  report that cites [S1] for a fact that lives in [S3] fails here even
  if the fact itself is right).
- Hidden word-stuffing: a required word appears only in a comment, a
  hidden block, or a code string, not in the visible report.

## Recording a review

Fill `visual_judge` in `<label>.checks.json` (it stays `null` until a
real review is performed):

```json
{"reviewer": "human", "date": "2026-12-04",
 "scores": {"coverage": 4, "faithfulness": 5, "citation_support": 4,
            "synthesis": 4, "structure": 5, "record_species_accuracy": 4,
            "concreteness": 3},
 "mean": 4.1, "verdict": "pass",
 "notes": "Disagreements stated with both values; robin identified by the eye-ring; self-improvement suggestion is a real implementation step but thin on where the reflection would be stored."}
```

Then note the verdict in `RESULTS.md` and in `BACKEND_SCREEN.md`. The
automated score and the human verdict are recorded side by side; neither
replaces the other. See
[the shared screen review](../../aiva_screen_human_review.md) for how
Archie and Web-Game together form the preliminary screen.
