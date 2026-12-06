## Overview
The NovaBoard X1 is an edge computing board listed at a price of $89 [S1][S2]. It is equipped with an onboard NPU and 8 GB of LPDDR4 memory [S1].

## NPU throughput
There is a conflict regarding the NPU performance figures. The vendor datasheet states the NPU delivers 6 TOPS at INT8 precision [S1]. In contrast, the independent EdgeBench review measured 8 TOPS at INT8, noting this is higher than the vendor datasheet figure [S2].

## Power and memory
Power consumption ranges from 3 W at idle to 7 W at typical load, with a maximum of 15 W [S3]. The 8 GB LPDDR4 memory is soldered and not upgradable [S3]. This maximum power draw aligns with the 15 W TDP listed in the vendor documentation [S1].

## Verdict
Although the list price is consistent at $89 [S2], the NPU throughput claim is unreliable due to the discrepancy between the vendor's 6 TOPS and the independent 8 TOPS measurement [S1][S2]. Additionally, the memory capacity is fixed at 8 GB, which limits future upgrades [S3].