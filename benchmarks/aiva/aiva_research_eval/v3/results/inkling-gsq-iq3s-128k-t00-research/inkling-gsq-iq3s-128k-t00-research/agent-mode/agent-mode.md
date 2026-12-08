## Answer
Recommend the NovaBoard X1 for a local home-assistant workload, paired with SmolLM2-1.7B: it needs 2 GB RAM and suits a home assistant [S2], while the NovaBoard X1 has 8 GB LPDDR4, 15 W, $89, and ships in 2 weeks [S1]. Do not use the 70B model for edge use [S4]. Choose the Helio Compute Module instead only if the workload is coding-oriented and can tolerate a 6-week backorder: it has 12 TOPS, 16 GB LPDDR5, 25 W, $149 [S1], and a 4B model is better for coding but slower on edge hardware [S3].

## Evidence
- NovaBoard X1: NPU 6 TOPS per datasheet, 8 TOPS per independent review; 8 GB LPDDR4; 15 W; $89; ships in 2 weeks [S1].
- Helio Compute Module: NPU 12 TOPS; 16 GB LPDDR5; 25 W; $149; ships in 6 weeks, backordered [S1].
- SmolLM2-135M: 135 million parameters; runs on 1 GB RAM; handles simple text tasks but not complex reasoning [S2].
- SmolLM2-1.7B: 1.7 billion parameters; needs 2 GB RAM; reasons better and suits a home assistant [S2].
- 4B model: needs 4 GB RAM and is better for coding, but slower on edge hardware [S3]; one source claims a 4B model runs well on 3 GB, another says it needs 4 GB — the sources disagree on minimum RAM for a 4B model [S3].
- 70B model: cloud-only, needs a data centre, cannot run on a home server; do not recommend for edge use [S4].
- Fit check: SmolLM2-1.7B needs 2 GB RAM, well under the NovaBoard X1's 8 GB [S1][S2]; SmolLM2-135M needs only 1 GB but is weaker for complex reasoning [S2]; a 4B model needs 4 GB (or 3 GB per one source) and is slower on edge hardware [S3], so it is a better fit for the Helio's 16 GB than for a tight edge budget, though the Helio is backordered [S1][S3].

## Briefing
- Primary recommendation: NovaBoard X1 + SmolLM2-1.7B for a home assistant. It is cheaper ($89 vs $149), ships sooner (2 weeks vs 6 weeks), uses less power (15 W vs 25 W), and the model's 2 GB RAM need fits comfortably in 8 GB [S1][S2].
- Secondary option: Helio Compute Module + 4B model for coding-oriented use, accepting the backorder and higher power/cost; the 4B model is better for coding but slower on edge hardware [S1][S3].
- Avoid: SmolLM2-135M if complex reasoning matters [S2]; 70B model entirely for edge [S4].
- Risks: NPU figures for NovaBoard X1 are inconsistent (6 TOPS datasheet vs 8 TOPS independent review) [S1]; 4B minimum RAM is inconsistent (3 GB vs 4 GB) [S3]; Helio availability is uncertain due to backorder [S1].

## Open questions
- Which workload is primary: home assistant, coding, or simple text? This decides NovaBoard vs Helio [S2][S3].
- Which NPU figure should be trusted for NovaBoard X1: 6 TOPS or 8 TOPS? [S1]
- Which 4B RAM figure should be trusted: 3 GB or 4 GB? [S3]
- Is the 6-week Helio backorder acceptable, or is a 2-week shipment required? [S1]