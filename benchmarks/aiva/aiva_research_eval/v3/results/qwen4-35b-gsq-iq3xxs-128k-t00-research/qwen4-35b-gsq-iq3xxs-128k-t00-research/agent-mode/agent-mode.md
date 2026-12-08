## Answer

Buy the **NovaBoard X1** ($89, 8 GB LPDDR4, 15 W, ships in 2 weeks) if the target model is SmolLM2-1.7B or smaller, and treat it as the default choice for a home server [S1][S2]. Choose the **Helio Compute Module** ($149, 12 TOPS, 16 GB LPDDR5, 25 W) only if you specifically want a 4B model for coding work and can accept a 6-week backordered wait [S1][S3].

The deciding factor is not raw NPU throughput but the model you actually intend to run: SmolLM2-1.7B needs 2 GB RAM and "suits a home assistant," which the NovaBoard X1's 8 GB covers comfortably [S1][S2]. A 4B model needs 4 GB RAM (or 3 GB, per the conflicting source) and is "slower on edge hardware" regardless of board [S3] — so the extra 4 TOPS and 8 GB of the Helio buys headroom, not a different class of experience. Do not plan around a 70B model: it needs a data centre and cannot run on a home server at all [S4].

## Evidence

**Boards [S1]**
- NovaBoard X1: NPU 6 TOPS per datasheet, **8 TOPS per an independent review** — the two figures disagree and both are in the pack. 8 GB LPDDR4, 15 W, $89, ships in 2 weeks.
- Helio Compute Module: NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered).
- The Helio is roughly 1.7× the price and ~1.67× the power of the NovaBoard X1, with 2× the memory and 2× the nominal NPU throughput.

**Models [S2][S3][S4]**
- SmolLM2-135M: 135M parameters, runs on 1 GB RAM, handles simple text tasks but not complex reasoning [S2].
- SmolLM2-1.7B: 1.7B parameters, needs 2 GB RAM, reasons better, suits a home assistant [S2].
- 4B model: needs 4 GB RAM, better for coding, slower on edge hardware [S3]. **Disagreement:** one source claims a 4B model runs well on 3 GB, another says it needs 4 GB — the pack does not resolve which is correct [S3].
- 70B model: cloud-only, needs a data centre, cannot run on a home server; explicitly not recommended for edge use [S4]. This is a different item from the edge models above and its figures should not be read across to either board.

**Fit against memory**
- SmolLM2-135M (1 GB) and SmolLM2-1.7B (2 GB) both fit inside the NovaBoard X1's 8 GB with large margin [S1][S2].
- A 4B model at 3–4 GB also nominally fits in 8 GB, but the pack gives no measured inference speed for either board, so the fit is a capacity statement only [S1][S3].

## Briefing

**Recommendation, stated plainly.** Take the NovaBoard X1 now and run SmolLM2-1.7B. It is the cheapest option, ships in 2 weeks rather than 6, draws 15 W rather than 25 W, and its 8 GB is four times the 2 GB that SmolLM2-1.7B requires [S1][S2]. The Helio's advantages — 12 TOPS, 16 GB LPDDR5 — only pay off if you move to a 4B model, and even then the pack warns a 4B model is slower on edge hardware [S1][S3].

**Risk list**
1. **Backorder risk on the Helio.** 6 weeks and explicitly flagged as backordered [S1]. If the server is needed soon, this is the single largest schedule risk.
2. **Unresolved TOPS figure for the NovaBoard X1.** 6 TOPS (datasheet) vs 8 TOPS (independent review) [S1]. Any throughput comparison against the Helio's 12 TOPS carries this uncertainty.
3. **Unresolved RAM figure for a 4B model.** 3 GB vs 4 GB [S3]. If you size memory tightly around a 4B model, you are sizing against a contested number.
4. **Power and cost step-up.** Moving to the Helio raises draw from 15 W to 25 W and price from $89 to $149 [S1] — relevant for an always-on home server.
5. **Ceiling.** The 70B tier is unreachable on either board; it is data-centre-only [S4]. Neither purchase buys a path to it.

**Concrete improvement.** Before committing, run a two-step test on the NovaBoard X1: benchmark SmolLM2-1.7B first (the pack's stated home-assistant fit, 2 GB RAM) [S2], then attempt a 4B model to measure how bad the "slower on edge hardware" penalty actually is on 8 GB [S3]. If the 4B result is unacceptable, the Helio's 12 TOPS and 16 GB become a justified upgrade rather than a speculative one [S1]. This converts the 6-vs-8 TOPS and 3-vs-4 GB ambiguities [S1][S3] from decision blockers into measured facts.

**What not to do.** Do not budget for or wait on a 70B model — the pack rules it out for edge use outright [S4]. Do not treat the Helio's 12 TOPS as automatically meaning a better assistant experience, since the pack ties model quality to parameter count and RAM, not to TOPS [S2][S3].

## Open questions

- Which model does the user actually want: a simple text assistant (SmolLM2-135M), a reasoning home assistant (SmolLM2-1.7B), or a coding model (4B)? The recommendation flips between boards depending on this [S2][S3].
- Is the NovaBoard X1's NPU 6 TOPS or 8 TOPS? The datasheet and the independent review disagree, and the pack offers no tiebreaker [S1].
- Does a 4B model need 3 GB or 4 GB of RAM? Two sources in the pack conflict [S3].
- Does the Helio's 6-week backorder hold, or slip? Only one ship date is given [S1].
- How much slower is a 4B model on each board in practice? The pack says only "slower on edge hardware" without numbers for either board [S3].
- Does LPDDR4 vs LPDDR5 memory type affect inference speed on these boards? The pack lists the memory types [S1] but says nothing about their relative effect.
- Is 25 W acceptable for continuous 24/7 operation in the user's setup? The pack gives the figure but no thermal or idle-draw data [S1].