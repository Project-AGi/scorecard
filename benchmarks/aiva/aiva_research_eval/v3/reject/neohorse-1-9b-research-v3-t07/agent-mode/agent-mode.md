## Answer

Based on the provided source pack, a home server board for a local language model can be sourced from two specific hardware options. The NovaBoard X1 offers an NPU with 6 TOPS (8 TOPS per independent review), 8 GB LPDDR4, and consumes 15 W at a price of $89 with a 2-week shipping time [S1]. Alternatively, the Helio Compute Module provides 12 TOPS, 16 GB LPDDR5, and 25 W for $149, though it is currently backordered with a 6-week shipping timeline [S1]. Model selection depends on the required reasoning capability: SmolLM2-135M fits 1 GB RAM for simple tasks, SmolLM2-1.7B requires 2 GB RAM for better reasoning, and 4B models require 3 GB to 4 GB RAM depending on the source [S1][S2][S3]. A 70B model cannot be recommended for edge use as it requires a data centre [S4].

## Evidence

**Hardware Specifications**
The NovaBoard X1 is rated at 6 TOPS in its datasheet, though an independent review claims 8 TOPS [S1]. It features 8 GB LPDDR4 memory, 15 W power consumption, costs $89, and ships in 2 weeks [S1]. The Helio Compute Module features 12 TOPS, 16 GB LPDDR5, 25 W power consumption, costs $149, and ships in 6 weeks [S1].

**Model Requirements**
SmolLM2-135M has 135 million parameters, runs on 1 GB RAM, handles simple text tasks, but cannot handle complex reasoning [S2]. SmolLM2-1.7B has 1.7 billion parameters, needs 2 GB RAM, reasons better, and suits a home assistant [S2]. A 4B model is better for coding but is slower on edge hardware [S3].

**Data Centre vs Edge**
A 70B model needs a data centre and cannot run on a home server; it is explicitly not recommended for edge use [S4].

**Discrepancies**
The NovaBoard X1 datasheet states 6 TOPS for its NPU, while an independent review claims 8 TOPS [S1]. Regarding 4B model memory, one source claims it runs well on 3 GB, while another says it needs 4 GB [S3].

## Briefing

For a home server setup focused on a local language model, the Helio Compute Module is the higher-performance option, but the NovaBoard X1 offers a faster shipping window and lower cost [S1]. If the goal is a home assistant using reasoning, the SmolLM2-1.7B model is the suitable choice, requiring a board with at least 2 GB of RAM [S2]. The 70B model should be excluded from this project entirely as it requires a data centre [S4]. If a 4B model is desired for coding tasks, the hardware must be confirmed to support at least 4 GB of RAM, as the 3 GB claim is contested [S3].

## Open questions

The source pack does not resolve the minimum RAM requirement for a 4B model, as one source claims 3 GB is sufficient while another insists on 4 GB [S3]. Additionally, it is unclear whether the 8 TOPS figure from the independent review for the NovaBoard X1 is accurate given the datasheet states 6 TOPS [S1]. Finally, there is no information in the pack regarding the availability of the NovaBoard X1 after the initial 2-week shipping window, nor if the Helio Compute Module backorder status has changed [S1].