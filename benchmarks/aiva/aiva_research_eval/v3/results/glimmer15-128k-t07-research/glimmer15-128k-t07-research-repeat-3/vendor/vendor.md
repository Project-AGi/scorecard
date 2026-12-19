## Options

- **NovaBoard X1** — NPU 6 TOPS per datasheet (8 TOPS per independent review) [S1], 8 GB LPDDR4, 15 W, $89, ships in 2 weeks, 1-year warranty, community support only with no phone support [S1].
- **Helio Compute Module** — NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered), 3-year warranty with phone support, and a vendor setup engineer for the first install [S2].
- **Atlas SBC Pro** — NPU 10 TOPS, 8 GB LPDDR5, 20 W, $119, ships in 1 week, 2-year warranty, with sparse documentation and several users reporting the setup guide is out of date [S3].

All three boards run the same Linux image [S4]. The Helio 12 TOPS, Atlas 10 TOPS, and NovaBoard 6 to 8 TOPS figures are all measured at INT8, so the TOPS numbers are comparable [S4]. Power figures are all maximum draw [S4].

## Comparison

| Board | NPU (INT8) | Memory | Max Power | Price | Ship Time | Warranty / Support |
|---|---|---|---|---|---|---|
| NovaBoard X1 | 6 TOPS per datasheet; 8 TOPS per independent review [S1] | 8 GB LPDDR4 [S1] | 15 W [S1] | $89 [S1] | 2 weeks [S1] | 1-year warranty; community support only, no phone support [S1] |
| Helio Compute Module | 12 TOPS [S2] | 16 GB LPDDR5 [S2] | 25 W [S2] | $149 [S2] | 6 weeks, backordered [S2] | 3-year warranty with phone support; setup engineer for first install [S2] |
| Atlas SBC Pro | 10 TOPS [S3] | 8 GB LPDDR5 [S3] | 20 W [S3] | $119 [S3] | 1 week [S3] | 2-year warranty [S3] |

**Disagreement on NovaBoard X1 TOPS:** The sources do not give a single NovaBoard figure. [S1] reports 6 TOPS per datasheet and 8 TOPS per independent review, and [S4] likewise gives the NovaBoard range as 6 to 8 TOPS. Both values should be treated as the reported range rather than selecting only one.

On the comparable INT8 basis [S4], the Helio has the highest NPU rating at 12 TOPS [S2], followed by the Atlas at 10 TOPS [S3], then the NovaBoard at 6 to 8 TOPS [S1][S4]. The Helio also has the most memory at 16 GB LPDDR5 [S2], while the NovaBoard and Atlas both have 8 GB, but the Atlas uses LPDDR5 [S3] and the NovaBoard uses LPDDR4 [S1].

## Trade-offs

- **Performance and memory vs. cost, power, and lead time:** The Helio offers the highest TOPS, most memory, longest warranty, phone support, and a first-install setup engineer [S2], but it is the most expensive at $149 [S2], has the highest maximum power draw at 25 W [S2], and is backordered for 6 weeks [S2].
- **Lowest cost and power vs. performance and support:** The NovaBoard X1 is the cheapest at $89 [S1] and lowest at 15 W maximum [S1], but it has the lowest TOPS range at 6 to 8 TOPS [S1][S4], uses LPDDR4 rather than LPDDR5 [S1], has only a 1-year warranty [S1], and has community support only with no phone support [S1].
- **Speed of delivery and middle specifications vs. documentation:** The Atlas ships fastest in 1 week [S3] and sits between the other two on price ($119 [S3]), power (20 W maximum [S3]), and NPU (10 TOPS [S3]), with 8 GB LPDDR5 [S3] and a 2-year warranty [S3]. Its main weakness in the source pack is documentation: it is described as sparse, with several users reporting the setup guide is out of date [S3].

## Recommendation

**Recommend the Atlas SBC Pro as the primary choice** for a balanced purchase: it provides 10 TOPS at INT8 [S3][S4], 8 GB LPDDR5 [S3], and a 2-year warranty [S3] for $119 [S3], with the fastest delivery at 1 week [S3], avoiding both the NovaBoard's lower 6 to 8 TOPS range and community-only support [S1] and the Helio's 6-week backorder, $149 price, and 25 W maximum draw [S2].

Choose the Helio instead if maximum NPU performance, 16 GB LPDDR5, 3-year phone-supported warranty, and first-install setup engineer are more important than waiting 6 weeks and paying $149 [S2]. Choose the NovaBoard X1 only if the $89 price and 15 W maximum draw outweigh its lower TOPS range, LPDDR4 memory, 1-year warranty, and lack of phone support [S1].