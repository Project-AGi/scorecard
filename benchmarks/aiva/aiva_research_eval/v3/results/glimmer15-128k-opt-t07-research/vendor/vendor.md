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
- Warranty and support: 2-year warranty [S3]; documentation is sparse and several users report the setup guide is out of date [S3]

All three boards run the same Linux image [S4].

## Comparison

| Factor | NovaBoard X1 | Helio Compute Module | Atlas SBC Pro |
|---|---|---|---|
| NPU (INT8) | 6 TOPS (datasheet) / 8 TOPS (independent review) [S1] | 12 TOPS [S2] | 10 TOPS [S3] |
| Memory | 8 GB LPDDR4 [S1] | 16 GB LPDDR5 [S2] | 8 GB LPDDR5 [S3] |
| Power (maximum) | 15 W [S1] | 25 W [S2] | 20 W [S3] |
| Price | $89 [S1] | $149 [S2] | $119 [S3] |
| Ship time | 2 weeks [S1] | 6 weeks, backordered [S2] | 1 week [S3] |
| Warranty | 1 year [S1] | 3 years [S2] | 2 years [S3] |
| Support | Community only, no phone [S1] | Phone support + setup engineer for first install [S2] | No phone support stated; sparse documentation [S3] |

The TOPS figures are comparable because the Helio 12 TOPS, Atlas 10 TOPS, and NovaBoard 6 to 8 TOPS figures are all measured at INT8 [S4]. Power figures are all maximum draw [S4].

**Disagreement on NovaBoard TOPS:** Sources do not agree on a single NovaBoard X1 value. [S1] gives 6 TOPS per datasheet and 8 TOPS per independent review, and [S4] reports the range as 6 to 8 TOPS. This report does not pick one value as definitive; the Helio and Atlas figures above are single values from [S2] and [S3] respectively.

## Trade-offs

**Performance vs. cost and power:** The Helio has the highest NPU at 12 TOPS and the most memory at 16 GB LPDDR5 [S2], but it is also the most expensive at $149 [S2] and the highest power draw at 25 W maximum [S2][S4]. The NovaBoard is the cheapest at $89 [S1] and lowest power at 15 W [S1], but it has the lowest and disputed TOPS range of 6 to 8 [S1][S4] and only 8 GB LPDDR4 [S1]. The Atlas sits between them at 10 TOPS [S3], 8 GB LPDDR5 [S3], 20 W [S3], and $119 [S3].

**Speed of delivery vs. support:** The Atlas ships fastest in 1 week [S3], followed by the NovaBoard in 2 weeks [S1], while the Helio takes 6 weeks and is backordered [S2]. That lead-time advantage for the Atlas and NovaBoard comes with weaker support: the NovaBoard has community support only and no phone support [S1], and the Atlas has sparse documentation with reports that the setup guide is out of date [S3]. The Helio offers the longest warranty at 3 years with phone support and a setup engineer for the first install [S2], but requires waiting the longest.

**Memory type:** Only the NovaBoard uses LPDDR4 [S1]; the Helio and Atlas both use LPDDR5, with the Helio providing double the capacity at 16 GB versus 8 GB for the Atlas [S2][S3].

## Recommendation

Recommend the **Atlas SBC Pro** as the default choice for most buyers who need a balanced, quickly available board: it offers 10 TOPS at INT8 [S3], 8 GB LPDDR5 [S3], ships in 1 week [S3], costs $119 [S3], and includes a 2-year warranty [S3] — a better performance and memory position than the NovaBoard at a lower price and shorter wait than the Helio.

Choose the **Helio Compute Module** instead if 12 TOPS, 16 GB LPDDR5, 3-year phone-supported warranty, and a setup engineer for the first install are required [S2] and a 6-week backordered lead time at $149 and 25 W maximum draw is acceptable [S2][S4].

Choose the **NovaBoard X1** only if lowest cost ($89 [S1]), lowest maximum power (15 W [S1]), and 2-week shipping [S1] outweigh the disputed 6 to 8 TOPS performance [S1][S4], 8 GB LPDDR4 [S1], 1-year warranty, and community-only support with no phone support [S1].