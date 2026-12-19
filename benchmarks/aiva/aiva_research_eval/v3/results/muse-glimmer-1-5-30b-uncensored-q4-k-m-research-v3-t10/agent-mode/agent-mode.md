## Answer

For a home server board for a local language model, the NovaBoard X1 is the better immediate choice for a home-assistant setup: it has 8 GB LPDDR4 and costs $89, and it ships in 2 weeks [S1]. Paired with SmolLM2-1.7B, which needs 2 GB RAM and suits a home assistant [S2], it provides more than the stated RAM requirement.

The Helio Compute Module is the higher-specification alternative, with 12 TOPS, 16 GB LPDDR5, and 25 W draw, but it costs $149 and ships in 6 weeks (backordered) [S1]. Choose it only if the extra NPU performance and RAM are needed enough to justify the higher price and longer wait.

Do not use a 70B model for this home-server purpose: it needs a data centre and cannot run on a home server [S4].

## Evidence

- **NovaBoard X1:** 8 GB LPDDR4, 15 W, $89, ships in 2 weeks [S1]. Its NPU rating is disputed: 6 TOPS per datasheet versus 8 TOPS per independent review [S1]. Both values should be reported; the source pack does not resolve which is correct.
- **Helio Compute Module:** NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered) [S1].
- **SmolLM2-135M:** 135 million parameters, runs on 1 GB RAM, handles simple text tasks but not complex reasoning [S2].
- **SmolLM2-1.7B:** 1.7 billion parameters, needs 2 GB RAM, reasons better and suits a home assistant [S2].
- **4B model:** One account in the source pack says it needs 4 GB RAM and is better for coding, but slower on edge hardware [S3]. Another account in the same source pack says it runs well on 3 GB [S3]. The two accounts disagree on the minimum RAM for a 4B model — 3 GB versus 4 GB — and that disagreement is unresolved in the pack.
- **70B model:** Cloud-only / not for edge; it needs a data centre and cannot run on a home server [S4]. It should not be recommended for edge use [S4].

## Briefing

The practical choice depends on the intended model size:

- **Home assistant with better reasoning:** SmolLM2-1.7B needs 2 GB RAM [S2]. Both boards exceed that on stated RAM — NovaBoard X1 with 8 GB [S1] and Helio with 16 GB [S1] — but the NovaBoard X1 is cheaper, lower power, and available sooner [S1].
- **Simple text tasks only:** SmolLM2-135M needs only 1 GB RAM and handles simple text tasks but not complex reasoning [S2]. Either board would meet its stated RAM requirement, but the smaller model limits the use case compared with the 1.7B model [S2].
- **Coding with a 4B model:** A 4B model is described as better for coding but slower on edge hardware [S3]. Both boards state at least 8 GB RAM [S1], above both disputed minima of 3 GB and 4 GB [S3], but the unresolved 3 GB versus 4 GB disagreement means the minimum should not be presented as settled.
- **Performance versus availability:** Helio has the higher stated NPU rating at 12 TOPS [S1], compared with the disputed NovaBoard X1 rating of 6 TOPS per datasheet or 8 TOPS per independent review [S1]. Helio also has 16 GB LPDDR5 versus NovaBoard X1's 8 GB LPDDR4 [S1]. The trade-off is $149 and 6 weeks backordered versus $89 and 2 weeks [S1].

The 70B model is a separate, non-edge item and must not be substituted for the edge models above [S4].

## Open questions

1. **Which NovaBoard X1 NPU figure is correct — 6 TOPS per datasheet or 8 TOPS per independent review?** [S1] The source pack gives both without resolving the difference.
2. **What is the minimum RAM for a 4B model — 3 GB or 4 GB?** [S3] The source pack explicitly records disagreement on this point, so a 4B recommendation should be qualified until it is resolved.
3. **Is the priority a home assistant (SmolLM2-1.7B, 2 GB RAM) or coding (4B model, slower on edge hardware)?** [S2] [S3] That choice affects whether the NovaBoard X1's sooner, cheaper offer [S1] is sufficient or whether the Helio's 12 TOPS and 16 GB [S1] justify waiting 6 weeks [S1].