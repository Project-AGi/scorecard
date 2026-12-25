## Answer
For a home server running local language models, the Helio Compute Module is the stronger choice for performance, featuring a 12 TOPS NPU and 16 GB LPDDR5 memory compared to the NovaBoard X1 [S1]. However, the NovaBoard X1 is sufficient for the SmolLM2-1.7B model, which requires only 2 GB RAM [S2]. You should avoid the 70B model as it requires a data centre and cannot run on a home server [S4].

## Evidence
The NovaBoard X1 is priced at $89 with 8 GB LPDDR4 and a 6 TOPS NPU per datasheet [S1]. The Helio Compute Module costs $149 with 16 GB LPDDR5 and a 12 TOPS NPU [S1]. SmolLM2-135M runs on 1 GB RAM but handles only simple text tasks [S2]. SmolLM2-1.7B needs 2 GB RAM and suits a home assistant [S2]. A 4B model is better for coding but slower on edge hardware [S3].

## Briefing
I recommend the Helio Compute Module to ensure compatibility with larger models, noting it ships in 6 weeks [S1]. A key risk is the ambiguity regarding the 4B model's minimum RAM; one source claims a 4B model runs well on 3 GB, while another says it needs 4 GB [S3]. If you prioritize lower cost, the NovaBoard X1 is viable for the 1.7B model [S2]. The 70B model is strictly not for edge use [S4].

## Open questions
Does the 4B model consistently require 4 GB or is the 3 GB requirement valid [S3]? How does the shipping delay of the Helio Compute Module impact immediate deployment needs [S1]? Are there other edge-optimized models between 1.7B and 4B parameters [S2]?