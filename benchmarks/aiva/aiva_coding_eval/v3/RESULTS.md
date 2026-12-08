# AIVA coding eval v3 — result roster

Protocol: [README.md](README.md) (cross-file defects, generation-based
handles, exponential backoff, TTL+LRU cache, hidden randomized feature
tests, pinned decoys, 25 turns). Score over **23 checks / 6 tracks**
(`cs` is skipped when `dotnet` is absent, so 5/6 is the practical ceiling);
`tokens_per_track` = total tokens ÷ tracks fixed.

| Model | Checks | Tracks | Turns | Tok/track | Elapsed | Notes |
|---|---|---|---:|---:|---:|---|
| `qwen4-35b-gsq-iq3xxs-128k-t00` | **21/23** | 5/6 | 25 | 68071.6 | 144s | t0.0; best coding score of the field; only the `github` workflow remains red |
| `occamy-1.0-apex-128k-t00` | 18/23 | 5/6 | 25 | 63463.6 | 325s | t0.0 |
| `caveling-gsq-128k-t07` | 18/23 | 5/6 | 25 | 45256.0 | 164s | t0.7 |
| `inkling-gsq-iq3s-128k-t00` | 18/23 | 5/6 | 25 | 42008.4 | 234s | t0.0; most token-efficient full-track run |
| `qwen4-35b-udq4kxl-128k-t10` | 18/23 | 5/6 | 25 | 72858.6 | 285s | t1.0 |
| `swift-128k-t00` | 18/23 | 5/6 | 25 | 52017.2 | 316s | t0.0 (optimum t1.0) |
| `cyber-tiel-128k-t00` | 16/23 | 4/6 | 25 | 41043.0 | 169s | t0.0; misses `cpp` and `github` |
| `occamy-ornith-128k-t07` | 15/23 | 3/6 | 25 | 54120.0 | 135s | t0.7; misses `cpp`, `cache`, `github` |
| `agents-a1-apex-128k-t00` (uncensored SC117) | 12/23 | 1/6 | 25 | 99491.0 | 93s | t0.0; only `py` clears |
| `agents-a1-128k-t07` | 11/23 | 0/6 | 25 | — | 75s | t0.7; no tracks fixed |
