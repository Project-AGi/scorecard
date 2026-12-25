## Overview

The NovaBoard X1 is an edge AI board whose onboard NPU is rated at 6 TOPS at INT8 precision according to the vendor datasheet [S1]. It ships with 8 GB LPDDR4 memory, carries a 15 W TDP, and has a list price of $89 [S1]. An independent review by EdgeBench tested the same board and measured a higher NPU throughput [S2]. A separate product, the Helio Compute Module, is a different board and must not be conflated with the NovaBoard X1 [S4].

## NPU throughput

The vendor datasheet specifies the NovaBoard X1 NPU at 6 TOPS at INT8 precision [S1]. EdgeBench's independent benchmark measured 8 TOPS at INT8, explicitly noting this is higher than the vendor datasheet figure of 6 TOPS [S2]. The two sources therefore disagree on the same fact: the vendor claims 6 TOPS [S1], while the independent reviewer measured 8 TOPS [S2]. The report presents both values rather than resolving the discrepancy, since the source pack does not explain which figure is authoritative. The 6 TOPS figure is a vendor-rated specification, whereas the 8 TOPS figure is a measured benchmark result under EdgeBench's workload.

## Power and memory

The NovaBoard X1 is equipped with 8 GB LPDDR4 memory that is soldered to the board and not upgradable [S3]. Its power profile is 3 W at idle, 7 W at typical load, and 15 W at maximum [S3]. The vendor datasheet's 15 W TDP [S1] is consistent with the 15 W full-load draw measured by EdgeBench [S2], and both align with the maximum figure in the power profile [S3]. The list price is $89 across both the vendor datasheet [S1] and the EdgeBench review [S2].

## Verdict

The NovaBoard X1 presents a low entry price of $89 for an edge NPU board [S1], and its 15 W maximum power draw keeps it suitable for thermally constrained deployments [S3]. The key open question is the true NPU throughput: the vendor's 6 TOPS claim [S1] conflicts with the independently measured 8 TOPS [S2], and the source pack does not reconcile them. Buyers should treat 6 TOPS as the conservative baseline and 8 TOPS as a benchmark-specific upper bound until an independent measurement under a standardized workload is published. The soldered, non-upgradable 8 GB LPDDR4 [S3] is a concrete limitation for users who need future memory headroom. The Helio Compute Module, rated at 12 TOPS, 16 GB LPDDR5, and 25 W TDP at $149, is a different board and should not be mixed into the NovaBoard X1's specifications [S4].