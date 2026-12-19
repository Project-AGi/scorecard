## Overview

The NovaBoard X1 is presented in the source pack as a board with an onboard NPU, 8 GB LPDDR4 memory, and a 15 W maximum power figure [S1][S3]. Its list price is given as $89 [S1], and the same price is reported independently as $89 [S2].

The main conflict in the pack is NPU throughput: the vendor datasheet and the independent review do not agree on the INT8 figure [S1][S2]. Power and memory figures are more consistent across sources, although the memory is described as soldered and not upgradable [S3].

The Helio Compute Module is a different board, not the NovaBoard X1, and its specifications should not be used for the X1 [S4].

## NPU throughput

There is a direct disagreement on NPU throughput at INT8 precision:

- The NovaBoard X1 vendor datasheet states 6 TOPS at INT8 precision [S1].
- EdgeBench's independent review measured 8 TOPS at INT8 and states this is higher than the vendor datasheet figure of 6 TOPS [S2].

Both values should be treated as unresolved claims for the NovaBoard X1 until the discrepancy is explained: the lower, vendor-stated figure is 6 TOPS [S1], and the higher, independently measured figure is 8 TOPS [S2].

The Helio Compute Module, a different board, is listed separately at 12 TOPS [S4]. That 12 TOPS figure belongs to the Helio Compute Module, not to the NovaBoard X1 [S4].

## Power and memory

Power figures for the NovaBoard X1 are consistent on the maximum:

- The vendor datasheet gives a 15 W TDP [S1].
- EdgeBench reports full-load power draw of 15 W [S2].
- The NovaBoard X1 power profile gives idle 3 W, typical load 7 W, and maximum 15 W [S3].

Memory is also consistent across sources on capacity and type:

- The vendor datasheet specifies 8 GB LPDDR4 [S1].
- The power profile specifies 8 GB LPDDR4 and states it is soldered, not upgradable [S3].

No source in the pack gives a different memory capacity or type for the NovaBoard X1. The Helio Compute Module's separate specification of 16 GB LPDDR5 [S4] does not apply to the NovaBoard X1 [S4].

## Verdict

**Recommendation: conditional — plan on the lower throughput figure and treat the higher figure as unconfirmed.**

Use 6 TOPS at INT8 as the conservative planning baseline from the vendor datasheet [S1], because EdgeBench's 8 TOPS measurement conflicts with that figure [S2] and the pack does not resolve why they differ. Do not present 8 TOPS as the established specification for the NovaBoard X1.

Power planning can use the agreed maximum of 15 W, supported by the 15 W TDP [S1], 15 W full-load measurement [S2], and 15 W maximum in the power profile [S3], with typical load at 7 W and idle at 3 W [S3].

Key risks and limitations grounded in the pack:

- **Throughput uncertainty:** 6 TOPS [S1] versus 8 TOPS [S2] leaves a 2 TOPS gap that affects performance expectations.
- **Fixed memory:** 8 GB LPDDR4 is soldered and not upgradable [S3], so memory cannot be increased after purchase.
- **Do not substitute Helio figures:** The Helio Compute Module's 12 TOPS, 16 GB LPDDR5, 25 W TDP, and $149 price [S4] are for a different board and do not describe the NovaBoard X1 [S4].

The NovaBoard X1 at $89 [S1][S2] is defensible on price, power, and memory consistency, but the NPU claim should be verified before relying on the 8 TOPS figure [S2].