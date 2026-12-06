# Due-diligence summary — NovaEdge Inc.

## Overview

NovaEdge Inc. is an edge-AI hardware startup with 12 employees, which raised a $2.1M seed round in 2025 and is now seeking a $5M Series A at a $20M valuation [S1]. The company's own pitch deck claims 40 percent month-over-month revenue growth and a $50M pipeline [S1]. The independent financial summary in the pack is unaudited and reports 2025 revenue of $180,000, a burn rate of $95,000 per month, and 8 months of cash runway at current burn [S2].

Two things frame everything below. First, the source pack contains two different tiers of evidence — a self-reported pitch deck [S1] and an unaudited financial summary [S2] — and they do not tell a consistent story about scale (see Financials). Second, the pack contains **no photographs and no field notes**, so no visual verification of the flagship board, its assembly, or its lab/bench setup was possible; every statement in this report rests on the four text sources only.

The product at issue is a single flagship board whose NPU driver is closed-source and licensed from a third party [S3]. The competitive backdrop is deteriorating: three competitors launched comparable boards in the last six months and average selling prices in the segment fell 15 percent year over year, while NovaEdge has no patents filed [S4].

## Financials

| Metric | Value | Source |
|---|---|---|
| Seed raised (2025) | $2.1M | [S1] |
| Series A sought | $5M at $20M valuation | [S1] |
| 2025 revenue (unaudited) | $180,000 | [S2] |
| Claimed revenue growth | 40% month-over-month | [S1] |
| Stated pipeline | $50M | [S1] |
| Monthly burn | $95,000 | [S2] |
| Cash runway at current burn | 8 months | [S2] |
| Largest customer share of revenue | 60% | [S2] |
| Employees | 12 | [S1], [S3] |

**The growth claim and the revenue figure do not reconcile on their face.** [S1] claims 40 percent month-over-month revenue growth; [S2] reports $180,000 of revenue for the whole of 2025. These are not strictly contradictory — 40 percent MoM compounding is roughly a doubling every two months, so a company could start 2025 near zero and still end the year with a modest annual total — but the pack gives no monthly revenue series, so the claim cannot be tested against the audited-grade number. Working the arithmetic from [S2] alone: if 40 percent MoM growth held across all twelve months of 2025, the full-year total of $180,000 would imply a January figure of roughly $1.3k and a December figure of roughly $64k, i.e. an exit run-rate near $765k annualised. That is the most generous reading available from the pack, and it is an inference, not a stated fact. The conservative reading is simply that [S1]'s growth claim is unverified and [S2]'s $180,000 is the only hard revenue number in the pack.

**Pipeline versus revenue.** The $50M pipeline [S1] is roughly 278 times the $180,000 of 2025 revenue [S2]. The pack says nothing about pipeline age, stage, win rate, or how much of it is qualified, so the pipeline should be treated as an aspiration until converted.

**Implied cash position.** [S2] states 8 months of runway at $95,000 per month, which implies roughly $760k of cash on hand. This is derived arithmetic from [S2], not a figure stated in the pack, and it should be confirmed against a bank statement.

**Valuation.** At a $20M valuation against $180,000 of 2025 revenue [S1][S2], the deal prices at roughly 111 times trailing revenue. The pack does not state whether $20M is pre- or post-money, which changes the dilution from the $5M raise materially (about 20 percent of the company if pre-money, 25 percent if post-money).

**Burn coverage.** $5M at the current $95,000 monthly burn [S1][S2] would fund roughly 52 months at a flat burn rate — but the pack gives no reason to expect flat burn, and the key-person and licensing exposures below are exactly the kind of items that force hiring.

## Risks

1. **Customer concentration.** The largest customer is 60 percent of revenue [S2]. Losing that single account removes most of the top line at a moment when the company is asking for growth capital.

2. **Single-source dependency on a licensed driver.** The flagship board's NPU driver is closed-source and licensed from a third party; the license renews annually and the licensor has already raised prices twice [S3]. NovaEdge therefore does not control the cost or the continuity of a core component of its own product, and it has no contractual multi-year protection described in the pack.

3. **Key-person risk on that same driver.** Two of the 12 employees are the only people who can maintain the driver [S3]. That is a 17 percent-of-headcount single point of failure sitting directly on top of the licensing dependency in item 2 — if either leaves, or if the licensor declines to renew, the flagship board is at risk.

4. **Price compression with no defensive IP.** Three competitors launched comparable boards in the last six months and segment average selling prices fell 15 percent year over year [S4]. NovaEdge has no patents filed [S4], so it has no patent-based barrier to slow that compression, and its most important software component is licensed rather than owned [S3].

5. **Runway versus financing timeline.** Eight months of runway [S2] is a short window in which to close a $5M Series A [S1]. A slipped process converts directly into a down-round or bridge negotiation from a weak position.

6. **Financial reporting quality.** The financial summary is explicitly unaudited [S2], and the growth claim comes from the founders' own deck [S1]. Nothing in the pack is independently verified.

7. **Pipeline conversion.** A $50M pipeline against $180,000 of realised revenue [S1][S2] means the investment case rests almost entirely on conversions that have not yet happened.

## Open questions

- **Reconcile the growth claim with the revenue figure.** Provide the monthly revenue series for 2025 so the 40 percent month-over-month claim in [S1] can be checked against the $180,000 total in [S2]. If the claim is based on a small base in a single late-quarter month, say so explicitly.
- **What is the $20M valuation — pre- or post-money?** [S1] does not say, and the answer changes dilution on the $5M raise by roughly five percentage points.
- **What are the terms of the NPU driver licence?** [S3] states annual renewal and two price increases but not the current price, the renewal notice period, change-of-control or termination clauses, or whether any source-code escrow exists. Ask for the executed agreement.
- **What is the retention position of the two driver engineers?** [S3] identifies them as the only maintainers. Ask about contracts, notice periods, equity vesting, and whether a third engineer is being trained.
- **Who is the 60 percent customer, and what is the contract term?** [S2] gives the concentration but not the counterparty, contract length, renewal date, or whether the relationship is under a purchase order or a framework agreement.
- **What is the actual composition of the $50M pipeline?** [S1] gives a single number. Ask for stage breakdown, age, and win rate on closed deals to date.
- **What is the gross margin trajectory under 15 percent ASP compression?** [S4] reports the price decline; the pack contains no cost-of-goods data, so it is unknown whether NovaEdge can absorb it — particularly given that the licensor has raised prices twice [S3].
- **Is there a patent strategy?** [S4] confirms none filed. Ask whether any filings are planned and what the freedom-to-operate position is on the licensed driver.
- **Confirm the cash balance.** [S2] implies roughly $760k from its runway and burn figures; verify against a bank statement and confirm there are no undisclosed liabilities or commitments.
- **Obtain the board itself for inspection.** No photographs or field notes accompanied this pack, so the physical product — board revision, connector layout, thermal design, and any visible rework or component substitutions — has not been examined at all.