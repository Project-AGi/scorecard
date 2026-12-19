## Answer

**Recommendation: NovaBoard X1 with SmolLM2-1.7B as the primary setup.**

The NovaBoard X1 has 8 GB LPDDR4, is rated at 6 TOPS per datasheet and 8 TOPS per independent review [S1], costs $89, draws 15 W, and ships in 2 weeks [S1]. SmolLM2-1.7B needs 2 GB RAM and is described as reasoning better and suiting a home assistant [S2], so the board's 8 GB exceeds that requirement [S1][S2].

The Helio Compute Module is the stronger board on paper — 12 TOPS, 16 GB LPDDR5, $149 [S1] — but it draws 25 W and ships in 6 weeks, backordered [S1]. For a home assistant use case that is already covered by the NovaBoard X1 and the 1.7B model, the extra cost, power, and wait are not justified by the source pack.

A 4B model is also possible on the NovaBoard X1's 8 GB [S1], but it is described as slower on edge hardware [S3]. The 70B model should not be chosen: it needs a data centre and cannot run on a home server [S4].

## Evidence

**Boards**

- NovaBoard X1: NPU 6 TOPS per datasheet, 8 TOPS per independent review [S1]; 8 GB LPDDR4, 15 W, $89, ships in 2 weeks [S1].
- Helio Compute Module: NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered) [S1].

**Disagreement on NovaBoard X1 NPU performance:** The source pack gives two different values for the same board — 6 TOPS per datasheet and 8 TOPS per independent review [S1]. Both values should be kept in mind; do not treat either one alone as settled.

**Edge models**

- SmolLM2-135M: 135 million parameters, runs on 1 GB RAM; handles simple text tasks but not complex reasoning [S2].
- SmolLM2-1.7B: 1.7 billion parameters, needs 2 GB RAM; reasons better and suits a home assistant [S2].

**4B model**

- A 4B model is better for coding but slower on edge hardware [S3].
- **Disagreement on minimum RAM:** One source claims a 4B model runs well on 3 GB, another says it needs 4 GB [S3]. The source pack also states a 4B model needs 4 GB RAM [S3]. Both the 3 GB and 4 GB figures must be reported; the disagreement is not resolved in the pack. Either way, both the NovaBoard X1 (8 GB) [S1] and the Helio (16 GB) [S1] exceed both figures.

**Non-edge model**

- A 70B model needs a data centre and cannot run on a home server; it is cloud-only and not for edge use [S4].

## Briefing

**Why the NovaBoard X1 fits the stated need**

The user needs a home server board for a local language model [S1]. The NovaBoard X1's 8 GB covers the 1.7B model's 2 GB requirement [S1][S2] and also covers both reported RAM figures for a 4B model (3 GB and 4 GB) [S3], though a 4B model will be slower on edge hardware [S3]. It also ships in 2 weeks versus 6 weeks backordered for the Helio [S1].

**Trade-offs and risks**

- **Performance uncertainty:** The NovaBoard X1 NPU is listed as both 6 TOPS (datasheet) and 8 TOPS (independent review) [S1]. Budget planning should not assume the higher figure is confirmed.
- **Helio delay:** Choosing the Helio means a 6-week wait and backorder status [S1], plus higher power draw (25 W vs 15 W) and cost ($149 vs $89) [S1].
- **Model capability ceiling:** SmolLM2-135M is only for simple text tasks, not complex reasoning [S2]. If complex reasoning matters, the 1.7B is the better-supported edge option in the pack [S2].
- **Coding vs. reasoning:** The 4B model is better for coding [S3] but slower on edge hardware [S3]; it is not a drop-in upgrade for responsiveness.
- **Do not substitute the 70B model:** Despite its size, the 70B model cannot run on a home server and needs a data centre [S4].

**Practical implication:** Start with NovaBoard X1 + SmolLM2-1.7B for a home assistant [S1][S2]. Consider the Helio only if the user explicitly prioritises 12 TOPS and 16 GB [S1] over the 6-week backorder, higher cost, and higher power draw [S1].

## Open questions

- Is the priority a home assistant with better reasoning (pointing to SmolLM2-1.7B [S2]) or coding work (pointing to a 4B model, but slower on edge hardware [S3])?
- Is shipping time decisive — 2 weeks for the NovaBoard X1 versus 6 weeks backordered for the Helio [S1]?
- Is the budget $89 or $149, and is 15 W versus 25 W power draw acceptable for the home server [S1]?
- For the 4B option, which RAM figure should be planned around — the 3 GB claim or the 4 GB claim reported in [S3]?