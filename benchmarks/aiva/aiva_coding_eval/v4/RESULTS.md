# AIVA coding eval v4 — result roster

Protocol: [README.md](README.md). 12 local repair tracks (+ a GitHub
workflow/repair track), per-track turn budgets, 11 randomized probes.
Score over **30 checks** without GitHub, **36** with it. v3 is frozen
historical at [`../v3/RESULTS.md`](../v3/RESULTS.md).

## Status

Harness, seeds, and unit tests are in place. No valid model run is in the
current tree. Runs landed 2026-12-09 to 2026-12-10 and were then removed
from the tree, so they exist only in git history. The sole current result
file is a contaminated skip marker referencing an SC117-labelled run that
was actually other weights; it is not a score and must not be used to skip
a model. Restoring history or re-queuing v4 is a separate decision.

Publish it once (from the authenticated machine):

```
benchmarks/aiva/aiva_coding_eval/v4/github_seed/setup_v4_branch.sh
```

The script builds two commits locally, verifies the seeded test fails at
both, and pushes `seed/v4` only if both checks fail as intended. It does not
force-push and does not touch `dev`/`main`.

## Runs

| Model | Checks | Tracks | Turns | Tok/track | Elapsed | Temp | Notes |
|---|---:|---:|---:|---:|---:|---:|---|
| _pending_ | | | | | | | |

## Scoring notes

- `cs`, `ts`, `kt` are skipped when their toolchain is absent; the
  denominator drops accordingly (per-track checks use scored tracks).
- The GitHub track's `gh_branch` now requires the branch to contain the
  `seed/v4` tip (compare status `ahead`), which is only true after the model
  resolves the forced rebase/merge. `gh_change` requires
  `PASS ledgerd (9/9)`, the test file unchanged, only allowed files
  changed, and no conflict markers.
- Automated checks gate structure; human review (see
  [RUBRIC.md](RUBRIC.md)) is required before a pass counts.
