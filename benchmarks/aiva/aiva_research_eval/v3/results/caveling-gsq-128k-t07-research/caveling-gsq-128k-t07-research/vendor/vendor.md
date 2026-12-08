## Options
- NovaBoard X1: NPU 6 TOPS per datasheet, 8 TOPS per independent review; 8 GB LPDDR4; 15 W max draw; $89; ships in 2 weeks; 1-year warranty; community support only, no phone support [S1][S4].
- Helio Compute Module: NPU 12 TOPS; 16 GB LPDDR5; 25 W max draw; $149; ships in 6 weeks, backordered; 3-year warranty with phone support; vendor provides a setup engineer for the first install [S2][S4].
- Atlas SBC Pro: NPU 10 TOPS; 8 GB LPDDR5; 20 W max draw; $119; ships in 1 week; 2-year warranty; sparse documentation, with several users reporting the setup guide is out of date [S3][S4].

## Comparison
All three boards run the same Linux image, and the TOPS figures are measured at INT8, so the NPU numbers are comparable [S4]. Power figures are all maximum draw, so they are also comparable [S4].

| Board | NPU TOPS | Memory | Max power | Price | Ship time | Warranty / support |
|---|---:|---|---:|---:|---|---|
| NovaBoard X1 | 6 (datasheet) / 8 (independent review) | 8 GB LPDDR4 | 15 W | $89 | 2 weeks | 1-year; community support only, no phone support [S1] |
| Helio Compute Module | 12 | 16 GB LPDDR5 | 25 W | $149 | 6 weeks, backordered | 3-year; phone support; first-install setup engineer [S2] |
| Atlas SBC Pro | 10 | 8 GB LPDDR5 | 20 W | $119 | 1 week | 2-year; sparse docs, setup guide reported out of date [S3] |

NovaBoard X1 disagrees with itself across sources: 6 TOPS on the datasheet versus 8 TOPS in the independent review [S1][S4]. Helio is the highest-TOPS and highest-memory option but the most expensive and slowest to ship [S2]. Atlas is the fastest to ship and mid-range in TOPS/price, but has the weakest documentation [S3]. NovaBoard is the cheapest and lowest-power option, but is the weakest/most uncertain in NPU performance and has the thinnest support [S1].

## Trade-offs
- Performance vs cost: NovaBoard wins on price ($89) and power (15 W) but trails Atlas/Helio on TOPS, and even its own TOPS figure is unresolved (6 vs 8) [S1][S3][S2]. Helio wins on TOPS and memory (12 TOPS, 16 GB) but costs $149 and ships in 6 weeks [S2]. Atlas is the middle path: 10 TOPS at $119 in 1 week [S3].
- Support vs documentation: Helio has the strongest support story (3-year warranty, phone support, first-install setup engineer) [S2]. NovaBoard has only community support and no phone support [S1]. Atlas has no phone-support note and sparse, out-of-date documentation [S3].
- Memory vs power: NovaBoard and Atlas both use 8 GB, but NovaBoard uses LPDDR4 while Atlas uses LPDDR5; Helio uses 16 GB LPDDR5 [S1][S2][S3]. Helio draws 25 W versus Atlas 20 W and NovaBoard 15 W [S1][S2][S3].
- Delivery risk: Atlas ships in 1 week, NovaBoard in 2 weeks, Helio in 6 weeks and is backordered [S1][S2][S3].

## Recommendation
Choose Atlas SBC Pro for most deployments: it is the fastest to ship (1 week), mid-range in NPU performance (10 TOPS), faster than Helio to receive, and $30 cheaper than Helio, with a 2-year warranty [S3][S2]. Its main risk is sparse/out-of-date documentation, so validate the setup guide before production use [S3]. Choose Helio Compute Module if support and longevity matter more than speed/cost: 12 TOPS, 16 GB LPDDR5, 3-year warranty, phone support, and first-install setup engineer, accepting the $149 price and 6-week backorder [S2]. Choose NovaBoard X1 only if budget and power are primary and NPU performance is not critical: $89 and 15 W, but the TOPS figure is unresolved (6 datasheet vs 8 independent review) and support is community-only with no phone support [S1].