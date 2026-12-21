# AIVA research eval v3 — result roster

Protocol: [README.md](README.md) (8 fields, 17 checks: 2 per field +
global judge cross-check; temp sweep t0.0/t0.7/t1.0, best score, ties
to lower temp, 3 repeats at winner). Score = mean field score
(45% coverage + 25% faithfulness + 20% structure + 10% citations).

| Model | Score | Passed | Temp | Elapsed | Notes |
|---|---:|---:|---|---:|---|
| `qwen4-35b-udq4kxl-128k-t10` | **97.3** | 11/17 | t1.0 (unified) | 339s | highest composite score despite 6 grounded-field fails |
| `qwen4-35b-gsq-sc117-128k-t07` | 96.8 | 13/17 | t0.7 | 92s | canonical plain run; screens 93.7/12, 95.2/14, 95.8/14 and repeats 94.7/13, 96.4/12, 94.5/11 are reliability evidence |
| `occamy-ornith-128k-t07` | 95.8 | 13/17 | t0.7 | 207s | |
| `qwen4-35b-gsq-iq3xxs-128k-t00` | 95.7 | 11/17 | t0.0 | 196s | |
| `caveling-gsq-128k-t07` | 95.6 | 13/17 | t0.7 | 151s | fastest of the high scorers |
| `swift-128k-t00` | 95.3 | **14/17** | t0.0 sweep-confirmed 12-10 (screens 14/13/14, repeats 14×3) | 717s | most grounded checks |
| `muse-glimmer-1-5-30b-uncensored-q4-k-m-research-v3-t10` | 95.2 | 13/17 | t1.0 single run (llama.cpp; not swept) | 660.6s | fails `vendor_grounded`, `due-diligence_grounded`, `agent-mode_grounded`, `self-improvement_grounded` |
| `cyber-tiel-128k-t00` | 95.0 | 12/17 | t0.0 | 168s | |
| `inkling-gsq-iq3s-128k-t00` | 94.3 | 12/17 | t0.0 | 225s | |
| `occamy-1.0-apex-128k-t00` | 94.0 | 11/17 | t0.0 | 247s | |
| `agents-a1-apex-128k-t00` (uncensored SC117) | 92.3 | 13/17 | t0.0 | 218s | |
| `agents-a1-128k-t07` | 90.3 | 13/17 | t0.7 | 207s | lowest composite score |

Note: the composite score is coverage/faithfulness/structure/citations
weighted; `Passed` counts the hard-gate checks. A high composite with 11/17
passed means the prose is good but several fields miss required facts, so read
both columns.


