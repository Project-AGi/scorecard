# aiva_research_eval — v2 result roster

Protocol: [README](README.md) — 3 source-grounded fields (hardware, biology,
history), fixed S1–S4 packs, required sections, deterministic scoring:
45% coverage + 25% faithfulness + 20% structure + 10% citations.

| Model | Score | Hardware | Biology | History | Notes |
|---|---:|---:|---:|---:|---|
| `inkling-2-mini-gsq-iqs3` | **96.3** | 100 | 88.8 | 100 | Missed one biology fact (PFK-1 rate-limiting/citrate); zero invented numbers. |
| `swift` | **96.3** | 100 | 88.8 | 100 | Same profile as Inkling; slowest of the three (154s), partly GPU contention. |
| `agents-a1-35b` | **94.4** | 100 | 83.1 | 100 | Two biology facts missed; zero invented numbers. First attempt truncated at the 2048-token cap (empty answer) and was rerun at 8192. |

Notes: all three are fully faithful on numbers — every numeric token in every
report appears in the source pack. The only spread is biology coverage.
Hardware and history are saturated at this difficulty; add harder packs or a
judge cross-check before ranking on this suite alone. The truncated first
`agents-a1-35b` run is preserved in `reject/agents-a1-v2-research-truncated/`
(harness budget artifact, not a model result).
