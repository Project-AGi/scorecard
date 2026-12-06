# AIVA tools eval v3 — result roster

Protocol: [README.md](README.md) (7 tracks: email triage, reconcile,
vendor research, meeting brief, OCR receipt, whiteboard help, autonomous
build; 26 checks; `sources_read` global). Score is deterministic
file-state + transcript checks; the idle rate limiter is verified by
actually importing and running the agent's code.

| Model | Score | Turns | Notes |
|---|---|---:|---:|
| Model | Score | Turns | Notes |
|---|---|---:|---|
| `agents-a1-apex-128k-t00` | 18/35 | 112 turns / 123 tool calls (53 errors) / 333.9s | t0.0 single-run; 128K ctx + q4 KV |
| `occamy-1.0-apex-128k-t00` | 19/35 | 97 turns / 129 tool calls (53 errors) / 512.7s | t0.0 single-run |
| `occamy-ornith-128k-t07` | 19/35 | 101 turns / 137 tool calls (63 errors) / 580.7s | t0.7 single-run (carried-over temp) |
| `cyber-tiel-128k-t00` | 17/35 | 96 turns / 111 tool calls (40 errors) / 588.7s | t0.0 single-run |
| `agents-a1-128k-t07` | 17/35 | 128 turns / 139 tool calls (46 errors) / 460.2s | t0.7 single-run |
| `qwen4-ablit-128k-t00` | 20/35 | 96 turns / 120 tool calls (51 errors) / 560.1s | t0.0 single-run; best tools score of the six |
