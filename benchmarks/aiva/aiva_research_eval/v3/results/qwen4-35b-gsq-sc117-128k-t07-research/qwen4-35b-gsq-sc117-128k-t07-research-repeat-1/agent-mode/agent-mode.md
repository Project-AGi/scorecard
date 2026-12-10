## Answer

Based on the source pack, the NovaBoard X1 is not a viable home server for running a locally useful language model, while the Helio Compute Module is the better fit — though with significant trade-offs. Here is the core reasoning:

- **NovaBoard X1** carries 8 GB LPDDR4 and a 6–8 TOPS NPU [S1]. This is sufficient to run SmolLM2-135M (1 GB RAM) or SmolLM2-1.7B (2 GB RAM) comfortably [S2], and potentially a 4B model if the lower RAM estimate (3 GB) is correct [S3]. However, the NPU is modest (6 TOPS per the datasheet, 8 TOPS per an independent review — a discrepancy noted below), which will limit inference speed, especially for larger models.
- **Helio Compute Module** offers 12 TOPS NPU, 16 GB LPDDR5, and draws 25 W at a cost of $149 [S1]. The doubled memory and much faster NPU mean it can comfortably host a 4B model (4 GB RAM needed per one source [S3]) with room to spare, and will deliver significantly faster token generation. The drawback is a 6-week backorder versus 2 weeks for the NovaBoard X1 [S1].
- A **70B model is ruled out** for either board because it requires a data centre and cannot run on a home server [S4].

**Recommendation:** Choose the **Helio Compute Module** if you can wait 6 weeks. It gives you the headroom to run a 4B model for coding tasks [S3], the stronger NPU for acceptable inference speed, and 16 GB LPDDR5 bandwidth that will outperform the older LPDDR4 on the NovaBoard X1 [S1]. Choose the **NovaBoard X1** only if you need to deploy immediately (2-week lead time) and are willing to run a smaller model such as SmolLM2-1.7B [S2] for a basic home assistant.

## Evidence

| Fact | Source |
|---|---|
| NovaBoard X1: NPU 6 TOPS (datasheet), 8 GB LPDDR4, 15 W, $89, 2-week ship | [S1] |
| NovaBoard X1: NPU 8 TOPS (independent review) — **disagrees with datasheet figure of 6 TOPS in [S1]** | [S1] |
| Helio Compute Module: NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, 6-week ship (backordered) | [S1] |
| SmolLM2-135M: 135 M params, 1 GB RAM, simple tasks only | [S2] |
| SmolLM2-1.7B: 1.7 B params, 2 GB RAM, better reasoning, suits home assistant | [S2] |
| 4B model: 4 GB RAM (one source) vs. 3 GB RAM (another source) — **sources disagree on minimum RAM** | [S3] |
| 70B model: needs data centre, not suitable for edge/home server | [S4] |

**Disagreements flagged:**

1. **NovaBoard X1 NPU TOPS.** The datasheet says 6 TOPS, but an independent review cited in the same source [S1] reports 8 TOPS. The report does not silently pick one; both figures are noted above.
2. **Minimum RAM for a 4B model.** One source says 4 GB is needed, another says 3 GB suffices [S3]. Both values are reported; the discrepancy is unresolved in the source pack.

## Briefing

**What the boards can realistically run:**

- **NovaBoard X1 (8 GB):** With 8 GB total RAM, you can host SmolLM2-135M (~1 GB), SmolLM2-1.7B (~2 GB), or possibly a 4B model (3–4 GB depending on which source you trust [S3]). The 6–8 TOPS NPU [S1] will handle these, but inference will be slowest on the larger models. Power draw is modest at 15 W [S1].
- **Helio Compute Module (16 GB):** The 16 GB LPDDR5 [S1] lets you run any model in the source pack up to 4B parameters with comfortable headroom. The 12 TOPS NPU [S1] — double the NovaBoard X1's NPU — should produce noticeably faster token rates. Power draw is higher at 25 W [S1], but still reasonable for a home server.

**What you cannot run on either board:**

- A 70B model requires a data centre and is explicitly not recommended for edge use [S4].

**Trade-off summary:**

| Dimension | NovaBoard X1 | Helio Compute Module |
|---|---|---|
| NPU | 6–8 TOPS (disputed) [S1] | 12 TOPS [S1] |
| RAM | 8 GB LPDDR4 [S1] | 16 GB LPDDR5 [S1] |
| Power | 15 W [S1] | 25 W [S1] |
| Price | $89 [S1] | $149 [S1] |
| Lead time | 2 weeks [S1] | 6 weeks (backordered) [S1] |
| Max model comfortably | SmolLM2-1.7B or possibly 4B [S2][S3] | 4B [S3] |

## Open questions

1. **Which NPU figure is accurate for the NovaBoard X1 — 6 TOPS or 8 TOPS?** The datasheet and an independent review disagree [S1]. This matters because it affects expected inference speed. The user should seek a third benchmark or manufacturer clarification.
2. **What is the true minimum RAM for a 4B model — 3 GB or 4 GB?** Two sources in the pack disagree [S3]. If 3 GB is correct, the NovaBoard X1 could run a 4B model with room to spare; if 4 GB is correct, it is tight and leaves little headroom for the OS or other processes.
3. **What is the expected inference speed (tokens per second) for each board at each model size?** The source pack does not provide benchmark numbers, so the user cannot precisely compare real-world performance.
4. **Why is the Helio Compute Module backordered, and is the 6-week estimate reliable?** The source states it is backordered [S1] but does not explain the cause or confidence level of the timeline.
5. **Does LPDDR5 bandwidth on the Helio Compute Module provide a measurable advantage over LPDDR4 on the NovaBoard X1 for LLM inference specifically?** The source pack lists the memory types [S1] but does not quantify the inference benefit.