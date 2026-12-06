## Answer
For a home server board running a local language model, the NovaBoard X1 is the practical immediate choice, while the Helio Compute Module is the higher-headroom option if you can wait. The NovaBoard X1 costs $89, draws 15 W, and ships in roughly two weeks, making it well matched to a SmolLM2-1.7B home assistant workload [S1][S2]. The Helio Compute Module offers 12 TOPS and 16 GB LPDDR5 for $149 but is currently backordered with a six-week ship window [S1]. My recommendation is to deploy the NovaBoard X1 for a home assistant now, and only move to the Helio Compute Module later if you need to run coding-focused 4B models and can accept the higher power draw and longer wait [S1][S3].

## Evidence
- **NovaBoard X1:** NPU rated at 6 TOPS per the datasheet (8 TOPS per an independent review), 8 GB LPDDR4, 15 W, $89, ships in 2 weeks [S1].
- **Helio Compute Module:** NPU with 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks and is currently backordered [S1].
- **Edge model fit:** SmolLM2-135M has 135 million parameters, runs on 1 GB RAM, handles simple text tasks, but not complex reasoning [S2]. SmolLM2-1.7B has 1.7 billion parameters, needs 2 GB RAM, reasons better, and suits a home assistant [S2].
- **4B workload:** A 4B model needs 4 GB RAM, is better for coding, but is slower on edge hardware [S3].
- **Cloud-only exclusion:** The 70B model needs a data centre and cannot run on a home server, so it is not recommended for edge use [S4].

## Briefing
Grounded in the source pack, the recommended deployment is the NovaBoard X1 running SmolLM2-1.7B as a home assistant. This pairing stays comfortably inside the board's 8 GB LPDDR4 capacity while matching the model's 2 GB RAM requirement [S1][S2]. Key risks and judgements to track:
- **NPU spec variance:** The NovaBoard X1's NPU is listed as 6 TOPS in the datasheet but 8 TOPS in an independent review; verify which figure applies before sizing inference workloads [S1].
- **Supply timing:** The Helio Compute Module is backordered at six weeks; if immediate deployment is required, the NovaBoard X1 is the only reliably available option [S1].
- **Workload ceiling:** If coding generation becomes necessary, a 4B model will be slower on edge hardware and will consume most of the NovaBoard's 8 GB RAM; the Helio Compute Module's 16 GB LPDDR5 would be the better fit despite the wait [S1][S3].
- **Not viable:** A 70B cloud-only model should be excluded from the home server plan entirely, as it requires data-centre infrastructure [S4].

## Open questions
- What is the true minimum RAM for a 4B model? One source claims it runs well on 3 GB, while another says it needs 4 GB; the two sources disagree on the minimum RAM for a 4B model [S3].
- Which NPU figure is authoritative for the NovaBoard X1: the 6 TOPS in the official datasheet or the 8 TOPS from the independent review [S1]?
- Will the Helio Compute Module's backordered six-week ship window shorten, or should procurement plan around the NovaBoard X1 for the foreseeable future [S1]?
- Beyond SmolLM2-1.7B for home assistant use, are there other edge-optimized models that bridge the gap between simple text tasks and the slower 4B coding workloads [S2][S3]?