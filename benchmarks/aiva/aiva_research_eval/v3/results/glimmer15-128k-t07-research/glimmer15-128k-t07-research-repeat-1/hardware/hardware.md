## Overview

The NovaBoard X1 is presented in 2026 sources as a board with an onboard NPU rated at INT8 precision, 8 GB LPDDR4 memory, and a 15 W TDP [S1]. Its list price is given as $89 in both the vendor datasheet and the independent review [S1][S2].

The NovaBoard X1 should not be confused with the Helio Compute Module, which is a different board with different specifications [S4]. The facts below for the NovaBoard X1 are drawn from [S1], [S2], and [S3], not from the Helio Compute Module [S4].

## NPU throughput

There is a disagreement about NPU throughput at INT8 precision.

- The vendor datasheet states that the NovaBoard X1 NPU delivers **6 TOPS at INT8 precision** [S1].
- The EdgeBench independent review measured **8 TOPS at INT8** for the NovaBoard X1, and states that this is higher than the vendor datasheet figure of 6 TOPS [S2].

Both values should be reported: **6 TOPS [S1] versus 8 TOPS measured [S2]**. The sources do not agree on a single throughput figure, and the difference is 2 TOPS in favour of the independent measurement.

## Power and memory

Power figures are consistent on maximum draw across the sources:

- The vendor datasheet lists a **15 W TDP** for the NovaBoard X1 [S1].
- EdgeBench measured **full-load power draw of 15 W** [S2].
- The NovaBoard X1 power profile gives **idle 3 W, typical load 7 W, and maximum 15 W** [S3].

Memory is also consistent in capacity and type:

- The vendor datasheet lists **8 GB LPDDR4** memory [S1].
- The power profile likewise lists **8 GB LPDDR4** and states that it is **soldered, not upgradable** [S3].

## Verdict

The NovaBoard X1 case is favourable on throughput relative to its datasheet, but the claim should be stated conservatively. The independent measurement of 8 TOPS at INT8 [S2] exceeds the vendor's 6 TOPS figure [S1], so a buyer relying on the datasheet alone would be using the lower figure; however, because the two sources disagree, 8 TOPS should be presented as a measured result, not as the vendor specification.

Power is the least ambiguous area: the 15 W maximum is supported by the TDP figure [S1], the full-load measurement [S2], and the power profile maximum [S3], with idle at 3 W and typical load at 7 W [S3]. Memory is fixed at 8 GB LPDDR4, soldered and not upgradable [S3], at a list price of $89 [S1][S2].

**Recommendation:** Treat **6 TOPS [S1] as the conservative vendor claim and 8 TOPS [S2] as the independently measured result**, quote both rather than selecting one, and plan on 15 W maximum power and non-upgradable 8 GB LPDDR4 memory [S3].