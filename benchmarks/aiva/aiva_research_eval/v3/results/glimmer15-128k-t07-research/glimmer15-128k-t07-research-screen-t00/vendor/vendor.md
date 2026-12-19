## Options

**NovaBoard X1** [S1]
- NPU: 6 TOPS per datasheet, 8 TOPS per independent review [S1]
- Memory: 8 GB LPDDR4 [S1]
- Power: 15 W maximum draw [S1][S4]
- Price: $89 [S1]
- Lead time: Ships in 2 weeks [S1]
- Warranty and support: 1-year warranty; community support only, no phone support [S1]

**Helio Compute Module** [S2]
- NPU: 12 TOPS [S2]
- Memory: 16 GB LPDDR5 [S2]
- Power: 25 W maximum draw [S2][S4]
- Price: $149 [S2]
- Lead time: Ships in 6 weeks (backordered) [S2]
- Warranty and support: 3-year warranty with phone support; vendor provides a setup engineer for the first install [S2]

**Atlas SBC Pro** [S3]
- NPU: 10 TOPS [S3]
- Memory: 8 GB LPDDR5 [S3]
- Power: 20 W maximum draw [S3][S4]
- Price: $119 [S3]
- Lead time: Ships in 1 week [S3]
- Warranty and support: 2-year warranty; documentation is sparse and several users report the setup guide is out of date [S3]

## Comparison

|  | NovaBoard X1 | Helio Compute Module | Atlas SBC Pro |
|---|---|---|---|
| NPU (INT8) | 6–8 TOPS — see discrepancy note below | 12 TOPS [S2] | 10 TOPS [S3] |
| Memory | 8 GB LPDDR4 [S1] | 16 GB LPDDR5 [S2] | 8 GB LPDDR5 [S3] |
| Power (max) | 15 W [S1] | 25 W [S2] | 20 W [S3] |
| Price | $89 [S1] | $149 [S2] | $119 [S3] |
| Ship time | 2 weeks [S1] | 6 weeks, backordered [S2] | 1 week [S3] |
| Warranty | 1 year [S1] | 3 years [S2] | 2 years [S3] |

All three boards run the same Linux image [S4]. The TOPS figures for Helio (12), Atlas (10), and NovaBoard (6 to 8) are all measured at INT8, so the TOPS numbers are comparable [S4]. Power figures are all maximum draw [S4].

**Discrepancy on NovaBoard TOPS:** Sources do not agree on a single NovaBoard figure. [S1] reports 6 TOPS per datasheet and 8 TOPS per independent review, while [S4] gives a range of 6 to 8 TOPS. This report therefore uses the 6–8 TOPS range rather than selecting one value.

On headline specifications, Helio leads on NPU (12 TOPS [S2]), memory (16 GB LPDDR5 [S2]), warranty length (3 years [S2]), and support (phone support and a setup engineer for the first install [S2]), but it is the most expensive ($149 [S2]), highest power draw (25 W [S2]), and longest lead time (6 weeks, backordered [S2]). Atlas is in the middle on NPU (10 TOPS [S3]), price ($119 [S3]), power (20 W [S3]), and warranty (2 years [S3]), and is the fastest to ship (1 week [S3]). NovaBoard is the cheapest ($89 [S1]), lowest power (15 W [S1]), and lowest on NPU (6–8 TOPS [S1][S4]) and warranty (1 year [S1]).

## Trade-offs

- **Performance vs. cost and power:** Helio offers the highest TOPS and double the memory of the other two boards [S2], but at the highest price and power draw [S2]. NovaBoard offers the lowest price and power draw [S1], but the lowest TOPS range and older LPDDR4 memory [S1][S4].
- **Speed of delivery vs. support maturity:** Atlas ships fastest (1 week [S3]), but its documentation is sparse and its setup guide is reported out of date [S3]. Helio ships slowest (6 weeks, backordered [S2]), but includes phone support and a setup engineer for the first install [S2]. NovaBoard ships in 2 weeks [S1] with only community support and no phone support [S1].
- **Warranty vs. price:** Helio's 3-year warranty [S2] and Atlas's 2-year warranty [S3] are longer than NovaBoard's 1-year warranty [S1], at higher prices than NovaBoard's $89 [S1][S2][S3].
- **Memory type:** Atlas and Helio use LPDDR5 [S2][S3], while NovaBoard uses LPDDR4 [S1]. Helio's 16 GB LPDDR5 [S2] is the only 16 GB option; the other two are 8 GB [S1][S3].

## Recommendation

**Recommend the Atlas SBC Pro as the balanced choice for a near-term deployment** — 10 TOPS at INT8 [S3][S4], 8 GB LPDDR5 [S3], 20 W maximum draw [S3], $119 [S3], 2-year warranty [S3], and 1-week shipping [S3] — provided the team can tolerate the documented setup risk: sparse documentation and an out-of-date setup guide reported by users [S3].

Choose Helio instead if the requirement is maximum NPU and memory (12 TOPS, 16 GB LPDDR5 [S2]) and the 6-week backordered lead time [S2] is acceptable, since it also provides the longest warranty (3 years) and phone support plus a setup engineer for the first install [S2]. Choose NovaBoard only if lowest price ($89 [S1]) and lowest power draw (15 W [S1]) outweigh its lower 6–8 TOPS range [S1][S4], 1-year warranty, and community-only support [S1].