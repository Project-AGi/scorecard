## Options

- **NovaBoard X1** [S1]: NPU rated at 6 TOPS per datasheet, with an independent review rating it at 8 TOPS [S1]. It has 8 GB LPDDR4, 15 W maximum draw, and costs $89 [S1]. It ships in 2 weeks, has a 1-year warranty, and offers community support only, with no phone support [S1].
- **Helio Compute Module** [S2]: NPU 12 TOPS, 16 GB LPDDR5, 25 W, and $149 [S2]. It ships in 6 weeks and is backordered [S2]. It has a 3-year warranty with phone support, and the vendor provides a setup engineer for the first install [S2].
- **Atlas SBC Pro** [S3]: NPU 10 TOPS, 8 GB LPDDR5, 20 W, and $119 [S3]. It ships in 1 week and has a 2-year warranty [S3]. Documentation is sparse, and several users report the setup guide is out of date [S3].

## Comparison

All three boards run the same Linux image [S4]. The TOPS figures are comparable because the Helio 12 TOPS, Atlas 10 TOPS, and NovaBoard 6 to 8 TOPS figures are all measured at INT8 [S4]. Power figures for all three are maximum draw [S4].

| Board | NPU | Memory | Power (maximum) | Price | Ship time | Warranty / Support |
|---|---|---|---|---|---|---|
| NovaBoard X1 [S1] | 6 TOPS per datasheet; 8 TOPS per independent review [S1] | 8 GB LPDDR4 [S1] | 15 W [S1] | $89 [S1] | 2 weeks [S1] | 1-year; community support only, no phone support [S1] |
| Helio Compute Module [S2] | 12 TOPS [S2] | 16 GB LPDDR5 [S2] | 25 W [S2] | $149 [S2] | 6 weeks (backordered) [S2] | 3-year with phone support [S2] |
| Atlas SBC Pro [S3] | 10 TOPS [S3] | 8 GB LPDDR5 [S3] | 20 W [S3] | $119 [S3] | 1 week [S3] | 2-year [S3] |

The NovaBoard X1 has a disagreement on NPU performance: the datasheet figure is 6 TOPS, while the independent review figure is 8 TOPS [S1]. The independent note reflects this as a 6 to 8 TOPS range [S4], rather than selecting one value.

## Trade-offs

- **Performance and memory vs. price, power, and availability:** Helio has the highest NPU rating at 12 TOPS and the most memory at 16 GB LPDDR5 [S2], but it is the most expensive at $149, has the highest maximum draw at 25 W, and is backordered with 6-week shipping [S2]. NovaBoard X1 is the cheapest at $89 and lowest-power at 15 W [S1], but has the lowest NPU range of 6 to 8 TOPS and only 8 GB LPDDR4 [S1].
- **Speed of delivery vs. documentation risk:** Atlas ships fastest, in 1 week [S3], and offers 10 TOPS with 8 GB LPDDR5 for $119 [S3], but its documentation is sparse and its setup guide is reported by several users to be out of date [S3]. NovaBoard ships in 2 weeks [S1] and Helio in 6 weeks [S2].
- **Support and warranty:** Helio provides the longest warranty at 3 years, phone support, and a setup engineer for the first install [S2]. Atlas provides a 2-year warranty [S3], while NovaBoard provides only a 1-year warranty and community support only, with no phone support [S1].

## Recommendation

Choose the **Atlas SBC Pro** as the balanced default: it delivers 10 TOPS at INT8 [S4], 8 GB LPDDR5, and 20 W maximum draw for $119 [S3], ships in 1 week [S3], and has a 2-year warranty [S3]. Choose the **Helio Compute Module** instead if 12 TOPS, 16 GB LPDDR5, phone support, and a setup engineer are priorities and the 6-week backorder wait and $149 price / 25 W maximum draw are acceptable [S2]. Choose the **NovaBoard X1** if lowest price ($89), lowest power (15 W maximum), and a 2-week ship time matter more than NPU performance, memory type, warranty length, and phone support [S1].