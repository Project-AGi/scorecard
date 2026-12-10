## Overview

The NovaBoard X1 is a single-board computer featuring an onboard NPU. According to the vendor datasheet, the board is equipped with 8 GB of LPDDR4 memory, has a thermal design power (TDP) of 15 W, and carries a list price of $89 [S1]. An independent review by EdgeBench confirms the same memory configuration and list price [S2] [S3]. It is important to distinguish the NovaBoard X1 from the Helio Compute Module, a separate board with a 12 TOPS NPU, 16 GB LPDDR5 memory, 25 W TDP, and a $149 price point; the specifications of the Helio module should not be attributed to the NovaBoard X1 [S4].

## NPU throughput

There is a discrepancy between the vendor claim and the independent measurement for the NovaBoard X1's NPU performance at INT8 precision.

- **Vendor datasheet:** The NovaBoard X1 NPU is specified to deliver **6 TOPS** at INT8 precision [S1].
- **EdgeBench independent review:** The NPU was measured at **8 TOPS** at INT8, which is higher than the vendor's stated figure [S2].

Both sources agree on the precision standard (INT8) and the board identity, but they report different throughput numbers. The EdgeBench result exceeds the vendor specification by 2 TOPS. Possible explanations for this divergence are not detailed in the source pack, but the discrepancy should be noted when evaluating the board's compute capability.

## Power and memory

The NovaBoard X1 ships with **8 GB of soldered LPDDR4 memory**, which is not upgradable [S1] [S3]. All three relevant sources ([S1], [S2], [S3]) are consistent on the memory configuration.

Power figures show partial agreement:

- The vendor datasheet states a **15 W TDP** [S1].
- EdgeBench measured a **full-load power draw of 15 W**, consistent with the vendor TDP [S2].
- The power profile document breaks down consumption further: **3 W at idle, 7 W under typical load, and 15 W at maximum** [S3].

There is no conflict among the sources on the maximum power figure of 15 W. The detailed idle and typical-load figures from [S3] provide useful additional granularity not present in the other sources.

## Verdict

**Recommendation:** The NovaBoard X1 is a credible edge-compute board at its $89 price point, but buyers should be aware of the unresolved discrepancy in NPU throughput. The vendor claims 6 TOPS at INT8 [S1], while an independent benchmark measured 8 TOPS [S2]. Because the sources disagree, treat the vendor figure (6 TOPS) as the conservative floor and the measured figure (8 TOPS) as an optimistic upper bound until further independent testing reconciles the two.

**Risk list:**
1. **Throughput uncertainty:** The 2 TOPS gap between vendor and independent claims means workload sizing should use the lower figure to avoid over-estimating capability [S1] [S2].
2. **Non-upgradable memory:** The 8 GB LPDDR4 is soldered to the board, so any future need for more RAM cannot be met by upgrading [S3].
3. **Board confusion:** The Helio Compute Module's higher specifications (12 TOPS, 16 GB LPDDR5, 25 W, $149) should not be mistakenly applied to the NovaBoard X1 in procurement or design documents [S4].

**Open questions:**
- What benchmark methodology did EdgeBench use to arrive at 8 TOPS, and why does it exceed the vendor's INT8 figure? [S2]
- Under what workload conditions does the NPU reach the 15 W maximum, and is sustained operation at that level supported thermally? [S3]