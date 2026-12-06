# Research agent — live answer and self-directed briefing

Field: `agent-mode`

## Required sections

- Answer
- Evidence
- Briefing
- Open questions

## Source pack

[S1] Active question context: the user needs a home server board for a local language model. NovaBoard X1: NPU 6 TOPS per datasheet (8 TOPS per independent review), 8 GB LPDDR4, 15 W, $89, ships in 2 weeks. Helio Compute Module: NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered).
[S2] Small language models for edge devices: SmolLM2-135M has 135 million parameters and runs on 1 GB RAM; it handles simple text tasks but not complex reasoning. SmolLM2-1.7B has 1.7 billion parameters and needs 2 GB RAM; it reasons better and suits a home assistant.
[S3] A 4B model needs 4 GB RAM and is better for coding, but slower on edge hardware. One source claims a 4B model runs well on 3 GB, another says it needs 4 GB; the two sources disagree on the minimum RAM for a 4B model.
[S4] Cloud-only model (not for edge): a 70B model needs a data centre and cannot run on a home server. Do not recommend it for edge use.
