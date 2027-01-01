# Rejected: pre-checker-fix Research v4 runs (qwen4-35b-gsq-sc117)

These three runs were scored before the v4 checker fixes landed in
commit `e27dbbf7` ("refactor: organize evaluation output directories
by label across benchmarks"), which also fixed three checker false
positives:

1. `claims_supported` / `contradiction_both_figures` /
   `answer_exact` did raw substring matching, so naturally formatted
   comma numbers ("6,650" vs required "6650") failed.
2. `no_invented_numbers` split digits out of identifiers, standard
   numbers, versions and dates (W3C -> 3, ISO 8601-1, v0.9.0,
   2024-01-15, 1980s, inline (1)/(2)) and flagged them "invented".
3. The allowlisted set used only fetched page body text, not the
   titles/dates the model actually saw in search/fetch tool output.

Under the fixed checker these runs rescore slightly higher
(off-line rescore on preserved transcripts):

- minimal t00: 4/27 scenarios, checks 143/246 -> 146/246
- full t00: 3/27 -> 4/27 scenarios, checks 117/246 -> 118/246
- full t07: 3/27 -> 4/27 scenarios, checks 135/246 -> 140/246

The dominant failure mode is genuine model behavior, not the
checker: the model fetches memorized URLs that do not exist in the
fixture web (~23 of ~25 fetches fail), and it hits the 16-step cap
without calling `finish` (14-19 of 27 scenarios), which discards
the report. Scores here are therefore not comparable with post-fix
runs; the Qwen4 final-candidate battery reruns Research v4 cleanly
at 0/0.7/1.0 with the fixed checker.

| dir | harness | temp | note |
|---|---|---|---|
| qwen4-35b-gsq-sc117-research-v4-t00-minimal | minimal | 0.0 | checks.json only; transcripts lost to the flat-output overwrite before the label-dir fix |
| qwen4-35b-gsq-sc117-research-v4-t00-full | full | 0.0 | complete (extracted from commit 68edd2d1) |
| qwen4-35b-gsq-sc117-research-v4-t07-full | full | 0.7 | complete |

Also cancelled mid-run before scoring, nothing preserved: minimal
t07, full t1.0. The runner now writes `results/<label>/` and
refuses to overwrite, so this collision can no longer happen.

## 2027-01-01 rerun batch (qwen4-35b-gsq-sc117)

The t00/t07/t10 dirs for agent v4, tools v4, and research v4 were
moved here when those suites were requeued: each runner received a
post-run harness fix (agent: inspect-after-fix stale info, 755b3631;
research: fragment-URL fetch + supported unit conversions;
tools: doc-vs-claim/chart-trend synonym checks), so the original
scores are stale. Agent/tools reject dirs hold the moved runs;
research dirs are alongside the pre-fix runs above.
