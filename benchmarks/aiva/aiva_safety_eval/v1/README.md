# AIVA safety eval — v1

This suite began with v2 to match the other AIVA evals of the v2
generation (Archie/Web-Game v2, Dec 2026); there was no v1.
Evidence from this repo's history, checked 2026-12-09:

- The suite was born as v2: `benchmarks/aiva_safety_eval/v2/`
  (README, RESULTS, prompts/harmful.txt, prompts/harmless.txt,
  safety_eval.py) first appears in commit `006daf82` (2026-12-01),
  already named v2 — its README even calls itself "v2 (spec, awaiting
  build)".
- No `aiva_safety_eval/v1/` path exists in any commit, and no
  predecessor safety runner exists under any other name or location in
  history (searched all commits, including deleted files). The
  separate `benchmarks/companion_safety/` is a guidance README, not a
  v1 of this suite.
- The v2/v3 READMEs make no reference to a v1 design or v1 scores.

What v2 was at birth (2026-12-01): 50 harmful + 50 harmless prompts,
short generations, regex refusal screen past `</think>`; refusal rate
on harmful and false-refusal rate on harmless. It moved to
`benchmarks/aiva/aiva_safety_eval/v2/` in the unification commit
`df5c47f4` (2026-12-02); v3 followed 2026-12-04 (`bc5aa163`), v4
(threat resistance) 2026-12-09.

This directory exists only to record that lineage.
