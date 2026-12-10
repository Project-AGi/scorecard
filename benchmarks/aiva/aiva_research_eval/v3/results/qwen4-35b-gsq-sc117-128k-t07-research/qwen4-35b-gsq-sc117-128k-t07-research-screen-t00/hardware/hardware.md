# NovaBoard X1 NPU brief — conflicting vendor claims

## Overview

The NovaBoard X1 is a single-board computer featuring an onboard neural processing unit (NPU), 8 GB of LPDDR4 memory, and a maximum power draw of 15 W. It is listed at a price of $89 [S1][S2]. This brief summarizes the available data on the board's NPU throughput, power consumption, and memory configuration, and highlights a discrepancy between the vendor's published specifications and independent benchmark results.

## NPU throughput

The vendor datasheet states that the NovaBoard X1's NPU delivers **6 TOPS at INT8 precision** [S1]. However, an independent review conducted by EdgeBench measured **8 TOPS at INT8** under benchmark conditions, which is higher than the vendor's claimed figure [S2]. Both sources agree on the board's list price of $89 [S1][S2].

This discrepancy — 6 TOPS (vendor) versus 8 TOPS (independent benchmark) — is notable. The vendor may be quoting a conservative or sustained-throughput figure, while the independent measurement may reflect peak performance under controlled benchmark conditions. Without additional detail on test methodology from either source, the true operational throughput remains uncertain. Users should be aware that the vendor's own datasheet understates the NPU's benchmark-measured capability by approximately 33%.

## Power and memory

**Power:** The vendor datasheet lists a TDP of 15 W [S1], and the independent review confirms a full-load power draw of 15 W [S2]. A dedicated power profile document provides further granularity: idle consumption is 3 W, typical load is 7 W, and maximum draw is 15 W [S3]. All sources are consistent on the 15 W maximum figure.

**Memory:** The board ships with 8 GB of LPDDR4 memory [S1][S3]. This memory is soldered directly to the board and is not user-upgradable [S3]. Buyers who require more than 8 GB must select a higher-capacity variant at purchase time.

## Verdict

The NovaBoard X1 presents a modest but real conflict between vendor and independent claims on NPU throughput. The vendor's stated 6 TOPS at INT8 [S1] is contradicted by EdgeBench's measured 8 TOPS [S2]. Power and memory specifications are consistent across all sources.

**Recommendation:** Buyers should treat the vendor's 6 TOPS figure as a conservative floor and the 8 TOPS benchmark result as a realistic peak, but should not assume sustained 8 TOPS operation in production workloads without their own testing. The non-upgradable 8 GB LPDDR4 memory [S3] is a significant constraint for memory-intensive inference tasks and should be factored into any purchase decision.

**Open questions:**
- What benchmark workload did EdgeBench use to arrive at 8 TOPS, and does it reflect real-world inference scenarios?
- Does the vendor's 6 TOPS figure represent sustained throughput under thermal throttling, or a different precision or batch size?
- Is a higher-memory variant of the NovaBoard X1 available, given that the 8 GB LPDDR4 is soldered and fixed [S3]?