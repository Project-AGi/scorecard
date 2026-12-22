## Overview

The NovaBoard X1 is an embedded NPU development board sold at a list price of $89 [S1]. It features an onboard neural-processing unit, 8 GB of LPDDR4 memory, and a 15 W thermal design power envelope [S1]. The board has been independently benchmarked by EdgeBench [S2], and its detailed power-draw profile across operating states has been documented separately [S3]. These three sources together provide the specification, independent test, and thermal-characterisation data used in this brief. A fourth source in the pack describes the Helio Compute Module, a different board with distinct specifications; its data is explicitly excluded from this report [S4].

## NPU throughput

There is a **direct conflict** between the vendor and the independent reviewer on peak NPU throughput at INT8 precision. The NovaBoard X1 vendor datasheet states 6 TOPS [S1], whereas the EdgeBench independent review measured 8 TOPS under its own benchmark conditions [S2]. EdgeBench explicitly notes that its figure is higher than the vendor number [S2]. Both values are reported here without resolving the discrepancy; the 2 TOPS gap could reflect differences in benchmark methodology, sustained-versus-burst measurement windows, or firmware revisions, but the source pack does not specify the cause.

For reference, the Helio Compute Module (a separate, higher-tier board) lists 12 TOPS, but that figure applies to a different product and must not be attributed to the NovaBoard X1 [S4].

## Power and memory

**Power.** The vendor datasheet specifies a 15 W TDP for the board [S1]. The EdgeBench review independently confirmed a full-load draw of 15 W [S2]. The dedicated power-profile document breaks the consumption down by operating state: 3 W at idle, 7 W at typical load, and 15 W at maximum load [S3]. All three sources agree on the 15 W maximum, so the sustained power envelope is consistent.

**Memory.** The board is equipped with 8 GB of LPDDR4 [S1]. This memory is soldered to the PCB and is therefore not user-upgradable [S3]. No source in the pack mentions a different capacity or a different memory generation for the NovaBoard X1. (The 16 GB LPDDR5 figure belongs to the Helio Compute Module [S4] and is not applicable here.)

## Verdict

The NovaBoard X1 is a compact, low-cost NPU platform at $89 [S1] with a well-characterised power envelope that stays within 15 W even at full load [S3]. The 8 GB of soldered LPDDR4 [S3] is adequate for small-to-medium inference workloads but, because it cannot be expanded, it sets a hard ceiling on model size. The principal open risk for a buyer is the **unresolved 6 TOPS vs. 8 TOPS throughput discrepancy** between the vendor datasheet [S1] and the EdgeBench measurement [S2]; until NovaBoard publishes the benchmark conditions behind its 6 TOPS claim, procurement decisions should budget for the lower figure to avoid over-provisioning assumptions. A concrete improvement for the vendor would be to publish a reproducible INT8 benchmark script and the exact firmware version used, so that the 6 TOPS and 8 TOPS figures can be reconciled against a single, auditable test. Customers who need more than 8 GB of memory or higher peak throughput should look to a different product class (such as the Helio Compute Module [S4]) rather than expecting an upgrade path on this board.