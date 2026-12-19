## Overview

The NovaBoard X1 is a board with an onboard NPU, 8 GB LPDDR4 memory, and a list price of $89 [S1]. An independent review also lists the NovaBoard X1 at $89 [S2], agreeing with the vendor datasheet on price.

The NovaBoard X1 should not be confused with the Helio Compute Module, a different board with 12 TOPS, 16 GB LPDDR5, 25 W TDP, and a price of $149 [S4]. Those specifications belong to the Helio Compute Module, not the NovaBoard X1 [S4].

## NPU throughput

There is a disagreement between sources about NPU throughput at INT8 precision.

- The vendor datasheet states that the NovaBoard X1 NPU delivers 6 TOPS at INT8 precision [S1].
- EdgeBench measured 8 TOPS at INT8 in its benchmark, which it describes as higher than the vendor datasheet figure of 6 TOPS [S2].

Both values are reported here without selecting one as definitive: 6 TOPS [S1] versus 8 TOPS measured [S2]. The sources do not provide additional information in the pack to explain the difference.

## Power and memory

Power figures are consistent on maximum draw across sources:

- The vendor datasheet lists a 15 W TDP for the NovaBoard X1 [S1].
- EdgeBench measured full-load power draw of 15 W [S2].
- The NovaBoard X1 power profile lists idle at 3 W, typical load at 7 W, and maximum at 15 W [S3].

Memory is also consistent across sources:

- The vendor datasheet lists 8 GB LPDDR4 memory [S1].
- The power profile lists memory as 8 GB LPDDR4 and soldered, not upgradable [S3].

## Verdict

The NovaBoard X1 presents a favourable but unresolved throughput picture: the conservative vendor claim is 6 TOPS at INT8 [S1], while the independent benchmark measured 8 TOPS at INT8 [S2]. A buyer should therefore treat 6 TOPS as the vendor-stated baseline and 8 TOPS as a benchmark result, not as a guaranteed specification, until the discrepancy is explained.

Power is the more settled area, with a 15 W maximum/TDP supported by the datasheet, independent review, and power profile [S1][S2][S3]. The main limitation to note is fixed memory: 8 GB LPDDR4 that is soldered and not upgradable [S3].

On the evidence in the pack, the NovaBoard X1 is a $89 board [S1][S2] whose NPU performance is at least the vendor's 6 TOPS claim and possibly higher in independent testing, with consistent 15 W maximum power, but with no upgradable memory.