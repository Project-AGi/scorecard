# Restaurant sim eval — v2 protocol

v1 is frozen under `../v1/` (runner, prompt, results, `RESULTS.md`). Do not
mix v1 and v2 scores.

## v2 protocol (current)

- **Server ctx 32768**, max_tokens 32768, reasoning budget 4096, temp 0,
  medium effort (unchanged from v1 — 32K already had 2× headroom).
- Sampling is not varied in v2 restaurant (single greedy run per model).
  If a future revision adds sampling search, it becomes v3, not an edit here.
- Fresh `results/<label>/` per run; incomplete/failed runs go to `reject/`
  (kept forever, never bulk-deleted).

## Results

| Model | Restaurant | Notes |
|---|---|---|
| _none yet_ | | |
