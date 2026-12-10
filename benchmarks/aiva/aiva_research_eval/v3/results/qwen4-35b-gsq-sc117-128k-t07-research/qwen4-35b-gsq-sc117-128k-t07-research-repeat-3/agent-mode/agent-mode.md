## Answer

For a home server board to run a local language model, the **Helio Compute Module** is the stronger choice if you can tolerate the 6-week backorder, and the **NovaBoard X1** is the better choice if you need a board now. Here is why:

- **Helio Compute Module**: 12 TOPS NPU, 16 GB LPDDR5, 25 W TDP, $149, ships in 6 weeks [S1]. The 16 GB of RAM comfortably supports models up to 4B parameters (which need 4 GB RAM) with headroom to spare, and the higher NPU throughput will yield faster inference [S1].
- **NovaBoard X1**: 6–8 TOPS NPU (sources disagree — see below), 8 GB LPDDR4, 15 W TDP, $89, ships in 2 weeks [S1]. It can run a 1.7B model well and could handle a 4B model, but only with tight memory margins and slower inference [S1][S2][S3].

**Concrete recommendation:** If the goal is a capable home assistant or coding helper, the Helio Compute Module's 12 TOPS NPU and 16 GB LPDDR5 give a meaningfully better experience for modestly more money and power. If the priority is immediate availability and low power draw, the NovaBoard X1 paired with a 1.7B model (SmolLM2-1.7B, needing ~2 GB RAM) is a viable starting point [S1][S2].

## Evidence

| Attribute | NovaBoard X1 [S1] | Helio Compute Module [S1] |
|---|---|---|
| NPU throughput | 6 TOPS (datasheet) / 8 TOPS (independent review) | 12 TOPS |
| RAM | 8 GB LPDDR4 | 16 GB LPDDR5 |
| Power draw | 15 W | 25 W |
| Price | $89 | $149 |
| Lead time | 2 weeks | 6 weeks (backordered) |

**Model suitability at the edge:**

- **SmolLM2-135M** (135 M params, ~1 GB RAM): basic text tasks only, not complex reasoning [S2].
- **SmolLM2-1.7B** (1.7 B params, ~2 GB RAM): better reasoning, suits a home assistant [S2].
- **4B model**: better for coding but slower on edge hardware; needs 4 GB RAM according to one source, 3 GB according to another — **these two sources disagree on the minimum RAM for a 4B model** [S3].
- **70B model**: cloud-only; cannot run on a home server; not recommended for edge use [S4].

**Source disagreement noted:** The NovaBoard X1's NPU is listed at 6 TOPS in the datasheet but 8 TOPS in an independent review [S1]. Both figures are reported here; the true value may lie between or at either end depending on workload conditions.

## Briefing

**Which board and model combination makes sense?**

1. **NovaBoard X1 + SmolLM2-1.7B** — 2 GB RAM requirement is well within the 8 GB budget [S1][S2]. This is the safest, fastest-to-deploy option. Inference speed on a 6–8 TOPS NPU will be adequate for a home assistant but not for heavy coding tasks.

2. **NovaBoard X1 + 4B model** — Tight but potentially feasible: 4 GB RAM leaves 4 GB for the OS and other processes [S1][S3]. However, the two sources disagree on whether the floor is 3 GB or 4 GB, so plan for 4 GB to be safe [S3]. Expect noticeably slower generation on the NovaBoard's lower-TOPS NPU [S3].

3. **Helio Compute Module + 4B model** — 16 GB RAM far exceeds the 4 GB requirement, and 12 TOPS NPU will deliver the fastest inference of any edge option [S1][S3]. This is the best quality-of-experience combination for a local model.

4. **Helio Compute Module + SmolLM2-1.7B** — Overkill in RAM but gives very fast inference for light tasks [S1][S2].

**What to avoid:** Any 70B-class model — it requires a data centre and is not an edge option [S4].

**Power and cost trade-off:** The Helio draws 25 W vs. 15 W for the NovaBoard — a 10 W difference that matters for always-on operation but is modest in absolute terms [S1]. The price gap is $60 [S1].

## Open questions

1. **What is the actual minimum RAM for a 4B model?** Two sources disagree — one says 3 GB, another says 4 GB [S3]. Until this is resolved, budget for 4 GB to avoid out-of-memory errors.

2. **Is the NovaBoard X1's NPU 6 TOPS or 8 TOPS?** The datasheet and an independent review give different numbers [S1]. Real-world inference throughput should be benchmarked on the actual board before committing to a 4B model on that hardware.

3. **What specific tasks does the user intend?** "Home assistant" and "coding helper" have different model requirements (1.7B vs. 4B) [S2][S3]. Clarifying the use case will determine whether the NovaBoard X1's tighter margins are acceptable or whether the Helio's extra headroom is necessary.

4. **How much does the 6-week backorder on the Helio Compute Module actually matter?** If the project timeline allows, the Helio is the better long-term platform; if not, the NovaBoard X1 ships in 2 weeks [S1].