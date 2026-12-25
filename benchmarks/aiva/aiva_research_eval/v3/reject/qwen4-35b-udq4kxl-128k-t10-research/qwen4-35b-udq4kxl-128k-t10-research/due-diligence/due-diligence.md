# Due-diligence summary — NovaEdge Inc.

## Overview

NovaEdge Inc. is presented by its own management as an edge-AI hardware startup: 12 employees, $2.1M of seed capital raised in 2025, 40 percent month-over-month revenue growth, and a $50M sales pipeline; the company is seeking $5M as a Series A at a $20M valuation [S1]. Everything in this paragraph is self-reported in the pitch deck and is currently unverified against audited or third-party material.

Two points from outside the deck calibrate that self-description. First, the only independent financial statement available is unaudited and shows 2025 revenue of $180,000, monthly burn of $95,000, and 8 months of runway — a customer-concentrated, pre-scale business rather than a scaling one [S2]. Second, the competitive environment has deteriorated quickly: three competitors launched comparable boards in the last six months, average selling prices in the segment fell 15 percent year over year, and NovaEdge has no patents filed [S4]. The product itself rests on an externally licensed, closed-source NPU driver that renews annually from a licensor who has already raised prices twice [S3].

Overall read: the ask is a growth-stage raise being made by a company whose financials, supply chain, and intellectual-property position all look early-stage. The due-diligence case is therefore not "is the market real" but "can NovaEdge survive eight months of runway while a licensor and three new competitors compress its margin, with two employees holding the key technical dependency" [S2][S3][S4].

## Financials

Reported figures, as available:

- 2025 revenue: $180,000 (unaudited) [S2]
- Burn rate: $95,000 per month [S2]
- Cash runway: 8 months at current burn [S2]
- Customer concentration: largest customer is 60 percent of revenue [S2]
- Capital raised to date: $2.1M seed, 2025 [S1]
- Amount sought and valuation: $5M Series A at a $20M valuation [S1]

Tensions and discrepancies in the pack (stated rather than resolved):

1. **Implied cash does not reconcile with the seed round.** Eight months of runway at $95,000 per month implies roughly $760K of available cash (derived arithmetic on [S2]). The deck reports $2.1M of seed raised in 2025 [S1]. The pack does not explain the gap — possible causes include prior-period spend, non-cash or deferred components of the raise, or a conservative runway statement, but the source pack does not say. Both numbers should be treated as standing until reconciled against bank statements.
2. **The growth claim and the revenue base are hard to hold together.** A sustained 40 percent month-over-month growth rate [S1] arithmetically implies a starting base of roughly $1.3K per month if it produced $180,000 of full-year 2025 revenue (derived from [S1][S2]). The claim is not impossible, but it only holds off a very small base, and the deck does not define the measurement window, the unit (revenue dollars vs. customers vs. orders), or whether it is annualised. Treat the 40 percent figure as unanchored.
3. **Pipeline is not revenue.** $50M of pipeline [S1] sits against $180,000 of realised revenue [S2] — a ratio of roughly 278:1 as reported. The pack contains no stage definition, win rate, or revenue-in-pipeline figure that would let the pipeline be weighted.
4. **Valuation and deal structure.** At a $20M valuation [S1] against $180,000 of unaudited 2025 revenue [S2], the stated valuation is on the order of 111x trailing revenue (derived). The deck also does not state whether $20M is pre- or post-money, which materially changes dilution on a $5M raise.
5. **Margin trajectory is unclear but directionally negative.** Average selling prices in the segment fell 15 percent year over year [S4] while the licensor of the closed-source NPU driver has raised prices twice [S3]. The pack gives no gross-margin figure, so the current and forward margin effect of these two facts cannot be computed.
6. **Concentration interacts with runway.** With 60 percent of revenue from one customer [S2] against eight months of runway [S2], a single non-renewal removes most of the revenue line while the $95,000 monthly burn is unchanged.

## Risks

| # | Risk | Evidence | Severity | Assessment and suggested mitigation |
|---|---|---|---|---|
| 1 | **Time-to-close risk (funding)** | 8 months of runway at $95,000/month [S2] | High | The company is negotiating while its weak hand is visible to every counterparty. Condition the investment on a reconciled cash position [S1] vs. [S2], and structure any bridge so that a Series A slippage does not leave the board with under two months of cash. |
| 2 | **Licensor dependency / supplier pricing power** | NPU driver is closed-source, third-party licensed, renews **annually**, and the licensor has raised prices twice [S3] | High | The core component cost is repriced every 12 months by a counterparty with demonstrated willingness to increase it [S3], while segment selling prices fall 15 percent YoY [S4]. Require, before closing or as a closing condition: a multi-year renewal price cap, source-code escrow, and at minimum a second-source or portability assessment for the driver. |
| 3 | **Key-person concentration on that same dependency** | Two of the 12 employees are the only ones who can maintain the driver [S3] | High | Roughly a sixth of the company, un-redundant, owns the part of the stack[S3] that also carries the external counterparty risk above — the two risks compound. Ask for documented knowledge transfer, a named third maintainer in the hiring plan, and retention terms (equity vesting / notice period) for both engineers. |
| 4 | **No intellectual-property moat** | No patents filed [S4] | Medium-High | With three comparable competitor boards launched in six months [S4] and no patent protection [S4], differentiation cannot rest on the board itself; it must rest on software, cost, or supply terms — none of which the pack evidences. Questions of defensibility should be answered directly. |
| 5 | **Price compression with no offsetting cost control** | Segment ASPs −15 percent YoY [S4]; licensor price rises ×2 [S3] | Medium-High | Margin is squeezed from both ends. Do not accept a revenue-led Series A thesis until gross margin by product and by customer is disclosed. |
| 6 | **Customer concentration** | Largest customer = 60 percent of revenue [S2] | Medium-High | Combined with risk 1, one account represents both the revenue line and much of the case for the raise. Obtain the contract term, renewal date, pricing, and any exclusivity or volume commitments. |
| 7 | **Competitive velocity** | Three comparable boards launched in the last 6 months [S4] | Medium | Window for the current product configuration is short; diligence should test how NovaEdge responds to a successor board at a lower price point. |
| 8 | **Reliance on unaudited management figures** | Revenue/growth/pipeline are deck claims [S1]; the only summary is unaudited [S2] | Medium | No audited or reviewed financials exist in the pack. Treat all of [S1] as unverified until substantiated. |

Judgement: this is worth proceeding with, but **not on the deck's terms**. The technical and commercial asset is real enough to test, yet three of the highest-severity items — the annual licensor renewal [S3], the two-person dependency on the closed driver [S3], and the 8-month runway [S2] — are all fixable in the months before a close, and none are currently fixed. A recommended structure is a smaller, milestone-linked instrument (or a tranched investment) that releases against: (a) reconciled bank/cash evidence, (b) a multi-year driver licence with price protection or escrow, and (c) evidence of a third engineer able to maintain the driver. Walk-away triggers: renewal of the driver licence at a higher price without protection [S3], or loss/non-renewal of the 60 percent customer [S2].

## Open questions

1. **Reconcile the cash.** How is $2.1M of seed raised in 2025 [S1] consistent with roughly $760K implied by 8 months of runway at $95,000/month [S2]? Provide bank balances and a monthly cash-flow statement.
2. **Define the 40 percent MoM growth claim.** What is the measurement period, the unit of measure, the base month, and what were absolute monthly revenues for each month of 2025 [S1]? Reconcile it to the $180,000 annual figure [S2].
3. **Break down the $50M pipeline [S1].** Stage definitions, deal sizes, expected close dates, win rates to date, and how much of it has converted (against $180,000 of realised revenue [S2]).
4. **Concentration detail.** Who is the 60 percent customer [S2], what is the contract term and renewal date, on what pricing, and is there any pipeline behind the remaining 40 percent [S1][S2]?
5. **Licensor terms.** What is the current unit price per driver licence, how does it scale with volume, what exactly changed in the two price increases [S3], and what renewal terms have been offered or discussed for the next annual cycle [S3]? Is source-code escrow available?
6. **Driver portability.** Given that only two of 12 employees can maintain the closed driver [S3], can an alternative NPU or a reimplementation be supported, what would it cost, and how long would it take (this determines how much negotiating leverage [S3] actually gives the licensor)?
7. **Retention.** What retention arrangements exist for the two employees holding the driver knowledge [S3]?
8. **Gross margin.** What is current gross margin by product and by customer [S2][S4], and what is the modelled margin if segment ASPs continue falling 15 percent YoY [S4] alongside another licensor increase [S3]?
9. **IP strategy.** With no patents filed [S4], what is the intended protection for the board design and software, and what specifically differentiates NovaEdge from the three boards launched in the last six months [S4]?
10. **Deal terms.** Is the $20M valuation pre- or post-money, what is the current cap table including the $2.1M seed round [S1], and is the $5M sized to a defined operating plan — the pack shows $95,000/month burn on 8 months of runway [S2], but no post-raise plan for what $5M buys?
11. **Runway extension options.** Beyond the Series A, are there non-dilutive or bridge options, and what would the company do at month 8 if the Series A does not close [S2]?