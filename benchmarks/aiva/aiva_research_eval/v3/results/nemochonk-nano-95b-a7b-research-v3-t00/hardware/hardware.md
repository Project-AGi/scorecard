## Overview
The NovaBoard X1 has a list price of $89. Its vendor datasheet specifies an onboard NPU rated at 6 TOPS at INT8, 8 GB LPDDR4 memory, and a 15 W TDP [S1]. EdgeBench’s independent review also lists the price as $89 and reports 15 W full-load power draw [S2].

## NPU throughput
The sources disagree about NPU throughput. The vendor datasheet gives **6 TOPS at INT8** [S1], while EdgeBench measured **8 TOPS at INT8** in its benchmark [S2]. Thus, 6 TOPS is the vendor claim and 8 TOPS is the independent benchmark result; neither should be presented as an agreed specification.

## Power and memory
The NovaBoard X1 uses 8 GB LPDDR4 memory [S1]. Its power profile is 3 W idle, 7 W typical load, and 15 W maximum. The memory is soldered and is not upgradable [S3]. EdgeBench independently reports 15 W full-load power draw [S2].

## Verdict
For a purchase decision, the NovaBoard X1 should be treated as a $89 board with 8 GB soldered LPDDR4 memory and a 15 W maximum/full-load power figure, but its NPU throughput remains unresolved because of the 6 TOPS versus 8 TOPS discrepancy [S1] [S2] [S3]. Before relying on a single TOPS rating, the buyer should seek clarification from the vendor; the soldered, non-upgradable memory configuration is also a concrete constraint [S3].

The Helio Compute Module is a different board, with 12 TOPS, 16 GB LPDDR5, a 25 W TDP, and a $149 list price. Its specifications should not be attributed to the NovaBoard X1 [S4].