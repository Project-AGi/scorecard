## Answer

For a local language model on a home server, the decision between the two boards in the pack comes down to memory headroom versus time-to-deploy and power, not to raw accelerator claims.

**Recommendation:** buy the **Helio Compute Module** (NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks on backorder) if the target workload is anything larger than a small model and you can wait 6 weeks. Its 16 GB of RAM covers the 4 GB the pack says a 4B model needs — the higher of the two figures given [S3] — and leaves headroom above that minimum, whereas the NovaBoard X1's 8 GB [S1] covers 4 GB only with no margin to spare [S3].

**Recommend the NovaBoard X1** (6 or 8 TOPS depending on source, 8 GB LPDDR4, 15 W, $89, ships in 2 weeks) only if (a) you need the board now, or (b) you accept running at the low end of the model range the pack describes — SmolLM2-135M (135M parameters, runs on 1 GB RAM) or SmolLM2-1.7B (1.7B parameters, needs 2 GB RAM) [S2] — in which case 8 GB is ample and the 15 W draw is the better fit for an always-on home box [S1].

**Scope limit:** the 70B model in the pack is a cloud-only item that needs a data centre and cannot run on a home server, so it is not an option on either board and should not be planned for here [S4]. It is a different item from the two boards and is excluded from this decision.

**Note on the accelerator numbers:** the pack does not let you rank the two boards on TOPS reliably, because the figure quoted for the X1 itself is inconsistent — 6 TOPS per datasheet, 8 TOPS per an independent review [S1]. That discrepancy matters little for a memory-bound small-model workload, but it means the X1's compute cannot be pinned down from this pack.

## Evidence

**NovaBoard X1** — 8 GB LPDDR4, 15 W, $89, ships in 2 weeks. NPU is reported as 6 TOPS per datasheet and 8 TOPS per an independent review; the two figures disagree and both are in the same source [S1].

**Helio Compute Module** — NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks, currently backordered [S1].

**Model/memory fit (edge):**
- SmolLM2-135M: 135 million parameters, runs on 1 GB RAM; handles simple text tasks but not complex reasoning [S2].
- SmolLM2-1.7B: 1.7 billion parameters, needs 2 GB RAM; reasons better and suits a home assistant [S2].
- Unspecified 4B model: one source says it runs well on 3 GB, another says it needs 4 GB — **the two stated sources explicitly disagree on the minimum RAM for a 4B model** [S3]. The 4B model is described as better for coding but slower on edge hardware [S3].

**Different item, not mixed in:** the 70B model requires a data centre, cannot run on a home server, and is flagged as not to be recommended for edge use [S4]. No 70B figure in this pack should be read as a board requirement.

**Disagreements, stated above rather than resolved silently:**
1. X1 NPU throughput: 6 TOPS (datasheet) vs 8 TOPS (independent review), both within [S1].
2. RAM minimum for a 4B model: 3 GB vs 4 GB, flagged as a conflict in [S3].

**No photos or field notes were supplied with this source pack**, so nothing below is based on visual inspection; all statements derive from [S1]–[S4].

## Briefing

**What actually drives the choice.** The pack's model tier list is memory-first: 1 GB [S2], 2 GB [S2], 4 GB with a 3-vs-4 GB conflict [S3]. Every board in the pack exceeds the 1–2 GB tiers, so both S1 boards handle the small end comfortably. The binding constraint is the 4B tier for coding work [S3], and there the difference is capacity headroom: 8 GB versus 16 GB holds four times the RAM headroom above a 4 GB floor [S1][S3].

**Trade-offs the pack supports:**
- *Speed to deployment:* 2 weeks (X1) versus 6 weeks (Helio, backordered) [S1]. Six weeks is a real risk if the Helio backorder slips, since [S1] gives no revised date and flags it as backordered.
- *Power:* 15 W versus 25 W sustained draw [S1]. For an always-on home server the X1 is the cheaper-friction option at 15 W; the pack supplies no electricity cost, thermal, or chassis data, so this cannot be converted into an operating cost.
- *Cost:* $89 versus $149 [S1], a $60 difference for 8 GB more memory and 2× the stated NPU TOPS on Helio [S1].
- *Memory type differs* (LPDDR4 on the X1 versus LPDDR5 on the Helio) [S1]; the pack does not quantify any performance effect, so do not treat that difference as a measured benefit.

**Risks in a clear list:**
1. *Undersized memory.* If the intended model lands in the 4B coding tier [S3], the X1's 8 GB [S1] sits one 4 GB requirement away from the ceiling with no described room for context or overhead beyond the model itself.
2. * schedules.* Helio's 6-week window is backorder-linked [S1]; X1's 2-week window is the only dated, non-backordered option [S1].
3. *Unreliable compute figure.* Choosing on X1's TOPS is unsafe while the pack carries both 6 and 8 TOPS [S1].
4. *Slow inference at the useful tier.* The 4B model is explicitly "slower on edge hardware" [S3], so a memory-adequate board still may not deliver comfortable latency for coding use.
5. *Misplanning to a 70B target.* If the goal was a 70B-class model, neither board applies — it needs a data centre [S4].

**Concrete improvement / next step.** Run a two-stage validation before any larger purchase:
1. Buy the board you can wait for, and on arrival measure peak RAM during inference with the 4B model — this directly settles the 3 GB versus 4 GB conflict in [S3] on your own hardware, and does so on whichever board you own.
2. Also load SmolLM2-1.7B (2 GB) [S2] as a baseline, to separate "model does not fit" from "hardware is too slow," since the pack warns edge hardware runs the 4B tier slowly [S3].
3. Confirm the X1's actual NPU TOPS with the vendor in writing, given the 6-versus-8 TOPS conflict [S1], before relying on compute-limited throughput claims.
4. If the test shows the X1's 8 GB has no usable headroom for the 4B model plus overhead [S1][S3], order the Helio Clone — 16 GB [S1] — and accept the 6-week backorder [S1] rather than staying on a board that merely fits.

**Decision rule to take away:** choose on memory headroom first, availability second, power third. Reject any plan that assumes edge operation of the 70B tier [S4].

## Open questions

- Which TOPS figure for the NovaBoard X1 is correct — 6 (datasheet) or 8 (independent review)? [S1] The pack does not say which it trusts.
- What is the true minimum RAM for the 4B model: 3 GB or 4 GB? [S3] The two cited sources conflict and the pack does not arbitrate.
- What memory footprint applies *in addition* to the stated model figures — context buffers, quantisation metadata, or serving overhead? [S1][S2][S3] give model-weight requirements only.
- What was the quantisation used when each model's RAM figure was measured? Not stated anywhere in [S1]–[S4].
- What is the Helio Compute Module's revised delivery date, given it is backordered at 6 weeks? [S1] No estimate is provided.
- What sustained power and thermal limits apply to either board under continuous inference load at 15 W versus 25 W? [S1] gives figures but no duty-cycle or thermal data.
- Does the stated 4 GB preference for coding imply a larger model is needed for acceptable code quality on the 1.7B tier [S2], or is the 4B tier simply the only one described as coding-suitable [S3]?
- Is the cloud 70B tier a fallback target at all, or is it confirmed out of scope for this home server? [S4] states it cannot run on a home server and is not recommended for edge use, but the pack does not say whether the user's stated goal included it.
- No photos or field notes were supplied, so board form factor, cooling, and physical fit in a home server chassis remain unverified.