# Research Report: Home Server Board for a Local Language Model

## Answer

Both boards in the source pack are viable for a home server running small-to-medium language models, but the right choice depends on how demanding you need the model to be:

- **NovaBoard X1** — sufficient for models up to ~1.7B parameters (e.g., SmolLM2-1.7B), with headroom for lighter 4B inference if memory can be stretched. It costs less, consumes less power, and ships faster [S1].
- **Helio Compute Module** — the better choice if you want to run a 4B model comfortably or prefer future-proofing for larger models, given its 16 GB LPDDR5 and 12 TOPS NPU [S1]. It costs more, draws more power, and is currently backordered [S1].

Neither board will run a 70B model locally; that tier requires a data centre [S4].

## Evidence

**Board specifications**

| Attribute | NovaBoard X1 | Helio Compute Module |
|---|---|---|
| NPU throughput | 6 TOPS (datasheet) / 8 TOPS (independent review) [S1] | 12 TOPS [S1] |
| RAM | 8 GB LPDDR4 [S1] | 16 GB LPDDR5 [S1] |
| Power draw | 15 W [S1] | 25 W [S1] |
| Price | $89 [S1] | $149 [S1] |
| Availability | Ships in 2 weeks [S1] | Backordered, ships in 6 weeks [S1] |

**Model-to-RAM requirements**

- SmolLM2-135M: 135 M parameters, 1 GB RAM, handles simple text tasks but not complex reasoning [S2].
- SmolLM2-1.7B: 1.7 B parameters, 2 GB RAM, reasons better, suited to a home assistant [S2].
- 4B model: one source claims it runs on 3 GB, another says it needs 4 GB — **these two sources disagree on the minimum RAM for a 4B model** [S3]. Even at the lower end, a 4B model is better for coding tasks but slower on edge hardware [S3].
- 70B model: requires a data centre; cannot run on a home server and should not be recommended for edge use [S4].

**Disagreement noted:** The NPU figure for the NovaBoard X1 is reported as 6 TOPS by its datasheet but 8 TOPS by an independent review [S1]. Both values are cited here; the actual thermal and sustained performance difference is not specified in the source pack. Similarly, the minimum RAM for a 4B model is reported as 3 GB by one source and 4 GB by another [S3]; both figures are reported above.

## Briefing

**Recommended path for a home user:**

1. If the primary goal is a **home assistant** handling everyday conversational tasks, the SmolLM2-1.7B model fits comfortably in both boards from a RAM perspective (2 GB needed, both boards have ≥8 GB) [S1][S2]. The NovaBoard X1's lower power draw (15 W) and lower cost ($89) make it the more efficient choice for this use case, and its 2-week lead time is faster than the Helio's 6-week backorder [S1].

2. If the user wants to experiment with **coding-oriented tasks**, a 4B model is the relevant tier [S3]. The Helio Compute Module's 16 GB LPDDR5 provides ample headroom; the NovaBoard X1's 8 GB LPDDR4 also suffices but with less margin, and inference will be slower on weaker NPU hardware [S1][S3].

3. **Do not plan around** a 70B model for local inference — it requires a data centre [S4].

**Practical considerations:**

- The Helio's backorder status (6 weeks) means any project with a hard deadline should default to the NovaBoard X1 unless the 4B-model requirement forces the Helio [S1].
- The Helio draws 25 W vs. 15 W for the NovaBoard — a meaningful difference for always-on home deployments [S1].
- The NPU TOPS discrepancy on the NovaBoard X1 (6 vs. 8) should be treated cautiously; if sustained throughput matters, benchmark with the actual workload rather than relying on a single figure [S1].

## Open questions

1. **What is the actual 4B-model minimum RAM — 3 GB or 4 GB?** Two sources in the pack disagree; a controlled benchmark on at least one of these boards would resolve this [S3].
2. **Is the NovaBoard X1's NPU throughput closer to 6 or 8 TOPS in sustained inference?** The datasheet and independent review differ; real-world sustained performance (especially under thermal throttling) is not addressed [S1].
3. **What latencies can each board achieve for SmolLM2-1.7B inference?** The source pack specifies RAM requirements but not tokens-per-second figures; testing on both boards would clarify whether the NovaBoard X1 is fast enough or whether the Helio's extra NPU headroom translates into a noticeable user experience improvement.
4. **How does the Helio Compute Module's 6-week backorder look going forward?** If the delay lengthens, the cost-benefit case for choosing it over the NovaBoard X1 weakens further [S1].