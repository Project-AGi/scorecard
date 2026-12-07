# AIVA research eval v3 — result roster

Protocol: [README.md](README.md) (8 fields, 17 checks: 2 per field +
global judge cross-check; temp sweep t0.0/t0.7/t1.0, best score, ties
to lower temp, 3 repeats at winner). Score = mean field score
(45% coverage + 25% faithfulness + 20% structure + 10% citations).

| Model | Score | Passed | Winner temp | Notes |
|---|---|---:|---|---|
| `agents-a1-apex-128k-t00` | 93.3 | 14/17 | t0.0 single-run | fails `due-diligence_grounded`, `agent-mode_grounded`, `animal-vision_grounded` |
| `occamy-1.0-apex-128k-t00` | 94.7 | 14/17 | t0.0 single-run | fails `due-diligence_grounded`, `animal-vision_grounded`, `self-improvement_grounded` |
| `occamy-ornith-128k-t07` | 93.7 | 12/17 | t0.7 single-run (carried-over temp) | 5 grounded-field fails |
| `cyber-tiel-128k-t00` | 96.3 | 13/17 | t0.0 single-run | best score of the six; fails vendor/due-diligence/agent-mode/self-improvement grounded |
| `agents-a1-128k-t07` | 88.3 | 12/17 | t0.7 single-run | lowest score of the six |
| `qwen4-ablit-128k-t00` | 85.1 | 8/17 | t0.0 single-run | weakest research of the six; fails 8 grounded checks + `judge_cross_check` |
