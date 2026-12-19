## Overview
The NovaBoard X1 is a small form‑factor AI accelerator board. The vendor datasheet states that the onboard NPU delivers 6 TOPS at INT8 precision, ships with 8 GB LPDDR4 memory, has a 15 W thermal design power (TDP), and lists a price of $89 [S1]. An independent EdgeBench review measured the same board’s NPU at 8 TOPS at INT8 in its benchmark, also reporting a full‑load power draw of 15 W and a list price of $89 [S2]. These two figures for NPU throughput differ, indicating a potential discrepancy between vendor specification and measured performance.

## NPU throughput
The NovaBoard X1 NPU is claimed by the vendor to deliver 6 TOPS at INT8 precision [S1]. The EdgeBench independent review measured 8 TOPS at INT8 under its benchmark conditions [S2]. The measured value exceeds the vendor’s stated figure, creating a conflict about the board’s throughput capability.

## Power and memory
The board uses 8 GB of LPDDR4 memory that is soldered and not upgradable [S3]. The vendor datasheet lists a 15 W TDP [S1] and the EdgeBench review notes a full‑load power draw of 15 W [S2]. Power profiling from the same board shows idle consumption of 3 W, typical load consumption of 7 W, and a maximum of 15 W [S3].

## Verdict
The vendor’s NPU throughput claim (6 TOPS INT8) is contradicted by an independent measurement of 8 TOPS INT8 [S1][S2]. Power consumption aligns with the vendor’s 15 W TDP and the measured full‑load draw, while typical load is about 7 W and idle about 3 W [S3][S1][S2]. Memory remains 8 GB LPDDR4 soldered [S3] and the list price is $89 [S1]. Because of the discrepancy in throughput, users should verify performance with their own benchmarks rather than relying solely on the vendor datasheet. The Helio Compute Module (S4) is a different board and should not be compared directly [S4].