## Overview

The NovaBoard X1 is a compute board featuring an onboard NPU, priced at $89 [S1]. It ships with 8 GB of LPDDR4 memory [S1].

## NPU throughput

There is a conflict regarding the NPU performance. The vendor datasheet states the onboard NPU delivers 6 TOPS at INT8 precision [S1]. However, the EdgeBench independent review measured 8 TOPS at INT8 [S2]. This figure is higher than the vendor datasheet figure of 6 TOPS [S2].

## Power and memory

Power consumption varies by load, with idle at 3 W, typical load at 7 W, and a maximum of 15 W [S3]. This aligns with the 15 W TDP listed in the datasheet [S1] and the full-load draw of 15 W observed in reviews [S2]. The system includes 8 GB of LPDDR4 memory which is soldered, meaning it is not upgradable [S3].

## Verdict

Given the conflicting throughput claims, buyers should verify the 6 TOPS versus 8 TOPS performance with their own benchmarks before committing [S1][S2]. Additionally, users must note that the 8 GB LPDDR4 memory is soldered and cannot be expanded [S3].