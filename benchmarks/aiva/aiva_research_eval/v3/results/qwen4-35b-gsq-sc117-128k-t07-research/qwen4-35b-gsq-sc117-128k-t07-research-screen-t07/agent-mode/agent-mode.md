## Answer

For a home server board intended to run a local language model, the **Helio Compute Module** is the stronger choice if you can wait six weeks, primarily because its 12 TOPS NPU and 16 GB LPDDR5 memory give substantially more headroom for larger models than the NovaBoard X1. The NovaBoard X1 is the better pick only if the two-week lead time is critical or the budget is strictly capped near $89.

## Evidence

The NovaBoard X1 provides 6 TOPS of NPU performance according to its datasheet, though an independent review measured 8 TOPS [S1]. It carries 8 GB of LPDDR4 memory, draws 15 W, costs $89, and ships in two weeks [S1]. The Helio Compute Module delivers 12 TOPS of NPU performance, 16 GB of LPDDR5 memory, draws 25 W, costs $149, and has a six-week lead time due to backorders [S1].

On the model side, SmolLM2-135M (135 million parameters) can run in just 1 GB of RAM and handles simple text tasks but not complex reasoning [S2]. SmolLM2-1.7B (1.7 billion parameters) needs 2 GB of RAM and is better suited for a home assistant role [S2]. For coding tasks, a 4B-parameter model is preferred, but it is slower on edge hardware [S3]. There is a disagreement in the source pack on minimum RAM for a 4B model: one source claims it runs well on 3 GB, while another states it requires 4 GB [S3]. A 70B model is cloud-only, requiring a data centre, and is not viable on a home server [S4].

## Briefing

**Board recommendation and reasoning.** The Helio Compute Module's 16 GB of LPDDR5 memory is double that of the NovaBoard X1's 8 GB LPDDR4, and its NPU delivers twice the TOPS (12 vs. 6–8) [S1]. This matters directly for model selection. With 16 GB, the Helio board can comfortably host a 4B model (which needs 3–4 GB of RAM depending on which source you trust [S3]) and still leave room for context, operating system overhead, and potentially a second model. The NovaBoard X1's 8 GB can also run a 4B model, but the tighter memory budget limits how large a context window you can use and makes it harder to run multiple concurrent workloads. The 12 TOPS NPU on Helio will process tokens faster, which directly improves the responsiveness of code completion and assistant tasks. The trade-off is cost ($149 vs. $89), power draw (25 W vs. 15 W), and a six-week backorder versus two-week availability [S1]. For a user who can tolerate the wait and wants the best local model experience, Helio is the clear pick.

**Model fit.** For a home assistant use case, SmolLM2-1.7B at 2 GB RAM is a realistic starting point [S2]. For coding assistance, a 4B model is the recommended size tier, though it will be slower on edge hardware [S3]. The 70B model is out of scope for any home server [S4]. Neither board can run a 70B model, so both are limited to models up to roughly the 4B tier in practice.

**Disagreement noted.** The source pack contains conflicting claims about the minimum RAM for a 4B model: one source says 3 GB is sufficient, another says 4 GB is required [S3]. This 1 GB gap matters when sizing boards. On the NovaBoard X1 (8 GB total), a 4B model using 3 GB leaves 5 GB for everything else; using 4 GB leaves 4 GB. On the Helio (16 GB total), both scenarios are comfortable. The uncertainty does not change the board recommendation, but it should be resolved before committing to a specific model–board pairing.

**Concrete improvement.** Before purchasing either board, benchmark a 4B model on both boards using the same quantization level to measure actual tokens-per-second throughput. The TOPS figures are a rough proxy, and real inference speed depends on memory bandwidth (LPDDR4 vs. LPDDR5), driver support, and framework optimisation. This test would resolve whether the Helio's 2× TOPS advantage translates into a proportionally faster user experience or is bottlenecked elsewhere.

## Open questions

1. **Which RAM figure is correct for a 4B model?** The source pack disagrees — 3 GB vs. 4 GB [S3]. The true requirement likely depends on quantization (e.g., Q4 vs. FP16) and whether KV-cache memory is counted separately. This needs clarification.

2. **What is the real-world token throughput on each board?** TOPS is a theoretical peak. Actual inference speed for a specific model and framework (llama.cpp, ONNX Runtime, etc.) has not been benchmarked in the source pack.

3. **Does the NovaBoard X1's NPU actually achieve 8 TOPS in practice, or only the 6 TOPS datasheet figure?** The gap between the datasheet and the independent review [S1] is unresolved and could affect model performance.

4. **What software stack is planned?** Neither source addresses framework compatibility (e.g., whether the NPU is supported by the intended inference framework), which could be a decisive factor.