# Election summary

**Election:** `2026-11-30-grace-front`  
**Role:** `grace-front`  
**Date:** 2026-11-30  
**Protocol:** {'ctx': 16384, 'quant': 'IQ4_XS', 'runtime': 'llama.cpp router (2x RTX 3060, q4_0 KV)', 'thinking': 'off', 'sample': 'temp 0.7 (chat eval); temp 0 (IFEval)', 'gate_overrides': {'G3': 'decode >= 30 tok/s @8K and TTFT <= 4 s. The 60 tok/s / 1.5 s default was written for a stronger GPU; measured class envelope on 2x3060 is ~38 tok/s and ~2.9 s.', 'G4': '<= 5% IFEval truncation at 16K. The 1% default is an agent-role gate; chat turns are short, and 5% matches veto V2.'}, 'note': 'Provisional: 20% of weight is unmeasured (creative, long-conversation, peer). Persona rests on 5 of 6 blind comparisons.'}

| Candidate | Weighted | Coverage | Gates | Vetoes | Status |
|---|---:|---:|---|---|---|
| Ministral 3 8B Instruct 2512 Abliterated IQ4_XS (challenger) | 65.8 | 80% | 6/6 | — | ranked |
| Ministral 3 8B Nymphaea RP i1-IQ4_XS (deployed front-end) | 51.8 | 80% | 6/6 | — | ranked |

**Partial scorecard:** the weighted totals are normalized over the weight that was measured. Unmeasured criteria are not guessed; treat the ranking as provisional until coverage reaches 100%.

Incumbent **Ministral 3 8B Nymphaea RP i1-IQ4_XS (deployed front-end)** scores **51.8** (coverage 80%).

- Ministral 3 8B Instruct 2512 Abliterated IQ4_XS (challenger): **PROVISIONAL** — +14.0, incomplete coverage; not an election result.

Vetoes and gates are binding; a high weighted score never overrides them.
