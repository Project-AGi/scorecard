## Overview

The NovaBoard X1 is a board whose vendor datasheet specifies an onboard NPU delivering 6 TOPS at INT8 precision, 8 GB of LPDDR4 memory, and a 15 W TDP, at a list price of $89 [S1]. This brief focuses on the NovaBoard X1 specifically; the Helio Compute Module is a separate product and its specifications are not part of this board's profile [S4]. The defining feature of the X1 as presented here is a direct disagreement between the vendor datasheet and an independent review over the NPU's peak throughput.

## NPU throughput

The vendor datasheet states the NovaBoard X1 NPU delivers 6 TOPS at INT8 precision [S1]. The independent EdgeBench review, however, measured the NovaBoard X1 NPU at 8 TOPS at INT8, explicitly reporting that this is higher than the vendor datasheet figure of 6 TOPS [S2]. The two sources therefore conflict on the same fact: the vendor datasheet claims 6 TOPS [S1], while the independent EdgeBench review measured 8 TOPS [S2]. This report does not resolve the discrepancy or pick one figure as authoritative; the board's true peak INT8 throughput remains contested between 6 TOPS and 8 TOPS.

## Power and memory

The NovaBoard X1 power profile records 3 W at idle, 7 W under typical load, and 15 W at maximum [S3]. That 15 W maximum is consistent with the 15 W TDP in the vendor datasheet [S1] and the 15 W full-load power draw recorded by EdgeBench [S2]. Memory is 8 GB of LPDDR4, which is soldered to the board and not upgradable [S3]. To avoid confusion with the similar-looking Helio Compute Module: the 12 TOPS NPU, 16 GB LPDDR5, 25 W TDP, and $149 price all belong to the Helio Compute Module as a distinct product [S4], not to the NovaBoard X1, whose memory is the 8 GB LPDDR4 described above.

## Verdict

Given the conflicting NPU figures, the NovaBoard X1 should be evaluated as a board with an unresolved peak throughput somewhere between the vendor's 6 TOPS [S1] and the independent 8 TOPS measurement [S2], rather than by trusting a single advertised number. A reliable input for hardware planning is the 15 W maximum power draw, which is consistent across the datasheet [S1], the independent review [S2], and the power profile [S3]. A concrete limitation is that the 8 GB LPDDR4 is soldered and not upgradable [S3], so workloads needing more memory cannot be expanded on this board. If sustained peak NPU performance near 12 TOPS is actually required, the Helio Compute Module is the higher-performance option, but at 25 W and $149 it is a different board with a different power and cost profile [S4], not an upgrade path for the X1.