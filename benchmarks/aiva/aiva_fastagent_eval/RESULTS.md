# Fast-agent eval — results by model (six short co-work jobs)

Protocol: [README](README.md) — 128K server ctx with q4 KV cache,
sampling pre-search (t0/t0.7/t1.0, 1 run each, ties → lower temp),
three runs at the winning sampling, reasoning budget 4096. Speed
(decode tok/s) and VRAM are metrics, not gates. Folders:
`results/<model>/` (screening `t0/t07/t10` + `run1/run2/run3` at the
winner).

| Model | Screen t0 / t0.7 / t1.0 | Winner | Runs at winner | Decode tok/s | VRAM | Notes |
|---|---|---|---|---|---|---|
| Model | Screen t0 / t0.7 / t1.0 | Winner | Runs at winner | Decode tok/s | VRAM | Notes |
|---|---|---|---|---|---|---|
| `agents-a1-apex-128k-t00` | — (single-run) | t0.0 | 23/26 @t0.0, 58.4s | n/a | n/a | 128K ctx + q4 KV; fails `s3_region_revenues`, `s5_calls_lookup_tool`, `min_total_length` |
| `occamy-1.0-apex-128k-t00` | — (single-run) | t0.0 | 25/26 @t0.0, 50.4s | n/a | n/a | best fastagent of the six; only fail `s3_region_revenues` |
| `occamy-ornith-128k-t07` | — (single-run) | t0.7 | 23/26 @t0.7, 45.6s | n/a | n/a | carried-over temp; fails `s3_region_revenues`, `s6_summary_length`, `min_total_length` |
| `cyber-tiel-128k-t00` | — (single-run) | t0.0 | 23/26 @t0.0, 38.6s | n/a | n/a | fails `s3_region_revenues`, `s5_calls_lookup_tool`, `min_total_length` |
| `agents-a1-128k-t07` | — (single-run) | t0.7 | 22/26 @t0.7, 54.9s | n/a | n/a | weakest fastagent of the six (4 fails) |
| `qwen4-ablit-128k-t00` | — (single-run) | t0.0 | 23/26 @t0.0, 71.2s | n/a | n/a | fails `s3_region_revenues`, `s5_calls_lookup_tool`, `min_total_length` |
