## Overview

The NovaBoard X1 is presented in the source pack as a board with an onboard NPU, 8 GB LPDDR4 memory, a 15 W maximum power rating, and a list price of $89 [S1]. The independent EdgeBench review also lists the NovaBoard X1 at $89 and reports a full-load power draw of 15 W, consistent with the vendor figures for price and maximum power [S2].

The main conflict in the source pack concerns NPU throughput. The vendor datasheet states 6 TOPS at INT8 precision [S1], while EdgeBench measured 8 TOPS at INT8 in its benchmark [S2]. This report treats those as two different reported values for the same board rather than selecting one silently.

The Helio Compute Module is a different board, not the NovaBoard X1, with 12 TOPS, 16 GB LPDDR5, a 25 W TDP, and a $149 price [S4]. Its specifications are not used for the NovaBoard X1 in this report.

## NPU throughput

The sources disagree on NovaBoard X1 NPU throughput at INT8 precision:

- **Vendor datasheet [S1]:** 6 TOPS at INT8 precision.
- **EdgeBench independent review [S2]:** 8 TOPS at INT8 in the EdgeBench benchmark, described as higher than the vendor datasheet figure of 6 TOPS.

The difference is 2 TOPS, with the EdgeBench measurement higher than the datasheet claim. The source pack does not provide enough detail to resolve why the values differ, such as benchmark conditions or measurement method beyond the statements in [S1] and [S2]. Therefore, neither value should be presented as the sole confirmed throughput without noting the other source.

For planning purposes, the conservative figure is the vendor datasheet value of 6 TOPS [S1], and the independent measured figure is 8 TOPS [S2]. Any claim that the NovaBoard X1 delivers 12 TOPS would be incorrect for this board; 12 TOPS belongs to the separate Helio Compute Module [S4].

## Power and memory

Power figures for the NovaBoard X1 are consistent across sources at the maximum level:

- The vendor datasheet lists a 15 W TDP [S1].
- EdgeBench reports a full-load power draw of 15 W [S2].
- The NovaBoard X1 power profile lists maximum power of 15 W, typical load of 7 W, and idle power of 3 W [S3].

Memory for the NovaBoard X1 is also consistent between sources:

- The vendor datasheet lists 8 GB LPDDR4 memory [S1].
- The power profile lists 8 GB LPDDR4 memory and states that it is soldered, not upgradable [S3].

The Helio Compute Module should not be confused with the NovaBoard X1 on these points: it is listed separately with 16 GB LPDDR5 and a 25 W TDP [S4], compared with 8 GB LPDDR4 and 15 W maximum for the NovaBoard X1 [S1][S3].

## Verdict

The NovaBoard X1 is a $89 board [S1][S2] with a consistent 15 W maximum power rating across the vendor datasheet, independent review, and power profile [S1][S2][S3], and fixed 8 GB LPDDR4 memory that is soldered and not upgradable [S3].

The key risk is NPU throughput uncertainty: the vendor claims 6 TOPS at INT8 [S1], while EdgeBench measured 8 TOPS at INT8 [S2]. Buyers should therefore budget using the lower 6 TOPS datasheet figure as the conservative baseline and treat 8 TOPS as an independently measured result, not as a guaranteed vendor specification.

Recommendation: the NovaBoard X1 is defensible on price, power, and memory as documented, but any performance-critical decision should account for the unresolved 6 TOPS versus 8 TOPS discrepancy and the non-upgradable 8 GB LPDDR4 memory [S1][S2][S3].