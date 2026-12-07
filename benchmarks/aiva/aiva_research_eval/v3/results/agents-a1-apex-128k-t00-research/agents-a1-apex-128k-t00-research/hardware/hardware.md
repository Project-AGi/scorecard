## Overview
The NovaBoard X1 is an edge computing board listed at $89 [S1][S2]. It is equipped with an onboard NPU and 8 GB of LPDDR4 memory [S1].

## NPU throughput
There is a discrepancy in reported performance figures for the NPU. The vendor datasheet claims the NPU delivers 6 TOPS at INT8 precision [S1]. However, the EdgeBench independent review measured 8 TOPS at INT8, stating this is higher than the vendor datasheet figure [S2].

## Power and memory
The board consumes 3 W at idle and up to 15 W at maximum load [S3]. Memory is 8 GB LPDDR4 and is soldered, not upgradable [S3]. This maximum power draw matches the 15 W TDP listed in the vendor datasheet [S1].

## Verdict
Users must accept that the 8 GB LPDDR4 memory is soldered and not upgradable [S3]. Furthermore, while the independent review suggests the NPU outperforms the vendor's 6 TOPS claim, the power profile remains consistent at 15 W maximum [S2].