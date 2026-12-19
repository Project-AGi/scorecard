## Options

- **NovaBoard X1** — NPU 6 TOPS per datasheet, 8 TOPS per independent review [S1]; 8 GB LPDDR4, 15 W maximum draw, $89, ships in 2 weeks, 1-year warranty, community support only with no phone support [S1].
- **Helio Compute Module** — NPU 12 TOPS, 16 GB LPDDR5, 25 W maximum draw, $149, ships in 6 weeks (backordered), 3-year warranty with phone support, and a vendor setup engineer for the first install [S2].
- **Atlas SBC Pro** — NPU 10 TOPS, 8 GB LPDDR5, 20 W maximum draw, $119, ships in 1 week, 2-year warranty, with sparse documentation and user reports that the setup guide is out of date [S3].

All three boards run the same Linux image [S4].

## Comparison

| Board | NPU (INT8) | Memory | Power (max) | Price | Ship time | Warranty / Support |
|---|---|---|---|---|---|---|
| NovaBoard X1 | 6 TOPS per datasheet; 8 TOPS per independent review [S1] | 8 GB LPDDR4 [S1] | 15 W [S1] | $89 [S1] | 2 weeks [S1] | 1-year; community only, no phone support [S1] |
| Helio Compute Module | 12 TOPS [S2] | 16 GB LPDDR5 [S2] | 25 W [S2] | $149 [S2] | 6 weeks, backordered [S2] | 3-year with phone support; setup engineer for first install [S2] |
| Atlas SBC Pro | 10 TOPS [S3] | 8 GB LPDDR5 [S3] | 20 W [S3] | $119 [S3] | 1 week [S3] | 2-year [S3] |

The TOPS figures are comparable because the Helio 12 TOPS, Atlas 10 TOPS, and NovaBoard 6 to 8 TOPS figures are all measured at INT8 [S4]. Power figures are all maximum draw, not typical or idle draw [S4].

**Disagreement on NovaBoard X1 performance:** The NovaBoard X1 NPU is reported as 6 TOPS per datasheet and 8 TOPS per independent review [S1]. The independent note summarizes this as a 6 to 8 TOPS range [S4]. Both values should be treated as the reported range rather than a single confirmed figure.

## Trade-offs

- **Performance vs. power and price:** The Helio offers the highest NPU performance at 12 TOPS and the most memory at 16 GB LPDDR5, but at the highest price ($149) and highest maximum power draw (25 W) [S2]. The NovaBoard X1 is cheapest at $89 and lowest power at 15 W, but has the lowest NPU range (6 to 8 TOPS) and older LPDDR4 memory [S1].
- **Speed of delivery vs. support:** The Atlas SBC Pro ships fastest in 1 week at 10 TOPS and $119 [S3], but its documentation is sparse and the setup guide is reported out of date [S3]. The Helio ships slowest at 6 weeks backordered [S2], but provides the strongest support package: 3-year warranty with phone support and a setup engineer for the first install [S2]. The NovaBoard X1 ships in 2 weeks [S1] but has only a 1-year warranty and community support only [S1].
- **Memory type:** The Helio and Atlas both use LPDDR5 [S2][S3], while the NovaBoard X1 uses LPDDR4 [S1].

## Recommendation

Choose the **Atlas SBC Pro** if the priority is a balanced, fastest-available option: 10 TOPS at INT8, 8 GB LPDDR5, 20 W maximum draw, $119, and 1-week shipping [S3][S4]. This gives most of the Helio's NPU performance at a lower price and power draw, with a 2-year warranty [S3], and avoids the Helio's 6-week backorder [S2].

Choose the **Helio Compute Module** instead if 12 TOPS, 16 GB LPDDR5, 3-year phone-supported warranty, and first-install engineering support outweigh the $149 price, 25 W maximum draw, and 6-week wait [S2].

Choose the **NovaBoard X1** only if lowest cost ($89) and lowest maximum power draw (15 W) are decisive and the 6 to 8 TOPS range, LPDDR4, 1-year warranty, and community-only support are acceptable [S1].

Before ordering the Atlas, budget extra setup time for its sparse, out-of-date documentation [S3]; if that setup risk is unacceptable, the Helio's setup engineer and phone support [S2] are the concrete mitigations in this source pack.