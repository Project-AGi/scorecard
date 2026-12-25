## Answer
For a home server running a local language model, the NovaBoard X1 is the practical immediate option: it ships in 2 weeks, costs $89, uses 15 W, and has 8 GB LPDDR4 [S1]. Its 8 GB memory is sufficient for the 2 GB SmolLM2-1.7B model [S2] and also covers both reported minimums for a 4B model, 3 GB and 4 GB [S3]. The Helio Compute Module is the stronger hardware option, with 12 TOPS NPU, 16 GB LPDDR5, and 25 W, but it costs $149 and is backordered for 6 weeks [S1]. A 70B model should not be recommended for this home server because it needs a data centre and cannot run on a home server [S4].

## Evidence
- NovaBoard X1: NPU 6 TOPS per datasheet, 8 TOPS per independent review; 8 GB LPDDR4; 15 W; $89; ships in 2 weeks [S1].
- Helio Compute Module: NPU 12 TOPS; 16 GB LPDDR5; 25 W; $149; ships in 6 weeks and is backordered [S1].
- SmolLM2-135M: 135 million parameters; runs on 1 GB RAM; handles simple text tasks but not complex reasoning [S2].
- SmolLM2-1.7B: 1.7 billion parameters; needs 2 GB RAM; reasons better and suits a home assistant [S2].
- 4B model: better for coding; slower on edge hardware; minimum RAM is disputed, with one source claiming 3 GB and another saying 4 GB [S3].
- 70B model: needs a data centre; cannot run on a home server; do not recommend for edge use [S4].

## Briefing
The user needs a home server board for a local language model. The source pack supports two edge boards and several model sizes. The SmolLM2-1.7B model is a suitable home-assistant option because it needs only 2 GB RAM and reasons better than the 135M model [S2]. A 4B model is better for coding but is slower on edge hardware, and its minimum RAM is disputed: one source says 3 GB, while another says 4 GB [S3]. The 70B model is excluded because it is cloud-only and cannot run on a home server [S4].

Between the boards, NovaBoard X1 is lower cost, lower power, and available in 2 weeks [S1]. Helio Compute Module has the higher NPU rating and more memory, but it is more expensive and backordered [S1]. The concrete recommendation is: choose NovaBoard X1 if the user needs the home server now and wants to run a 1.7B model or a 4B model within 8 GB RAM; choose Helio Compute Module if the user can wait 6 weeks and wants the 16 GB LPDDR5 and 12 TOPS NPU for greater hardware headroom [S1].

## Open questions
- Which model size is required: 135M, 1.7B, or 4B? [S2][S3]
- Can the user wait 6 weeks for the backordered Helio Compute Module? [S1]
- Which NovaBoard X1 NPU figure should be treated as reliable: 6 TOPS per datasheet or 8 TOPS per independent review? [S1]
- What is the true minimum RAM for a 4B model: 3 GB or 4 GB? [S3]
- Will the slower edge-hardware performance of a 4B model meet the user’s latency needs? [S3]