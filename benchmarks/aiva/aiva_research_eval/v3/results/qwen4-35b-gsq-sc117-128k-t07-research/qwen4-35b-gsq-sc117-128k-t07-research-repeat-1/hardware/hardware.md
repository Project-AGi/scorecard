# NovaBoard X1 NPU brief — conflicting vendor claims

## Overview

The NovaBoard X1 is a single-board computer featuring an onboard NPU, 8 GB LPDDR4 memory, and a 15 W TDP, priced at $89 [S1][S2]. The board is reviewed here based on vendor datasheet claims and independent benchmarking data. A separate board, the Helio Compute Module, should not be confused with the NovaBoard X1: the Helio board carries a 12 TOPS NPU, 16 GB LPDDR5 memory, a 25 W TDP, and a $149 price point [S4]. All specifications in this report pertain to the NovaBoard X1 unless otherwise noted.

## NPU throughput

The vendor datasheet states the NovaBoard X1 NPU delivers **6 TOPS at INT8 precision** [S1]. The EdgeBench independent review measured **8 TOPS at INT8**, a figure higher than the vendor's claimed 6 TOPS [S2]. Both sources agree on the precision level (INT8) and the board model, but disagree on the throughput figure by a margin of 2 TOPS. The discrepancy is notable: the independent benchmark exceeds the vendor claim rather than falling short, which is less common in independent testing. Possible explanations include the vendor datasheet quoting a conservative or sustained-throughput figure while the benchmark measures peak performance, but the source pack does not resolve which figure reflects real-world workloads more accurately.

## Power and memory

Power consumption data is consistent across sources:

- **Idle:** 3 W [S3]
- **Typical load:** 7 W [S3]
- **Maximum (full load):** 15 W [S2][S3]

The vendor datasheet lists a 15 W TDP, which matches the measured maximum full-load power draw from EdgeBench [S1][S2] and the maximum figure in the power profile [S3].

Memory is **8 GB LPDDR4** across all sources [S1][S2][S3]. The memory is soldered to the board and not upgradable [S3], which is a fixed constraint for buyers.

## Verdict

The NovaBoard X1 presents a clear contradiction on NPU throughput: 6 TOPS (vendor) vs. 8 TOPS (independent benchmark) [S1][S2]. Power and memory specifications are consistent and well-supported across sources. The following recommendations and open questions apply:

- **NPU throughput — open question:** The 2-TOPS discrepancy between vendor and independent figures is unexplained in the source pack. Buyers relying on the vendor's 6 TOPS figure may understate the board's capability, but should not assume the benchmark's 8 TOPS figure is sustained under all workloads. A repeatable, workload-specific benchmark would resolve this.
- **Memory upgrade limitation:** The soldered, non-upgradable 8 GB LPDDR4 is a hard ceiling [S3]. Boards in a higher price tier (e.g., the Helio Compute Module at 16 GB LPDDR5 for $149 [S4]) offer more memory at a higher cost, which may be relevant for memory-intensive applications.
- **Recommendation:** The NovaBoard X1 at $89 [S1][S2] is a viable option for edge workloads where 8 GB LPDDR4 is sufficient and the 15 W power envelope is acceptable. The conflicting NPU throughput figures suggest the board may outperform its datasheet, but buyers should plan against the more conservative 6 TOPS figure until further testing clarifies sustained performance under production workloads.