## Overview
The NovaBoard X1 vendor datasheet lists a board price of $89, an onboard NPU rated at 6 TOPS at INT8, 8 GB LPDDR4 memory, and a 15 W TDP [S1]. EdgeBench also reports a list price of $89 [S2]. The Helio Compute Module is a different board: its 12 TOPS NPU, 16 GB LPDDR5 memory, 25 W TDP, and $149 price must not be attributed to the NovaBoard X1 [S4].

## NPU throughput
The sources disagree on NovaBoard X1 NPU throughput. The vendor datasheet specifies **6 TOPS at INT8** [S1], while EdgeBench measured **8 TOPS at INT8** in its benchmark and notes that this exceeds the vendor figure [S2]. Both results should therefore be retained and attributed rather than treating either one as the sole confirmed specification [S1][S2].

## Power and memory
The vendor datasheet gives a 15 W TDP [S1], and EdgeBench independently reports a 15 W full-load power draw [S2]. NovaBoard X1’s power profile further breaks this down into **3 W at idle, 7 W at typical load, and 15 W maximum** [S3]. Its memory is **8 GB LPDDR4**, and the memory is soldered and therefore not upgradable [S3].

## Verdict
The NovaBoard X1 has a $89 list price and fixed, non-upgradable memory, with power figures consistent with a 15 W maximum [S1][S3]. However, its NPU throughput cannot be summarized without noting the conflict between the vendor’s 6 TOPS datasheet rating and EdgeBench’s 8 TOPS measurement [S1][S2].

**Recommendation:** assess the board using a reproducible benchmark for the intended workload rather than relying on either NPU figure alone. A concrete vendor improvement would be to reconcile the 6 TOPS and 8 TOPS results or publish benchmark conditions that make the two claims directly comparable [S1][S2].