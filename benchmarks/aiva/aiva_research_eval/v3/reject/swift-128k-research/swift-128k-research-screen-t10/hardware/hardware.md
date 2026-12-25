## Overview
The NovaBoard X1 is described as an edge board with an onboard NPU, 8 GB LPDDR4 memory, and a 15 W TDP, with a list price of $89 [S1]. An independent review reports the same list price and a measured full-load power draw of 15 W [S2]. Its memory is specified as 8 GB LPDDR4 and is soldered, not upgradable [S3]. These facts are distinct from the Helio Compute Module, a different board with higher NPU, memory, power, and price specifications [S4].

## NPU throughput
The vendor datasheet states that the NovaBoard X1 NPU delivers 6 TOPS at INT8 precision [S1]. EdgeBench’s independent review measured the NovaBoard X1 NPU at 8 TOPS at INT8, which is higher than the vendor datasheet figure of 6 TOPS [S2]. Because the sources disagree, the report must present both values: 6 TOPS according to the vendor datasheet [S1] and 8 TOPS according to the independent EdgeBench measurement [S2].

## Power and memory
The NovaBoard X1’s power profile is given as 3 W at idle, 7 W at typical load, and 15 W at maximum [S3]. The vendor datasheet lists a 15 W TDP [S1], and the independent review reports a full-load power draw of 15 W [S2], consistent with the maximum power figure. The board ships with 8 GB LPDDR4 memory [S1], and that memory is soldered and not upgradable [S3]. The list price is $89 according to both the vendor datasheet and the independent review [S1][S2].

## Verdict
The main conflicting claim is NPU throughput: the vendor claims 6 TOPS at INT8 [S1], while the independent review measures 8 TOPS at INT8 [S2]. For a NovaBoard X1 NPU brief, the defensible summary is that the board is specified at 6 TOPS INT8 by the vendor, independently measured at 8 TOPS INT8, with 8 GB non-upgradable LPDDR4 memory and a 15 W maximum/full-load power envelope [S1][S2][S3]. The brief should avoid stating a single TOPS figure without naming the source, and it should not mix in the Helio Compute Module’s 12 TOPS, 16 GB LPDDR5, 25 W, or $149 specifications [S4].