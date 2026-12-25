## Options

Three edge compute boards are in the pack, all of them running the same Linux image [S4]:

- **NovaBoard X1** — NPU 6 TOPS per the datasheet, but 8 TOPS per an independent review [S1]; 8 GB LPDDR4; 15 W; $89; ships in 2 weeks; 1-year warranty; community support only, no phone support [S1].
- **Helio Compute Module** — NPU 12 TOPS; 16 GB LPDDR5; 25 W; $149; ships in 6 weeks (backordered); 3-year warranty with phone support; the vendor supplies a setup engineer for the first install [S2].
- **Atlas SBC Pro** — NPU 10 TOPS; 8 GB LPDDR5; 20 W; $119; ships in 1 week; 2-year warranty; documentation is sparse and several users report the setup guide is out of date [S3].

## Comparison

| | NovaBoard X1 [S1] | Helio Compute Module [S2] | Atlas SBC Pro [S3] |
|---|---|---|---|
| NPU (INT8) | 6 TOPS (datasheet) / 8 TOPS (independent review) | 12 TOPS | 10 TOPS |
| Memory | 8 GB LPDDR4 | 16 GB LPDDR5 | 8 GB LPDDR5 |
| Power (max draw) | 15 W | 25 W | 20 W |
| Price | $89 | $149 | $119 |
| Lead time | 2 weeks | 6 weeks (backordered) | 1 week |
| Warranty | 1 year | 3 years | 2 years |
| Support | Community only, no phone | Phone support + setup engineer for first install | Not stated in pack |
| Documentation | Not stated in pack | Not stated in pack | Sparse; setup guide reported out of date |

Two comparability notes from the independent note [S4]:

- **The TOPS figures are directly comparable.** All three are measured at INT8 — Helio 12, Atlas 10, NovaBoard 6 to 8 — so the ranking on raw throughput is real, not an artefact of different measurement bases [S4].
- **The power figures are all maximum draw**, not typical or idle draw [S4]. They are therefore comparable as worst-case sizing numbers, but they are not a measure of steady-state efficiency.

**Disagreement in the pack:** the NovaBoard X1 NPU is quoted as **6 TOPS in the vendor datasheet and 8 TOPS in an independent review** [S1]; the independent note carries the same range, "6 to 8 TOPS" [S4]. Both values are reported here rather than one being chosen. The practical consequence is that NovaBoard's throughput is somewhere between 6 and 8 TOPS, which does not change its position relative to Atlas (10 TOPS) or Helio (12 TOPS) under either reading [S1][S2][S3].

Derived from the figures above (arithmetic on [S1][S2][S3], subject to the max-draw caveat in [S4]): TOPS per watt of maximum draw is roughly 0.40–0.53 for NovaBoard X1, 0.48 for Helio, and 0.50 for Atlas SBC Pro. On this metric the three are close, and NovaBoard's apparent edge depends entirely on whether the 6 or the 8 TOPS figure is correct [S1][S4].

## Trade-offs

- **Throughput vs. price.** Helio delivers 12 TOPS for $149; Atlas delivers 10 TOPS for $119; NovaBoard delivers 6–8 TOPS for $89 [S1][S2][S3]. Atlas is the cheapest way to 10 TOPS, but only $30 below Helio for two-thirds of the throughput gap's cost — the Helio premium buys 2 TOPS, double the memory (16 GB LPDDR5 vs 8 GB LPDDR5), and the support package [S2][S3].
- **Memory.** Helio is the only board with 16 GB; NovaBoard and Atlas are both 8 GB, differing in LPDDR4 vs LPDDR5 [S1][S2][S3]. If the workload needs more than 8 GB, the choice narrows to Helio on the facts given.
- **Lead time vs. support.** The fastest board (Atlas, 1 week) has the weakest documented setup experience — sparse documentation and an out-of-date setup guide reported by several users [S3]. The best-supported board (Helio, phone support plus a setup engineer for the first install) is the slowest at 6 weeks and is backordered [S2]. NovaBoard sits in between on timing (2 weeks) but is the only one with community-only support and no phone option, on a 1-year warranty [S1].
- **Power budget.** NovaBoard's 15 W is the lowest maximum draw, Helio's 25 W the highest [S1][S2][S3]. Since all three figures are maximum draw [S4], this is the right number for sizing a power supply or thermal envelope, but it should not be read as expected consumption.
- **Risk of the support gap.** With NovaBoard, any failure is handled by community support only, with no phone support and a 1-year warranty [S1]. With Helio, the 3-year warranty, phone support and first-install engineer [S2] shift risk to the vendor. The pack does not state Atlas's support terms, so that is an open question rather than a known trade-off [S3].

## Recommendation

**Default choice: Helio Compute Module**, unless the schedule or the power budget rules it out.

Reasoning grounded in the pack: it is the only board that combines the highest throughput (12 TOPS INT8, comparable to the others per [S4]) with 16 GB of memory [S2], and it is the only one whose support package is described in the pack — 3-year warranty, phone support, and a setup engineer for the first install [S2]. The $60 premium over Atlas [S2][S3] is the price of that support and memory, and the 6-week backordered lead time [S2] is the price of availability.

**Choose Atlas SBC Pro instead when the delivery date is the binding constraint.** At 1 week it is the fastest to arrive [S3], and 10 TOPS is within 2 TOPS of Helio on a comparable INT8 basis [S2][S4]. Budget engineering time for the documentation gap: the docs are sparse and several users report the setup guide is out of date [S3]. Confirm Atlas's warranty and support terms before committing, since the pack does not state them [S3].

**Choose NovaBoard X1 only when 15 W maximum draw and $89 are the deciding factors** and the team is willing to work without phone support on a 1-year warranty [S1]. Do not plan around a specific TOPS figure for it: the datasheet says 6 and the independent review says 8 [S1][S4], so size the workload against 6 TOPS as the conservative case.

**Open questions to resolve before ordering:**
1. Is the 6-week Helio lead time acceptable, given it is backordered [S2]? If not, Atlas at 1 week is the fallback [S3].
2. Does the workload need more than 8 GB of memory? If yes, only Helio qualifies on the facts given [S1][S2][S3].
3. Are the 15 W / 20 W / 25 W figures adequate for sizing, given they are maximum draw rather than typical draw [S4]?
4. What are Atlas SBC Pro's support terms, and is NovaBoard's community-only support acceptable for a production deployment [S1][S3]?
5. Which NovaBoard TOPS figure is correct — 6 or 8 [S1][S4]?