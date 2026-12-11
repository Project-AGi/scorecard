## Answer
Recommend the **NovaBoard X1** as the practical home-server board if the user needs a local language model soon. It has **8 GB LPDDR4**, **15 W** power, **$89** price, and **ships in 2 weeks** [S1]. That memory is enough for **SmolLM2-1.7B**, which needs **2 GB RAM** and is described as suitable for a home assistant [S2]. It is also enough for a 4B model under the **4 GB** requirement, although the minimum RAM for a 4B model is disputed [S3].

Choose the **Helio Compute Module** only if the user can accept a **6-week backorder** and wants more headroom: it has **12 TOPS**, **16 GB LPDDR5**, **25 W**, and costs **$149** [S1]. Do not recommend the **70B model** for this home server, because it needs a data centre and is not for edge use [S4].

## Evidence
- **NovaBoard X1**: NPU is listed as **6 TOPS per datasheet** and **8 TOPS per independent review**; **8 GB LPDDR4**; **15 W**; **$89**; ships in **2 weeks** [S1].
- **Helio Compute Module**: NPU **12 TOPS**; **16 GB LPDDR5**; **25 W**; **$149**; ships in **6 weeks** and is backordered [S1].
- **SmolLM2-135M**: **135 million parameters**, runs on **1 GB RAM**, handles simple text tasks but not complex reasoning [S2].
- **SmolLM2-1.7B**: **1.7 billion parameters**, needs **2 GB RAM**, reasons better, and suits a home assistant [S2].
- **4B model**: better for coding but slower on edge hardware; the source pack reports a disagreement on minimum RAM — one source claims it runs well on **3 GB**, while another says it needs **4 GB** [S3].
- **70B model**: cloud-only, needs a data centre, cannot run on a home server, and should not be recommended for edge use [S4].

## Briefing
Treat the user’s need as a **home server for a local language model**, not a data-centre deployment. The safest near-term choice is the **NovaBoard X1** because it is available in **2 weeks**, cheaper, lower-power, and has enough RAM for the assistant-oriented **SmolLM2-1.7B** model [S1][S2]. If the user’s priority is coding, a **4B model** is the better fit, but the RAM requirement is not settled: one source says **3 GB** is enough, while another says **4 GB** is needed [S3]. The **NovaBoard X1** still has **8 GB**, so it can cover the higher 4 GB figure [S1].

The **Helio Compute Module** is the stronger hardware option on paper, with **12 TOPS** and **16 GB LPDDR5**, but it is backordered for **6 weeks** and costs more [S1]. I would only choose it if the user can wait and expects to run larger local models than the 1.7B assistant model. The **70B model** should be excluded from the home-server recommendation because it requires a data centre [S4].

## Open questions
- Does the user need the board immediately, making the **2-week NovaBoard X1** shipment decisive, or can they wait **6 weeks** for the Helio Compute Module [S1]?
- Is the primary use case a home assistant, which fits **SmolLM2-1.7B**, or coding, which points toward a **4B model** [S2][S3]?
- Which 4B RAM figure should be trusted for planning: **3 GB** or **4 GB**, since the source pack reports a direct disagreement [S3]?
- Should planning use the NovaBoard X1 NPU figure of **6 TOPS** from the datasheet or **8 TOPS** from the independent review [S1]?
- Does the slower edge performance of a 4B model matter enough to prefer the smaller 1.7B model [S3]?