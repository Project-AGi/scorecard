## Answer

For a home server board intended to run a local language model, the **Helio Compute Module** is the stronger choice if you can wait for delivery, while the **NovaBoard X1** is the better option if you need a board immediately. The Helio Compute Module offers double the NPU throughput (12 TOPS vs. 6–8 TOPS), twice the RAM (16 GB LPDDR5 vs. 8 GB LPDDR4), and a more modern memory standard, all of which directly expand the range of models you can run locally [S1]. The trade-off is cost ($149 vs. $89), power draw (25 W vs. 15 W), and a 6-week backorder versus 2-week availability [S1].

## Evidence

- **NovaBoard X1 specs:** NPU rated at 6 TOPS per the manufacturer's datasheet, though an independent review measured 8 TOPS — a discrepancy between sources that should be noted [S1]. It carries 8 GB LPDDR4, draws 15 W, costs $89, and ships in 2 weeks [S1].
- **Helio Compute Module specs:** NPU rated at 12 TOPS, 16 GB LPDDR5, 25 W power draw, $149, and a 6-week backorder for shipping [S1].
- **Model-to-RAM fit:** SmolLM2-135M (135 M parameters) runs on 1 GB RAM and handles simple text tasks but not complex reasoning [S2]. SmolLM2-1.7B (1.7 B parameters) needs 2 GB RAM and is better suited for a home assistant with reasoning capabilities [S2]. A 4 B model is better for coding tasks but slower on edge hardware; two sources disagree on its minimum RAM requirement — one claims 3 GB, the other claims 4 GB [S3]. A 70 B model requires a data centre and cannot run on a home server at all [S4].
- **NPU discrepancy on NovaBoard X1:** The datasheet states 6 TOPS; an independent review states 8 TOPS [S1]. Both figures are reported here; the true value may depend on workload or measurement methodology.

## Briefing

**Which board to buy.** The Helio Compute Module is the recommended board for most users who want to run a capable local language model. Its 16 GB of LPDDR5 memory comfortably accommodates a 4 B model (which needs 3–4 GB RAM depending on the source [S3]) with headroom for context windows, operating system overhead, and future model upgrades. Its 12 TOPS NPU provides significantly more inference throughput than the NovaBoard X1's 6–8 TOPS [S1], which matters because 4 B models are already described as "slower on edge hardware" [S3] and extra NPU capacity directly mitigates that limitation.

The NovaBoard X1 is a viable fallback if budget is tight or delivery speed is critical. With 8 GB RAM it can run SmolLM2-1.7B (2 GB RAM) [S2] and potentially a 4 B model (3–4 GB RAM) [S3], though inference will be slower. Its 15 W power draw is attractive for an always-on server [S1].

**What models to plan for.** On either board, SmolLM2-1.7B is the practical ceiling for a home assistant use case [S2]. A 4 B model is feasible on the Helio Compute Module and likely feasible on the NovaBoard X1, but expect slower inference on edge hardware [S3]. The 70 B model is not an option for either board and requires cloud infrastructure [S4].

**Power and cost comparison.** Over a year of continuous operation, the NovaBoard X1 at 15 W consumes roughly 131 kWh, while the Helio Compute Module at 25 W consumes roughly 219 kWh [S1]. The Helio costs $60 more upfront [S1]. The decision hinges on whether the user values the doubled NPU and RAM enough to justify the higher cost and power draw.

## Open questions

1. **NovaBoard X1 NPU rating:** Which is correct — 6 TOPS (datasheet) or 8 TOPS (independent review) [S1]? This affects whether the NovaBoard X1 can realistically handle a 4 B model at acceptable latency.
2. **4 B model minimum RAM:** One source says 3 GB, another says 4 GB [S3]. Which is accurate, and does it depend on quantization level or framework? This determines whether the NovaBoard X1's 8 GB can comfortably host a 4 B model alongside other processes.
3. **LPDDR5 availability on Helio Compute Module:** The 6-week backorder [S1] — is this a supply-chain issue that may extend further, or is the timeline firm?
4. **Real-world inference speed:** No source provides tokens-per-second benchmarks for either board with specific models. Without this data, the practical speed difference between 6 TOPS and 12 TOPS on a 4 B model remains an estimate rather than a measured fact.