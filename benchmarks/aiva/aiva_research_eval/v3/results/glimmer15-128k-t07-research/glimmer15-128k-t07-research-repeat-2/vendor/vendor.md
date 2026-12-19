## Options

**NovaBoard X1** [S1]
- NPU: 6 TOPS per datasheet, 8 TOPS per independent review [S1]
- Memory: 8 GB LPDDR4 [S1]
- Power: 15 W [S1]
- Price: $89 [S1]
- Shipping: 2 weeks [S1]
- Warranty and support: 1-year warranty; community support only, no phone support [S1]

**Helio Compute Module** [S2]
- NPU: 12 TOPS [S2]
- Memory: 16 GB LPDDR5 [S2]
- Power: 25 W [S2]
- Price: $149 [S2]
- Shipping: 6 weeks (backordered) [S2]
- Warranty and support: 3-year warranty with phone support; vendor provides a setup engineer for the first install [S2]

**Atlas SBC Pro** [S3]
- NPU: 10 TOPS [S3]
- Memory: 8 GB LPDDR5 [S3]
- Power: 20 W [S3]
- Price: $119 [S3]
- Shipping: 1 week [S3]
- Warranty and support: 2-year warranty; documentation is sparse and several users report the setup guide is out of date [S3]

All three boards run the same Linux image [S4].

## Comparison

| Feature | NovaBoard X1 | Helio Compute Module | Atlas SBC Pro |
|---|---|---|---|
| NPU (INT8) | 6 TOPS per datasheet / 8 TOPS per independent review [S1] | 12 TOPS [S2] | 10 TOPS [S3] |
| Memory | 8 GB LPDDR4 [S1] | 16 GB LPDDR5 [S2] | 8 GB LPDDR5 [S3] |
| Power | 15 W [S1] | 25 W [S2] | 20 W [S3] |
| Price | $89 [S1] | $149 [S2] | $119 [S3] |
| Shipping | 2 weeks [S1] | 6 weeks, backordered [S2] | 1 week [S3] |
| Warranty | 1 year [S1] | 3 years [S2] | 2 years [S3] |
| Support | Community only, no phone support [S1] | Phone support and setup engineer for first install [S2] | No phone support stated; sparse documentation [S3] |

The TOPS figures are comparable because the Helio 12 TOPS, Atlas 10 TOPS, and NovaBoard 6 to 8 TOPS figures are all measured at INT8 [S4]. Power figures are all maximum draw [S4].

There is a disagreement on the NovaBoard X1 NPU rating: [S1] gives 6 TOPS per datasheet and 8 TOPS per independent review, and [S4] likewise reports the NovaBoard range as 6 to 8 TOPS. The Helio and Atlas figures do not have this range in the source pack.

## Trade-offs

- **Performance and memory:** The Helio offers the highest NPU at 12 TOPS and the only 16 GB LPDDR5 configuration [S2], versus 10 TOPS and 8 GB LPDDR5 for the Atlas [S3] and 6 to 8 TOPS and 8 GB LPDDR4 for the NovaBoard [S1]. The trade-off is cost, power, and availability: the Helio is $149 and 25 W [S2], compared with $119 and 20 W for the Atlas [S3] and $89 and 15 W for the NovaBoard [S1], and the Helio is backordered for 6 weeks [S2] versus 1 week for the Atlas [S3] and 2 weeks for the NovaBoard [S1].

- **Support and warranty:** The Helio has a 3-year warranty with phone support and a setup engineer for the first install [S2]. The Atlas has a 2-year warranty [S3], and the NovaBoard has a 1-year warranty with community support only and no phone support [S1].

- **Speed versus documentation risk:** The Atlas ships fastest at 1 week [S3], but its documentation is sparse and several users report the setup guide is out of date [S3]. The NovaBoard ships in 2 weeks [S1] and costs less, but has the lowest TOPS range and shortest warranty in the set [S1].

## Recommendation

Recommend the **Atlas SBC Pro** as the primary choice for most deployments: it provides 10 TOPS at INT8 [S3], 8 GB LPDDR5 [S3], and ships in 1 week [S3] for $119 [S3], with a 2-year warranty [S3], while avoiding the Helio's 6-week backorder [S2] and higher $149 price and 25 W maximum draw [S2].

Choose the Helio instead only if the 12 TOPS NPU [S2], 16 GB LPDDR5 [S2], 3-year warranty with phone support [S2], and first-install setup engineer [S2] outweigh the 6-week backorder [S2]. Choose the NovaBoard X1 only if lowest price at $89 [S1] and lowest maximum power at 15 W [S1] outweigh its 6 to 8 TOPS range [S1], 1-year warranty [S1], and community-only support [S1].

Before ordering the Atlas, verify the current setup documentation, since the source pack reports it as sparse and out of date [S3].