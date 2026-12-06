## Overview

The NovaBoard X1 is documented in a 2026 vendor datasheet that lists an onboard NPU rated at 6 TOPS at INT8 precision, 8 GB of LPDDR4 memory, a 15 W TDP, and a list price of $89 [S1]. Independent testing has since raised questions about the vendor's NPU figure, which is the focus of this brief. The NovaBoard X1 must be distinguished from other modules in the same product category, such as the Helio Compute Module, which carries a separate 12 TOPS NPU, 16 GB LPDDR5, 25 W TDP, and $149 price tag [S4].

## NPU throughput

The most significant discrepancy concerns the NPU's inference performance. The vendor datasheet specifies 6 TOPS at INT8 [S1]. The EdgeBench independent review, however, measured 8 TOPS at INT8 during its benchmark and explicitly noted that this is higher than the vendor datasheet figure of 6 TOPS [S2]. This report presents both values without resolving the gap: 6 TOPS per the vendor datasheet [S1] and 8 TOPS per the EdgeBench review [S2].

## Power and memory

Power measurements are consistent across the sources regarding maximum draw. The board's full-load power draw is 15 W [S2], matching the 15 W TDP listed in the vendor datasheet [S1]. The detailed power profile breaks this down further: 3 W at idle, 7 W at typical load, and 15 W at maximum [S3]. Memory is configured as 8 GB LPDDR4 [S1]. This memory is soldered to the board and is not upgradable [S3].

## Verdict

Given the conflicting NPU claims, the NovaBoard X1 should be evaluated with the vendor's 6 TOPS figure treated as a baseline rather than a guaranteed ceiling, since independent benchmarking recorded 8 TOPS [S2]. For projects that require predictable NPU headroom, the soldered 8 GB LPDDR4 limits future upgrades, so capacity requirements should be confirmed at purchase time [S3]. Buyers comparing against higher-end options should note that the Helio Compute Module offers 12 TOPS and 16 GB LPDDR5 but at a $149 price and 25 W TDP; this is a separate product and not a direct upgrade path for the X1 [S4]. The recommendation is to request workload-specific benchmarks from the vendor or rely on the independent 8 TOPS result while accounting for the non-upgradable memory constraint.