## Answer

For a home server for a local language model, the best immediate fit in the source pack is the **NovaBoard X1 paired with SmolLM2-1.7B**.

The NovaBoard X1 has 8 GB LPDDR4, 15 W power, costs $89, and ships in 2 weeks [S1]. SmolLM2-1.7B needs 2 GB RAM, reasons better than the smaller model, and suits a home assistant [S2]. The 8 GB board therefore covers the 2 GB requirement with headroom, at lower cost and with faster shipping than the alternative.

The Helio Compute Module is the stronger board on paper — 12 TOPS, 16 GB LPDDR5, $149 [S1] — but it is backordered and ships in 6 weeks [S1], and draws 25 W [S1]. Choose the Helio only if the user prefers to wait for more NPU performance and RAM, rather than using the NovaBoard now.

Do not use the 70B cloud-only model for this home server: it needs a data centre and cannot run on a home server [S4].

## Evidence

**Boards**

- **NovaBoard X1:** NPU 6 TOPS per datasheet, 8 TOPS per independent review [S1]; 8 GB LPDDR4; 15 W; $89; ships in 2 weeks [S1].
- **Helio Compute Module:** NPU 12 TOPS; 16 GB LPDDR5; 25 W; $149; ships in 6 weeks (backordered) [S1].

The two NPU figures for the NovaBoard X1 disagree by source type — 6 TOPS per datasheet versus 8 TOPS per independent review [S1] — so the report does not treat either figure as settled.

**Edge models**

- **SmolLM2-135M:** 135 million parameters; runs on 1 GB RAM; handles simple text tasks but not complex reasoning [S2].
- **SmolLM2-1.7B:** 1.7 billion parameters; needs 2 GB RAM; reasons better and suits a home assistant [S2].
- **4B model:** Better for coding, but slower on edge hardware [S3]. Its minimum RAM is disputed: one source in [S3] claims a 4B model runs well on 3 GB, while another says it needs 4 GB [S3]. Both values are reported here; neither is silently chosen as the single minimum.
- **70B model:** Cloud-only, not for edge; needs a data centre and cannot run on a home server [S4].

Both boards have at least 8 GB RAM [S1], so on RAM alone both exceed the stated 2 GB need for SmolLM2-1.7B [S2] and the higher 4 GB figure stated for a 4B model [S3]. That does not resolve the 3 GB versus 4 GB disagreement for the 4B model [S3].

## Briefing

**Recommendation and risk summary**

1. **Use SmolLM2-1.7B for a home assistant, not SmolLM2-135M if reasoning matters.** The 1.7B model reasons better and suits a home assistant [S2], whereas the 135M model handles simple text tasks but not complex reasoning [S2].
2. **NovaBoard X1 is the practical default.** It is cheaper ($89 vs. $149) [S1], lower power (15 W vs. 25 W) [S1], and ships in 2 weeks rather than 6 weeks [S1].
3. **Helio is the wait-for-more-headroom option.** Its 12 TOPS NPU and 16 GB LPDDR5 [S1] exceed the NovaBoard X1's 8 GB LPDDR4 [S1], but backordering makes it slower to deploy [S1].
4. **Treat a 4B model as a coding trade-off, not a default.** It is better for coding [S3] but slower on edge hardware [S3], and its minimum RAM is disputed between 3 GB and 4 GB [S3].
5. **Exclude the 70B model from this use case.** It is cloud-only and cannot run on a home server [S4].

The key uncertainty affecting the choice is not whether the NovaBoard X1 meets the 1.7B model's 2 GB requirement — it does, on the stated 8 GB [S1] versus 2 GB [S2] — but whether the user needs the Helio's extra NPU/RAM enough to justify waiting 6 weeks [S1], and whether the NovaBoard's true NPU performance is the datasheet 6 TOPS or the independent-review 8 TOPS figure [S1].

## Open questions

- Is the priority a home assistant (favouring SmolLM2-1.7B, which suits that use) or coding (favouring a 4B model, which is better for coding but slower on edge hardware) [S2] [S3]?
- Will the user accept the Helio Compute Module's 6-week backordered shipping and $149 cost, or prefer the NovaBoard X1's 2-week shipping and $89 cost [S1]?
- Which figure should be relied on for the NovaBoard X1 NPU: 6 TOPS per datasheet or 8 TOPS per independent review [S1]?
- Which minimum RAM figure for a 4B model is correct: 3 GB or 4 GB [S3]?