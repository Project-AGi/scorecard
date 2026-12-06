## Overview

The NovaBoard X1 is a low-power edge board whose onboard NPU, memory and power envelope are described in three sources that agree on most specifications but disagree on one headline number. The vendor datasheet states an INT8 NPU figure of 6 TOPS, 8 GB LPDDR4 memory, a 15 W TDP and a list price of $89 [S1]. An independent review measured a *higher* NPU throughput than the datasheet, confirmed the 15 W full-load figure, and confirmed the same $89 list price [S2]. A separate power profile document gives the board's idle, typical and maximum draw and confirms the memory configuration [S3].

One item in the source pack is **not** about this board and must not be mixed in: the Helio Compute Module, a different product, is specified at 12 TOPS, 16 GB LPDDR5, 25 W TDP and $149 [S4]. Those figures belong to the Helio module only.

## NPU throughput

This is the one genuine conflict in the pack.

- Vendor datasheet: **6 TOPS at INT8** [S1].
- Independent benchmark: **8 TOPS at INT8**, explicitly noted as higher than the vendor's 6 TOPS figure [S2].

Both sources are cited for the same precision (INT8) and the same board, so the discrepancy is not a units or precision mismatch — it is a real disagreement between the vendor's published number and a measured number. The report does not resolve it silently: the defensible planning range is **6–8 TOPS INT8**, with 6 TOPS as the conservative floor and 8 TOPS as the observed best case [S1][S2].

Note that the direction of the disagreement is unusual — the independent measurement exceeds the datasheet rather than falling short of it [S2]. That pattern is consistent with a vendor figure that is a guaranteed-minimum or derated specification rather than a peak, but the source pack does not state which, so this remains an open question rather than a conclusion.

For comparison only, and not attributable to the X1: the Helio Compute Module is rated at 12 TOPS [S4].

## Power and memory

Power figures are consistent across all three NovaBoard X1 sources, but they describe different points on the load curve and should not be quoted interchangeably:

- Idle: **3 W** [S3]
- Typical load: **7 W** [S3]
- Maximum: **15 W** [S3]
- Full-load power draw measured by the independent reviewer: **15 W** [S2]
- Vendor TDP: **15 W** [S1]

There is no numeric conflict here — S1, S2 and S3 all land on 15 W at the top of the range [S1][S2][S3]. The distinction that matters is that 15 W is a *ceiling*, not an operating point: at typical load the board draws 7 W [S3], so a design that budgets 15 W continuously is over-provisioning by roughly a factor of two for normal workloads.

Memory: **8 GB LPDDR4**, agreed by all three X1 sources [S1][S2][S3]. Critically, S3 states the memory is **soldered and not upgradable**, which means 8 GB is a hard, permanent ceiling for the life of the board — there is no later field upgrade path.

Price: **$89 list**, agreed by both the datasheet and the independent review [S1][S2]. The Helio Compute Module at $149 is a different product and a different price point [S4].

## Verdict

**Recommendation: the NovaBoard X1 is a reasonable buy at $89 for INT8 workloads that fit in 8 GB and stay under a 15 W thermal/power budget — but size the compute budget against 6 TOPS, not 8 TOPS, until the throughput conflict is resolved.**

Reasoning grounded in the pack:

1. **Budget for 6 TOPS, treat 8 TOPS as upside.** The vendor's own published figure is 6 TOPS [S1]; the 8 TOPS number is a single independent measurement [S2] with no stated benchmark conditions in the pack. Committing a product to 8 TOPS on one unreplicated measurement is the riskier choice.
2. **The memory ceiling is the real constraint, not the NPU.** 8 GB LPDDR4 is soldered and non-upgradable [S3]. Any workload that will eventually need more than 8 GB cannot be fixed by a memory upgrade — it forces a board change. This is a stronger argument against the X1 than the throughput discrepancy.
3. **Power is a non-issue at typical load.** 7 W typical, 15 W maximum [S3], with the 15 W figure independently confirmed [S2]. Enclosure and supply design should target 15 W worst case but can assume ~7 W for energy and thermal-average calculations.
4. **Know the escape hatch.** If a project needs more than 8 GB or materially more than 12 TOPS, the Helio Compute Module (12 TOPS, 16 GB LPDDR5, 25 W, $149) [S4] is the alternative in this pack — at the cost of roughly 67% more price and 67% more TDP. Do not carry those numbers into an X1 design.

**Open questions to close before committing:**
- Under what benchmark conditions did the reviewer obtain 8 TOPS [S2] — sustained or burst, and at what ambient temperature? The pack does not say.
- Is the vendor's 6 TOPS [S1] a guaranteed minimum, a derated figure, or a throttled sustained figure?
- Does the NPU sustain 8 TOPS thermally over a long run, or does it throttle toward the 15 W ceiling [S3]?
- Memory bandwidth is not stated in any source; for NPU-bound work this may matter more than TOPS.

**Concrete improvement to the evidence base:** re-run the INT8 benchmark on at least two X1 units under a documented, sustained load with logged temperatures, and ask the vendor in writing whether 6 TOPS [S1] is a minimum or a typical figure. That single exercise would collapse the only unresolved conflict in this pack.