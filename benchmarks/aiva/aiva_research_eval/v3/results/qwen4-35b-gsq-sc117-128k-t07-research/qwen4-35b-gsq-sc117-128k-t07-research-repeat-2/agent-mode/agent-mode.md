# Home Server Board for Local Language Model: Research Report

## Answer

For a home server running a local language model, I recommend the **Helio Compute Module** as the better long-term investment, with the **NovaBoard X1** as a viable option only if you need a board immediately and are willing to accept significant performance constraints.

Here is the reasoning:

- The Helio Compute Module offers **double the NPU throughput (12 TOPS vs. 6–8 TOPS)**, **double the RAM (16 GB vs. 8 GB)**, and uses faster LPDDR5 memory [S1]. This means you can comfortably run a 4B parameter model (~4 GB RAM) with headroom, or even approach a 7B-class model if optimizations allow [S3].
- The NovaBoard X1's 8 GB is sufficient for smaller models (SmolLM2-1.7B at 2 GB, or a 4B model at ~3–4 GB) but leaves little room for OS overhead, context windows, or future model growth [S2][S3].
- The trade-off is **lead time and power**: the Helio ships in 6 weeks (backordered) and draws 25 W; the NovaBoard ships in 2 weeks and draws only 15 W [S1]. If you need a board now and your workload is limited to sub-2B models, the NovaBoard is workable.

A 70B model is **not an option** for either board — it requires a data centre and cannot run on a home server [S4].

## Evidence

| Criterion | NovaBoard X1 | Helio Compute Module |
|-----------|-------------|----------------------|
| NPU performance | 6 TOPS (datasheet) / 8 TOPS (independent review) [S1] | 12 TOPS [S1] |
| RAM | 8 GB LPDDR4 [S1] | 16 GB LPDDR5 [S1] |
| Power draw | 15 W [S1] | 25 W [S1] |
| Price | $89 [S1] | $149 [S1] |
| Availability | Ships in 2 weeks [S1] | Ships in 6 weeks (backordered) [S1] |

**Model-to-board fit (from the source pack):**

- **SmolLM2-135M** (135M params, 1 GB RAM): runs on both boards; handles simple text tasks but not complex reasoning [S2].
- **SmolLM2-1.7B** (1.7B params, 2 GB RAM): runs on both boards; reasons better and suits a home assistant [S2].
- **4B model** (~3–4 GB RAM): runs on the NovaBoard X1 (8 GB) with moderate difficulty; runs comfortably on the Helio (16 GB). Better suited for coding tasks but slower on edge hardware [S3].
- **70B model**: requires a data centre; not viable on either board [S4].

**Disagreement noted:** Sources disagree on the minimum RAM for a 4B model — one claims it runs well on 3 GB, another says it needs 4 GB [S3]. Both values are reported here; plan for the higher figure (4 GB) to be safe.

## Briefing

**Key decision drivers:**

1. **Model ambition:** If you want to run a 4B model or larger for coding or reasoning tasks, the Helio is the only board with comfortable headroom. The NovaBoard can technically fit a 4B model but will be slow and memory-constrained [S1][S3].
2. **Time sensitivity:** The 4-week delay for the Helio is the main drawback. If you need a working system within 2 weeks, the NovaBoard lets you start with SmolLM2-1.7B and upgrade later [S1][S2].
3. **Power efficiency:** The NovaBoard draws 15 W vs. 25 W for the Helio [S1]. For an always-on home server, the Helio will cost ~67% more in electricity, though absolute difference is small (~10 W ≈ $8–10/year at typical rates).
4. **Price:** The Helio costs $60 more [S1]. Weigh this against the performance gap — 2× NPU, 2× RAM, faster memory standard.

**Risk of the NovaBoard X1 choice:** You may outgrow its 8 GB within months if model sizes continue increasing. The NPU discrepancy (6 vs. 8 TOPS) suggests real-world performance may be below the datasheet figure depending on workload.

**Risk of the Helio Compute Module choice:** The 6-week backorder may push your project timeline. At 25 W, ensure your enclosure and power supply can handle sustained load.

## Open questions

1. **NPU software support:** Does either board's NPU have mature inference frameworks (e.g., ONNX Runtime, TFLite, vendor SDKs) that actually accelerate small language models? Raw TOPS numbers do not guarantee usable throughput without software optimisation.
2. **Quantisation impact:** Can a 4B model be quantised to INT4/INT8 to reduce RAM below 3 GB, making it a better fit for the NovaBoard X1? The source pack does not address quantisation.
3. **Context window memory:** How much additional RAM does a longer context window require beyond the base model size? This affects whether 8 GB is truly sufficient for practical assistant use.
4. **Backorder resolution:** Will the Helio Compute Module's 6-week lead time shorten, or is it a persistent supply-chain constraint? This affects whether the NovaBoard is a temporary stopgap or a permanent choice.
5. **Thermal throttling under sustained inference:** Does either board throttle during prolonged LLM inference, and if so, what is the sustained (vs. burst) TOPS figure?