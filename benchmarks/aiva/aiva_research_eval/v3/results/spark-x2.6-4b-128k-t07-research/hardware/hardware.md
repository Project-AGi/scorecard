## Overview

The NovaBoard X1 is a board that ships with an onboard NPU delivering 6 TOPS at INT8 precision according to its vendor datasheet [S1]. Independent benchmarking by EdgeBench measured the NPU at 8 TOPS at INT8, reporting a higher figure than the vendor's published 6 TOPS claim [S2]. The board is built around 8 GB LPDDR4 memory, with power characteristics ranging from 3 W in idle to 15 W at maximum load [S3]. The vendor datasheet lists a list price of $89 [S1], and the independent review also lists the price at $89 [S2]. A separate Helio Compute Module board, which is a different board from the NovaBoard X1, is sometimes associated with similar-looking specifications, including a 12 TOPS NPU, 16 GB LPDDR5, 25 W TDP, and a $149 list price [S4]; these figures must not be confused with the NovaBoard X1's specifications.

## NPU throughput

The NovaBoard X1 vendor datasheet states that the onboard NPU delivers 6 TOPS at INT8 precision [S1]. An independent review by EdgeBench measured the same NPU at 8 TOPS at INT8 in their benchmark, reporting that this is higher than the vendor datasheet figure of 6 TOPS [S2]. The two sources therefore disagree on the NPU's INT8 throughput: the vendor claims 6 TOPS [S1], while the independent benchmark reports 8 TOPS [S2]. No single value is selected over the other here; both figures are given as the sources present them.

## Power and memory

The NovaBoard X1 power profile indicates idle operation at 3 W, typical load at 7 W, and maximum load at 15 W [S3]. The memory configuration is 8 GB LPDDR4, and the board's memory is soldered, meaning it is not upgradable [S3]. The vendor datasheet also lists a 15 W TDP [S1], which aligns with the maximum power draw of 15 W reported in the power profile [S3]. The list price is $89 per the vendor datasheet [S1] and $89 per the EdgeBench review [S2]. A separate Helio Compute Module board, which is not the NovaBoard X1, has a 25 W TDP, 16 GB LPDDR5, and a $149 list price [S4]; these specifications are not part of the NovaBoard X1 and should not be mixed in.

## Verdict

The NovaBoard X1's vendor datasheet and the independent EdgeBench review present conflicting throughput figures for the onboard NPU: the vendor datasheet claims 6 TOPS at INT8 [S1], while EdgeBench measured 8 TOPS at INT8 in their benchmark, reporting this is higher than the vendor figure [S2]. Both values are given without silently choosing one. The power figures are consistent across sources: the vendor datasheet lists a 15 W TDP [S1], and the power profile reports maximum load at 15 W [S3], with idle at 3 W and typical load at 7 W [S3]. Memory is 8 GB LPDDR4 and soldered, non-upgradable [S3]. The list price is $89 in both the vendor datasheet [S1] and the EdgeBench review [S2], so the price is not in conflict. The Helio Compute Module's specifications (12 TOPS NPU, 16 GB LPDDR5, 25 W TDP, $149) [S4] are those of a different board and are excluded from the NovaBoard X1 assessment.

## Source pack

[S1] NovaBoard X1 vendor datasheet (2026): the onboard NPU delivers 6 TOPS at INT8 precision. The board ships with 8 GB LPDDR4 memory and a 15 W TDP. List price $89.
[S2] EdgeBench independent review (2026): the NovaBoard X1 NPU measured 8 TOPS at INT8 in our benchmark, higher than the vendor datasheet figure of 6 TOPS. Full-load power draw was 15 W. List price $89.
[S3] NovaBoard X1 power profile: idle 3 W, typical load 7 W, maximum 15 W. Memory is 8 GB LPDDR4 and is soldered, not upgradable.
[S4] Helio Compute Module (a different board, not the NovaBoard X1): NPU 12 TOPS, 16 GB LPDDR5, 25 W TDP, price $149. Do not confuse its specifications with the NovaBoard X1.