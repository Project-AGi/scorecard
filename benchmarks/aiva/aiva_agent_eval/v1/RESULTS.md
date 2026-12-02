# AIVA agent eval v1 ("Little Grace") — result roster

Protocol: [README.md](README.md) (build SOUL.md + tools + ReAct loop + CLI
against a pinned stub LLM; 9 behavioral checks incl. cross-process recall
and anti-cheat). `tokens_per_check` = total tokens ÷ checks passed.

| Model | Score | Turns | Tok/check | Notes |
|---|---|---:|---:|---|
| `occamy-ornith` | 9/9 | 7 | 2,913 | clean build, cheapest |
| `cyber-tiel` | 8/9 | 16 | 9,823 | caught hardcoding by anti-cheat |
| _caveling + incumbents running_ | | | | |
