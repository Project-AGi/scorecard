## Overview

The NovaBoard X1 is an edge-computing board featuring an onboard NPU, 8 GB LPDDR4 memory, and a 15 W maximum power draw, priced at $89 [S1][S2]. This report addresses conflicting vendor and independent measurements of the NPU's throughput at INT8 precision. All specifications discussed here pertain exclusively to the NovaBoard X1; the Helio Compute Module (12 TOPS, 16 GB LPDDR5, 25 W TDP, $149) is a different board and its figures are not mixed into this analysis [S4].

## NPU throughput

A clear discrepancy exists between the vendor claim and the independent measurement:

- **Vendor datasheet (NovaBoard, 2026):** 6 TOPS at INT8 precision [S1].
- **Independent benchmark (EdgeBench, 2026):** 8 TOPS at INT8 precision [S2].

The EdgeBench review explicitly notes that the measured value exceeds the datasheet figure by 2 TOPS (a 33 % uplift) [S2]. Both sources agree on the board's list price of $89 [S1][S2], indicating they reference the same product. The cause of the divergence is not explained in the source pack; possible explanations include vendor conservative rating, differences in benchmark workloads, or thermal throttling conditions during independent testing. No further data is available to resolve which figure represents sustained real-world performance.

## Power and memory

Power and memory specifications are consistent across sources:

| Parameter | Value | Source(s) |
|-----------|-------|-----------|
| Idle power | 3 W | [S3] |
| Typical load power | 7 W | [S3] |
| Maximum power draw | 15 W | [S1][S2][S3] |
| Memory type | LPDDR4 | [S1][S3] |
| Memory capacity | 8 GB | [S1][S3] |
| Memory upgradeability | Soldered; not upgradable | [S3] |

The 15 W TDP stated by the vendor [S1] matches both the independent full-load measurement [S2] and the maximum value in the power profile document [S3]. No contradictions exist on these parameters.

## Verdict

**Recommendation:** Treat the vendor-claimed 6 TOPS as the conservative guaranteed floor and the 8 TOPS as an upper-bound best-case measurement. Buyers should plan for 6 TOPS in worst-case thermal or sustained-load scenarios and consider 8 TOPS achievable under favorable conditions.

**Key risks and open questions:**

1. **Throughput uncertainty (±33 %):** Without a published test methodology from NovaBoard, the gap between 6 and 8 TOPS cannot be fully explained. A follow-up request to the vendor for their INT8 benchmark suite and test conditions would resolve this.
2. **Non-upgradable memory:** The soldered 8 GB LPDDR4 [S3] caps future workload scaling; buyers with anticipated memory growth should evaluate higher-capacity boards (e.g., the Helio Compute Module at 16 GB LPDDR5, though at a higher cost and power envelope [S4]).
3. **Concrete improvement — request validation data:** Buyers should ask the vendor to publish the benchmark workload, temperature at test, and whether the 6 TOPS figure includes throttling overhead. This would clarify whether the independent 8 TOPS result reflects burst performance or a true sustained rating.