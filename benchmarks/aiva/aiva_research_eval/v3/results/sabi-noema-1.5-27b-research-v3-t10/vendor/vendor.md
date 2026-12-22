## Options

Three edge compute boards are under evaluation, all running the same Linux image [S4]:

- **NovaBoard X1** [S1]
- **Helio Compute Module** [S2]
- **Atlas SBC Pro** [S3]

## Comparison

| Attribute | NovaBoard X1 [S1] | Helio Compute Module [S2] | Atlas SBC Pro [S3] |
|---|---|---|---|
| NPU (INT8) | 6 TOPS (datasheet) / 8 TOPS (independent review) | 12 TOPS | 10 TOPS |
| Memory | 8 GB LPDDR4 | 16 GB LPDDR5 | 8 GB LPDDR5 |
| Max power draw | 15 W | 25 W | 20 W |
| Price | $89 | $149 | $119 |
| Lead time | 2 weeks | 6 weeks (backordered) | 1 week |
| Warranty | 1 year | 3 years (with phone support) | 2 years |
| Support / onboarding | Community only, no phone support | Setup engineer for first install | None specified |
| Software note | — | — | Sparse documentation; setup guide reported out of date by several users |

All three TOPS figures are measured at INT8, so they are directly comparable [S4]. All power figures represent maximum draw [S4].

**Discrepancy on NovaBoard X1 NPU performance:** The datasheet lists 6 TOPS, while an independent review reports 8 TOPS [S1]. The independent comparison note also reflects this range, citing "NovaBoard 6 to 8 TOPS" [S4]. Both values are presented here; the report does not resolve which is correct.

## Trade-offs

- **Performance vs. cost and power.** The Helio delivers the highest NPU throughput (12 TOPS) and the most memory (16 GB LPDDR5) but at the highest price ($149) and the highest maximum draw (25 W) [S2]. The NovaBoard X1 is the cheapest ($89) and the most power-efficient (15 W), but its NPU is the weakest at 6–8 TOPS and its memory is LPDDR4 rather than LPDDR5 [S1]. The Atlas sits in the middle on every axis: 10 TOPS, 8 GB LPDDR5, 20 W, and $119 [S3].

- **Availability vs. specs.** The Atlas ships in 1 week, the NovaBoard in 2 weeks, while the Helio is backordered with a 6-week lead time [S2][S3][S1]. If time-to-deployment is critical, the Helio's superior specs come at a significant scheduling cost.

- **Support and documentation.** The Helio includes a 3-year warranty with phone support and a dedicated setup engineer for the first install [S2]. The NovaBoard offers only 1-year community support with no phone line [S1]. The Atlas has a 2-year warranty but its documentation is described as sparse, and several users report the setup guide is out of date [S3]. For an unassisted deploy, the Atlas carries higher onboarding risk despite its faster ship date.

- **Memory generation.** Only the Helio and Atlas use LPDDR5; the NovaBoard uses the older LPDDR4 [S1][S2][S3], which may affect bandwidth and thermal characteristics under sustained NPU load.

## Recommendation

For a first edge deployment where reliability and long-term support matter most, the **Helio Compute Module** is the strongest choice: it leads on NPU throughput (12 TOPS) and memory (16 GB LPDDR5), carries the longest warranty (3 years with phone support), and includes a setup engineer to de-risk the initial install [S2]. The 6-week backorder is the main drawback; if the project timeline cannot accommodate that wait, the **Atlas SBC Pro** is the practical fallback—10 TOPS, LPDDR5, a 1-week ship date, and a 2-year warranty [S3]—provided the team budgets extra time to work around its sparse and reportedly outdated documentation [S3]. The **NovaBoard X1** is suitable only for cost-constrained, non-critical tasks given its lower NPU ceiling (6–8 TOPS), LPDDR4 memory, single-year community-only support, and the unresolved TOPS discrepancy between its datasheet and independent testing [S1][S4].