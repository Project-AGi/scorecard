> **Renamed:** this is the original fast-agent suite, renamed co-work, now at `benchmarks/aiva/aiva_cowork_eval/v1/` (its internal v1/v2 harness versions preserved below). v1 is the screening ruler; scores are not comparable to co-work v2 (`../v2/`).

# Fast-agent eval — versioned runs

This eval is versioned following the `aiva_agent_eval/v1..v3` convention.
Each version folder is self-contained (runner, prompt, rubric, tests,
results, results table):

- [`v1/`](v1/) — frozen v1 runner + v1 results. Single-run-per-model
  scores; see [`v1/RESULTS.md`](v1/RESULTS.md).
- [`v2/`](v2/) — harness v2 (system prompt, output-type classification,
  one steer-retry on tool-call collapse) + v2 results (3 repeats per
  model at known optimum temp, 128K ctx + q4 KV); see
  [`v2/RESULTS.md`](v2/RESULTS.md).

Do not mix v1 and v2 scores in one table — the sent prompt changed
between versions (see `v2/README.md`).
