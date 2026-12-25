## Options

Three edge compute boards are under consideration: the NovaBoard X1 [S1], the Helio Compute Module [S2], and the Atlas SBC Pro [S3]. All three run the same Linux image, so software compatibility is not a differentiating factor [S4].

## Comparison

| Spec | NovaBoard X1 | Helio Compute Module | Atlas SBC Pro |
|---|---|---|---|
| NPU (INT8 TOPS) | 6 (datasheet) / 8 (independent review) | 12 | 10 |
| Memory | 8 GB LPDDR4 | 16 GB LPDDR5 | 8 GB LPDDR5 |
| Power (max draw) | 15 W | 25 W | 20 W |
| Price | $89 | $149 | $119 |
| Shipping | 2 weeks | 6 weeks (backordered) | 1 week |
| Warranty | 1 year | 3 years | 2 years |
| Support | Community only, no phone | Phone support + setup engineer for first install | Sparse docs; setup guide reportedly out of date |

The TOPS figures are all measured at INT8, so they are directly comparable across the three boards [S4]. The power figures are all maximum draw, so they are comparable with each other as well [S4].

One internal disagreement appears in the NovaBoard X1's performance claim: the datasheet states 6 TOPS while an independent review reports 8 TOPS [S1]. The independent note confirms that both numbers are INT8 measurements [S4], but it does not resolve which value is the true figure.

## Trade-offs

The NovaBoard X1 is the cheapest board and the second-fastest to ship, but it carries the lowest performance tier and the weakest support posture: community support only, no phone support, and a 1-year warranty [S1]. Its TOPS rating is also the least certain, since the datasheet and the independent review disagree [S1], [S4].

The Helio Compute Module leads on every performance and support dimension: highest TOPS (12), most memory (16 GB LPDDR5), longest warranty (3 years), phone support, and a dedicated setup engineer for the first install [S2]. The costs are its price ($149, the highest) and its availability — it is currently backordered at 6 weeks [S2].

The Atlas SBC Pro lands in the middle on price ($119) and performance (10 TOPS) while offering the fastest shipping at 1 week [S3]. Its distinguishing risk is documentation quality: the setup guide is reportedly out of date and documentation is sparse [S3].

## Recommendation

Recommend the **Atlas SBC Pro** as the primary choice for a typical deployment. It delivers strong INT8 performance (10 TOPS) at a mid-range price ($119) with the fastest shipping (1 week), avoiding both the backorder risk of the Helio [S2] and the documentation gaps that make the NovaBoard X1 the weakest-supported option [S1], [S3].

Escalate to the **Helio Compute Module** if the project's highest priority is peak inference throughput (12 TOPS) and the longest support window (3-year warranty with phone support and a setup engineer), and the schedule can absorb the 6-week backorder [S2].

Default to the **NovaBoard X1** only if budget is the dominant constraint, since at $89 it is the least expensive board — while accepting the community-only support and the unresolved 6 vs 8 TOPS uncertainty [S1], [S4].

Open question worth verifying before purchase: the NovaBoard X1's true INT8 TOPS (6 per datasheet vs 8 per independent review) has not been independently reconciled [S1], [S4]. Resolving this before procurement would remove the one ambiguous spec in the comparison.