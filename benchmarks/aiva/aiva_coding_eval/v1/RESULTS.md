# AIVA coding eval v1 — result roster

Protocol: [README.md](README.md) (py/js/cpp/c#, 20 turns, tools, real
toolchains; C# skips without a dotnet SDK). Score over completed tracks;
`tokens_per_track` = total tokens ÷ tracks fixed.

| Model | Score | Turns | Tok/track | Notes |
|---|---|---:|---:|---|
| `cyber-tiel` | 3/3 (py, js, cpp) | 12 | 14,874 | C# skipped (no SDK); 100% |
| `occamy-ornith` | 3/3 (py, js, cpp) | 12 | 15,251 | C# skipped (no SDK); 100% |
| `caveling-2-mini` | 3/3 (py, js, cpp) | 6 | 7,105 | half the turns/tokens of the MoEs |
