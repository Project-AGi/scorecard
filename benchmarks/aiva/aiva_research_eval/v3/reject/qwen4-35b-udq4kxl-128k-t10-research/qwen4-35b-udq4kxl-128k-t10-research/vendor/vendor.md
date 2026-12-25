## Options

Three candidate boards are in the source pack, plus one note that governs how they may be compared.

**NovaBoard X1** — NPU listed at 6 TOPS on its own datasheet and 8 TOPS in an independent review; 8 GB LPDDR4; 15 W; $89; ships in 2 weeks; 1-year warranty; community support only, with no phone support [S1].

**Helio Compute Module** — NPU 12 TOPS; 16 GB LPDDR5; 25 W; $149; ships in 6 weeks (backordered); 3-year warranty with phone support; the vendor supplies a setup engineer for the first install [S2].

**Atlas SBC Pro** — NPU 10 TOPS; 8 GB LPDDR5; 20 W; $119; ships in 1 week; 2-year warranty; sparse documentation, and several users report the setup guide is out of date [S3].

**Cross-board note** — all three boards run the same Linux image, the three TOPS figures are all measured at INT8 and are therefore comparable, and the published power figures are all maximum draw [S4]. This note is about all three boards; it does not add any board-specific specification, and board specs above come only from [S1], [S2] and [S3] respectively.

No photos accompanied this source pack, so nothing below is based on visual inspection; every claim is drawn from the text of [S1]–[S4].

## Comparison

| Attribute | NovaBoard X1 [S1] | Helio Compute Module [S2] | Atlas SBC Pro [S3] | Comparability |
|---|---|---|---|---|
| NPU (INT8) | 6 TOPS per datasheet vs 8 TOPS per independent review — conflicting [S1] | 12 TOPS [S2] | 10 TOPS [S3] | Comparable — all INT8 [S4] |
| Memory | 8 GB LPDDR4 [S1] | 16 GB LPDDR5 [S2] | 8 GB LPDDR5 [S3] | Different memory types |
| Power | 15 W [S1] | 25 W [S2] | 20 W [S3] | All maximum draw [S4] |
| Price | $89 [S1] | $149 [S2] | $119 [S3] | — |
| Lead time | 2 weeks [S1] | 6 weeks, backordered [S2] | 1 week [S3] | — |
| Warranty / support | 1 year; community only, no phone [S1] | 3 years; phone support; setup engineer for first install [S2] | 2 years [S3] | — |
| Documentation | Not commented on in the pack | Setup engineer provided for first install [S2] | Sparse; setup guide reported out of date [S3] | — |
| Software | Same Linux image as the others [S4] | Same Linux image as the others [S4] | Same Linux image as the others [S4] | — |

**Disagreement in the pack.** The only conflicting fact is the NovaBoard X1's NPU throughput: [S1] carries both "6 TOPS per datasheet" and "8 TOPS per independent review" for the same board, and [S4] restates that board as a "6 to 8 TOPS" range rather than resolving it. Both values are reported here and neither is preferred silently; for planning, the conservative 6 TOPS figure is the one to size against, with 8 TOPS treated as the upper claim [S1][S4]. There is no disagreement between sources on the Helio or Atlas figures [S2][S3].

**Derived arithmetic (from the source figures only, not new facts):** the Helio is $60 above the NovaBoard and $30 above the Atlas on unit price [S1][S2][S3], and it is the only board offering 16 GB, with the other two both at 8 GB [S1][S2][S3]. On price-per-TOPS using the conservative figures, the Helio works out to roughly $12 per TOPS and the Atlas roughly $12 per TOPS (12 and 10 TOPS from [S2][S3]), whereas the NovaBoard falls in a band between about $11 and $15 per TOPS because its TOPS number is disputed [S1]. These ratios are illustrative only and are sensitive to the unresolved NovaBoard figure [S4].

## Trade-offs

- **Compute versus price on the cheapest board.** The NovaBoard X1 is $89, well below the other two [S1][S2][S3], but it has the lowest and least certain NPU figure (6 vs 8 TOPS) [S1][S4], 8 GB of LPDDR4 — the only LPDDR4 in the set [S1] — the weakest support model (1-year warranty, community only, no phone support) [S1], and no comment in the pack on its documentation quality.
- **Capability and support versus lead time.** The Helio gives the highest throughput (12 TOPS), double the memory (16 GB) and the strongest commercial cover (3-year warranty, phone support, vendor setup engineer for the first install) [S2] — but at the highest price ($149), the highest maximum draw (25 W) and by far the worst availability (6 weeks, backordered) [S1][S2][S3]. The 6-week position is the binding constraint for any date-driven decision [S2].
- **Speed versus documentation debt.** The Atlas ships fastest (1 week) at a middle price ($119) with 10 TOPS and 8 GB LPDDR5 [S3], and sits between the other two on maximum draw (20 W) [S3]. Its cost is documentation: sparse materials and a setup guide several users report as out of date [S3], which translates into unrecounted engineering hours at bring-up. The 2-year warranty has no phone-support commitment stated in the pack [S3].
- **Comparability limits.** The TOPS numbers can be compared directly (all INT8) [S4], but power cannot be used to rank energy efficiency: all three figures are maximum draw [S4], so idle, throttled and sustained figures are unknown for every board [S1][S2][S3][S4]. Memory hierarchy also differs (LPDDR4 vs LPDDR5), which the TOPS and price figures do not capture [S1][S2][S3].
- **Portability reduces lock-in.** All three run the same Linux image [S4], so switching between them late does not require a new software baseline — a real mitigation against the 6-week Helio lead time and against the Atlas documentation gap [S2][S3].

Open questions this pack does not answer, and which should not be assumed away: the NovaBoard's true INT8 throughput (6 or 8 TOPS) [S1][S4]; sustained and idle power draw for all three, since only maximum draw is published [S4]; whether the workload actually needs more than 8 GB, which decides whether the Helio's 16 GB advantage is worth $30–$60 [S1][S2][S3]; and what the NovaBoard's documentation quality is, since the pack is silent [S1].

## Recommendation

**Choose the Helio Compute Module as the production target, and order it now.** Its NPU (12 TOPS) is the highest of the three, and its 16 GB is the only board in the pack that clears the 8 GB ceiling of both alternatives [S1][S2][S3]; the TOPS figures are directly comparable, so this is a real capability gap and not a measurement artefact [S4]. The commercial package — 3-year warranty with phone support, plus a vendor setup engineer for the first install [S2] — is the only one in the pack that covers both a long warranty tail and live phone escalation, which matters most in the field-deployed edge case this comparison is for. The one thing that makes "order now" urgent rather than optional is the 6-week backordered lead time [S2]: start the purchase order at least six weeks ahead of the deployment date rather than after evaluation.

**If the deployment date is inside six weeks, take the Atlas SBC Pro as the bridge, not the NovaBoard.** At 1 week lead time, 10 TOPS and $119 [S3], the Atlas buys schedule with a modest capability gap; the NovaBoard is only $30 cheaper [S1] and in exchange hands you the disputed TOPS number, LPDDR4 rather than LPDDR5 [S1][S3], the shortest warranty (1 year) and no phone support at all [S1]. Because all three run the same Linux image [S4], the Atlas-to-Helio swap is a hardware change, not a software port — so running the Atlas first as a qualification board and moving to Helio for volume is the lowest-risk sequence available in this pack.

**Explicitly budget for the Atlas's documentation problem if you take the bridge option.** Plan setup from first principles rather than from the guide, and expect to write your own bring-up notes, because the setup guide is reported out of date by several users and the documentation is otherwise sparse [S3]. Do not take the 2-year warranty for granted as a substitute for that work, since the pack attributes phone support only to the Helio [S2][S3].

**Do not use the NovaBoard X1 unless one of two conditions holds:** the per-unit price of $89 dominates a large build [S1], or the workload is confirmed to fit within 6 TOPS, 8 GB LPDDR4 and 15 W [S1][S4] and the team can absorb community-only support [S1]. Before committing to it, get the vendor to resolve the 6-vs-8 TOPS conflict in writing [S1], and solve the power question by measurement rather than by datasheet, since all three published wattages are maximum draw only [S4].