## Overview

The NovaBoard X1 is presented in the vendor datasheet as a board with an onboard NPU, 8 GB LPDDR4 memory, a 15 W TDP, and a list price of $89 [S1]. The independent EdgeBench review also lists the NovaBoard X1 list price as $89 [S2], and the power profile confirms 8 GB LPDDR4 memory [S3]. The Helio Compute Module is a different board, not the NovaBoard X1, with different specifications [S4], so its 12 TOPS, 16 GB LPDDR5, 25 W TDP, and $149 price should not be attributed to the NovaBoard X1 [S4].

## NPU throughput

The sources disagree on NovaBoard X1 NPU throughput at INT8 precision. The vendor datasheet states 6 TOPS at INT8 [S1]. EdgeBench measured 8 TOPS at INT8 in its benchmark, explicitly described as higher than the vendor datasheet figure of 6 TOPS [S2]. Both values should be reported: 6 TOPS according to [S1] and 8 TOPS according to [S2]. The pack does not establish whether the difference reflects benchmark conditions, measurement method, or vendor conservatism, so neither value should be silently preferred as the sole specification.

## Power and memory

Power figures are consistent across the sources. The NovaBoard X1 has a 15 W TDP [S1] and a full-load power draw of 15 W [S2]. Its power profile is idle 3 W, typical load 7 W, and maximum 15 W [S3].

Memory is also consistent: 8 GB LPDDR4 [S1][S3]. The memory is soldered and not upgradable [S3], so the 8 GB capacity is fixed for the board as described.

## Verdict

Treat 6 TOPS INT8 as the conservative vendor-claimed figure [S1], with 8 TOPS INT8 as an independent benchmark result that requires the same benchmark conditions to assume [S2]. Power and memory are better supported because the 15 W maximum/full-load figure and 8 GB LPDDR4 configuration are corroborated across sources [S1][S2][S3]. The main risks are throughput uncertainty and fixed, non-upgradable memory [S3]. The NovaBoard X1 is best justified on the $89 list price and consistent power/memory specifications [S1][S2], but a buyer needing guaranteed 8 TOPS should verify that performance before relying on the higher EdgeBench figure [S2].