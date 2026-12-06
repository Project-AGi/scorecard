## Answer

For a home server board running a local language model, the choice between the two candidate boards comes down to which model size you actually intend to run.

**Recommendation: buy the NovaBoard X1** if your target is a home-assistant-class model (SmolLM2-1.7B, which needs 2 GB RAM) [S2]. It has 8 GB LPDDR4, draws 15 W, costs $89, and ships in 2 weeks [S1] — that is 4× the memory the 1.7B model requires, at the lower power draw and lower price of the two options.

**Choose the Helio Compute Module instead** if you want to run a 4B-class model for coding work, or want headroom you are unlikely to use later. It offers 12 TOPS and 16 GB LPDDR5 for $149, but draws 25 W and is backordered with a 6-week ship time [S1]. The 4B model is "better for coding, but slower on edge hardware" [S3], so the extra NPU throughput is the one substantive argument for paying more and waiting longer.

**Do not plan around a 70B model.** It needs a data centre and cannot run on a home server, so it should not be recommended for edge use at all [S4].

Two facts in the source pack are contested and are flagged rather than resolved below: the NovaBoard X1's NPU rating (6 vs 8 TOPS) [S1] and the minimum RAM for a 4B model (3 GB vs 4 GB) [S3]. Neither disagreement changes the board recommendation, for the reasons given in Evidence.

## Evidence

**Candidate boards** [S1]
- NovaBoard X1: NPU 6 TOPS per datasheet, 8 TOPS per an independent review; 8 GB LPDDR4; 15 W; $89; ships in 2 weeks.
- Helio Compute Module: NPU 12 TOPS; 16 GB LPDDR5; 25 W; $149; ships in 6 weeks (backordered).

**Model sizing**
- SmolLM2-135M: 135 million parameters, runs on 1 GB RAM, handles simple text tasks but not complex reasoning [S2].
- SmolLM2-1.7B: 1.7 billion parameters, needs 2 GB RAM, reasons better and suits a home assistant [S2].
- A 4B model needs 4 GB RAM per one source and 3 GB per another — the two sources disagree on the minimum RAM for a 4B model; it is better for coding but slower on edge hardware [S3].
- A 70B model needs a data centre and cannot run on a home server [S4].

**Disagreements, stated explicitly**
1. *NovaBoard X1 NPU throughput*: 6 TOPS (datasheet) vs 8 TOPS (independent review), both from [S1]. The pack does not explain the gap. Note that the ranking is unaffected either way: even at 8 TOPS the NovaBoard X1 is below the Helio Compute Module's 12 TOPS [S1].
2. *Minimum RAM for a 4B model*: 3 GB vs 4 GB, from two sources reported in [S3]. This also does not change the board choice, because both candidate boards (8 GB and 16 GB) exceed either figure [S1]. It would matter if you were considering a smaller or cheaper board not in this pack.

**Not applicable to this decision**
- The 70B model is a cloud-only item and is explicitly not for edge use [S4]; its requirements should not be mixed into the board comparison.

## Briefing

**What each board buys you.** The NovaBoard X1 is the cheaper, cooler, faster-to-arrive option: $89, 15 W, 2 weeks [S1]. The Helio Compute Module costs $149 and 25 W and takes 6 weeks because it is backordered, in exchange for 12 TOPS and 16 GB LPDDR5 [S1]. The NovaBoard X1's own NPU figure is uncertain within the pack (6 or 8 TOPS) [S1], so treat any throughput comparison as approximate — but the direction of the comparison is stable.

**Matching board to model.** A 135M model needs 1 GB and handles simple text tasks but not complex reasoning [S2]; either board is far oversized for it. A 1.7B model needs 2 GB and is the one the pack describes as suiting a home assistant [S2]; both boards clear that comfortably, and the NovaBoard X1's 8 GB leaves room to spare [S1]. A 4B model needs 3–4 GB depending on which source you believe [S3] and is the better choice for coding, but is slower on edge hardware [S3] — this is the case where the Helio's 12 TOPS is most likely to matter [S1].

**Power and cost.** The Helio draws 25 W against the NovaBoard X1's 15 W, and costs $60 more [S1]. For a machine intended to run continuously as a home server, that is a real ongoing difference, though the pack does not state whether these figures are idle, typical, or peak.

**Timing.** If the board is needed soon, the NovaBoard X1 ships in 2 weeks; the Helio is backordered at 6 weeks [S1]. A 4-week delay is the price of the Helio before any shipping variance.

**What to rule out.** Any plan that assumes a 70B model on this hardware is wrong: it needs a data centre and cannot run on a home server [S4].

**No visual material.** No photographs or field notes accompanied this source pack, so nothing in this report is based on images of the boards themselves.

## Open questions

1. **Which model size is the actual target?** The recommendation flips between the two boards depending on whether the user wants a 1.7B home assistant [S2] or a 4B coding model [S3]. This is the single question that most changes the answer.
2. **Why do the NovaBoard X1's NPU figures differ — 6 TOPS per datasheet vs 8 TOPS per independent review [S1]?** The pack does not say whether these were measured under different conditions, whether one is a sustained and the other a peak figure, or whether one is simply wrong. Until that is resolved, throughput comparisons should be treated as approximate.
3. **Which 4B RAM figure is correct — 3 GB or 4 GB [S3]?** It does not affect these two boards, but it would matter for any cheaper or lower-memory board considered later.
4. **Are the 15 W and 25 W figures [S1] idle, typical, or peak?** The pack does not specify, and this determines how much the Helio's higher draw costs in continuous home-server operation.
5. **Is the Helio's 6-week backorder firm [S1]?** If it can slip, the NovaBoard X1's 2-week lead becomes more valuable than the price gap suggests.
6. **Does the LPDDR4 vs LPDDR5 difference [S1] affect inference throughput?** The pack lists the memory types but says nothing about their performance implications, so this cannot be answered from the sources provided.
7. **Is there a use case that needs more than 8 GB?** If the user anticipates models or workloads beyond the 135M / 1.7B / 4B range described [S2][S3], the 16 GB Helio becomes the safer buy — but anything at 70B scale still requires a data centre, not a home server [S4].