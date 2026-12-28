## Answer

Recommend the **NovaBoard X1** for the home server and **SmolLM2-1.7B** for a home assistant. The board has 8 GB LPDDR4, uses 15 W, costs $89, and ships in 2 weeks; the model needs 2 GB RAM, reasons better than SmolLM2-135M, and suits a home assistant [S1][S2]. The Helio Compute Module is a higher-spec alternative—12 TOPS and 16 GB LPDDR5—but costs $149, uses 25 W, and ships in 6 weeks because it is backordered [S1]. A 70B model is not suitable for this home-server deployment because it needs a data centre [S4].

## Evidence

- **NovaBoard X1:** S1 reports **6 TOPS** from the datasheet and **8 TOPS** from an independent review, so the NPU figures disagree. It also lists 8 GB LPDDR4, 15 W, $89, and shipping in 2 weeks [S1].
- **Helio Compute Module:** 12 TOPS, 16 GB LPDDR5, 25 W, $149, and shipping in 6 weeks (backordered) [S1].
- **SmolLM2 models:** SmolLM2-135M has 135 million parameters, runs on 1 GB RAM, handles simple text tasks, but not complex reasoning. SmolLM2-1.7B has 1.7 billion parameters, needs 2 GB RAM, reasons better, and suits a home assistant [S2].
- **4B model:** S3 says it is better for coding but slower on edge hardware. It also records a disagreement: one source claims it runs well on 3 GB RAM, while another says it needs 4 GB, leaving the minimum RAM requirement unresolved [S3].
- **70B model:** This is a cloud-only model requiring a data centre and should not be recommended for edge use [S4].

## Briefing

Use the NovaBoard X1 with SmolLM2-1.7B for the home-assistant use case: the board’s 8 GB memory exceeds the model’s stated 2 GB requirement, while the board’s $89 price, 15 W power use, and 2-week shipping are lower or sooner than the Helio module’s figures [S1][S2]. Choose SmolLM2-135M only when simple text tasks are sufficient, since it does not handle complex reasoning [S2]. Treat a 4B model as a coding-oriented option, while accounting for its slower edge performance and unresolved 3 GB versus 4 GB RAM requirement [S3]. Exclude the 70B model from edge deployment [S4].

Key risks are the conflicting NovaBoard NPU figures, the Helio module’s backorder, and the unresolved 4B RAM requirement [S1][S3].

## Open questions

- Should NovaBoard X1 planning use the datasheet’s 6 TOPS or the independent review’s 8 TOPS? [S1]
- Does a 4B model run well on 3 GB RAM or require 4 GB? [S3]
- Is the priority simple text tasks, better home-assistant reasoning, or coding performance? [S2][S3]