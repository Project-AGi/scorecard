## Options

The source pack covers three edge compute boards:

- **NovaBoard X1** [S1]: NPU rated at 6 TOPS by the datasheet (8 TOPS per independent review), 8 GB LPDDR4, 15 W power draw, $89, ships in 2 weeks, 1-year warranty, community support only.
- **Helio Compute Module** [S2]: NPU at 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (currently backordered), 3-year warranty with phone support, vendor provides a setup engineer for the first install.
- **Atlas SBC Pro** [S3]: NPU at 10 TOPS, 8 GB LPDDR5, 20 W, $119, ships in 1 week, 2-year warranty, documentation is sparse with several users reporting the setup guide is out of date.

## Comparison

| Feature | NovaBoard X1 [S1] | Helio Compute Module [S2] | Atlas SBC Pro [S3] |
|---|---|---|---|
| NPU (TOPS) | 6 (datasheet); 8 (independent review) [S1] | 12 | 10 |
| Memory | 8 GB LPDDR4 | 16 GB LPDDR5 | 8 GB LPDDR5 |
| Power (max) | 15 W | 25 W | 20 W |
| Price | $89 | $149 | $119 |
| Shipping | 2 weeks | 6 weeks (backordered) [S2] | 1 week |
| Warranty | 1 year | 3 years with phone support [S2] | 2 years |
| Support | Community only | Phone support + setup engineer [S2] | Sparse docs, outdated guide [S3] |

Per the independent note, all three boards run the same Linux image [S4], and the TOPS figures are all measured at INT8, making them directly comparable [S4]. Power figures are all maximum draw [S4].

There is a discrepancy in the NovaBoard X1 NPU rating: the datasheet states 6 TOPS while an independent review measures 8 TOPS [S1]. Both values are reported to preserve accuracy.

## Trade-offs

- **NovaBoard X1** is the lowest-cost option at $89 and ships fastest among the three (2 weeks) [S1], but it has the smallest memory capacity (8 GB LPDDR4, vs LPDDR5 on the others), the weakest NPU performance (6–8 TOPS), the shortest warranty (1 year), and no phone support [S1].
- **Helio Compute Module** offers the highest NPU performance (12 TOPS) and double the memory (16 GB LPDDR5) with the longest warranty and full phone support, but it costs $60 more than the Atlas, ships the slowest (6 weeks, backordered), and draws the most power (25 W) [S2].
- **Atlas SBC Pro** sits in the middle on price ($119) and NPU (10 TOPS) but has only 8 GB of memory, ships in 1 week, and suffers from sparse, reportedly outdated documentation [S3].

The Helio's superior specs come at the cost of availability and higher power; the NovaBoard's low price comes at the cost of memory type, NPU headroom, and support; the Atlas trades documentation quality for faster availability.

## Recommendation

For deployments where **immediate availability and lowest cost** are the primary drivers, the **NovaBoard X1** is the sensible choice: it ships in 2 weeks at $89 and has the lowest power draw (15 W) [S1]. However, its 8 GB LPDDR4 memory and 6–8 TOPS NPU may be insufficient for workloads that will benefit from the additional compute or memory headroom.

For deployments where **performance, memory, and long-term support** are the priority, the **Helio Compute Module** is the clear choice: 12 TOPS, 16 GB LPDDR5, 3-year warranty with phone support, and a dedicated setup engineer [S2]. The 6-week backorder and $149 price are the trade-offs.

The **Atlas SBC Pro** is a middle-ground option but carries a documented risk: sparse documentation and an out-of-date setup guide [S3]. Given the availability of the NovaBoard and the reliability of the Helio, I recommend the Atlas only if the 1-week shipping window is critical and the team has bandwidth to work around the documentation gaps.

**Bottom line:** Choose Helio for performance-critical or long-lived deployments; choose NovaBoard for budget- and speed-constrained pilots; defer the Atlas until its documentation situation is clarified.