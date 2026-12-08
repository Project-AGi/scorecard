# NovaBoard X1 NPU brief — conflicting vendor claims

## Overview

The NovaBoard X1 is a single-board product covered by three sources that agree on its identity and pricing: a vendor datasheet [S1], an independent benchmark review [S2], and a power profile document [S3]. All three describe the same board — an NPU-equipped board with 8 GB LPDDR4 memory and a list price of $89 [S1][S2].

The main point of contention is NPU throughput: the vendor claims 6 TOPS at INT8 [S1], while the independent reviewer measured 8 TOPS at INT8 and explicitly notes this is higher than the datasheet figure [S2]. Power and memory are consistent across sources, with the power profile [S3] adding useful granularity that the datasheet [S1] does not provide.

One item in the pack is **not** the NovaBoard X1 and must not be conflated with it: the Helio Compute Module, a different board with 12 TOPS NPU, 16 GB LPDDR5, 25 W TDP and a $149 price [S4]. Its figures are quoted below only as a contrast, never as NovaBoard X1 specifications.

## NPU throughput

| Claim | Value (INT8) | Source |
|---|---|---|
| Vendor datasheet | 6 TOPS | [S1] |
| Independent benchmark | 8 TOPS | [S2] |

The two sources disagree directly. [S1] states the onboard NPU delivers 6 TOPS at INT8 precision. [S2] reports a measured 8 TOPS at INT8 and names the discrepancy itself, describing the result as "higher than the vendor datasheet figure of 6 TOPS" [S2]. The gap is roughly 33% above the datasheet number.

The source pack does not explain the cause of the gap — no benchmark model, batch size, clock state, or thermal conditions are given in either [S1] or [S2] — so the disagreement cannot be resolved from these sources alone. Both figures should be carried forward rather than one being silently adopted: 6 TOPS is the vendor's stated figure [S1], and 8 TOPS is an independently observed figure [S2].

For contrast only, the Helio Compute Module is a different board rated at 12 TOPS [S4]; that number says nothing about the NovaBoard X1.

## Power and memory

Power is the area of agreement, with [S3] supplying the detail the other sources lack:

- Idle: 3 W [S3]
- Typical load: 7 W [S3]
- Maximum: 15 W [S3]

The datasheet's 15 W TDP [S1] matches the maximum figure in [S3] and the full-load power draw of 15 W measured by [S2]. So 15 W is a ceiling, not a typical operating point — a board that idles at 3 W and runs at 7 W under typical load [S3] will not usually be drawing its rated 15 W.

Memory is consistent across sources: 8 GB LPDDR4 [S1][S3]. [S3] adds a constraint the datasheet does not state — the memory is soldered and not upgradable [S3]. That makes 8 GB a hard ceiling for the lifetime of the board, not a starting configuration.

Price is $89 in both [S1] and [S2], so there is no conflict there.

## Verdict

**Recommendation.** Treat 6 TOPS at INT8 [S1] as the planning floor and 8 TOPS [S2] as the observed upper case. Size any workload so it still fits inside 6 TOPS; if it only fits at 8 TOPS, treat that as dependent on conditions the source pack does not document and validate on your own hardware before committing.

**Power budgeting.** Budget the enclosure and power supply for 15 W [S1][S2][S3], but expect 7 W typical and 3 W idle [S3]. Designing cooling around the typical figure rather than the maximum would be a mistake; designing the power supply around typical load would be wasteful.

**Memory is the binding constraint.** Because the 8 GB LPDDR4 is soldered and not upgradable [S3], model selection must fit within 8 GB permanently. This is the specification most likely to disqualify the board, and it cannot be fixed later by purchase.

**Risk list.**
1. Throughput uncertainty — a 33% spread between vendor and independent figures [S1][S2] with no stated cause.
2. Non-upgradable memory [S3] — no recovery path if 8 GB proves insufficient.
3. Peak power at 15 W [S1][S3] — relevant for thermals and supply sizing in a fanless or thermally constrained enclosure.

**Open questions the source pack does not answer.** What benchmark produced the 8 TOPS measurement in [S2], and under what precision, batch size, and thermal state? Does the NPU sustain 8 TOPS or throttle toward 6 TOPS under sustained load? Is the 15 W figure [S2] a whole-board draw or an NPU-only draw?

**When to look elsewhere.** If the requirement exceeds 8 GB of memory or 8 TOPS at INT8, the NovaBoard X1 does not meet it, and the pack contains one alternative: the Helio Compute Module, a different board at 12 TOPS, 16 GB LPDDR5, 25 W TDP and $149 [S4]. That is a different product with a higher power envelope and a higher price, not an upgrade path for the X1.