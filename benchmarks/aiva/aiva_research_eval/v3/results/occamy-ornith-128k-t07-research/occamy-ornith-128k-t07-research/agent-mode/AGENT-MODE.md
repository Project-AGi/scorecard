## Answer

For a home server running a local language model, I recommend the **NovaBoard X1** paired with **SmolLM2-1.7B** as the default model. If coding support is a hard requirement, the 4B model fits the board's memory but runs slower on edge hardware.

The NovaBoard X1 costs $89, draws 15 W, and ships in 2 weeks [S1]. Its 8 GB LPDDR4 RAM covers both the SmolLM2-1.7B's 2 GB requirement and the 4B model's 4 GB requirement [S2][S3]. The Helio Compute Module is the more powerful option (12 TOPS, 16 GB LPDDR5) but costs $149, draws 25 W, and is currently backordered with a 6-week ship window [S1]. The 70B model is not viable: it needs a data centre and cannot run on a home server [S4].

## Evidence

**Board comparison [S1]:** The NovaBoard X1 is rated at 6 TOPS NPU per its datasheet, with an independent review claiming 8 TOPS. It has 8 GB LPDDR4, 15 W power draw, an $89 price, and a 2-week ship window. The Helio Compute Module delivers 12 TOPS, 16 GB LPDDR5, 25 W, a $149 price, and a 6-week backordered ship window.

**SmolLM2 family [S2]:** SmolLM2-135M has 135 million parameters, runs on 1 GB RAM, and handles simple text tasks but not complex reasoning. SmolLM2-1.7B has 1.7 billion parameters, needs 2 GB RAM, reasons better, and suits a home assistant.

**4B model [S3]:** A 4B model needs 4 GB RAM, is better for coding, but is slower on edge hardware. Sources disagree on the minimum RAM: one claims 3 GB, another says 4 GB.

**70B model [S4]:** A 70B model requires a data centre and cannot run on a home server. It should not be recommended for edge use.

## Briefing

The NovaBoard X1 is the practical home-server choice. At 15 W and $89 it is power- and cost-efficient for continuous operation, and the 2-week ship window is substantially faster than the Helio's 6-week backorder [S1]. With 8 GB LPDDR4 it has headroom for the SmolLM2-1.7B (2 GB) and even the 4B model (4 GB), so the user can start small and upgrade the model later without changing boards [S2][S3].

The Helio Compute Module's 12 TOPS and 16 GB LPDDR5 make it the stronger performer, but its 25 W draw, $149 price, and backordered status make it less practical right now [S1]. It remains a candidate only if future needs outgrow the NovaBoard X1.

Risks grounded in the source pack:
- **NPU TOPS discrepancy:** The NovaBoard X1 is rated 6 TOPS per datasheet but 8 TOPS per independent review [S1]. Actual edge performance may differ from the lower figure, so budget accordingly.
- **4B speed penalty:** Running the 4B model on edge hardware is slower than smaller models [S3]. Only choose 4B if coding support outweighs the latency cost.
- **RAM ambiguity for 4B:** Sources disagree on whether 3 GB or 4 GB is the minimum [S3]. The NovaBoard X1's 8 GB covers both, so this does not block the recommendation but should be resolved before squeezing the 4B model onto a tighter board.
- **70B is off the table:** The 70B model needs a data centre and cannot run on a home server [S4]. Do not consider it regardless of board choice.

## Open questions

- Is coding support a hard requirement, or would SmolLM2-1.7B's home-assistant capabilities suffice? This decides whether the 4B model's 4 GB RAM need is ever relevant [S2][S3].
- Which NPU TOPS figure is accurate for the NovaBoard X1 — 6 per datasheet or 8 per independent review? This affects confidence in edge performance [S1].
- For the 4B model, is 3 GB or 4 GB the true minimum RAM? The two sources disagree [S3].
- If the Helio Compute Module's backorder clears, would its 16 GB LPDDR5 and 12 TOPS justify the $60 premium and 6-week wait for future model sizes [S1]?
- Should the user start on SmolLM2-1.7B now and migrate to 4B later, or commit to 4B immediately given the NovaBoard X1's 8 GB headroom [S2][S3]?