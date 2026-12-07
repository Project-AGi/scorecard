## Answer

For a home server board running a local language model, I recommend the **NovaBoard X1**. It costs $89, draws 15 W, ships in 2 weeks, and its 8 GB LPDDR4 memory can accommodate the models discussed here — SmolLM2-135M (1 GB RAM), SmolLM2-1.7B (2 GB RAM), and a 4B model (4 GB RAM) [S1][S2][S3]. The Helio Compute Module is the more powerful alternative (12 TOPS, 16 GB LPDDR5), but it is backordered at $149 with a 6-week ship time [S1]. For the models in scope, the NovaBoard X1 offers the better balance of cost, availability, and power efficiency.

## Evidence

- The NovaBoard X1 is priced at $89, consumes 15 W, ships in 2 weeks, and has 8 GB LPDDR4 with an NPU rated at 6 TOPS per the datasheet [S1].
- The Helio Compute Module is priced at $149, consumes 25 W, ships in 6 weeks (backordered), and has 16 GB LPDDR5 with a 12 TOPS NPU [S1].
- SmolLM2-135M has 135 million parameters, runs on 1 GB RAM, and handles simple text tasks but not complex reasoning [S2].
- SmolLM2-1.7B has 1.7 billion parameters, needs 2 GB RAM, reasons better, and suits a home assistant [S2].
- A 4B model needs 4 GB RAM, is better for coding, but is slower on edge hardware [S3].
- The 70B model requires a data centre and cannot run on a home server; it should not be recommended for edge use [S4].

## Briefing

The NovaBoard X1 is the recommended board for the home server language model. Key considerations:

- **Cost and availability**: At $89 with a 2-week ship time, it is the more accessible option compared to the Helio Compute Module, which is backordered at $149 with a 6-week wait [S1].
- **Memory headroom**: With 8 GB LPDDR4, the NovaBoard X1 can run SmolLM2-1.7B (2 GB RAM) and a 4B model (4 GB RAM) with room to spare [S2][S3].
- **Power efficiency**: At 15 W, it is more power-efficient than the Helio Compute Module's 25 W [S1].
- **NPU performance**: The NovaBoard X1 delivers 6 TOPS per the datasheet (8 TOPS per independent review), adequate for the edge models in scope [S1][S3].

Risks and caveats:
- The NovaBoard X1's NPU TOPS figure is contested: the datasheet states 6 TOPS while an independent review reports 8 TOPS [S1].
- A 4B model is slower on edge hardware, so performance expectations should be managed [S3].
- The 70B cloud-only model is not viable for a home server and should be excluded from consideration [S4].

## Open questions

- Does the user need the 4B model's coding capabilities, or would SmolLM2-1.7B suffice for their home assistant use case? [S2][S3]
- Given the disagreement on minimum RAM for a 4B model — one source claims 3 GB, another claims 4 GB — how much headroom is truly needed for the intended workload? [S3]
- Is the 6-week wait and higher price of the Helio Compute Module justified by the need for 16 GB RAM and 12 TOPS, or will the NovaBoard X1's 8 GB and 6 TOPS be sufficient? [S1]
- Will the NovaBoard X1's NPU (6 TOPS datasheet / 8 TOPS independent review) provide acceptable inference speed for the chosen model, or is a dedicated NPU a bottleneck? [S1][S3]