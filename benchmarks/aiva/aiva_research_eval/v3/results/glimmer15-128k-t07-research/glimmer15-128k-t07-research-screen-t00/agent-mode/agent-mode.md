## Answer

For a home server board for a local language model, the NovaBoard X1 is the practical recommendation from the source pack: it has 8 GB LPDDR4, 15 W, costs $89, and ships in 2 weeks [S1]. Pair it with SmolLM2-1.7B, which needs 2 GB RAM and suits a home assistant [S2].

The Helio Compute Module is the stronger specification on paper — 12 TOPS NPU, 16 GB LPDDR5, 25 W, $149 — but it ships in 6 weeks and is backordered [S1]. Choose it only if the higher NPU and RAM justify the extra cost and wait.

Do not use a 70B model for this home-server use: it needs a data centre and cannot run on a home server [S4].

## Evidence

- **NovaBoard X1:** NPU 6 TOPS per datasheet, 8 TOPS per independent review, 8 GB LPDDR4, 15 W, $89, ships in 2 weeks [S1]. The two NPU figures disagree — 6 TOPS [S1] versus 8 TOPS [S1] — so the report does not pick one as settled.
- **Helio Compute Module:** NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered) [S1].
- **SmolLM2-135M:** 135 million parameters, runs on 1 GB RAM, handles simple text tasks but not complex reasoning [S2].
- **SmolLM2-1.7B:** 1.7 billion parameters, needs 2 GB RAM, reasons better and suits a home assistant [S2].
- **4B model:** Better for coding, but slower on edge hardware [S3]. On minimum RAM, sources disagree: one claims a 4B model runs well on 3 GB, another says it needs 4 GB [S3]. Both the NovaBoard X1 (8 GB) [S1] and the Helio Compute Module (16 GB) [S1] exceed both figures, so the disagreement does not change the RAM fit for either board.
- **70B model:** Cloud-only / not for edge; needs a data centre and cannot run on a home server [S4]. This is a different item from the edge models above and should not be recommended for edge use [S4].

## Briefing

**Recommendation in context:** The NovaBoard X1 plus SmolLM2-1.7B is the lowest-risk starting point in the pack: the board's 8 GB [S1] comfortably covers the model's 2 GB requirement [S2], and it arrives in 2 weeks rather than 6 [S1].

**Trade-offs and risks:**

1. **Speed vs. wait:** The Helio's 12 TOPS [S1] is higher than the NovaBoard X1's disputed 6 TOPS per datasheet / 8 TOPS per independent review [S1], and its 16 GB LPDDR5 [S1] exceeds the NovaBoard's 8 GB LPDDR4 [S1]. The cost is $149 versus $89 and a 6-week backordered ship time versus 2 weeks [S1].
2. **Model choice:** SmolLM2-135M needs only 1 GB RAM but handles simple text tasks and not complex reasoning [S2]. SmolLM2-1.7B reasons better and suits a home assistant [S2], making it the better fit if reasoning matters.
3. **Coding use:** A 4B model is better for coding but slower on edge hardware [S3]. It fits either board on RAM under both disputed minimums (3 GB vs. 4 GB) [S3], but slowness on edge hardware remains a risk [S3].
4. **Do not substitute the 70B model:** It is explicitly not for edge use and cannot run on a home server [S4].

## Open questions

- Which NovaBoard X1 NPU figure is correct — 6 TOPS per datasheet or 8 TOPS per independent review? [S1]
- What is the settled minimum RAM for a 4B model — 3 GB or 4 GB? The sources disagree [S3].
- Does the user prioritise the Helio's higher NPU/RAM [S1] enough to accept $149 and a 6-week backordered wait [S1], or is the NovaBoard X1's $89 price and 2-week ship time [S1] sufficient?
- Is the primary use a home assistant (favouring SmolLM2-1.7B) [S2] or coding (favouring a 4B model, despite slower edge performance) [S3]?