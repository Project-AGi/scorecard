## Overview
The NovaBoard X1 is a compact edge device equipped with an onboard NPU capable of delivering up to 6 TOPS at INT8 precision. The board includes 8 GB of soldered LPDDR4 memory and operates at a maximum thermal design power (TDP) of 15 W.

## NPU throughput
The NovaBoard X1 vendor datasheet specifies a peak NPU throughput of 6 TOPS at INT8 precision. However, the independent EdgeBench review measured the NPU at 8 TOPS under the same INT8 precision, indicating a potential discrepancy between the vendor's claimed specification and the actual performance. Both sources agree that the board's memory is 8 GB LPDDR4 and is soldered.

## Power and memory
The board draws 3 W in idle state, 7 W under typical load, and up to 15 W at maximum load. Memory capacity is fixed at 8 GB LPDDR4, which is not upgradable.

## Verdict
The NovaBoard X1 offers a competitive balance of performance (8 TOPS NPU), memory (8 GB), and power efficiency. However, the NPU throughput discrepancy between the vendor datasheet and the EdgeBench review suggests further validation may be needed. For edge applications requiring higher NPU performance, the Helio Compute Module (12 TOPS) presents a stronger alternative despite its higher price and power consumption.