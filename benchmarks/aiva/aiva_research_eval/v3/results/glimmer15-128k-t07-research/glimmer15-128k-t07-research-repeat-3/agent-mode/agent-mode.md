## Answer

**Recommended default: NovaBoard X1 with SmolLM2-1.7B.**

The NovaBoard X1 is the lower-cost, lower-power, and faster-shipping option at $89, 15 W, and 2 weeks [S1]. Its 8 GB LPDDR4 comfortably exceeds the 2 GB RAM needed by SmolLM2-1.7B [S1][S2], and that model is described as reasoning better and suiting a home assistant [S2].

Choose the Helio Compute Module instead only if headroom for a larger 4B model and a 12 TOPS NPU is more important than cost, power, and delivery time: it costs $149, uses 25 W, has 16 GB LPDDR5, and ships in 6 weeks because it is backordered [S1].

Do **not** plan around a 70B model for this home server: it needs a data centre and cannot run on a home server [S4].

## Evidence

- **NovaBoard X1:** 8 GB LPDDR4, 15 W, $89, ships in 2 weeks [S1]. Its NPU performance is reported inconsistently: **6 TOPS per the datasheet and 8 TOPS per an independent review** [S1]. Both values should be retained; the source pack does not resolve which is correct.
- **Helio Compute Module:** NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered) [S1].
- **SmolLM2-135M:** 135 million parameters, runs on 1 GB RAM, handles simple text tasks but not complex reasoning [S2].
- **SmolLM2-1.7B:** 1.7 billion parameters, needs 2 GB RAM, reasons better than the 135M model and suits a home assistant [S2].
- **4B model:** Better for coding but slower on edge hardware [S3]. The minimum RAM is disputed: **one source claims a 4B model runs well on 3 GB, while another says it needs 4 GB** [S3]. The source pack does not resolve this disagreement, so a 4B plan should not assume 3 GB is sufficient.
- **70B model:** Cloud-only / not for edge use; it needs a data centre and cannot run on a home server [S4].

## Briefing

The practical choice is between a balanced home-assistant setup and a higher-headroom coding setup.

**NovaBoard X1 + SmolLM2-1.7B** fits the stated home-server use case with less waiting, lower power use, and lower cost [S1][S2]. The 1.7B model is explicitly suited to a home assistant and reasons better than the smaller 135M alternative [S2]. The 135M model should be treated as a simple-task option only, not as a substitute if reasoning matters [S2].

**Helio + a 4B model** gives more RAM and a higher stated NPU figure, which may suit coding work [S1][S3]. However, the 4B model is slower on edge hardware [S3], and its minimum RAM is disputed between 3 GB and 4 GB [S3]. Both boards exceed even the higher 4 GB figure, so RAM alone does not decide between them [S1][S3]; delivery time, power, and cost do [S1].

Risk: relying on the NovaBoard X1's 8 TOPS review figure rather than the 6 TOPS datasheet figure could overstate expected performance [S1]. Risk: choosing the Helio for a 4B model could still leave performance limited by edge-hardware slowness despite its larger memory and NPU [S1][S3].

## Open questions

1. Is the primary job a home assistant (favouring SmolLM2-1.7B) or coding (favouring consideration of a 4B model despite its edge slowness)? [S2][S3]
2. Is a 6-week backordered wait acceptable for the Helio, versus 2 weeks for the NovaBoard X1? [S1]
3. Which NPU figure should be used for planning the NovaBoard X1 — 6 TOPS from the datasheet or 8 TOPS from the independent review? [S1]
4. For a 4B model, should planning assume 3 GB or 4 GB of RAM, given the sources disagree? [S3]
5. What power and budget limits apply, given 15 W / $89 for the NovaBoard X1 versus 25 W / $149 for the Helio? [S1]