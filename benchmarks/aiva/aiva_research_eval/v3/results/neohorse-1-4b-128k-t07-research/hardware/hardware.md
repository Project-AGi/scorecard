## Overview

The NovaBoard X1 is an edge compute board featuring an onboard NPU. According to the vendor datasheet, it ships with 8 GB LPDDR4 memory and has a 15 W TDP, with a list price of $89 [S1]. An independent review from EdgeBench also confirms the $89 list price and reports a full-load power draw of 15 W [S2]. The board's NPU performance is the subject of conflicting claims between the vendor and independent testing.

## NPU throughput

The vendor datasheet states the onboard NPU delivers 6 TOPS at INT8 precision [S1]. In contrast, EdgeBench's independent benchmark measured 8 TOPS at INT8 on the same NPU, which is higher than the vendor's stated figure [S2]. There is a discrepancy of 2 TOPS between the vendor claim and the independent measurement; the report gives both values and attributes them to their respective sources.

## Power and memory

Power consumption profiles show idle draw of 3 W, typical load of 7 W, and a maximum of 15 W [S3]. The vendor datasheet lists a 15 W TDP [S1], which aligns with the maximum measured power. Memory is 8 GB LPDDR4, and per the power profile source, it is soldered and not upgradable [S3].

## Verdict

The NovaBoard X1 NPU outperforms the vendor's own INT8 throughput claim by EdgeBench's measurement. Power consumption is as specified at 15 W maximum, and memory is fixed at 8 GB LPDDR4 [S1][S3]. The Helio Compute Module should not be confused with this board: it is a different item with 12 TOPS NPU, 16 GB LPDDR5, 25 W TDP, and $149 price [S4]. The key open question is whether the vendor's 6 TOPS figure is a conservative rating or an error, pending independent verification.