## Answer

The user needs a home server board to run a local language model. Two boards are available: the NovaBoard X1 and the Helio Compute Module [S1]. For a home-assistant use case, the model that best fits is SmolLM2-1.7B, which needs only 2 GB of RAM and reasons well enough for a home assistant [S2].

Recommendation: For immediate home-assistant use, the NovaBoard X1 is the pragmatic pick — it costs $89 and ships in 2 weeks, and its 8 GB of RAM comfortably covers the 2 GB that SmolLM2-1.7B needs [S1][S2]. The Helio Compute Module offers more headroom (16 GB LPDDR5 and a 12 TOPS NPU) but costs $149 and is backordered for 6 weeks [S1].

## Evidence

- Boards: The NovaBoard X1 is rated at 6 TOPS per its datasheet (8 TOPS per an independent review), with 8 GB LPDDR4, 15 W, $89, shipping in 2 weeks. The Helio Compute Module has a 12 TOPS NPU, 16 GB LPDDR5, 25 W, $149, and ships in 6 weeks while backordered [S1].
- Models: SmolLM2-135M has 135 million parameters, runs on 1 GB RAM, handles simple text tasks but not complex reasoning. SmolLM2-1.7B has 1.7 billion parameters, needs 2 GB RAM, reasons better, and suits a home assistant [S2].
- 4B model: A 4B model needs 4 GB RAM, is better for coding, but is slower on edge hardware. One source claims a 4B model runs well on 3 GB while another says it needs 4 GB; the two sources disagree on the minimum RAM for a 4B model [S3].
- Cloud-only: A 70B model needs a data centre and cannot run on a home server; it should not be recommended for edge use [S4].

## Briefing

Risks and next steps:

- If the user wants coding capability, a 4B model is better, but it is slower on edge hardware and its RAM requirement is uncertain (3 GB vs 4 GB per the disagreeing sources) [S3]. The Helio Compute Module's 16 GB would cover it either way, but it is backordered for 6 weeks [S1].
- Do not recommend the 70B cloud model for this home server; it requires a data centre and cannot run on edge hardware [S4].
- The NovaBoard X1's NPU rating is inconsistent (6 TOPS on the datasheet vs 8 TOPS in an independent review), so treat its compute figure with caution [S1].
- SmolLM2-135M cannot do complex reasoning, so it is not suitable if the user needs reasoning beyond simple text tasks [S2].

## Open questions

- Which board does the user actually need: a cheap, fast-shipping board for a home assistant, or a more powerful board for larger/coding models?
- What is the true minimum RAM for a 4B model — 3 GB or 4 GB — given the two sources disagree?
- Is the NovaBoard X1's 8 TOPS (review) or 6 TOPS (datasheet) figure the one to trust for performance planning?
- Does the user's timeline allow for the Helio Compute Module's 6-week backorder, or is immediate availability required?