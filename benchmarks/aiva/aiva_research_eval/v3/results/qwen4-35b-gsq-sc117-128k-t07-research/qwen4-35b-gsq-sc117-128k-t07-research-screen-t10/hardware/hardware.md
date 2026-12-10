## Overview

The NovaBoard X1 is a single-board computer featuring an onboard NPU, 8 GB of LPDDR4 memory, and a 15 W TDP, with a list price of $89 [S1]. This report consolidates information from the vendor's own datasheet, an independent review, and supplementary power profiling data. It is important to note at the outset that the Helio Compute Module is a distinct board — equipped with a 12 TOPS NPU, 16 GB LPDDR5 memory, a 25 W TDP, and a $149 price tag — and its specifications must not be conflated with those of the NovaBoard X1 [S4].

## NPU throughput

The vendor datasheet states the NovaBoard X1 NPU delivers **6 TOPS at INT8 precision** [S1]. However, the EdgeBench independent review measured **8 TOPS at INT8** under benchmark conditions, noting that this result exceeded the vendor's figure [S2]. Both sources agree on the board's $89 list price [S1][S2].

This represents a significant discrepancy — 33% more throughput in the independent test than the vendor claims. Possible explanations include burst performance not reflected in the sustained specification, differences in model or workload used, or conservative headline figures in the datasheet. Users and system integrators should be aware that real-world throughput may depend heavily on workload characteristics and that published figures diverge between vendor and independent testing.

## Power and memory

Power consumption data is consistent across sources. The power profile document specifies **3 W at idle, 7 W under typical load, and 15 W at maximum load** [S3]. The EdgeBench review independently measured **15 W at full load**, matching the datasheet TDP figure [S1][S2][S3]. There is no conflict in the power numbers reported across sources.

All sources confirm the memory configuration: **8 GB LPDDR4** on-board [S1][S3]. The power profile document additionally clarifies that this memory is **soldered and not upgradable**, a meaningful constraint for deployment scenarios requiring more than 8 GB [S3].

## Verdict

The NovaBoard X1 presents a well-documented but partially contradictory picture from its vendors and reviewers. Key findings and recommendations:

1. **Throughput uncertainty is the primary concern.** The gap between the 6 TOPS vendor claim and the 8 TOPS independent measurement [S1][S2] is wide enough to warrant caution. Engineers should benchmark the board under their *actual* target workload rather than relying on either published figure.

2. **The 8 GB soldered LPDDR4 memory is a hard ceiling.** Because it cannot be upgraded [S3], any application expected to exceed 8 GB of working memory cannot be served by this board in future iterations. Buyers should plan memory requirements conservatively.

3. **Power envelope is well-characterized and consistent.** With idle at 3 W, typical at 7 W, and peak at 15 W [S3], the power profile is predictable — a point in the board's favor for thermally constrained or battery-powered deployments.

4. **Price-to-performance comparison.** At $89 [S1][S2], the NovaBoard X1 sits well below the Helio Compute Module's $149 [S4], but the Helio board offers 12 TOPS, 16 GB LPDDR5, and a 25 W TDP [S4]. Whether the X1 represents better value depends entirely on whether 6–8 TOPS and 8 GB are sufficient for the workload.

**Open question for vendors:** Reconcile the 6 vs. 8 TOPS discrepancy — publish both sustained and burst throughput figures under standardized benchmarks to reduce integrator uncertainty.