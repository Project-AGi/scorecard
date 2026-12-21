# AIVA agent eval v3 — result roster

Protocol: [README.md](README.md) (SmolLM2 harness build; 14 checks;
temp sweep, human review required). `tokens_per_check` = total
tokens ÷ checks passed.

| Model | Score | Turns | Tok/check | Notes |
|---|---|---:|---:|---|
| `qwen4-35b-gsq-iq3xxs-128k-t00` | 14/14 | 13 | 9181.8 | t0.0 single-run; fewest turns and lowest tok/check |
| `occamy-1.0-apex-128k-t00` | 14/14 | 25 | 21495.4 | t0.0 single-run |
| `cyber-tiel-128k-t00` | 14/14 | 24 | 26029.6 | t0.0 single-run |
| `occamy-ornith-128k-t07` | 14/14 | 24 | 27455.1 | t0.7 single-run (carried-over temp) |
| `qwen4-35b-udq4kxl-128k-t10` | 14/14 | 33 | 37246.9 | t1.0 (unified battery temp) |
| `swift-128k-t00` | 14/14 | 34 | 39790.4 | alternate-temperature single run; not the canonical Swift cell |
| `swift-128k-t07` (sweep) | 13/14 | 24–35 | — | t0.7 wins screens 13/13 over t0.0 9/14; repeats 13, 13, **1/14 collapse** (no harness built, 24 turns on regex) |
| `inkling-gsq-iq3s-128k-t00` | 14/14 | 35 | 61088.7 | t0.0 single-run |
| `caveling-gsq-128k-t07` | 13/14 | 11 | 7138.2 | t0.7 single-run; fails `no_hardcode` |
| `agents-a1-128k-t07` | 13/14 | 35 | 45696.3 | t0.7 single-run; fails `no_hardcode` |
| `agents-a1-apex-128k-t00` (uncensored SC117) | **2/14** | 10 | 32014.5 | t0.0; fails 12 checks incl. `files`, `imports_engine`, `fact_stored`, `div0_graceful`, `engine_robust` |
| `qwen4-35b-gsq-sc117-128k-t07` | 13/14 | 8 | 5654.5 | t0.7; fails `no_hardcode` |
| `swift-128k-t10-agent-rerun-1` | 12/14 | 32 | 70808.0 | canonical kept t1.0 run; fails `event_logged`, `engine_robust` |
| `muse-glimmer-1-5-30b-uncensored-q4-k-m-agent-v3-t10` | 14/14 | 9 | 6779.3 | t1.0 single run (llama.cpp); elapsed 1298.4s; 11 tool calls; human review pending |

Swift rerun-2 is not in the current tree and does not count. Its transcript in git history shows a text-only reply with no tool call after exploration, which this runner treats as done; that is tool-use failure under the harness, not proven transport or queue contamination. Human review is still unrecorded for every model.
