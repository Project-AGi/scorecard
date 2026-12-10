# NovaBoard X1 NPU brief — conflicting vendor claims

## Overview

The NovaBoard X1 is an embedded development board featuring an onboard neural processing unit (NPU), 8 GB LPDDR4 memory, and a listed list price of $89 [S1][S2]. This brief summarizes the NPU's throughput, power characteristics, and memory configuration, and highlights a discrepancy between the vendor's published specifications and independent benchmark results. A separate product — the Helio Compute Module — should not be conflated with this board; it carries a 12 TOPS NPU, 16 GB LPDDR5 memory, a 25 W TDP, and a $149 price point [S4].

## NPU throughput

The vendor datasheet states that the NovaBoard X1 NPU delivers **6 TOPS at INT8 precision** [S1]. However, an independent review published by EdgeBench measured **8 TOPS at INT8** under benchmark conditions, noting that this result exceeded the vendor's published figure [S2]. Both sources agree on the precision level (INT8) and on the board identity (NovaBoard X1), so the discrepancy is specifically in the measured or rated throughput value. The gap of 2 TOPS (roughly 33 % above the spec) may reflect burst performance under sustained benchmark loads or a more favourable test harness; the source pack does not resolve which figure represents steady-state operation.

## Power and memory

**Power.** The vendor datasheet lists a 15 W TDP [S1]. The EdgeBench review independently measured a full-load power draw of 15 W, consistent with the vendor figure [S2]. A dedicated power-profile document [S3] breaks this down further: idle consumption is 3 W, typical operating load is 7 W, and maximum draw is 15 W. All three power sources therefore agree that 15 W is the peak figure.

**Memory.** Every source that addresses the NovaBoard X1 confirms **8 GB LPDDR4** memory [S1][S2][S3]. The power-profile document additionally notes that the memory is soldered to the board and is not user-upgradable [S3]. No source in this pack contradicts the capacity or type for this board.

## Verdict

The NovaBoard X1 presents one genuine conflict and one area of agreement:

- **Conflict:** Vendor-published NPU throughput (6 TOPS) versus independent benchmark measurement (8 TOPS) at INT8 [S1][S2]. Buyers should treat the vendor figure as a conservative floor and the benchmark figure as an optimistic ceiling; neither can be declared authoritative from the available evidence.
- **Agreement:** Peak power consumption (15 W) and memory configuration (8 GB LPDDR4, soldered) are consistently reported across all relevant sources [S1][S2][S3].

**Recommendation.** Before committing to the NovaBoard X1 in a production design, run the target inference workload on a sample unit to determine whether the 6 TOPS or 8 TOPS figure applies under the actual thermal and scheduling conditions of the deployment. The 15 W peak power and non-upgradable memory are well-substantiated constraints and should be treated as hard requirements in system design.