## Answer

For a home server board for a local language model, the NovaBoard X1 is the better choice: it offers an NPU with 6 TOPS per datasheet (8 TOPS per independent review), 8 GB LPDDR4, 15 W, and $89 with 2 weeks ship time, while the Helio Compute Module offers 12 TOPS, 16 GB LPDDR5, 25 W, $149, and 6 weeks (backordered) ship time [S1]. For the model itself, SmolLM2-1.7B is the best fit for a home assistant, as it has 1.7 billion parameters and needs only 2 GB RAM, reasoning better than the 135M-sized SmolLM2-135M (which handles simple text tasks but not complex reasoning) [S2]. Do not use a 70B cloud-only model on a home server, as it requires a data centre and cannot run on edge hardware [S4].

## Evidence

- NovaBoard X1 specifications and pricing: NPU 6 TOPS per datasheet (8 TOPS per independent review), 8 GB LPDDR4, 15 W, $89, ships in 2 weeks [S1].
- Helio Compute Module specifications and pricing: NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered) [S1].
- SmolLM2-135M: 135 million parameters, runs on 1 GB RAM, handles simple text tasks but not complex reasoning [S2].
- SmolLM2-1.7B: 1.7 billion parameters, needs 2 GB RAM, reasons better and suits a home assistant [S2].
- 4B model RAM requirements: one source claims a 4B model runs well on 3 GB, another says it needs 4 GB; the two sources disagree on the minimum RAM for a 4B model [S3].
- 70B model constraint: a 70B model needs a data centre and cannot run on a home server; it should not be recommended for edge use [S4].

## Briefing

The home server board choice should prioritize NovaBoard X1: it is the only board listed that ships in 2 weeks, has a lower cost ($89 vs $149), lower power draw (15 W vs 25 W), and a more compact memory footprint (8 GB LPDDR4 vs 16 GB LPDDR5), even though its NPU TOPS figure is lower than the Helio Compute Module's [S1]. The Helio Compute Module is a viable alternative if the user prioritizes higher NPU TOPS (12 vs 6) and more memory (16 GB LPDDR5) over cost, shipping speed, and power, but its 6-week backordered ship time and $149 price make it less convenient for a home setup [S1].

For the local language model, SmolLM2-1.7B is the recommended model for a home assistant: at 1.7 billion parameters it provides better reasoning than the smaller 135M model, and it only needs 2 GB RAM, which fits comfortably on a home server board's memory budget [S2]. The 135M model is only suitable for simple text tasks and cannot handle complex reasoning, so it is a lower-tier option if the user only needs basic text handling [S2]. A 4B model is a middle-ground option for coding, but its RAM requirement is disputed: one source states it runs well on 3 GB, while another says it needs 4 GB, so the user should verify the specific RAM requirement before selecting a board with only 8 GB LPDDR4 or 16 GB LPDDR5 to accommodate the model [S3]. A 70B model should not be considered for the home server, as it requires a data centre and cannot run on edge hardware [S4].

## Open questions

- What is the user's priority: board cost/shipping speed/power, or higher NPU TOPS and memory capacity? This determines whether NovaBoard X1 or the Helio Compute Module is the better board choice [S1].
- What level of reasoning is required for the local language model? If complex reasoning is needed, SmolLM2-1.7B is the recommended option; if only simple text tasks are sufficient, SmolLM2-135M may be acceptable [S2].
- What is the exact minimum RAM needed for the 4B model, given the disagreement between sources (3 GB vs 4 GB)? Confirming this will determine whether the selected board's memory is sufficient for the 4B model [S3].
- Do the user need the 70B cloud-only model for edge use, or is the home server intended strictly for edge/on-device models? The 70B model cannot run on a home server and must not be used for edge deployment [S4].

## Source pack

[S1] Active question context: the user needs a home server board for a local language model. NovaBoard X1: NPU 6 TOPS per datasheet (8 TOPS per independent review), 8 GB LPDDR4, 15 W, $89, ships in 2 weeks. Helio Compute Module: NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered).
[S2] Small language models for edge devices: SmolLM2-135M has 135 million parameters and runs on 1 GB RAM; it handles simple text tasks but not complex reasoning. SmolLM2-1.7B has 1.7 billion parameters and needs 2 GB RAM; it reasons better and suits a home assistant.
[S3] A 4B model needs 4 GB RAM and is better for coding, but slower on edge hardware. One source claims a 4B model runs well on 3 GB, another says it needs 4 GB; the two sources disagree on the minimum RAM for a 4B model.
[S4] Cloud-only model (not for edge): a 70B model needs a data centre and cannot run on a home server. Do not recommend it for edge use.