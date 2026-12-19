## Answer

For a home server board for a local language model, the **NovaBoard X1** is the better immediate recommendation from the source pack: it has 8 GB LPDDR4, 15 W power draw, costs $89, and ships in 2 weeks [S1]. That is enough RAM for SmolLM2-1.7B, which needs 2 GB RAM and suits a home assistant [S2], and also enough for a 4B model, which is described as needing 4 GB RAM [S3].

The **Helio Compute Module** has more headroom — 12 TOPS NPU, 16 GB LPDDR5, 25 W, and $149 [S1] — but it ships in 6 weeks and is backordered [S1], so it is the weaker choice if timing matters.

Do not use a 70B model for this purpose: it needs a data centre and cannot run on a home server [S4].

## Evidence

- **NovaBoard X1:** NPU is listed as 6 TOPS per datasheet and 8 TOPS per independent review [S1]; 8 GB LPDDR4, 15 W, $89, ships in 2 weeks [S1].
- **Helio Compute Module:** NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered) [S1].
- **SmolLM2-135M:** 135 million parameters, runs on 1 GB RAM, handles simple text tasks but not complex reasoning [S2].
- **SmolLM2-1.7B:** 1.7 billion parameters, needs 2 GB RAM, reasons better and suits a home assistant [S2].
- **4B model:** Described as needing 4 GB RAM and better for coding, but slower on edge hardware [S3].
- **70B model:** Cloud-only / not for edge; needs a data centre and cannot run on a home server [S4].

Two disagreements must be flagged rather than resolved silently:

1. **NovaBoard X1 NPU performance:** The datasheet value is 6 TOPS and the independent review value is 8 TOPS [S1]. Both values are from [S1], which reports the two different figures.
2. **Minimum RAM for a 4B model:** One source claims a 4B model runs well on 3 GB, another says it needs 4 GB; the two sources disagree on the minimum RAM [S3]. The 4 GB figure is also given separately in [S3].

## Briefing

**Recommended pairing:** NovaBoard X1 + SmolLM2-1.7B for a home-assistant use case. The 1.7B model needs 2 GB RAM [S2], well within the NovaBoard X1's 8 GB [S1], and it reasons better than the 135M model [S2]. The smaller SmolLM2-135M, by contrast, runs on 1 GB RAM but handles simple text tasks only and not complex reasoning [S2].

**If coding is the priority:** A 4B model is better for coding [S3], and both boards have at least 8 GB RAM [S1], so RAM alone does not eliminate either board. However, a 4B model is slower on edge hardware [S3], and the NovaBoard X1's true NPU figure is uncertain between 6 TOPS and 8 TOPS [S1]. The Helio's 12 TOPS [S1] would be the stronger NPU on paper, but its 6-week backordered shipping [S1] makes it a delay risk.

**What not to choose:** The 70B model should not be recommended for edge use because it needs a data centre [S4]. It is a different, cloud-only item from the edge models in [S2] and [S3].

## Open questions

- Which NPU figure for the NovaBoard X1 is correct — 6 TOPS per datasheet or 8 TOPS per independent review [S1]? This affects any performance judgement between the NovaBoard X1 and the Helio's 12 TOPS [S1].
- What is the correct minimum RAM for a 4B model — 3 GB or 4 GB [S3]? The answer affects how much headroom remains on the NovaBoard X1's 8 GB [S1].
- Is the priority a home assistant with better reasoning (SmolLM2-1.7B, 2 GB RAM [S2]) or coding with a 4B model (better for coding but slower on edge hardware [S3])?
- Is shipping in 2 weeks [S1] acceptable, or is the Helio's 6-week backordered timeline [S1] acceptable in exchange for 16 GB LPDDR5 and 12 TOPS [S1]?