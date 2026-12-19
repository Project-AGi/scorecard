## Answer

A home server board for a local language model should balance NPU performance, memory, power, cost, and delivery speed. The NovaBoard X1 provides an NPU rated at 6 TOPS (datasheet) or 8 TOPS (independent review) [S1], 8 GB LPDDR4, 15 W, $89, and ships in 2 weeks [S1]. The Helio Compute Module provides an NPU of 12 TOPS, 16 GB LPDDR5, 25 W, $149, and ships in 6 weeks (backordered) [S1]. For model fit, SmolLM2-135M (135M parameters) runs on 1 GB RAM but handles only simple text tasks [S2]; SmolLM2-1.7B (1.7B parameters) needs 2 GB RAM, reasons better, and suits a home assistant [S2]. A 4B model is better for coding but slower on edge hardware [S3], and a 70B model cannot run on a home server [S4].

## Evidence

[S1] NovaBoard X1: NPU 6 TOPS per datasheet (8 TOPS per independent review), 8 GB LPDDR4, 15 W, $89, ships in 2 weeks. Helio Compute Module: NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered) [S1].

[S2] SmolLM2-135M: 135 million parameters, runs on 1 GB RAM, handles simple text tasks. SmolLM2-1.7B: 1.7 billion parameters, needs 2 GB RAM, reasons better, suits a home assistant [S2].

[S3] A 4B model needs 4 GB RAM and is better for coding, but slower on edge hardware [S3]. The source pack also notes a disagreement: one source claims a 4B model runs well on 3 GB, another says it needs 4 GB [S3].

[S4] A 70B model needs a data centre and cannot run on a home server; it should not be recommended for edge use [S4].

## Briefing

Recommend the NovaBoard X1 for most home-server scenarios: $89, 8 GB LPDDR4, 15 W, 2-week ship, sufficient for SmolLM2-1.7B (2 GB) and a 4B model (4 GB under the stricter claim) [S1][S3]. Choose the Helio Compute Module only if 16 GB RAM is required and a 6-week backorder wait is acceptable [S1]. Avoid the 70B cloud-only model [S4]. Note the RAM discrepancy for 4B models; confirm your model's actual requirement before committing to a board with only 8 GB [S3].

## Open questions

1. Does the user need more than 4 GB RAM for their intended model, given the disagreement on whether 3 GB suffices for a 4B model? [S3]
2. Is the 6-week backorder for the Helio Compute Module acceptable, or should the NovaBoard X1 be the sole consideration? [S1]
3. Does the user want NPU-accelerated inference (TOPS) or CPU-only operation, as the boards' NPU specs differ? [S1]
4. Which specific local model (e.g., SmolLM2-1.7B vs. a 4B variant) will be run, since RAM requirements and coding suitability vary by model? [S2][S3]