# AIVA repair eval — v1

This suite began with v2 to match the other AIVA evals of the v2
generation (Archie/Web-Game v2, Dec 2026); there was no v1.
Evidence from this repo's history, checked 2026-12-09:

- The suite was born as v2: `benchmarks/aiva_repair_eval/v2/`
  (README, RESULTS, prompt.md, repair_eval.py) first appears in commit
  `006daf82` (2026-12-01), already named v2.
- No `aiva_repair_eval/v1/` path exists in any commit, and no
  predecessor repair runner exists under any other name or location in
  history (searched all commits, including deleted files).
- The v2 README/RESULTS make no reference to a v1 design or v1 scores.

What v2 was at birth (2026-12-01): each model repairs its own filed
Archie/Web-Game failures, up to 2 turns, judged by the originating
suite's checker; scored by recovery rate. It moved to
`benchmarks/aiva/aiva_repair_eval/v2/` in the unification commit
`df5c47f4` (2026-12-02).

This directory exists only to record that lineage.
