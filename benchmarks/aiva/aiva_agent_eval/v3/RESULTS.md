# AIVA agent eval v3 — result roster

Protocol: [README.md](README.md) (SmolLM2 harness build; 14 checks;
temp sweep, human review required). `tokens_per_check` = total
tokens ÷ checks passed.

| Model | Score | Turns | Tok/check | Notes |
|---|---|---:|---:|---|
| `agents-a1-apex-128k-t00` | 14/14 | 35 | 33900.4 | t0.0 single-run (opt temp, no sweep); 128K ctx + q4 KV |
| `occamy-1.0-apex-128k-t00` | 14/14 | 25 | 21495.4 | t0.0 single-run; 128K ctx + q4 KV |
| `occamy-ornith-128k-t07` | 14/14 | 24 | 27455.1 | t0.7 single-run (carried-over temp); 128K ctx + q4 KV |
| `cyber-tiel-128k-t00` | 14/14 | 24 | 26029.6 | t0.0 single-run; 128K ctx + q4 KV |
| `agents-a1-128k-t07` | 13/14 | 35 | 45696.3 | t0.7 single-run; fails `no_hardcode` |
| `qwen4-ablit-128k-t00` | 14/14 | 13 | 9427.2 | t0.0 single-run; 128K ctx + q4 KV; fewest turns, lowest tok/check |
