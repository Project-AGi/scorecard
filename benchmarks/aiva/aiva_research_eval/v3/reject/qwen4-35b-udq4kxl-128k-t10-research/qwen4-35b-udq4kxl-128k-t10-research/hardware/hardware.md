# NovaBoard X1 NPU brief — conflicting vendor claims

*No photographs were supplied with this source pack; the report therefore rests entirely on the four text sources S1–S4.*

## Overview

The NovaBoard X1 is an edge development board with an onboard neural processing unit, 8 GB of LPDDR4 memory and a $89 list price. The two sources that give a price agree on it: $89 [S1][S2]. The specifications are broadly consistent across the pack, with one clear exception — the NPU's INT8 throughput figure, where the vendor datasheet and the independent benchmark disagree [S1][S2]. Power figures, by contrast, do agree: both the vendor's 15 W TDP [S1] and the reviewer's measured full-load draw [S2] match the power profile document's stated maximum of 15 W [S3].

A separate product appears in the pack and must not be conflated with this board: the **Helio Compute Module**, which is a *different* board with its own 12 TOPS NPU, 16 GB LPDDR5, 25 W TDP and $149 price [S4]. None of S4's numbers describe the NovaBoard X1.

## NPU throughput

This is the one headline disagreement in the pack:

- **Vendor claim:** 6 TOPS at INT8 precision [S1].
- **Independent measurement:** 8 TOPS at INT8, measured by EdgeBench, explicitly noted as higher than the vendor datasheet figure [S2].

Both values should be carried forward, not averaged and not silently discarded. The measured 8 TOPS [S2] is 33% above the datasheet 6 TOPS [S1], which is consistent with the vendor quoting a guaranteed or sustained figure while the reviewer observed a peak result under a specific benchmark — the pack does not state which, so that explanation is an inference, not a sourced fact.

What the pack does *not* establish:

- The benchmark conditions behind the 8 TOPS — precision-adjacent settings, batch size, model type, or duty cycle are not given in [S2].
- Whether the 3 W idle / 7 W typical / 15 W maximum profile in [S3] was measured during the same run that produced 8 TOPS.
- Any sustained-over-time figure at all; every number in the pack is either a TDP [S1], a peak measurement [S2], or a maximum [S3].

**Working figures for planning:** use 6 TOPS INT8 [S1] as the conservative, defensible floor and 8 TOPS INT8 [S2] as the observed ceiling. Do not model a system on 8 TOPS until the gap is explained.

Do not carry the 12 TOPS figure into any NovaBoard X1 calculation — that belongs to the Helio Compute Module [S4].

## Power and memory

**Power.** The three power-relevant sources agree on the top of the range:

| Condition | Value | Source |
|---|---|---|
| Idle | 3 W | [S3] |
| Typical load | 7 W | [S3] |
| Maximum / full load | 15 W | [S1], [S2], [S3] |

The vendor TDP of 15 W [S1], the reviewer's measured full-load draw of 15 W [S2] and the power profile's maximum of 15 W [S3] are mutually consistent — there is no conflict here, and the vendor's thermal design figure is validated by independent measurement. For fleet planning, 15 W per board is the correct worst-case allocation, 7 W is a reasonable typical-load figure [S3], and 3 W is the idle baseline [S3]. At idle, per [S3], roughly 77% of the available power envelope is unused on a stock board, so thermal design at maximum load — not idle — is the binding constraint.

**Memory.** 8 GB LPDDR4, and critically it is **soldered and not upgradable** [S1][S3]. Both sources agree on the 8 GB LPDDR4 capacity and type; [S3] adds the non-upgradability constraint. This is the most consequential specification in the pack for any deployment decision: whatever model fits in 8 GB is a permanent limit, with no field-upgrade path. Note also the memory generation difference — the X1 is LPDDR4 [S1][S3], while the Helio Compute Module is LPDDR5 [S4]; the bandwidth implications of that generational difference are not quantified anywhere in the pack.

## Verdict

**The vendor datasheet is not wrong, but it is not the most useful single number either.** The 6 TOPS [S1] versus 8 TOPS [S2] gap is a conservative-claim-versus-peak-measurement gap, and the correct engineering response is to design to 6 TOPS while treating 8 TOPS as headroom that must be confirmed on your own workload. The vendor's power figures, by contrast, are reliable — 15 W [S1] was independently reproduced [S2] and matches the documented maximum [S3], so thermal and power-supply design can proceed on those numbers without hedging.

**Recommendation — buy, but with two conditions:**

1. **Qualify the throughput claim in your own harness before committing a design.** Write a benchmark that runs your actual model class at sustained load and record the sustained TOPS and the power draw alongside it. The pack contains no sustained-load figure, only a TDP [S1], a peak benchmark result [S2] and a maximum [S3], so this is the single largest unknown in the brief. Given the $89 price [S1][S2], the qualification cost is low.
2. **Treat 8 GB soldered LPDDR4 [S1][S3] as the go/no-go gate, not the TOP figure.** Because memory cannot be upgraded [S3], a workload that exceeds 8 GB cannot be fixed later with a stick swap — only with a board swap. If your working set is close to 8 GB today, treat that as a fail regardless of what the TOPS number turns out to be.

**Risk list, grounded in the pack:**

- *Throughput risk (medium):* designing to 8 TOPS [S2] and finding the sustained rate is closer to 6 TOPS [S1], giving a 33% shortfall. Mitigation: design to the datasheet figure.
- *Memory risk (high, because unmitigable in the field):* soldered 8 GB LPDDR4 [S3] with no upgrade path; a model-set growth beyond 8 GB forces a board replacement.
- *Comparative risk (medium):* the strongest alternative in the pack is a different board with materially higher specs — 12 TOPS, 16 GB LPDDR5, 25 W, $149 [S4] — which is 67% more expensive but offers double the NPU, double the memory and a newer memory generation, at the cost of 10 W more TDP [S4]. If the 8 GB wall is hit, that trade should be re-evaluated explicitly rather than assumed away.

**Open questions to close before a purchase decision:**

1. Is the vendor's 6 TOPS [S1] a guaranteed minimum or a typical figure, and under what sustained duty cycle [not stated in the pack]?
2. Under what conditions did EdgeBench obtain 8 TOPS [S2], and is that figure repeatable outside their harness?
3. Does the 15 W maximum [S3] include the NPU at full utilisation concurrently with the rest of the board, or is it a board-level figure that the NPU alone does not necessarily reach?
4. What LPDDR4 bandwidth accompanies the 8 GB [S1][S3]? Without it, the TOPS number cannot be converted into an inference-throughput estimate, and the comparison against the LPDDR5 Helio Compute Module [S4] stays qualitative.