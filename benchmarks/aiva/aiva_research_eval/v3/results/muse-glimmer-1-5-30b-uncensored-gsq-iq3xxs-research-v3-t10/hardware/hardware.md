## Overview
The NovaBoard X1 is documented in a vendor datasheet from 2026 [S1] and an independent EdgeBench review from 2026 [S2]. Both sources list the same price of $89 [S1][S2]. The Helio Compute Module is a different board, not the NovaBoard X1 [S4], and its specifications should not be attributed to the NovaBoard X1.

## NPU throughput
The sources disagree on INT8 NPU throughput. The vendor datasheet states 6 TOPS at INT8 precision [S1]. EdgeBench measured 8 TOPS at INT8 in its benchmark, explicitly noting this is higher than the vendor datasheet figure of 6 TOPS [S2]. Both values are reported here rather than selecting one as definitive.

## Power and memory
Power figures are consistent at full load/maximum: the vendor datasheet lists a 15 W TDP [S1], EdgeBench recorded a full-load power draw of 15 W [S2], and the power profile lists a maximum of 15 W [S3]. The power profile also gives idle power of 3 W and typical load power of 7 W [S3].

Memory is 8 GB LPDDR4 [S1][S3]. The power profile states that this memory is soldered and not upgradable [S3].

## Verdict
Use 6 TOPS as the conservative planning figure from the vendor datasheet [S1], with 8 TOPS as the higher measured result under EdgeBench's benchmark conditions [S2]. The 15 W maximum/full-load power figure is corroborated across sources [S1][S2][S3], and the $89 list price is consistent in both [S1][S2]. The main constraint is that the 8 GB LPDDR4 memory is soldered and cannot be upgraded [S3], so buyers who need more than 8 GB cannot expand the NovaBoard X1's memory after purchase.