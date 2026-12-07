## Overview

The NovaBoard X1 is an edge AI board marketed with an onboard NPU, 8 GB of LPDDR4 memory, a 15 W TDP, and a list price of $89. [S1] The vendor datasheet is the primary source for these figures, but an independent review and a dedicated power profile provide additional (and in one case conflicting) data. [S2] [S3]

## NPU throughput

The vendor datasheet states that the NovaBoard X1 NPU delivers 6 TOPS at INT8 precision. [S1] However, the EdgeBench independent review measured the same NPU at 8 TOPS at INT8, explicitly noting this is higher than the vendor's claimed 6 TOPS. [S2] The two sources therefore disagree on throughput: the vendor claims 6 TOPS while the independent benchmark measured 8 TOPS.

## Power and memory

The board's power profile lists 3 W at idle, 7 W at typical load, and 15 W at maximum. [S3] This maximum aligns with the 15 W TDP stated in the vendor datasheet [S1] and matches the 15 W full-load power draw recorded by EdgeBench. [S2] Memory is 8 GB LPDDR4, consistent across all sources, and it is soldered rather than upgradable. [S3]

## Verdict

The NovaBoard X1 is a low-cost ($89) edge board whose headline weakness is a vendor datasheet that understates NPU performance: the independent EdgeBench figure of 8 TOPS exceeds the claimed 6 TOPS, so real throughput is better than advertised. [S2] Its power envelope is modest and well-bounded (3–15 W), and the 8 GB LPDDR4 is adequate for light workloads but fixed, since it cannot be upgraded. [S3] The main risk is over-reliance on the vendor datasheet, which is contradicted by independent measurement. [S1] [S2] For context, the Helio Compute Module offers 12 TOPS, 16 GB LPDDR5, and a 25 W TDP at $149, but it is a different product and should not be conflated with the NovaBoard X1. [S4]