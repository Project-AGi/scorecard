## Overview

The NovaBoard X1 is an embedded board with an onboard NPU, 8 GB of LPDDR4 memory, and a 15 W TDP, priced at $89 list [S1]. The vendor datasheet and an independent review agree on the memory, power draw, and price, but they disagree on the NPU throughput — the single point of contention for this board [S2].

## NPU throughput

The vendor datasheet lists the NPU at 6 TOPS at INT8 precision [S1]. The EdgeBench independent review, however, measured the same board at 8 TOPS at INT8 and explicitly states this is higher than the vendor's stated 6 TOPS figure [S2]. These two sources conflict directly on NPU performance, so the true throughput is disputed rather than settled — the independent measurement is higher, but the vendor figure has not been independently confirmed.

## Power and memory

Power figures are consistent across sources: a 15 W TDP [S1], a 15 W full-load draw in the independent benchmark [S2], and a power profile of 3 W idle, 7 W typical load, and 15 W maximum [S3]. Memory is 8 GB LPDDR4 in every source [S1] [S2] [S3], and it is soldered rather than upgradable [S3].

## Verdict

The NovaBoard X1 is a low-cost ($89), low-power (15 W) edge board, but its headline NPU spec is unreliable: the vendor claims 6 TOPS while an independent test measured 8 TOPS, so neither figure can be trusted as authoritative without further testing [S1] [S2]. Two practical risks stand out: the 8 GB LPDDR4 memory is soldered and cannot be upgraded [S3], and buyers should not confuse this board with the Helio Compute Module, a separate product offering 12 TOPS, 16 GB LPDDR5, and a 25 W TDP at $149 [S4]. Recommended next step: obtain an independent NPU benchmark before purchasing, since the vendor's own throughput claim is directly contradicted by a third-party measurement.