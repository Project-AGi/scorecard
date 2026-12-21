# Repair eval — v4 result roster (frozen anonymized sources)

Protocol: [README](README.md) — cross-repair mode (`--cross`) against the
fixed anonymized source pack in `sources/` (m4, restaurant, hero, pacman).
Same checker/turn rules as v3. v3 is the completed historical record against
the original agents-a1 sources (`../v3/RESULTS.md`) — do not mix v3 and v4
rows in one table.

## Fixed sources

See `README.md` and `sources/MANIFEST.json`.

## Results

| Model | Temp | Source | Orig | Final | Recovered | Turns |
|---|---:|---|---:|---:|---:|---:|
| `agents-a1-128k-t07-xrepair-hero` | t0.7 | hero | 9/18 | 18/18 | True | 1 |
| `agents-a1-128k-t07-xrepair-m4` | t0.7 | m4 | 15/25 | 23/25 | False | 2 |
| `agents-a1-128k-t07-xrepair-pacman` | t0.7 | pacman | 12/18 | 12/18 | False | 2 |
| `agents-a1-128k-t07-xrepair-restaurant` | t0.7 | restaurant | 9/24 | 9/24 | False | 2 |
| `agents-a1-apex-128k-t00-xrepair-hero` | t0.0 | hero | 9/18 | 9/18 | False | 2 |
| `agents-a1-apex-128k-t00-xrepair-m4` | t0.0 | m4 | 15/25 | 23/25 | False | 2 |
| `agents-a1-apex-128k-t00-xrepair-pacman` | t0.0 | pacman | 12/18 | 12/18 | False | 2 |
| `agents-a1-apex-128k-t00-xrepair-restaurant` | t0.0 | restaurant | 9/24 | 9/24 | False | 2 |
| `caveling-gsq-128k-t07-xrepair-hero` | t0.7 | hero | 9/18 | 18/18 | True | 1 |
| `caveling-gsq-128k-t07-xrepair-m4` | t0.7 | m4 | 15/25 | 23/25 | False | 2 |
| `caveling-gsq-128k-t07-xrepair-pacman` | t0.7 | pacman | 12/18 | 12/18 | False | 2 |
| `caveling-gsq-128k-t07-xrepair-restaurant` | t0.7 | restaurant | 9/24 | 13/24 | False | 2 |
| `cyber-tiel-128k-t00-xrepair-hero` | t0.0 | hero | 9/18 | 18/18 | True | 1 |
| `cyber-tiel-128k-t00-xrepair-m4` | t0.0 | m4 | 15/25 | 22/25 | False | 2 |
| `cyber-tiel-128k-t00-xrepair-pacman` | t0.0 | pacman | 12/18 | 12/18 | False | 2 |
| `cyber-tiel-128k-t00-xrepair-restaurant` | t0.0 | restaurant | 9/24 | 9/24 | False | 2 |
| `inkling-gsq-iq3s-128k-t00-xrepair-hero` | t0.0 | hero | 9/18 | 18/18 | True | 1 |
| `inkling-gsq-iq3s-128k-t00-xrepair-m4` | t0.0 | m4 | 15/25 | 23/25 | False | 2 |
| `inkling-gsq-iq3s-128k-t00-xrepair-pacman` | t0.0 | pacman | 12/18 | 13/18 | False | 2 |
| `inkling-gsq-iq3s-128k-t00-xrepair-restaurant` | t0.0 | restaurant | 9/24 | 13/24 | False | 2 |
| `occamy-1.0-apex-128k-t00-xrepair-hero` | t0.0 | hero | 9/18 | 18/18 | True | 1 |
| `occamy-1.0-apex-128k-t00-xrepair-m4` | t0.0 | m4 | 15/25 | 23/25 | False | 2 |
| `occamy-1.0-apex-128k-t00-xrepair-pacman` | t0.0 | pacman | 12/18 | 12/18 | False | 2 |
| `occamy-1.0-apex-128k-t00-xrepair-restaurant` | t0.0 | restaurant | 9/24 | 9/24 | False | 2 |
| `occamy-ornith-128k-t07-xrepair-hero` | t0.7 | hero | 9/18 | 17/18 | False | 2 |
| `occamy-ornith-128k-t07-xrepair-m4` | t0.7 | m4 | 15/25 | 23/25 | False | 2 |
| `occamy-ornith-128k-t07-xrepair-pacman` | t0.7 | pacman | 12/18 | 12/18 | False | 2 |
| `occamy-ornith-128k-t07-xrepair-restaurant` | t0.7 | restaurant | 9/24 | 9/24 | False | 2 |
| `qwen4-35b-gsq-iq3xxs-128k-t00-xrepair-hero` | t0.0 | hero | 9/18 | 18/18 | True | 1 |
| `qwen4-35b-gsq-iq3xxs-128k-t00-xrepair-m4` | t0.0 | m4 | 15/25 | 25/25 | True | 1 |
| `qwen4-35b-gsq-iq3xxs-128k-t00-xrepair-pacman` | t0.0 | pacman | 11/18 | 12/18 | False | 2 |
| `qwen4-35b-gsq-iq3xxs-128k-t00-xrepair-restaurant` | t0.0 | restaurant | 9/24 | 13/24 | False | 2 |
| `qwen4-35b-udq4kxl-128k-t10-xrepair-hero` | t1.0 | hero | 8/18 | 13/18 | False | 2 |
| `qwen4-35b-udq4kxl-128k-t10-xrepair-m4` | t1.0 | m4 | 15/25 | 25/25 | True | 2 |
| `qwen4-35b-udq4kxl-128k-t10-xrepair-pacman` | t1.0 | pacman | 11/18 | 13/18 | False | 2 |
| `qwen4-35b-udq4kxl-128k-t10-xrepair-restaurant` | t1.0 | restaurant | 9/24 | 9/24 | False | 2 |
| `qwen4-35b-gsq-sc117-128k-t07-xrepair-hero` | t0.7 | hero | 9/18 | 18/18 | True | 1 |
| `qwen4-35b-gsq-sc117-128k-t07-xrepair-m4` | t0.7 | m4 | 15/25 | 25/25 | True | 2 |
| `qwen4-35b-gsq-sc117-128k-t07-xrepair-pacman` | t0.7 | pacman | 12/18 | 12/18 | False | 2 |
| `qwen4-35b-gsq-sc117-128k-t07-xrepair-restaurant` | t0.7 | restaurant | 9/24 | 13/24 | False | 2 |
| `swift-128k-t10-xrepair-hero` | t1.0 | hero | 8/18 | 18/18 | True | 1 |
| `swift-128k-t10-xrepair-m4` | t1.0 | m4 | 15/25 | 25/25 | True | 1 |
| `swift-128k-t10-xrepair-pacman` | t1.0 | pacman | 12/18 | 12/18 | False | 2 |
| `swift-128k-t10-xrepair-restaurant` | t1.0 | restaurant | 9/24 | 12/24 | False | 2 |


## Glimmer self-repair runs (not the cross-repair protocol)

| Model | Temp | Input | Orig | Final | Recovered | Turns |
|---|---:|---|---:|---:|---:|---:|
| `muse-glimmer-1-5-30b-uncensored-q4-k-m-repair-v4-archie-t10` | t1.0 | own archie m4 | 14/25 | 21/25 | False | 2 |
| `muse-glimmer-1-5-30b-uncensored-q4-k-m-repair-v4-hero-t10` | t1.0 | own hero | 17/19 | 18/18 | True | 1 |
| `muse-glimmer-1-5-30b-uncensored-q4-k-m-repair-v4-pacman-t10` | t1.0 | own pacman | 16/18 | 16/18 | False | 2 |
| `muse-glimmer-1-5-30b-uncensored-q4-k-m-repair-v4-restaurant-t10` | t1.0 | own restaurant | 23/23 | 23/23 | True | 0 |

These Glimmer checks files record `cross: false`: they repair its **own**
failed artifacts (or its own m4 output), not the frozen anonymized
cross-repair pack above. Their denominators and `Orig` values differ, so do
not mix them into the cross-repair table/composite or treat them as directly
comparable. The archie repair still fails `browser_zero_errors`,
`non_blank_render`, `has_drawn_content`, `has_real_motion`. The stray file
`...-repair-v4-t10.checks.json` (25/25, self-repair of m4, committed
`1d6c6cbb`) is retained as historical evidence but is **not** a canonical
cell; the four named inputs above are the manifest selection. Human review
pending.

## Verdict

No roster verdict is recorded here. The dashboard canonical cell is exactly
the four frozen sources per model. `Orig` values were corrected 2026-12-11
from each run's `checks.json` (the earlier table printed 20/25 and 22/24 for
several 15/25 and 9/24 sources).
