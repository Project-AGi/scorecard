## Overview

The NovaBoard X1 is an NPU board listed at $89 [S1][S2]. The vendor datasheet describes it with 8 GB LPDDR4 memory and a 15 W TDP [S1]. Independent testing also lists the price as $89 [S2].

The NovaBoard X1 should not be confused with the Helio Compute Module, which is a different board [S4]. The Helio has 12 TOPS, 16 GB LPDDR5, a 25 W TDP, and a $149 price [S4]; those specifications do not apply to the NovaBoard X1 [S4].

## NPU throughput

There is a disagreement between the sources about NPU throughput at INT8 precision.

- The vendor datasheet states that the onboard NPU delivers 6 TOPS at INT8 precision [S1].
- The EdgeBench independent review measured 8 TOPS at INT8 in its benchmark, which it describes as higher than the vendor datasheet figure of 6 TOPS [S2].

Both values are reported here: 6 TOPS according to [S1] and 8 TOPS according to [S2]. The source pack does not explain the difference, so the 8 TOPS result should be treated as a benchmark-specific measurement rather than replacing the 6 TOPS datasheet figure.

## Power and memory

Power figures are consistent at maximum load, but the sources give different levels of detail:

- The vendor datasheet lists a 15 W TDP [S1].
- EdgeBench measured full-load power draw of 15 W [S2].
- The NovaBoard X1 power profile lists idle at 3 W, typical load at 7 W, and maximum at 15 W [S3].

Memory is listed as 8 GB LPDDR4 in both the vendor datasheet [S1] and the power profile [S3]. The power profile states that the memory is soldered and not upgradable [S3].

## Verdict

Use 6 TOPS at INT8 as the conservative, datasheet-backed baseline for the NovaBoard X1 [S1], while noting that EdgeBench measured 8 TOPS at INT8 in its benchmark [S2]. A buyer who requires more than 6 TOPS should treat performance above 6 TOPS as unconfirmed by the vendor datasheet.

On power, the 15 W maximum is supported consistently by the 15 W TDP [S1], the 15 W full-load measurement [S2], and the 15 W maximum in the power profile [S3]. The lower idle and typical-load figures — 3 W and 7 W respectively [S3] — distinguish normal operation from maximum load.

The main limitation in the source pack is fixed memory: 8 GB LPDDR4 that is soldered and not upgradable [S3]. At the agreed $89 list price [S1][S2], the NovaBoard X1 is best judged as a 6 TOPS-class, 8 GB, 15 W-max board, with the 8 TOPS EdgeBench result as a higher benchmark observation, not as a guaranteed specification.