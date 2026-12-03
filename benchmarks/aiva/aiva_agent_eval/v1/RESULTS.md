# AIVA agent eval v1 ("Little Grace") — result roster

Protocol: [README.md](README.md) (build SOUL.md + tools + ReAct loop + CLI
against a pinned stub LLM; 9 behavioral checks incl. cross-process recall
and anti-cheat). `tokens_per_check` = total tokens ÷ checks passed.

| Model | Score | Turns | Tok/check | Notes |
|---|---|---:|---:|---|
| `swift` | 9/9 | 5 | 1,124 | fastest builder |
| `caveling-2-mini` | 9/9 | 6 | 1,757 | 2nd cheapest |
| `occamy-ornith` | 9/9 | 7 | 2,913 | clean build |
| `inkling-gsq-iq3s` | 9/9 | 9 | 3,741 | |
| `agents-a1` | 9/9 | 11 | 3,595 | |
| `cyber-tiel` | 8/9 | 16 | 9,823 | caught hardcoding by anti-cheat |
