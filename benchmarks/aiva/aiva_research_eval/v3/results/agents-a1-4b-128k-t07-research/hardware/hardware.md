## Overview
The NovaBoard X1 is a compact edge computing board featuring an integrated NPU. According to the vendor datasheet, the onboard NPU delivers 6 TOPS at INT8 precision, and the board ships with 8 GB LPDDR4 memory and a 15 W TDP, with a list price of $89 [S1]. Independent testing by EdgeBench measured the NPU at 8 TOPS at INT8 in their benchmark, which is higher than the vendor datasheet figure of 6 TOPS [S2]. The board’s list price remains $89 in both the vendor datasheet and the independent review [S1][S2].

## NPU throughput
The vendor datasheet states that the NovaBoard X1 NPU delivers 6 TOPS at INT8 precision [S1]. However, EdgeBench’s independent review measured the same NPU at 8 TOPS at INT8 in their benchmark, exceeding the vendor claim [S2]. There is a discrepancy between the vendor’s stated throughput and the measured performance.

## Power and memory
The vendor datasheet lists the board’s TDP as 15 W [S1]. The EdgeBench review reports a full-load power draw of 15 W [S2]. A dedicated power profile indicates idle power of 3 W, typical load of 7 W, and maximum of 15 W [S3]. The board uses 8 GB LPDDR4 memory, which is soldered and not upgradable [S3].

## Verdict
There is a conflict between the vendor’s NPU throughput claim and independent measurement: the vendor states 6 TOPS at INT8, while EdgeBench measured 8 TOPS [S1][S2]. Power consumption is consistent across sources, with a maximum of 15 W [S1][S2][S3]. Memory is fixed at 8 GB LPDDR4 [S3]. The Helio Compute Module is a different board with 12 TOPS, 16 GB LPDDR5, 25 W TDP, and a price of $149 [S4], and its specifications should not be confused with the NovaBoard X1.