# AIVA coding eval v3 — result roster

Protocol: [README.md](README.md) (cross-file defects, generation-based
handles, exponential backoff, TTL+LRU cache, hidden randomized feature
tests, pinned decoys, 25 turns). Score over 15 checks; `tokens_per_track`
= total tokens ÷ tracks fixed.

| Model | Checks | Tracks | Turns | Tok/track | Notes |
|---|---|---|---|---|---|
| `agents-a1-apex-128k-t00` | 15/17 | 3/5 | 25 | 34432.0 | t0.0 single-run; fails `feature_green`, `cache_green` |
| `occamy-1.0-apex-128k-t00` | 14/17 | 3/5 | 25 | 75992.7 | t0.0 single-run; fails `cpp_green`, `feature_green`, `probe_cpp_double_release` |
| `occamy-ornith-128k-t07` | 17/17 | 5/5 | 25 | 45403.4 | t0.7 single-run (carried-over temp); full pass |
| `cyber-tiel-128k-t00` | 17/17 | 5/5 | 25 | 36186.8 | t0.0 single-run; full pass |
| `agents-a1-128k-t07` | 10/17 | 0/5 | 25 | — | t0.7 single-run; no tracks fixed |
| `qwen4-ablit-128k-t00` | 17/17 | 5/5 | 25 | 74888.8 | t0.0 single-run; full pass |
