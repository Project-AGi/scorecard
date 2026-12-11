## Options

- **NovaBoard X1**: NPU 6 TOPS per datasheet, 8 TOPS per independent review [S1]. 8 GB LPDDR4, 15 W maximum draw, $89 [S1]. Ships in 2 weeks; 1-year warranty; community support only, no phone support [S1].
- **Helio Compute Module**: NPU 12 TOPS, 16 GB LPDDR5, 25 W maximum draw, $149 [S2]. Ships in 6 weeks and is backordered [S2]. 3-year warranty with phone support; vendor provides a setup engineer for the first install [S2].
- **Atlas SBC Pro**: NPU 10 TOPS, 8 GB LPDDR5, 20 W maximum draw, $119 [S3]. Ships in 1 week; 2-year warranty [S3]. Documentation is sparse, and several users report the setup guide is out of date [S3].
- All three boards run the same Linux image, and the NPU figures are comparable because they are measured at INT8: Helio 12 TOPS, Atlas 10 TOPS, NovaBoard 6 to 8 TOPS [S4]. Power figures are all maximum draw [S4].

## Comparison

| Factor | NovaBoard X1 | Helio Compute Module | Atlas SBC Pro |
|---|---:|---:|---:|
| NPU performance | 6 TOPS per datasheet / 8 TOPS per independent review [S1] | 12 TOPS [S2] | 10 TOPS [S3] |
| Memory | 8 GB LPDDR4 [S1] | 16 GB LPDDR5 [S2] | 8 GB LPDDR5 [S3] |
| Maximum power draw | 15 W [S1] | 25 W [S2] | 20 W [S3] |
| Price | $89 [S1] | $149 [S2] | $119 [S3] |
| Lead time | 2 weeks [S1] | 6 weeks, backordered [S2] | 1 week [S3] |
| Warranty / support | 1-year warranty, community support only, no phone support [S1] | 3-year warranty, phone support, setup engineer for first install [S2] | 2-year warranty; sparse documentation and reported outdated setup guide [S3] |

The TOPS numbers are directly comparable because all are INT8 measurements [S4]. The NovaBoard NPU figure is not a single agreed number: the datasheet says 6 TOPS, while the independent review says 8 TOPS [S1][S4].

## Trade-offs

- **NovaBoard X1** is the lowest cost and has the lowest maximum power draw, but it has the least memory, the shortest warranty, and only community support [S1]. Its NPU performance is also the lowest of the three, with a discrepancy between the 6 TOPS datasheet figure and the 8 TOPS independent review figure [S1][S4].
- **Helio Compute Module** offers the highest NPU performance, the most memory, the longest warranty, phone support, and a setup engineer for the first install [S2]. The trade-offs are higher price, higher maximum power draw, and a 6-week backordered lead time [S2].
- **Atlas SBC Pro** is the fastest to ship and has mid-range performance, LPDDR5 memory, and a 2-year warranty [S3]. The main trade-off is documentation quality: it is sparse, and users report the setup guide is out of date [S3].

## Recommendation

Choose **Helio Compute Module** if the 6-week lead time is acceptable, because it has the highest NPU performance, the most memory, the longest warranty, phone support, and a setup engineer for the first install [S2][S4]. If immediate availability is more important than maximum performance, choose **Atlas SBC Pro**, because it ships in 1 week and has a 2-year warranty, but budget extra time for setup because its documentation is sparse and the setup guide is reported to be out of date [S3]. **NovaBoard X1** is the best fit only for the lowest-budget, lowest-power case where 15 W draw, 8 GB LPDDR4, community support, and a 1-year warranty are acceptable [S1].