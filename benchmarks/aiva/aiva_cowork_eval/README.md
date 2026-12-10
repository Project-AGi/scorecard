# Co-work eval — versioned runs

Renamed 2026-12-09: this suite was formerly named fast-agent
(`aiva_fastagent_eval/`); v1 and v2 are that suite's versions,
preserved as-is, and every reference was renamed to co-work.
There is no separate fast-agent suite anymore — co-work only.

Each version folder is self-contained (runner, prompt, rubric, tests,
results, results table):

- [`v1/`](v1/) — frozen v1 runner + v1 results. Single-run-per-model
  scores; see [`v1/RESULTS.md`](v1/RESULTS.md).
- [`v2/`](v2/) — harness v2 (system prompt, output-type classification,
  one steer-retry on tool-call collapse) + v2 results (3 repeats per
  model at known optimum temp, 128K ctx + q4 KV); see
  [`v2/RESULTS.md`](v2/RESULTS.md).
- [`v3/`](v3/) — pumped-up final-candidate verification (18 jobs,
  74 checks, frozen core anchors). New ruler: scores are NOT
  comparable to v1/v2; see [`v3/README.md`](v3/README.md).

Do not mix scores across versions in one table — the sent prompt
changed between versions.
