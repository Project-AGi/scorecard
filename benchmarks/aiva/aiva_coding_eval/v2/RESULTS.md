# AIVA coding eval v2 — result roster

Protocol: [README.md](README.md) (contract bugs, masked defects, ASan C++,
pinned decoys, 25 turns). Score over completed tracks; `tokens_per_track`
= total tokens ÷ tracks fixed.

| Model | Score | Turns | Tok/track | Notes |
|---|---|---:|---:|---|
| `swift` | 3/3 | 10 | 12,075 | most efficient |
| `inkling-gsq-iq3s` | 3/3 | 12 | 17,453 | |
| `occamy-ornith` | 3/3 | 15 | 16,481 | 2nd on tokens |
| `cyber-tiel` | 3/3 | 14 | 16,950 | |
| `caveling-2-mini` | 3/3 | 14 | 22,525 | costliest of the new three |
| `caveling-gsq` | 3/3 | 15 | 23,466 | passed on first run; 80.8s |
| `agents-a1` | 3/3 | 23 | 34,985 | near cap; 2.5× costliest |
