## Answer

For a home-server board paired with a local language model, the **Helio Compute Module** is the stronger fit: its 16 GB LPDDR5 and 12 TOPS NPU give enough headroom for a 4B-parameter model, while the NovaBoard X1's 8 GB LPDDR4 comfortably covers the 135 M and 1.7 B models but sits at or near the RAM ceiling for a 4B model [S1][S3]. The 70B cloud-only model should be ruled out entirely for edge use [S4]. If the user needs the board in two weeks, the NovaBoard X1 is the only option that ships immediately, but they should plan around the smaller models [S1].

## Evidence

**Board specifications [S1]:**

| Spec | NovaBoard X1 | Helio Compute Module |
|---|---|---|
| NPU | 6 TOPS (datasheet) / 8 TOPS (independent review) | 12 TOPS |
| Memory | 8 GB LPDDR4 | 16 GB LPDDR5 |
| Power | 15 W | 25 W |
| Price | $89 | $149 |
| Availability | Ships in 2 weeks | 6 weeks (backordered) |

> **Disagreement on NovaBoard X1 NPU:** The datasheet states 6 TOPS, while an independent review reports 8 TOPS [S1]. Both figures come from the same source entry; the report presents them side-by-side rather than selecting one.

**Model requirements [S2][S3][S4]:**

| Model | Parameters | RAM needed | Notes |
|---|---|---|---|
| SmolLM2-135M | 135 M | 1 GB | Simple text tasks; no complex reasoning [S2] |
| SmolLM2-1.7B | 1.7 B | 2 GB | Better reasoning; suited to a home assistant [S2] |
| 4B model | 4 B | 3 GB (one source) / 4 GB (another source) | Better for coding; slower on edge hardware [S3] |
| 70B model | 70 B | Data-centre class | Cloud-only; cannot run on a home server [S4] |

> **Disagreement on 4B minimum RAM:** One source states a 4B model runs well on 3 GB, while another says it needs 4 GB [S3]. The report does not resolve the conflict; the user should budget for 4 GB to be safe.

**Fit analysis:** The NovaBoard X1's 8 GB LPDDR4 exceeds the 2 GB requirement of SmolLM2-1.7B [S1][S2] and is at or above the disputed 3–4 GB floor for the 4B model [S3]. The Helio Compute Module's 16 GB LPDDR5 clears every listed model with margin [S1][S3]. The 70B model is explicitly excluded from edge recommendations [S4].

## Briefing

**Recommended path (if 6-week lead time is acceptable):**
Choose the Helio Compute Module ($149, 16 GB LPDDR5, 12 TOPS) [S1]. Pair it with SmolLM2-1.7B for day-to-day home-assistant tasks [S2], and keep the 4B model available for coding workloads where the extra reasoning depth is worth the slower inference on edge hardware [S3]. The 16 GB buffer eliminates any concern about the 3-vs-4 GB RAM disagreement for the 4B model [S3].

**Fallback (if the board is needed in two weeks):**
Take the NovaBoard X1 ($89, 8 GB LPDDR4) [S1]. Run SmolLM2-135M or SmolLM2-1.7B, both of which fit comfortably within 8 GB [S2]. Attempt the 4B model only if the 3 GB figure holds; otherwise it will exceed available RAM [S3].

**What to avoid:**
Do not plan around the 70B model for any home-server configuration; it requires a data-centre environment and is unsuitable for edge use [S4].

**Power and cost note:** The Helio draws 25 W versus 15 W for the NovaBoard, a 10 W difference that matters for a 24/7 home server but is modest in absolute terms [S1].

## Open questions

1. **NPU throughput in practice:** The NovaBoard X1's NPU is listed at 6 TOPS on the datasheet but 8 TOPS in an independent review [S1]. Until the discrepancy is resolved, the user cannot be certain which figure governs real-world token-generation speed on that board.

2. **4B model true RAM floor:** One source says 3 GB, another says 4 GB for a 4B model [S3]. The NovaBoard X1 has 8 GB total, but the OS and runtime overhead are not specified in the source pack, so it is unclear whether 4 GB (or even 3 GB) of *model* RAM leaves enough headroom on an 8 GB board.

3. **Helio backorder risk:** The Helio Compute Module is listed as backordered with a 6-week ship time [S1]. The source pack does not state whether that window is a guaranteed delivery date or an estimate, nor whether a cancellation or substitution is possible.

4. **Model–NPU compatibility:** The source pack gives NPU TOPS and model RAM/parameter counts but does not specify which model architectures (e.g., SmolLM2 vs. the unnamed 4B model) are optimised for each board's NPU [S1][S2][S3]. The user should verify software-stack support before committing.