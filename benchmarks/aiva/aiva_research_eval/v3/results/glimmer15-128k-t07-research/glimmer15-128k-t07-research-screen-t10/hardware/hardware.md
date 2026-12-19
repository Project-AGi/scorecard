## Overview

The NovaBoard X1 is an NPU-equipped board listed at $89 [S1][S2]. Both the vendor datasheet and the independent review give the same list price [S1][S2]. Its reported configuration includes 8 GB LPDDR4 memory [S1][S3] and a 15 W power ceiling [S1][S2][S3].

The Helio Compute Module is a different board, not the NovaBoard X1, and its specifications should not be attributed to the NovaBoard X1 [S4].

## NPU throughput

The sources disagree about NPU throughput at INT8 precision:

- The vendor datasheet states 6 TOPS at INT8 precision [S1].
- EdgeBench measured 8 TOPS at INT8 in its benchmark, explicitly noting this is higher than the vendor datasheet figure of 6 TOPS [S2].

This is a direct conflict between [S1] and [S2]. The report does not resolve it by selecting one value: the claimed throughput is 6 TOPS according to the vendor [S1], while the independently measured value reported by EdgeBench is 8 TOPS [S2].

## Power and memory

Power figures are consistent across sources at the upper end, with additional detail in the power profile:

- The vendor datasheet lists a 15 W TDP [S1].
- EdgeBench measured 15 W full-load power draw [S2].
- The power profile lists maximum 15 W, typical load 7 W, and idle 3 W [S3].

Memory is likewise consistent:

- The board ships with 8 GB LPDDR4 memory [S1][S3].
- That memory is soldered, not upgradable [S3].

## Verdict

The NovaBoard X1 is best treated as a 6 TOPS INT8 board with a possible 8 TOPS upside, not as a confirmed 8 TOPS board: the guaranteed figure is the vendor's 6 TOPS [S1], while the higher 8 TOPS result is an independent benchmark measurement that still needs vendor explanation [S2]. Power and memory claims are more reliable because 15 W maximum/full-load, 8 GB LPDDR4, and the $89 price are corroborated across sources [S1][S2][S3].

Buyers who require the higher throughput should seek clarification from the vendor before relying on 8 TOPS [S1][S2]. Buyers who can work within 6 TOPS, 15 W maximum, and fixed 8 GB soldered LPDDR4 memory [S1][S3] have a coherent specification set; the soldered memory means the 8 GB capacity cannot be upgraded later [S3].