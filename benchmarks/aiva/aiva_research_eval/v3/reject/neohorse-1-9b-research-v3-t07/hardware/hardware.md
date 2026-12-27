# NovaBoard X1 NPU Brief

## Overview

The NovaBoard X1 is a compact edge compute board that ships with 8 GB of LPDDR4 memory and carries a list price of $89 [S1]. It is designed around an onboard NPU, with a stated thermal design power (TDP) of 15 W [S1]. The memory is soldered to the board and is not upgradable [S3].

## NPU throughput

The vendor datasheet claims the onboard NPU delivers 6 TOPS at INT8 precision [S1]. An independent review by EdgeBench measured the same NPU at 8 TOPS at INT8, which is higher than the vendor's stated figure [S2]. The two sources therefore disagree on the peak NPU throughput: 6 TOPS per the vendor vs. 8 TOPS per independent testing.

## Power and memory

Power draw across the board is consistent across sources. The TDP is rated at 15 W [S1], and the EdgeBench review confirms 15 W at full load [S2]. A detailed power profile indicates idle draw of 3 W, typical load of 7 W, and a maximum of 15 W [S3]. Memory is 8 GB LPDDR4 and is soldered rather than upgradable [S1][S3].

## Verdict

The NovaBoard X1 is a low-power edge board whose NPU throughput is overstated by the vendor datasheet: independent testing shows 8 TOPS at INT8, exceeding the claimed 6 TOPS [S2]. Power behavior is well-behaved, with a 3–15 W range that matches the 15 W TDP rating [S3]. The board's primary limitation is its fixed 8 GB of soldered LPDDR4 memory, which cannot be upgraded [S3]. Compared to the Helio Compute Module, the NovaBoard X1 is positioned as a lower-cost option at $89 versus $149, though it also offers less memory (8 GB LPDDR4 vs. 16 GB LPDDR5) and a lower TDP (15 W vs. 25 W) [S4].

Recommendation: Use the NovaBoard X1 for INT8 inference workloads where the extra 2 TOPS measured by EdgeBench may provide a meaningful performance margin over the vendor claim, but do not rely on the datasheet's 6 TOPS figure for capacity planning. The non-upgradable memory should be factored into long-term deployment decisions, and the Helio Compute Module should be considered only if 16 GB of LPDDR5 and higher sustained power headroom are required [S4].