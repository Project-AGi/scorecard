## Answer
For a home server running a local language model, the NovaBoard X1 is the better fit: it ships in 2 weeks, is cheaper ($89 vs $149), is far lower power (15 W vs 25 W), and its 8 GB RAM comfortably covers a SmolLM2-1.7B (2 GB) or a 4B model (4 GB, or 3 GB per one source) [S1][S2][S3]. The Helio Compute Module is the stronger-spec alternative (12 TOPS NPU, 16 GB LPDDR5) but costs more, draws 25 W, and is backordered (6 weeks) [S1]. Do not use the 70B cloud-only model for this edge use [S4].

## Evidence
- NovaBoard X1: NPU 6 TOPS per datasheet, 8 TOPS per independent review — sources disagree; treat as 6–8 TOPS [S1]. 8 GB LPDDR4, 15 W, $89, ships in 2 weeks [S1].
- Helio Compute Module: NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered) [S1].
- SmolLM2-135M: 135M params, 1 GB RAM, simple text tasks only [S2]. SmolLM2-1.7B: 1.7B params, 2 GB RAM, better reasoning, suits a home assistant [S2].
- 4B model: needs 4 GB RAM, better for coding, slower on edge hardware; one source says it runs on 3 GB, another says 4 GB — disagreement unresolved [S3].
- 70B model: needs a data centre, not for edge/home server [S4].

## Briefing
Recommend NovaBoard X1 for the stated need. It covers SmolLM2-1.7B (2 GB RAM) with headroom, and even a 4B model fits its 8 GB (4 GB minimum per one source; 3 GB per the other — either way within 8 GB) [S1][S2][S3]. The Helio Compute Module is the fallback if more NPU/RAM headroom is wanted and the 6-week backorder is acceptable: 12 TOPS and 16 GB LPDDR5 [S1]. A 4B model is better for coding but slower on edge hardware [S3]; SmolLM2-1.7B is the safer edge fit for a home assistant [S2]. The 70B model is out of scope for a home server [S4].

## Open questions
- NPU rating for NovaBoard X1 is unresolved: 6 TOPS (datasheet) vs 8 TOPS (independent review) [S1].
- Minimum RAM for a 4B model is unresolved: 3 GB vs 4 GB [S3].
- Whether the 4B model's speed on edge hardware is acceptable for the user's workload is not established [S3].