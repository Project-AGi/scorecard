## Overview

The NovaBoard X1 is a single-board computer featuring an onboard Neural Processing Unit (NPU), 8 GB of LPDDR4 memory, and a 15 W thermal design power (TDP), with a list price of $89 [S1]. This brief examines the device's performance characteristics, focusing specifically on NPU throughput and power/memory specifications. It is important to distinguish the NovaBoard X1 from the Helio Compute Module, which is a separate board with different specifications (12 TOPS NPU, 16 GB LPDDR5, 25 W TDP, $149) and should not be conflated with the NovaBoard X1 [S4].

## NPU throughput

The vendor datasheet for the NovaBoard X1 states that the onboard NPU delivers 6 TOPS at INT8 precision [S1]. However, an independent review by EdgeBench measured the NPU at 8 TOPS at INT8 — a figure higher than the vendor's claimed specification [S2]. The two sources disagree on this key performance metric: the vendor claims 6 TOPS [S1], while EdgeBench's benchmark yielded 8 TOPS [S2]. This discrepancy may reflect differences in test methodology, sustained vs. peak throughput measurement, or thermal throttling conditions during independent testing. The gap of 2 TOPS (approximately 33% higher than the vendor figure) is notable and suggests the vendor may be quoting a conservative or sustained-workload figure rather than peak benchmark performance.

## Power and memory

Both the vendor datasheet and the EdgeBench review agree that full-load power draw is 15 W, consistent with the stated 15 W TDP [S1][S2]. The power profile further breaks down as follows: 3 W at idle, 7 W under typical load, and 15 W at maximum [S3]. Memory is 8 GB LPDDR4, soldered directly to the board and not upgradable [S3][S1]. The Helio Compute Module uses LPDDR5 and offers 16 GB, but this is a different product and does not apply to the NovaBoard X1 [S4].

## Verdict

Based on the available evidence, the NovaBoard X1 offers a competitive price point at $89 with measurable NPU throughput that appears to exceed the vendor's own published figure. Key findings and recommendations:

1. **Throughput discrepancy**: The independent measurement of 8 TOPS [S2] vs. the vendor's 6 TOPS [S1] suggests the vendor datasheet may understate real-world performance. Buyers should treat the vendor figure as a floor rather than a ceiling, but should be aware that sustained throughput under their specific workload may differ from either number depending on thermal conditions.

2. **Memory limitation**: The 8 GB LPDDR4 is soldered and non-upgradable [S3]. Workloads requiring more than 8 GB cannot be addressed post-purchase — this is a hard constraint that should be evaluated against the intended application before deployment.

3. **Power envelope is well-characterized**: The three-tier power profile (3 W idle, 7 W typical, 15 W max) [S3] is consistent across sources and provides a reliable basis for thermal and power-budget planning.

4. **Open question**: No source explains why the independent benchmark exceeds the vendor figure. Users requiring guaranteed NPU throughput at or above 6 TOPS should consider whether the vendor's conservative figure reflects throttling under extended workloads — a risk not addressed in the available documentation.