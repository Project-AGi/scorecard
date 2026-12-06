## Options

The candidate edge compute boards are the NovaBoard X1, the Helio Compute Module, and the Atlas SBC Pro. The NovaBoard X1 lists an NPU performance of 6 TOPS per its official datasheet, but an independent review claims 8 TOPS [S1]. The Helio Compute Module specifies 12 TOPS with 16 GB LPDDR5 [S2]. The Atlas SBC Pro is specified with 10 TOPS and 8 GB LPDDR5 [S3].

## Comparison

All three boards operate on the same Linux image, meaning the software environment is consistent across them [S4]. The TOPS figures for the Helio, Atlas, and NovaBoard are comparable because they are all measured at INT8 [S4]. Maximum power draw ranges from 15 W for the NovaBoard to 25 W for the Helio [S1][S2].

## Trade-offs

Support models vary significantly; the NovaBoard provides community support only, excluding phone access [S1], while the Helio includes phone support and a dedicated setup engineer for the first install [S2]. Delivery times also differ, with the Atlas shipping in 1 week, the NovaBoard in 2 weeks, and the Helio currently backordered for 6 weeks [S1][S2][S3]. Furthermore, documentation for the Atlas is reported by several users to be sparse and out of date [S3].

## Recommendation

If immediate deployment is the priority, the Atlas SBC Pro is recommended despite the documentation issues [S3]. If long-term support and higher compute power are required over speed, the Helio Compute Module is the suggested option [S2].