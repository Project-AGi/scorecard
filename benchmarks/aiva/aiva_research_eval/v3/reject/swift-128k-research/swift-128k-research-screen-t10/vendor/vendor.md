## Options

- **NovaBoard X1**: NPU listed as **6 TOPS in the datasheet** and **8 TOPS in an independent review** [S1][S4]. It has 8 GB LPDDR4, a 15 W maximum power draw, costs $89, ships in 2 weeks, and includes a 1-year warranty with community support only [S1].
- **Helio Compute Module**: NPU is 12 TOPS, with 16 GB LPDDR5, a 25 W maximum power draw, and a $149 price [S2][S4]. It ships in 6 weeks due to backorder, has a 3-year warranty with phone support, and includes a setup engineer for the first install [S2].
- **Atlas SBC Pro**: NPU is 10 TOPS, with 8 GB LPDDR5, a 20 W maximum power draw, and an $119 price [S3][S4]. It ships in 1 week and has a 2-year warranty, but documentation is sparse and several users report the setup guide is out of date [S3].

## Comparison

| Factor | NovaBoard X1 | Helio Compute Module | Atlas SBC Pro |
|---|---|---|---|
| NPU performance | 6 TOPS datasheet / 8 TOPS independent review [S1][S4] | 12 TOPS [S2] | 10 TOPS [S3] |
| Memory | 8 GB LPDDR4 [S1] | 16 GB LPDDR5 [S2] | 8 GB LPDDR5 [S3] |
| Power | 15 W maximum draw [S1][S4] | 25 W maximum draw [S2][S4] | 20 W maximum draw [S3][S4] |
| Price | $89 [S1] | $149 [S2] | $119 [S3] |
| Lead time | 2 weeks [S1] | 6 weeks, backordered [S2] | 1 week [S3] |
| Warranty | 1 year [S1] | 3 years [S2] | 2 years [S3] |
| Support | Community only, no phone support [S1] | Phone support and setup engineer for first install [S2] | No support details beyond sparse/outdated documentation reports [S3] |
| OS compatibility | Runs the same Linux image as the other boards [S4] | Runs the same Linux image as the other boards [S4] | Runs the same Linux image as the other boards [S4] |

The TOPS figures are comparable because the Helio 12 TOPS, Atlas 10 TOPS, and NovaBoard 6 to 8 TOPS figures are all measured at INT8 [S4].

## Trade-offs

- **NovaBoard X1** is the cheapest and has the lowest power draw, but it has the least memory, the weakest support, and the shortest warranty [S1]. Its NPU rating is also inconsistent: the datasheet says 6 TOPS while the independent review says 8 TOPS [S1][S4].
- **Helio Compute Module** offers the highest NPU performance, the most memory, the strongest warranty, and included setup help, but it costs the most, draws the most power, and has the longest lead time at 6 weeks [S2].
- **Atlas SBC Pro** is available fastest at 1 week and sits in the middle on price, power, and NPU performance, but its documentation is sparse and the setup guide may be out of date, which can increase setup risk [S3].
- All three boards run the same Linux image, so software compatibility is not a differentiator among them [S4].

## Recommendation

Recommend the **Helio Compute Module** if the project can absorb a 6-week lead time and the higher $149 cost. It provides the strongest combination of NPU performance, memory, warranty, and vendor support: 12 TOPS, 16 GB LPDDR5, a 3-year warranty, phone support, and a setup engineer for the first install [S2].

If immediate availability matters more than performance, choose the **Atlas SBC Pro** because it ships in 1 week, but expect to compensate for sparse and potentially outdated setup documentation [S3]. If budget and low power draw are the dominant constraints, choose the **NovaBoard X1**, accepting its 8 GB LPDDR4 memory, community-only support, 1-year warranty, and unresolved 6 versus 8 TOPS NPU discrepancy [S1][S4].