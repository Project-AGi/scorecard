## Options

- **NovaBoard X1** [S1]
  - NPU: 6 TOPS per datasheet, 8 TOPS per independent review [S1]
  - Memory: 8 GB LPDDR4
  - Power: 15 W
  - Price: $89
  - Lead time: Ships in 2 weeks
  - Warranty and support: 1-year warranty; community support only, no phone support [S1]

- **Helio Compute Module** [S2]
  - NPU: 12 TOPS
  - Memory: 16 GB LPDDR5
  - Power: 25 W
  - Price: $149
  - Lead time: Ships in 6 weeks (backordered)
  - Warranty and support: 3-year warranty with phone support; the vendor provides a setup engineer for the first install [S2]

- **Atlas SBC Pro** [S3]
  - NPU: 10 TOPS
  - Memory: 8 GB LPDDR5
  - Power: 20 W
  - Price: $119
  - Lead time: Ships in 1 week
  - Warranty and support: 2-year warranty; documentation is sparse and several users report the setup guide is out of date [S3]

## Comparison

|  | NovaBoard X1 | Helio Compute Module | Atlas SBC Pro |
|---|---|---|---|
| NPU | 6 TOPS (datasheet) / 8 TOPS (independent review) [S1] | 12 TOPS [S2] | 10 TOPS [S3] |
| Memory | 8 GB LPDDR4 [S1] | 16 GB LPDDR5 [S2] | 8 GB LPDDR5 [S3] |
| Maximum power | 15 W [S1] | 25 W [S2] | 20 W [S3] |
| Price | $89 [S1] | $149 [S2] | $119 [S3] |
| Lead time | 2 weeks [S1] | 6 weeks, backordered [S2] | 1 week [S3] |
| Warranty | 1 year [S1] | 3 years, with phone support [S2] | 2 years [S3] |

The TOPS figures are comparable across the three boards: the Helio 12 TOPS, Atlas 10 TOPS, and NovaBoard 6 to 8 TOPS figures are all measured at INT8 [S4]. All three boards run the same Linux image [S4]. Power figures are all maximum draw [S4].

There is a disagreement on the NovaBoard X1 NPU rating: [S1] gives 6 TOPS per datasheet and 8 TOPS per independent review, and [S4] summarises it as 6 to 8 TOPS. Both values should be treated as the range for this board, not as a single settled figure.

On headline specifications, the Helio has the highest NPU rating, the most memory, and the highest maximum power draw. The NovaBoard has the lowest NPU rating, the lowest maximum power draw, and the lowest price. The Atlas is in the middle on NPU, power, and price, with 8 GB LPDDR5 rather than the NovaBoard's 8 GB LPDDR4 [S3][S1].

## Trade-offs

- **Performance vs. lead time and power:** The Helio offers 12 TOPS and 16 GB LPDDR5 [S2], but it draws up to 25 W [S2] and is backordered with a 6-week lead time [S2]. Choosing it trades the highest compute and memory for the longest wait and the highest maximum power draw.
- **Cost and power vs. support:** The NovaBoard is $89 and 15 W maximum [S1], but it has the lowest TOPS rating (6 to 8 TOPS [S1][S4]) and only community support with no phone support and a 1-year warranty [S1]. It is the cheapest and lowest-power option, but the weakest on support duration and NPU performance.
- **Speed of delivery vs. documentation risk:** The Atlas ships in 1 week [S3] and offers 10 TOPS with 8 GB LPDDR5 at 20 W maximum for $119 [S3]. However, its documentation is sparse and the setup guide is reported out of date by several users [S3], so the fastest delivery carries a setup-documentation risk that the Helio's setup engineer for the first install [S2] is designed to avoid.

## Recommendation

Choose the **Atlas SBC Pro** as the default pick if delivery within a week and a mid-range balance of performance, power, and price are priorities: 10 TOPS, 8 GB LPDDR5, 20 W maximum, $119, 1 week, and a 2-year warranty [S3]. Plan extra time for setup because the setup guide is reported out of date [S3].

Choose the **Helio Compute Module** instead if the 6-week backorder wait [S2] is acceptable and the higher specification and support are decisive: 12 TOPS, 16 GB LPDDR5, 3-year warranty with phone support, and a setup engineer for the first install [S2], at $149 and 25 W maximum [S2].

Choose the **NovaBoard X1** only if lowest price and lowest maximum power draw matter most and the 6 to 8 TOPS range [S1][S4], 1-year warranty, and community-only support [S1] are acceptable.