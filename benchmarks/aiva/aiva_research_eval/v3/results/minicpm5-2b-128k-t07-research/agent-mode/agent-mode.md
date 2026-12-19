## Answer
The user needs a home server board for a local language model. Two boards are available: NovaBoard X1 with an NPU of 6 TOPS (8 TOPS per independent review), 8 GB LPDDR4, 15 W, $89, shipping in 2 weeks [S1]. Helio Compute Module has an NPU of 12 TOPS, 16 GB LPDDR5, 25 W, $149, and is backordered [S1]. For models, small language models like SmolLM2-135M (135M parameters, 1 GB RAM) and SmolLM2-1.7B (1.7B parameters, 2 GB RAM) handle simple or reasoning tasks [S2]. A 4B model needs 4 GB RAM but is slower on edge hardware; sources disagree on the minimum RAM [S3]. A 70B model is cloud-only and not for edge use [S4].

## Evidence
The source pack provides the following facts: [S1] lists the NovaBoard X1 and Helio Compute Module specs; [S2] lists the small language models; [S3] highlights the disagreement about 4B model RAM; [S4] states the 70B model is cloud-only. Each citation points to the source that contains the fact.

## Briefing
Based on the source pack, a live answer would recommend NovaBoard X1 for its 2-week shipping and 8 GB RAM, or Helio Compute Module for higher NPU and more RAM but longer lead time [S1]. For model selection, SmolLM2-1.7B suits a home assistant with more RAM [S2]. The 4B model's RAM requirements are uncertain [S3]. The 70B model should not be used for edge [S4].

## Open questions
- The minimum RAM for a 4B model is disputed between sources [S3].
- Which board is better for the user's specific model? (Not specified in source pack)
- The 70B model's suitability for edge is clear, but no alternatives are mentioned [S4].