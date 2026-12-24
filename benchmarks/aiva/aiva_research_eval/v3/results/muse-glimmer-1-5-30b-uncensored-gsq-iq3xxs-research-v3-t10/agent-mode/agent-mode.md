## Answer

For a home server board for a local language model, recommend the NovaBoard X1 [S1]. It has 8 GB LPDDR4, which covers SmolLM2-1.7B, which needs 2 GB RAM and suits a home assistant [S2], at $89, 15 W, and shipping in 2 weeks [S1].

The Helio Compute Module is the more capable alternative, with 12 TOPS, 16 GB LPDDR5, and 25 W, but it costs $149 and ships in 6 weeks because it is backordered [S1]. Do not choose the 70B cloud-only model for this use: it needs a data centre and cannot run on a home server [S4].

## Evidence

- **NovaBoard X1:** 8 GB LPDDR4, 15 W, $89, ships in 2 weeks [S1]. Its NPU is reported as 6 TOPS per datasheet and 8 TOPS per independent review [S1] — the two figures disagree, so both should be stated rather than picking one.
- **Helio Compute Module:** 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered) [S1].
- **SmolLM2-135M:** 135 million parameters, runs on 1 GB RAM, handles simple text tasks but not complex reasoning [S2].
- **SmolLM2-1.7B:** 1.7 billion parameters, needs 2 GB RAM, reasons better and suits a home assistant [S2].
- **4B model:** Better for coding, but slower on edge hardware [S3]. The sources disagree on minimum RAM: one claims a 4B model runs well on 3 GB, another says it needs 4 GB [S3]. The report should not silently pick one value.
- **70B model:** Cloud-only, needs a data centre, and cannot run on a home server [S4].

## Briefing

The NovaBoard X1 is the practical starting point because its 8 GB meets the 2 GB requirement for SmolLM2-1.7B [S2] and its stated 3 GB or 4 GB requirement for a 4B model [S3], while being cheaper, lower-power, and faster to ship than the Helio Compute Module [S1]. The Helio provides double the RAM of the NovaBoard X1 — 16 GB versus 8 GB — and a higher stated NPU figure, 12 TOPS versus 6 TOPS per datasheet or 8 TOPS per independent review [S1], but at higher cost, higher power, and a 6-week backordered wait [S1].

Model choice should stay within edge-suitable options. SmolLM2-135M is only for simple text tasks and not complex reasoning [S2], whereas SmolLM2-1.7B reasons better and suits a home assistant [S2]. A 4B model is better for coding but slower on edge hardware [S3]. The 70B model should be excluded from edge recommendations because it needs a data centre [S4].

## Open questions

- Is the NovaBoard X1 NPU 6 TOPS, as per the datasheet, or 8 TOPS, as per the independent review [S1]?
- Is the minimum RAM for a 4B model 3 GB or 4 GB [S3] — this determines whether a 4B model should be planned on the NovaBoard X1's 8 GB or deferred?
- Is coding performance more important than the slower edge performance of a 4B model [S3], or should SmolLM2-1.7B be prioritised for home-assistant reasoning [S2]?
- Is a 6-week backordered wait for the Helio Compute Module acceptable, given its $149 price and 25 W versus the NovaBoard X1's $89, 15 W, and 2-week shipping [S1]?