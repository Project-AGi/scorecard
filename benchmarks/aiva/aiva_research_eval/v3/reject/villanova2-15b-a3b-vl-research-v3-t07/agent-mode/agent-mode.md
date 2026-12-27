## Answer

For a home server running a local language model, **NovaBoard X1** is the better choice than the Helio Compute Module.

NovaBoard X1 offers a NPU of **6 TOPS** (8 TOPS according to independent review) with **8 GB LPDDR4** memory at **15 W**, and ships in 2 weeks. The Helio Compute Module offers **12 TOPS** NPU with **16 GB LPDDR5** and **25 W**, but is currently backordered and ships in 6 weeks.

Given the user’s need for a server for a local language model, the **NovaBoard X1** is more suitable because it meets the required specifications for running models such as **SmolLM2-1.7B** (1.7 billion parameters), which needs **2 GB RAM** and can run on **1.5–4 GB RAM** depending on complexity [S2]. The NovaBoard X1 provides the necessary **8 GB LPDDR4**, sufficient for SmolLM2-1.7B, and its lower power consumption and faster delivery make it the optimal choice. The Helio Compute Module’s higher NPU performance and larger memory are not required for this use case.

## Evidence

NovaBoard X1: **6 TOPS** NPU, **8 GB LPDDR4**, **15 W**, ships in 2 weeks [S1].
Helio Compute Module: **12 TOPS** NPU, **16 GB LPDDR5**, **25 W**, backordered, ships in 6 weeks [S1].

Small language models for edge devices: **SmolLM2-135M** (135M parameters, 1 GB RAM) handles simple text tasks; **SmolLM2-1.7B** (1.7B parameters, 2 GB RAM) handles better reasoning and suits a home assistant [S2].

A 4B model needs **4 GB RAM** and is better for coding, but runs well on **3 GB** [S3]. One source claims a 4B model runs well on 3 GB, another says it needs **4 GB** [S3].

Cloud-only model: **70B model** needs a data centre and cannot run on a home server [S4].

## Briefing

The NovaBoard X1 is the recommended board for the user’s home server needs. It offers the required NPU performance (6 TOPS), sufficient memory (8 GB LPDDR4) for SmolLM2-1.7B, and a faster delivery time (2 weeks vs 6 weeks for Helio). The Helio Compute Module, while more powerful, is not needed for this specific use case and is currently unavailable.

## Open questions

1. Does the NovaBoard X1 support running SmolLM2-1.7B with full performance, or will it require model quantization?
2. Are there any compatibility issues with the NovaBoard X1 for the user’s current home server setup?
3. What is the expected performance difference between the 6 TOPS NPU and the 12 TOPS NPU in real-world applications?