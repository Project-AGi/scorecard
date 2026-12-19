## Options

**NovaBoard X1** — NPU 6 TOPS per datasheet, 8 TOPS per independent review [S1]; 8 GB LPDDR4, 15 W, $89, ships in 2 weeks, 1-year warranty, community support only, no phone support [S1].

**Helio Compute Module** — NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered), 3-year warranty with phone support, vendor provides a setup engineer for the first install [S2].

**Atlas SBC Pro** — NPU 10 TOPS, 8 GB LPDDR5, 20 W, $119, ships in 1 week, 2-year warranty; documentation is sparse and several users report the setup guide is out of date [S3].

## Comparison

| Board | NPU (TOPS) | Memory | Power | Price | Lead time | Warranty / Support |
|---|---|---|---|---|---|---|
| NovaBoard X1 | 6 per datasheet; 8 per independent review [S1] | 8 GB LPDDR4 [S1] | 15 W [S1] | $89 [S1] | 2 weeks [S1] | 1-year; community only, no phone support [S1] |
| Helio Compute Module | 12 [S2] | 16 GB LPDDR5 [S2] | 25 W [S2] | $149 [S2] | 6 weeks, backordered [S2] | 3-year with phone support [S2] |
| Atlas SBC Pro | 10 [S3] | 8 GB LPDDR5 [S3] | 20 W [S3] | $119 [S3] | 1 week [S3] | 2-year [S3] |

The TOPS figures are comparable across the three boards: the Helio 12 TOPS, Atlas 10 TOPS, and NovaBoard 6 to 8 TOPS figures are all measured at INT8 [S4]. Power figures are all maximum draw [S4]. All three boards run the same Linux image [S4].

On NPU performance, there is a disagreement for the NovaBoard X1 that should not be resolved by picking one value: [S1] reports 6 TOPS per datasheet and 8 TOPS per independent review, while [S4] gives the NovaBoard range as 6 to 8 TOPS. On the other two boards the figures are consistent: Helio at 12 TOPS [S2] and Atlas at 10 TOPS [S3].

## Trade-offs

The Helio offers the highest NPU performance (12 TOPS [S2]), the most memory (16 GB LPDDR5 [S2]), the longest warranty (3 years with phone support [S2]), and a setup engineer for the first install [S2]. The trade-off is cost and availability: it is the most expensive at $149 [S2], draws the most power at 25 W maximum [S2][S4], and is backordered with a 6-week ship time [S2].

The NovaBoard X1 is the lowest-cost and lowest-power option at $89 and 15 W maximum [S1][S4], with a 2-week ship time [S1]. The trade-off is the lowest and least certain NPU performance (6 to 8 TOPS [S1][S4]), 8 GB LPDDR4 rather than LPDDR5 [S1], only a 1-year warranty, and community support only with no phone support [S1].

The Atlas SBC Pro sits between the other two on performance, price, and power — 10 TOPS [S3], $119 [S3], and 20 W maximum [S3][S4] — with 8 GB LPDDR5 [S3] and a 2-year warranty [S3]. Its advantage is the fastest availability at 1 week [S3]. Its main risk is usability: documentation is sparse and several users report the setup guide is out of date [S3], unlike the Helio's phone support and first-install setup engineer [S2].

## Recommendation

Recommend the **Atlas SBC Pro** as the best balanced choice for most deployments: it delivers 10 TOPS at INT8 [S3][S4], 8 GB LPDDR5 [S3], and 20 W maximum draw [S3][S4] for $119 [S3], ships in 1 week [S3], and includes a 2-year warranty [S3] — avoiding the Helio's 6-week backorder [S2] and the NovaBoard's lower/uncertain 6 to 8 TOPS range and community-only support [S1].

Choose the Helio instead if maximum NPU performance (12 TOPS [S2]), 16 GB memory [S2], 3-year phone-supported warranty [S2], and first-install setup engineering [S2] outweigh its $149 price [S2], 25 W maximum draw [S2], and 6-week backorder [S2].

Choose the NovaBoard X1 only if lowest price ($89 [S1]) and lowest power (15 W [S1]) are the priority and the 6 to 8 TOPS uncertainty [S1][S4] and lack of phone support [S1] are acceptable.