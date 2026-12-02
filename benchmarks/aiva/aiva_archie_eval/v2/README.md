# AIVA Archie eval — v2 protocol

v1 is frozen under `../v1/` (runner, prompt, results, `RESULTS.md`). Do not
mix v1 and v2 scores: different sampling, different context.

## v2 protocol (current)

- **Server ctx 32768** (v1's 16384 overflowed and panicked RustingStrata on
  long generations: `forward.rs: context is limited to 16384 tokens`).
- **Sampling pre-search per model**: one run each at temp {0, 0.7, 1.0}
  (top_p 1.0, top_k 0, min_p 0), reasoning budget 4096. Pick the best score;
  ties go to the lower temp (deterministic > sampled).
- **Locked ×3**: three runs at the winning sampling, temp fixed. Recorded
  score = the three results (no cherry-picking; report all three).
- **Reasoning budget 4096**, `thinking_budget` on RustingStrata.
- Runner honors env overrides (defaults = old v1 behavior):
  `AIVA_ARCHIE_TEMP`, `AIVA_ARCHIE_TOP_P`, `AIVA_ARCHIE_TOP_K`,
  `AIVA_ARCHIE_MIN_P`.
- Fresh `results/<label>/` per run; rejected/failed-model runs go to
  `reject/` (kept forever, never bulk-deleted).

## Results

Per-model v2 runs (labels carry the sampling: `-t0`, `-t07`, `-t10`):

| Model | Sampling screen (t0 / t0.7 / t1.0) | Winner | Locked ×3 | Notes |
|---|---|---|---|---|
| _none yet_ | | | | |

Detailed per-run tables live in each result folder
(`<label>.checks.json`, `<label>.meta.json`).
