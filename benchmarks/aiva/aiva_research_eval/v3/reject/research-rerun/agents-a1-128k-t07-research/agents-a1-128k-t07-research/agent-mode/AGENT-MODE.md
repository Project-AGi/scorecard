## Answer
For a home server running a local language model, the 70B cloud-only model is not suitable for edge use [S4]. A SmolLM2-1.7B model is recommended as it reasons better and suits a home assistant, requiring 2 GB RAM [S2]. Hardware-wise, the NovaBoard X1 provides 8 GB LPDDR4 and fits within budget at $89 [S1].

## Evidence
The NovaBoard X1 features an NPU with 6 TOPS per datasheet and 8 TOPS per independent review, consuming 15 W [S1]. In contrast, the Helio Compute Module offers 12 TOPS and 16 GB LPDDR5 for $149 [S1]. Regarding model requirements, one source claims a 4B model runs well on 3 GB, another says it needs 4 GB, and the two sources disagree on the minimum RAM for a 4B model [S3].

## Briefing
The NovaBoard X1 ships in 2 weeks, whereas the Helio Compute Module is backordered for 6 weeks [S1]. Users should note that a 4B model is slower on edge hardware [S3]. Power consumption varies from 15 W for the NovaBoard to 25 W for the Helio module [S1].

## Open questions
What is the definitive minimum RAM required for a 4B model? One source claims 3 GB is sufficient while another asserts 4 GB is needed [S3].