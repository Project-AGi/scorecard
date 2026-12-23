## Overview

The NovaBoard X1 is an edge-computing board built around an onboard NPU, 8 GB of LPDDR4 memory, and a 15 W thermal design power [S1]. Its list price is $89 [S1]. An independent EdgeBench review of 2026 confirmed both the price and the full-load power draw, measuring 15 W at maximum load [S2]. A separate product, the Helio Compute Module, is described in [S4]; it is a different board with different specifications and is not the subject of this brief.

## NPU throughput

A direct conflict exists between the two primary sources on NPU performance. The vendor datasheet states that the onboard NPU delivers **6 TOPS** at INT8 precision [S1]. In contrast, the EdgeBench independent benchmark measured **8 TOPS** at INT8 and explicitly noted that this figure is higher than the vendor's 6 TOPS claim [S2]. Both values refer to INT8 precision on the same NovaBoard X1 board. The 2 TOPS gap (roughly 33 %) is unexplained in the source pack: no measurement-methodology details are provided to determine which figure is accurate, so both values must be carried forward as an open discrepancy.

## Power and memory

Power consumption follows a three-tier profile: **3 W** at idle, **7 W** at typical load, and **15 W** at maximum load [S3]. The 15 W ceiling matches the TDP stated in the vendor datasheet [S1] and the full-load draw recorded by EdgeBench [S2], so the three sources are consistent on peak power.

Memory is **8 GB LPDDR4** and is soldered directly to the board, making it non-upgradable [S3]. This specification is corroborated by the vendor datasheet, which also lists 8 GB LPDDR4 [S1]. No source in the pack describes a removable or expandable memory configuration for this board.

## Verdict

The NovaBoard X1 is a low-cost edge board whose headline feature—an NPU rated at either 6 or 8 TOPS (see the unresolved conflict above)—is constrained by two practical limitations evident in the source pack. First, the soldered 8 GB LPDDR4 [S3] caps the model sizes and batch sizes a developer can run locally, with no upgrade path. Second, the 2 TOPS discrepancy between the vendor figure [S1] and the independent measurement [S2] makes workload planning uncertain; a system architect should treat **6 TOPS as the conservative floor** and **8 TOPS as the optimistic ceiling** until a third-party trace is published.

At $89 [S2], the board is competitively priced for prototyping, but buyers must not conflate its specifications with those of the Helio Compute Module (12 TOPS, 16 GB LPDDR5, 25 W, $149) listed in [S4], which is an entirely different product. For teams that need guaranteed throughput for production edge inference, the non-upgradable memory ceiling and the unverified NPU figure are material risks that should be validated on-bench before a design commitment is made.