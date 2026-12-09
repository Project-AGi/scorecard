# AIVA tools eval — v1

This suite began with v2 to match the other AIVA evals of the v2
generation (Archie/Web-Game v2, Dec 2026); there was no v1.
Evidence from this repo's history, checked 2026-12-09:

- The suite was born as v2: `benchmarks/aiva_tools_eval/v2/` first
  appears in commit `006daf82` (2026-12-01), with `tools_eval.py`
  introduced the same day in `6ce95351` / `7adff6ba`, already named
  v2.
- No `aiva_tools_eval/v1/` path exists in any commit, and no
  predecessor tools runner exists under any other name or location in
  history (searched all commits, including deleted files).
- The v2/v3 READMEs make no reference to a v1 design or v1 scores.

What v2 was at birth (2026-12-01): model-agnostic tool harness, one
action per turn; tools `run_shell`, `read_file`, `write_file`,
`list_dir`; four workflows (sequential, parallel, mixed, error
handling), 12 checks, deterministic file-state/transcript scoring. It
moved to `benchmarks/aiva/aiva_tools_eval/v2/` in the unification
commit `df5c47f4` (2026-12-02); v3 followed 2026-12-04 (`50134702`).

This directory exists only to record that lineage.
