## Options

Three boards are in scope, all described in the source pack:

- **NovaBoard X1** — 6 TOPS NPU per the datasheet, but 8 TOPS per an independent review; 8 GB LPDDR4; 15 W; $89; ships in 2 weeks; 1-year warranty; community support only, no phone support [S1].
- **Helio Compute Module** — 12 TOPS NPU; 16 GB LPDDR5; 25 W; $149; ships in 6 weeks (backordered); 3-year warranty with phone support; the vendor supplies a setup engineer for the first install [S2].
- **Atlas SBC Pro** — 10 TOPS NPU; 8 GB LPDDR5; 20 W; $119; ships in 1 week; 2-year warranty; documentation is sparse and several users report the setup guide is out of date [S3].

Two facts from the independent note govern how these should be read: all three boards run the same Linux image, and all TOPS figures (Helio 12, Atlas 10, NovaBoard 6–8) are measured at INT8, so the TOPS numbers are directly comparable; the power figures are all **maximum** draw [S4].

## Comparison

| | NovaBoard X1 [S1] | Helio Compute Module [S2] | Atlas SBC Pro [S3] |
|---|---|---|---|
| NPU (INT8) [S4] | 6 TOPS (datasheet) / 8 TOPS (independent review) [S1][S4] | 12 TOPS [S2][S4] | 10 TOPS [S3][S4] |
| Memory | 8 GB LPDDR4 [S1] | 16 GB LPDDR5 [S2] | 8 GB LPDDR5 [S3] |
| Power (max draw) [S4] | 15 W [S1] | 25 W [S2] | 20 W [S3] |
| Price | $89 [S1] | $149 [S2] | $119 [S3] |
| Lead time | 2 weeks [S1] | 6 weeks, backordered [S2] | 1 week [S3] |
| Warranty | 1 year [S1] | 3 years [S2] | 2 years [S3] |
| Support | Community only, no phone [S1] | Phone support + setup engineer for first install [S2] | Not stated beyond documentation quality [S3] |
| Documentation | Not stated [S1] | Not stated [S2] | Sparse; setup guide reported out of date [S3] |

Derived figures (arithmetic on the pack's own numbers, not new claims):

- **Cost per TOPS:** Atlas ≈ $11.90/TOPS; Helio ≈ $12.42/TOPS; NovaBoard ≈ $14.83/TOPS at 6 TOPS but ≈ $11.13/TOPS if the 8 TOPS review figure is correct [S1][S2][S3].
- **Max-draw watts per TOPS:** Atlas 2.0 W/TOPS; Helio ≈ 2.08 W/TOPS; NovaBoard 2.5 W/TOPS at 6 TOPS, ≈ 1.88 W/TOPS at 8 TOPS [S1][S2][S3][S4].

**Disagreement to flag:** the source pack gives two different NPU figures for the NovaBoard X1 — 6 TOPS per its datasheet [S1] and 8 TOPS per an independent review [S4]. Both are reported here; neither is silently preferred. This is not a cosmetic discrepancy: it is the difference between the NovaBoard being the *most* expensive board per TOPS and the *cheapest* per TOPS of the three.

## Trade-offs

- **Support and warranty vs. price and lead time.** The NovaBoard is the cheapest and mid-range on lead time, but carries the shortest warranty (1 year) and no phone support at all [S1]. The Helio is the most expensive and the slowest to arrive (6 weeks, backordered), but is the only option with a 3-year warranty, phone support, and a vendor setup engineer for the first install [S2]. Atlas sits in between on price, warranty and lead time, but its support story is weak in a different way: sparse documentation with a setup guide users report as out of date [S3].
- **Compute and memory vs. power.** The Helio offers the most NPU (12 TOPS) and double the memory of the other two (16 GB vs 8 GB) [S2][S3][S1], but the highest maximum draw at 25 W [S2]. The Atlas delivers 10 TOPS at 20 W and the best derived watts-per-TOPS ratio (2.0) [S3][S4]. The NovaBoard is the lowest draw at 15 W but also the least certain on compute [S1][S4].
- **Schedule risk.** Atlas at 1 week and NovaBoard at 2 weeks are near-immediate [S3][S1]; the Helio's 6-week backorder is the dominant schedule constraint [S2].
- **Software portability cuts across all of this.** Because all three boards run the same Linux image [S4], model and OS work is not locked to one vendor — which materially reduces the cost of choosing a cheap board first and a supported board later.
- **Caveat on the power numbers.** All power figures are maximum draw [S4], so they are comparable as worst-case sizing figures but say nothing about typical consumption; the pack gives no idle or average figures for any board.

## Recommendation

**Primary recommendation: prototype on the Atlas SBC Pro, then commit production volume to the Helio Compute Module.**

Rationale, grounded in the pack:

1. The shared Linux image across all three boards [S4] means the prototype work done on the Atlas transfers to the Helio, so the Atlas's 1-week lead time [S3] buys schedule without locking in the platform.
2. The Helio is the only option that removes the two risks that typically bite at deployment scale: it is the only board with phone support and a 3-year warranty, and the only one where the vendor supplies a setup engineer for the first install [S2]. That directly offsets the Atlas's known weakness — sparse documentation and an out-of-date setup guide [S3].
3. The Helio also has the most headroom on both NPU (12 TOPS) and memory (16 GB) [S2], and at ≈ $12.42/TOPS it is cheaper per unit of compute than the NovaBoard at its datasheet figure [S1][S2].

**Order the Helio early.** The 6-week backorder [S2] is longer than the Atlas's 1 week and the NovaBoard's 2 weeks [S3][S1], so the purchase order should be placed before the prototype concludes, not after.

**When the Atlas alone is the right answer:** if the deployment is small, the team has strong in-house Linux capability to work around the sparse documentation [S3], and the 20 W maximum draw [S3] fits the power and thermal budget.

**When the NovaBoard X1 is the right answer:** for a short-lived pilot or a cost-constrained unit run where community-only support and a 1-year warranty are acceptable [S1]. Do **not** select it for a production commitment until the TOPS question is resolved — at 6 TOPS it is the worst value per TOPS of the three, and at 8 TOPS it is the best [S1][S4].

**Open questions to close before committing:**
- Which NovaBoard figure is correct under our workload — 6 TOPS (datasheet) or 8 TOPS (independent review) [S1][S4]? This single number flips its cost-per-TOPS ranking.
- Do the maximum-draw figures of 15 W, 20 W and 25 W [S1][S2][S3][S4] fit our enclosure, supply and thermal limits, and what are the typical (non-maximum) draws, which the pack does not state?
- Is the Atlas setup guide's staleness [S3] something we can absorb, or does it require vendor input we would otherwise get from the Helio's setup engineer [S2]?
- Does the 8 GB memory on the NovaBoard and Atlas [S1][S3] versus 16 GB on the Helio [S2] cover our model footprint, given the pack states no memory bandwidth or capacity requirements?