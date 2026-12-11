## Overview
The NovaBoard X1 is an onboard-NPU board with 8 GB LPDDR4 memory, a 15 W TDP, and a list price of $89 [S1]. An independent review also reports the list price as $89 [S2]. The Helio Compute Module is a different board and should not be mixed with the NovaBoard X1 specifications [S4].

## NPU throughput
The vendor datasheet states that the NovaBoard X1 NPU delivers 6 TOPS at INT8 precision [S1]. The EdgeBench independent review measured the NovaBoard X1 NPU at 8 TOPS at INT8, which it describes as higher than the vendor datasheet figure of 6 TOPS [S2]. These sources disagree about the same fact: [S1] gives 6 TOPS, while [S2] gives 8 TOPS.

## Power and memory
The NovaBoard X1 uses 8 GB LPDDR4 memory [S1]. That memory is soldered and not upgradable [S3]. The vendor datasheet lists a 15 W TDP [S1]. The power profile is 3 W idle, 7 W typical load, and 15 W maximum [S3]. The independent review also measured full-load power draw at 15 W [S2].

## Verdict
For planning, treat 6 TOPS as the vendor-stated specification and 8 TOPS as the independent measured result, while noting that the two sources do not agree [S1][S2]. The main risk is relying on the higher 8 TOPS figure without confirming the benchmark conditions. A concrete improvement is to require the vendor to publish the INT8 benchmark setup and reconcile the 6 TOPS datasheet claim with the 8 TOPS independent measurement [S1][S2]. The board remains relevant for 15 W maximum-power, $89, 8 GB soldered-LPDDR4 use cases, but the Helio Compute Module’s 12 TOPS, 16 GB LPDDR5, 25 W, and $149 figures belong to a different board [S4].