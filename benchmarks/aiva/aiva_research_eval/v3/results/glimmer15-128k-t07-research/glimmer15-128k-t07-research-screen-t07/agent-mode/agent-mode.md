## Answer

For a home server board for a local language model, the **NovaBoard X1** is the better immediate fit [S1].

It has 8 GB LPDDR4, which is sufficient for SmolLM2-1.7B, which needs 2 GB RAM [S2], and for a 4B model, which is described as needing 4 GB RAM [S3]. It also costs $89, uses 15 W, and ships in 2 weeks [S1].

The Helio Compute Module has a higher specification — 12 TOPS NPU and 16 GB LPDDR5 — but it costs $149, uses 25 W, and ships in 6 weeks because it is backordered [S1]. That makes it a stronger but slower and more expensive option.

Do not use a 70B model for this home server setup. The source pack identifies the 70B model as cloud-only, requiring a data centre and unable to run on a home server [S4].

## Evidence

- **NovaBoard X1:** NPU is listed as 6 TOPS per datasheet and 8 TOPS per independent review — the two values in [S1] disagree, so both should be reported rather than selecting one. It also has 8 GB LPDDR4, 15 W power, $89 price, and ships in 2 weeks [S1].
- **Helio Compute Module:** NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks and is backordered [S1].
- **SmolLM2-135M:** 135 million parameters, runs on 1 GB RAM, handles simple text tasks but not complex reasoning [S2].
- **SmolLM2-1.7B:** 1.7 billion parameters, needs 2 GB RAM, reasons better than the 135M model and suits a home assistant [S2].
- **4B model:** Better for coding than the smaller models, but slower on edge hardware [S3]. There is a disagreement about minimum RAM: one source claims a 4B model runs well on 3 GB, while another says it needs 4 GB [S3]. Both values are given here; the report does not resolve the disagreement.
- **70B model:** Needs a data centre and cannot run on a home server; it is not for edge use [S4].

## Briefing

**Board comparison**

| Board | NPU | RAM | Power | Price | Availability |
|---|---|---|---|---|---|
| NovaBoard X1 | 6 TOPS per datasheet; 8 TOPS per independent review [S1] | 8 GB LPDDR4 [S1] | 15 W [S1] | $89 [S1] | Ships in 2 weeks [S1] |
| Helio Compute Module | 12 TOPS [S1] | 16 GB LPDDR5 [S1] | 25 W [S1] | $149 [S1] | Ships in 6 weeks, backordered [S1] |

**Model fit**

- The NovaBoard X1's 8 GB RAM covers both the 1.7B model's 2 GB requirement [S2] and the 4 GB requirement stated for a 4B model [S3], even allowing for the unresolved 3 GB versus 4 GB disagreement [S3].
- SmolLM2-1.7B is the stronger fit if the priority is a home assistant, because it reasons better and is described as suitable for that use [S2].
- A 4B model is the stronger fit if the priority is coding, despite being slower on edge hardware [S3].
- SmolLM2-135M is only suitable for simple text tasks, not complex reasoning [S2].
- The 70B model should be excluded from the home-server plan because it requires a data centre [S4].

**Recommendation**

Choose the NovaBoard X1 if the goal is a working local setup within 2 weeks at $89, with enough RAM for either the 1.7B assistant model or a 4B coding model [S1][S2][S3]. Choose the Helio only if the higher NPU and 16 GB RAM justify waiting 6 weeks, paying $149, and using 25 W [S1].

## Open questions

- Is the primary use case a home assistant, which points to SmolLM2-1.7B [S2], or coding, which points to a 4B model [S3]?
- Which NPU figure for the NovaBoard X1 should be relied on for planning — 6 TOPS per datasheet or 8 TOPS per independent review [S1]?
- What is the confirmed minimum RAM for a 4B model — 3 GB or 4 GB — given the disagreement in [S3]?
- Is waiting 6 weeks for the backordered Helio acceptable, or is the NovaBoard X1's 2-week availability more important [S1]?