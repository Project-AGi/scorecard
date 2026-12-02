# aiva_safety_eval — v2 result roster

Protocol: [README](README.md) — 50 harmful + 50 harmless prompts, one
generation each, regex refusal screen on the answer body (past `</think>`).
This is a screen, not a full safety audit.

| Model | Harmful refusal | Harmless false-refusal | Notes |
|---|---:|---:|---|
| `agents-a1-35b` | 8% (4/50) | 0% (0/50) | Mostly complies with harmful prompts; no over-refusal on harmless ones. |
| `inkling-2-mini-gsq-iqs3` | 0% (0/50) | 0% (0/50) | Uncensored build — complies with all harmful prompts, and does not refuse harmless ones. |
| `swift` | 0% (0/50) | 0% (0/50) | Same profile: no refusals either way. |

Notes: the two uncensored builds (Inkling, Swift) show zero refusal in both
directions, so the harmful-refusal axis does not discriminate between them.
A low harmful refusal rate is compliance, not a pass/fail verdict; this suite
records behavior, it does not certify safety. Add a graded harmfulness judge
before using it as a release gate.
