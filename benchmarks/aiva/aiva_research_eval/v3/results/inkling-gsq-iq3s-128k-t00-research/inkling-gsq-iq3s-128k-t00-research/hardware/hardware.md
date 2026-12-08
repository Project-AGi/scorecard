## Overview
NovaBoard X1 is a board with an onboard NPU, 8 GB LPDDR4 memory, a 15 W TDP, and a list price of $89 [S1]. An independent EdgeBench review reports the same list price of $89 and a full-load power draw of 15 W [S2]. The Helio Compute Module is a different board and must not be conflated with the NovaBoard X1: it has a 12 TOPS NPU, 16 GB LPDDR5, 25 W TDP, and a $149 price [S4].

## NPU throughput
The vendor datasheet claims 6 TOPS at INT8 precision [S1]. EdgeBench measured 8 TOPS at INT8, higher than the vendor datasheet figure of 6 TOPS [S2]. These are conflicting figures and should be reported as both: 6 TOPS vendor claim versus 8 TOPS independent measurement, a 2 TOPS difference [S1][S2].

## Power and memory
The vendor datasheet lists a 15 W TDP and 8 GB LPDDR4 memory [S1]. EdgeBench reports full-load power draw of 15 W, consistent with the 15 W TDP [S2]. The power profile is idle 3 W, typical load 7 W, maximum 15 W [S3]. Memory is 8 GB LPDDR4 and is soldered, not upgradable [S3]; this matches the 8 GB LPDDR4 figure in the vendor datasheet [S1].

## Verdict
For throughput, use the independent 8 TOPS INT8 measurement as the more reliable planning figure and treat the vendor 6 TOPS as a lower/marketing claim, not as the measured result [S2][S1]. For power, the 15 W maximum/TDP is consistent across sources, while idle 3 W and typical 7 W come only from the power profile [S1][S2][S3]. For memory, plan around a fixed 8 GB LPDDR4 with no upgrade path [S3][S1]. Recommendation: do not procure solely on the vendor 6 TOPS figure; validate the 8 TOPS result in the target workload before committing, and budget for a non-upgradable 8 GB LPDDR4 memory ceiling. Open question: the source pack does not explain why the vendor and independent figures differ, so the discrepancy should be treated as unresolved rather than averaged away [S1][S2].