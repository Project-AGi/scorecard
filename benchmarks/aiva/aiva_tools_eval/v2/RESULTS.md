# aiva_tools_eval — v2 result roster

Protocol: [README](README.md) — 4 workflows (sequential, parallel, mixed,
error recovery), one action per turn, 8–10 turn cap per task, sandboxed
filesystem. Score is deterministic file-state + transcript checks.

| Model | Checks | Tasks | Turns | Tool errors | Elapsed | Notes |
|---|---:|---:|---:|---:|---:|---|
| `agents-a1-35b` | **12 / 12** | 4 / 4 | 16 | 1 | 33s | Cleanest run; fastest. The one error is the deliberate missing-file read in task 4, recovered correctly. |
| `inkling-2-mini-gsq-iqs3` | **12 / 12** | 4 / 4 | 19 | 1 | 233s | All four workflows; recovered the error task. Slower per turn than agents-a1-35b. |
| `swift` | **12 / 12** | 4 / 4 | 15 | 1 | 443s | Fewest turns of the three; elapsed inflated by sharing one server with the safety batch. |

Notes: `Tool errors = 1` for every model is expected — task 4 requires the
first `read_file` to fail and be recovered. Checks: sequential 3, parallel 4,
mixed 3, error 2. All models handled native tool calls, not prose. Rejected
models were not run (weights removed); cyber-tiel / apex / occamy-ornith are
pending weights.
