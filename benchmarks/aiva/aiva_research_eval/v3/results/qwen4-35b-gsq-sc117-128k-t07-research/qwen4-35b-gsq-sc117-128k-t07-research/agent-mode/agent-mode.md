## Answer

For a local language model on a home server, the **Helio Compute Module** is the recommended board. It offers a 12 TOPS NPU, 16 GB LPDDR5 memory, and sufficient headroom to run a 1.7B or even a 4B parameter model locally [S1]. The NovaBoard X1 is a viable budget alternative but carries meaningful trade-offs in NPU throughput, RAM ceiling, and spec reliability.

## Evidence

| Criterion | NovaBoard X1 | Helio Compute Module |
|---|---|---|
| **NPU performance** | 6 TOPS (datasheet) / 8 TOPS (independent review) — sources disagree [S1] | 12 TOPS [S1] |
| **RAM** | 8 GB LPDDR4 [S1] | 16 GB LPDDR5 [S1] |
| **Power draw** | 15 W [S1] | 25 W [S1] |
| **Price** | $89 [S1] | $149 [S1] |
| **Availability** | Ships in 2 weeks [S1] | Ships in 6 weeks (backordered) [S1] |

**Model-to-hardware fit:**

- **SmolLM2-135M** (135 M params, 1 GB RAM) — handles simple text tasks only, not complex reasoning [S2]. Runs on either board with ease.
- **SmolLM2-1.7B** (1.7 B params, 2 GB RAM) — better reasoning, suited to a home assistant [S2]. Runs comfortably on either board.
- **4B model** (4 GB RAM per one source, 3 GB per another — the two sources disagree on the exact minimum) — better for coding but slower on edge hardware [S3]. The Helio's 16 GB provides ample headroom; the NovaBoard's 8 GB is sufficient but leaves less room for OS and context overhead.
- **70B model** — requires a data centre; not recommended for any edge board [S4].

The Helio Compute Module's NPU delivers at least 1.5× the NovaBoard X1's best-case throughput (12 vs. 8 TOPS) and its 16 GB LPDDR5 memory supports larger models and longer context windows [S1]. The NovaBoard X1's conflicting NPU figures — 6 TOPS from the datasheet versus 8 TOPS from an independent review — introduce uncertainty about real-world inference speed [S1].

## Briefing

**Recommendation: Buy the Helio Compute Module.**

1. **Performance headroom.** At 12 TOPS and 16 GB, the Helio can run a 4B model for coding tasks with room to spare [S1][S3]. The NovaBoard X1's 8 GB LPDDR4 is adequate for a 1.7B model but may bottleneck a 4B model once OS overhead is included [S1][S3].
2. **Spec reliability.** The NovaBoard X1's NPU rating is inconsistent across sources (6 vs. 8 TOPS), making it harder to plan around [S1]. The Helio's figures are unambiguous.
3. **Trade-off to accept.** The Helio costs $60 more ($149 vs. $89), draws 10 W more (25 W vs. 15 W), and takes 6 weeks to ship instead of 2 [S1]. If budget or immediate availability is the primary constraint, the NovaBoard X1 paired with SmolLM2-1.7B is a workable fallback [S2].
4. **Do not plan around 70B-class models.** They need data-centre infrastructure and cannot run on either board [S4].

## Open questions

1. **What is the NovaBoard X1's actual NPU throughput — 6 or 8 TOPS?** The datasheet and an independent review disagree; a controlled benchmark would resolve this [S1].
2. **What is the true minimum RAM for a 4B model — 3 GB or 4 GB?** Two sources give different figures [S3]. This matters for sizing the NovaBoard X1's 8 GB budget against OS and runtime overhead.
3. **What is the Helio Compute Module's actual restock date?** It is listed as backordered with a 6-week estimate [S1]; the real ship date could slip.
4. **What quantisation formats does each NPU support?** Neither source specifies whether INT4/INT8 inference is supported, which would significantly affect which models are practically runnable.