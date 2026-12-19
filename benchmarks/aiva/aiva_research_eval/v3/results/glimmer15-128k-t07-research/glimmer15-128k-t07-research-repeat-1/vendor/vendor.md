## Options

- **NovaBoard X1** — NPU 6 TOPS per datasheet, 8 TOPS per independent review [S1]; 8 GB LPDDR4; 15 W; $89; ships in 2 weeks; 1-year warranty; community support only, no phone support [S1].
- **Helio Compute Module** — NPU 12 TOPS; 16 GB LPDDR5; 25 W; $149; ships in 6 weeks (backordered); 3-year warranty with phone support; vendor provides a setup engineer for the first install [S2].
- **Atlas SBC Pro** — NPU 10 TOPS; 8 GB LPDDR5; 20 W; $119; ships in 1 week; 2-year warranty; documentation is sparse and several users report the setup guide is out of date [S3].

## Comparison

| Board | NPU | Memory | Power | Price | Lead time | Warranty / Support |
|---|---|---|---|---|---|---|
| NovaBoard X1 | 6 TOPS per datasheet [S1] / 8 TOPS per independent review [S1] | 8 GB LPDDR4 [S1] | 15 W [S1] | $89 [S1] | 2 weeks [S1] | 1-year, community only [S1] |
| Helio Compute Module | 12 TOPS [S2] | 16 GB LPDDR5 [S2] | 25 W [S2] | $149 [S2] | 6 weeks, backordered [S2] | 3-year with phone support [S2] |
| Atlas SBC Pro | 10 TOPS [S3] | 8 GB LPDDR5 [S3] | 20 W [S3] | $119 [S3] | 1 week [S3] | 2-year [S3] |

The TOPS figures are comparable across the three boards: the Helio 12 TOPS, Atlas 10 TOPS, and NovaBoard 6 to 8 TOPS figures are all measured at INT8 [S4]. All three boards run the same Linux image [S4], and all power figures are maximum draw [S4].

There is a disagreement on the NovaBoard X1 NPU figure: [S1] gives 6 TOPS per datasheet and 8 TOPS per independent review, while [S4] reports the NovaBoard range as 6 to 8 TOPS. This report retains both values rather than selecting one.

## Trade-offs

- **Performance vs. cost and power:** Helio offers the highest NPU (12 TOPS) and most memory (16 GB LPDDR5) [S2], but at the highest price ($149) and highest maximum draw (25 W) [S2]. Atlas is intermediate on NPU (10 TOPS), price ($119), and power (20 W) [S3], with 8 GB LPDDR5 [S3]. NovaBoard is lowest on price ($89), power (15 W), and memory type (8 GB LPDDR4) [S1], with the lowest and least certain NPU figure (6 to 8 TOPS) [S1][S4].
- **Lead time vs. support:** Atlas ships fastest at 1 week [S3] and Helio slowest at 6 weeks backordered [S2], while NovaBoard ships in 2 weeks [S1]. Helio has the longest warranty (3-year with phone support) plus a setup engineer for the first install [S2]; Atlas has a 2-year warranty [S3] but sparse, out-of-date documentation reported by users [S3]; NovaBoard has only a 1-year warranty and no phone support [S1].
- **Documentation risk:** The Atlas advantage in speed and mid-range performance is offset by the reported documentation problem [S3]. Helio mitigates setup risk through its setup engineer and phone support [S2], whereas NovaBoard relies on community support only [S1].

## Recommendation

Recommend the **Atlas SBC Pro** as the default choice for a balanced purchase: 10 TOPS at INT8 [S3][S4], 8 GB LPDDR5 [S3], $119 [S3], and 1-week shipping [S3] — a better performance and lead-time position than NovaBoard, at lower cost, lower maximum power, and faster availability than Helio.

Choose Helio instead if maximum NPU and memory are decisive and the 6-week backorder, $149 price, and 25 W maximum draw [S2] are acceptable, since it also provides the strongest support package [S2]. Choose NovaBoard only if lowest price ($89) and lowest maximum power (15 W) outweigh its 6 to 8 TOPS uncertainty [S1][S4], 1-year warranty, and lack of phone support [S1].