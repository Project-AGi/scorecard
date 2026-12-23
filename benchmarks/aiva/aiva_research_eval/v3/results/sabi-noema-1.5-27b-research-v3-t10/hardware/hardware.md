## Overview

The NovaBoard X1 is an edge-computing board with an onboard NPU, listed at $89 [S1]. An independent review by EdgeBench also confirms the $89 list price [S2]. The primary concern in this brief is a direct discrepancy in NPU throughput figures between the vendor datasheet and the independent benchmark, while power and memory specifications remain consistent across all NovaBoard X1 sources. A separate product, the Helio Compute Module [S4], has markedly different specifications (12 TOPS, 16 GB LPDDR5, 25 W TDP, $149) and must not be conflated with the NovaBoard X1 in any analysis.

## NPU throughput

The two primary sources disagree on the NPU's INT8 throughput. The NovaBoard X1 vendor datasheet states the onboard NPU delivers **6 TOPS at INT8** [S1]. The EdgeBench independent review, however, measured **8 TOPS at INT8** in its own benchmark and explicitly notes this figure is higher than the vendor datasheet's 6 TOPS [S2]. Both values therefore stand; the 2 TOPS gap (approximately 33 % above the vendor claim) is unexplained in the source pack. No third source addresses the discrepancy, so the report does not resolve which figure is authoritative.

No throughput data from the Helio Compute Module [S4] is applicable here, as it is a different board with a 12 TOPS NPU.

## Power and memory

Power consumption for the NovaBoard X1 is consistent across sources. The vendor datasheet lists a **15 W TDP** [S1], and the EdgeBench review confirms a full-load draw of **15 W** [S2]. The dedicated power-profile document breaks the figure down as **3 W idle, 7 W typical load, and 15 W maximum** [S3]. All three sources agree on the 15 W ceiling.

Memory is **8 GB LPDDR4** on the NovaBoard X1 [S1]. The power-profile document adds that this memory is **soldered and not upgradable** [S3]. The Helio Compute Module's 16 GB LPDDR5 [S4] must not be attributed to the NovaBoard X1.

## Verdict

The NovaBoard X1 is a compact, low-cost ($89) edge board with a 15 W power envelope and 8 GB of soldered LPDDR4 [S1][S3]. However, the **unresolved 6 vs. 8 TOPS throughput conflict** [S1][S2] is the single greatest risk for anyone sizing workloads against this board: if the true figure is 6 TOPS, a workload budgeted for 8 TOPS will miss its target; if it is truly 8 TOPS, the vendor datasheet understates capability. The report flags both figures without privileging one.

A concrete improvement for the vendor would be to publish the raw benchmark configuration (model, input shape, batch size, precision calibration method) used for the 6 TOPS claim, so that an independent lab can reproduce or refute the EdgeBench 8 TOPS result under identical conditions. Until that reconciliation occurs, engineering teams should design against the **lower** 6 TOPS figure as a conservative baseline and treat the 8 TOPS measurement as an unverified upper bound.

Open questions not answerable from this source pack: whether the soldered-memory limitation [S3] constrains the NPU's working set, and whether the 7 W typical load [S3] corresponds to a specific NPU utilisation level that would explain a throughput variance between the two measurements.