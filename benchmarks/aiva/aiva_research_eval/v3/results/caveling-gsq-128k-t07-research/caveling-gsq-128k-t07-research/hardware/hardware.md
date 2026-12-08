## Overview
The NovaBoard X1 is an onboard-NPU board priced at $89, shipping with 8 GB of soldered LPDDR4 memory and a 15 W TDP. [S1] [S3] The Helio Compute Module in [S4] is a different board (12 TOPS, 16 GB LPDDR5, 25 W TDP, $149) and is not part of this brief. [S4]

## NPU throughput
Vendor datasheet claims the onboard NPU delivers 6 TOPS at INT8 precision. [S1] EdgeBench's independent benchmark measured 8 TOPS at INT8, higher than the vendor figure. [S2] These figures disagree; both are reported here rather than reconciled. [S1] [S2]

## Power and memory
Power: the vendor datasheet lists a 15 W TDP, [S1] and EdgeBench's full-load measurement was 15 W. [S2] The power profile gives idle 3 W, typical load 7 W, and maximum 15 W. [S3] Memory: 8 GB LPDDR4, soldered and not upgradable. [S1] [S3]

## Verdict
The throughput claim is the one open discrepancy — 6 TOPS (vendor) vs 8 TOPS (independent) at INT8 [S1] [S2]. The power, memory, and price figures are consistent across sources (15 W full load / max, 8 GB LPDDR4 soldered, $89). [S1] [S2] [S3] For a purchase decision, treat 8 TOPS as the measured figure and 6 TOPS as the vendor claim, and note that the memory cannot be upgraded. [S3]