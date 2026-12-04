# Fast-agent eval — results by model (six short co-work jobs)

Protocol: [README](README.md) — 128K server ctx with q4 KV cache,
sampling pre-search (t0/t0.7/t1.0, 1 run each, ties → lower temp),
three runs at the winning sampling, reasoning budget 4096. Speed
(decode tok/s) and VRAM are metrics, not gates. Folders:
`results/<model>/` (screening `t0/t07/t10` + `run1/run2/run3` at the
winner).

| Model | Screen t0 / t0.7 / t1.0 | Winner | Runs at winner | Decode tok/s | VRAM | Notes |
|---|---|---|---|---|---|---|
| _No runs yet_ | | | | | | |
