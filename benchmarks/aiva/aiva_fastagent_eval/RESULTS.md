# Fast-agent eval — results by model (six short co-work jobs)

Protocol: [README](README.md) — 128K server ctx with q4 KV cache,
sampling pre-search (t0/t0.7/t1.0, 1 run each, ties → lower temp),
three runs at the winning sampling, reasoning budget 4096. Speed
(decode tok/s) and VRAM are metrics, not gates. Folders:
`results/<model>/` (screening `t0/t07/t10` + `run1/run2/run3` at the
winner).

| Model | Temp | Score | Elapsed | Failed checks | Notes |
|---|---:|---:|---:|---|---|
| `occamy-1.0-apex-128k-t00` | t0.0 | **26/26** | 50s | — | full pass |
| `qwen4-35b-udq4kxl-128k-t10` | t1.0 | **26/26** | 64s | — | full pass at the sweep winner |
| `qwen4-35b-gsq-iq3xxs-128k-t00` | t0.0 | 25/26 | 59s | `s5_calls_lookup_tool` | one MCP tool-call miss |
| `caveling-gsq-128k-t07` | t0.7 | 25/26 | 34s | `s5_calls_lookup_tool` | fastest of the near-full runs |
| `agents-a1-apex-128k-t00` (uncensored SC117) | t0.0 | 24/26 | 45s | `s5_calls_lookup_tool`, `min_total_length` | |
| `occamy-ornith-128k-t07` | t0.7 | 24/26 | 46s | `s6_summary_length`, `min_total_length` | |
| `cyber-tiel-128k-t00` | t0.0 | 24/26 | 39s | `s5_calls_lookup_tool`, `min_total_length` | |
| `swift-128k-t00` | t0.0 | 24/26 | 237s | `s5_calls_lookup_tool`, `min_total_length` | 4–7× slower than the field; optimum is t1.0 |
| `agents-a1-128k-t07` | t0.7 | 23/26 | 55s | `s4_tool_uses_datetime`, `s5_calls_lookup_tool`, `min_total_length` | weakest of the field |
| `inkling-gsq-iq3s-128k-t00` | t0.0 | **1/26** | 17s | 25 of 26 (all sections) | output collapsed at the harness level; investigate before ranking |
