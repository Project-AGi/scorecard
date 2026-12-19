## Overview

The NovaBoard X1 is presented in the source pack as a board with an onboard NPU, 8 GB LPDDR4 memory, a 15 W maximum power figure, and a list price of $89 [S1]. EdgeBench independently lists the same list price of $89 for the NovaBoard X1 [S2].

The Helio Compute Module is a different board, not the NovaBoard X1 [S4]. Its specifications should not be attributed to the NovaBoard X1 [S4].

## NPU throughput

The sources disagree about NovaBoard X1 NPU throughput at INT8 precision.

- The vendor datasheet states 6 TOPS at INT8 [S1].
- EdgeBench measured 8 TOPS at INT8 in its benchmark, which it describes as higher than the vendor datasheet figure of 6 TOPS [S2].

Both figures refer to INT8 precision [S1][S2], but they are not the same value: 6 TOPS in [S1] versus 8 TOPS in [S2]. The report does not resolve this conflict by selecting one value as definitive; the vendor claim and the independent benchmark measurement should be treated as separate claims.

## Power and memory

Power figures for the NovaBoard X1 are consistent on maximum load across the sources:

- The vendor datasheet lists a 15 W TDP [S1].
- EdgeBench measured a full-load power draw of 15 W [S2].
- The power profile lists idle at 3 W, typical load at 7 W, and maximum at 15 W [S3].

Memory is also consistently listed as 8 GB LPDDR4 [S1][S3]. The power profile additionally states that this memory is soldered and not upgradable [S3].

## Verdict

The NovaBoard X1 has consistent reported figures for list price ($89 [S1][S2]), maximum power (15 W [S1][S2][S3]), and memory capacity and type (8 GB LPDDR4 [S1][S3]), but its NPU throughput is disputed: 6 TOPS at INT8 according to the vendor [S1] versus 8 TOPS at INT8 measured by EdgeBench [S2].

For a buyer or evaluator, the safer baseline to plan around is the vendor-stated 6 TOPS, with the 8 TOPS figure treated as a benchmark-specific independent result rather than a guaranteed datasheet specification [S1][S2]. The main risks from the source pack are throughput uncertainty and fixed memory: the 8 GB LPDDR4 is soldered and not upgradable [S3], so memory cannot be expanded later.