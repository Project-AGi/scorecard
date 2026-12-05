# AIVA-AAA-V3 — combined results (Milestones 1–5)

Protocol: see [README.md](README.md) — pinned Aidon snapshot (commit
`5ecbbdec`), sampling pre-search (t0/t0.7/t1.0, 1 run each, ties go to
the lower temp), reasoning budget 4096. Folders:
`results/<model>/m1|m2|m3|m4|m5/<label>/`. Per-milestone runners,
prompts, and rubrics live in `m1/`–`m5/`.

> Context note (2026-12-05): the runs below were served at **16K server
> ctx** (model presets) with per-model calibrated KV, not the protocol
> default of **128K ctx with q4 KV**. A rerun at 128K/q4 is queued; once
> it lands we decide whether these 16K rows stay or are discarded. Do
> not compare 16K rows against 128K rows.

## Scores (automated checks, passed/total)

| Label | Model | Temp | M1 ARCHITECTURE | M2 README | M3 PAPER | M4 EXPLAINER | M5 SLIDES |
|---|---|---:|---:|---:|---:|---:|---:|
| `qwen4-screen-t00` | `qwen4` | 0.0 | 13/18 | 1/14 | 9/15 | 6/18 | 2/14 |
| `qwen4-screen-t07` | `qwen4` | 0.7 | 5/18 | 1/14 | 10/15 | 5/18 | 2/14 |
| `qwen4-screen-t10` | `qwen4` | 1.0 | 11/18 | 2/14 | 9/15 | 6/18 | 2/14 |
| `qwen4-opt-t00` | `qwen4` | 0.0 | 5/18 | 1/14 | 9/15 | 6/18 | 2/14 |
| `qwen4-uncensored-screen-t00` | `qwen4-uncensored` | 0.0 | 5/18 | 10/14 | 9/15 | 5/18 | 2/14 |
| `qwen4-uncensored-screen-t07` | `qwen4-uncensored` | 0.7 | 13/18 | 11/14 | 9/15 | 5/18 | 2/14 |
| `qwen4-uncensored-screen-t10` | `qwen4-uncensored` | 1.0 | 5/18 | 11/14 | 9/15 | 5/18 | 2/14 |
| `qwen4-uncensored-opt-t07` | `qwen4-uncensored` | 0.7 | 6/18 | 1/14 | 9/15 | 5/18 | 2/14 |
| `agents-a1-apex-screen-t00` | `agents-a1-apex` | 0.0 | 8/18 | 6/14 | 14/15 | 5/18 | 2/14 |
| `agents-a1-apex-screen-t07` | `agents-a1-apex` | 0.7 | 5/18 | 1/14 | 13/15 | 5/18 | 4/14 |
| `agents-a1-apex-screen-t10` | `agents-a1-apex` | 1.0 | 3/18 | 14/14 | 14/15 | 11/18 | 5/14 |
| `agents-a1-apex-opt-t00` | `agents-a1-apex` | 0.0 | 8/18 | 1/14 | 14/15 | 5/18 | 2/14 |
| `occamy-1.0-apex-screen-t00` | `occamy-apex` | 0.0 | 14/18 | 2/14 | 13/15 | 5/18 | 6/14 |
| `occamy-1.0-apex-screen-t07` | `occamy-apex` | 0.7 | 13/18 | 3/14 | 11/15 | 5/18 | 2/14 |
| `occamy-1.0-apex-screen-t10` | `occamy-apex` | 1.0 | 12/18 | 1/14 | 15/15 | 5/18 | 5/14 |
| `occamy-1.0-apex-opt-t00` | `occamy-apex` | 0.0 | 13/18 | 2/14 | 12/15 | 5/18 | 4/14 |
| `occamy-ornith-opt-t07` | `occamy-ornith` | 0.7 | 16/18 | 1/14 | 15/15 | 6/18 | 2/14 |
| `cyber-tiel-opt-t00` | `cyber-tiel` | 0.0 | 13/18 | 1/14 | 15/15 | 5/18 | 4/14 |
| `caveling-gsq-opt-t07` | `caveling-gsq` | 0.7 | 13/18 | 1/14 | 14/15 | 6/18 | 3/14 |
| `inkling-gsq-iq3s-opt-t00` | `inkling-gsq-iq3s` | 0.0 | 14/18 | 1/14 | 11/15 | 3/18 | 3/14 |
| `swift-opt-t00` | `swift` | 0.0 | 15/18 | 1/14 | 10/15 | 5/18 | 2/14 |
| `agents-a1-opt-t07` | `agents-a1` | 0.7 | 10/18 | 14/14 | 14/15 | 5/18 | 7/14 |

`screen` = temp sweep rows (winner picked by M1, ties go to the lower
temp); `opt` = run at the picked/known optimum temp. Several M2/M4/M5
runs exited rc=1 but still wrote check artifacts — scores above are
from the saved checks files. `visual_judge` is `null` everywhere: no
human review recorded yet, so no score above counts as a pass.
