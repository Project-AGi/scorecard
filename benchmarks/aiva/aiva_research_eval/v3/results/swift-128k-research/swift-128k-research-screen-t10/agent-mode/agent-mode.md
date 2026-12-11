## Answer
Recommend the **NovaBoard X1** as the default home-server board if the target is a small local model such as SmolLM2-1.7B and the user needs hardware soon: it has **8 GB RAM**, costs **$89**, uses **15 W**, and **ships in 2 weeks** [S1].  
Choose the **Helio Compute Module** only if a 4B model is the priority and the **6-week backorder** is acceptable, because it has **16 GB RAM**, a **12 TOPS NPU**, and costs **$149** [S1]. Do not recommend the **70B model** for a home server, because it needs a data centre and cannot run on a home server [S4].

## Evidence
- **NovaBoard X1**: NPU is **6 TOPS per datasheet** and **8 TOPS per independent review**; it has **8 GB LPDDR4**, uses **15 W**, costs **$89**, and ships in **2 weeks** [S1].
- **Helio Compute Module**: NPU is **12 TOPS**; it has **16 GB LPDDR5**, uses **25 W**, costs **$149**, and ships in **6 weeks** while backordered [S1].
- **SmolLM2-135M**: has **135 million parameters**, runs on **1 GB RAM**, handles simple text tasks, and does not handle complex reasoning [S2].
- **SmolLM2-1.7B**: has **1.7 billion parameters**, needs **2 GB RAM**, reasons better, and suits a home assistant [S2].
- **4B model**: is better for coding but slower on edge hardware; the source pack reports a disagreement on minimum RAM — one source claims it runs well on **3 GB**, while another says it needs **4 GB** [S3].
- **70B model**: is cloud-only, needs a data centre, and cannot run on a home server, so it should not be recommended for edge use [S4].

## Briefing
The practical choice depends on which model tier the user wants to run. If the goal is a home assistant, **SmolLM2-1.7B** is the relevant model: it needs only **2 GB RAM** and is described as suitable for a home assistant [S2]. For that use case, the **NovaBoard X1** is sufficient because it has **8 GB RAM** [S1], and it is cheaper, lower-power, and available sooner [S1].

If the user wants coding performance, the **4B model** is the better fit, but it is slower on edge hardware [S3]. The RAM requirement is disputed: **3 GB** versus **4 GB** [S3]. Even under the higher **4 GB** figure, the **NovaBoard X1** has enough RAM [S1], but the **Helio Compute Module** has more headroom with **16 GB RAM** and a higher NPU rating of **12 TOPS** [S1]. The cost of that headroom is **$149**, **25 W**, and a **6-week backorder** [S1].

The **70B model** should be excluded from this decision: it is not suitable for a home server [S4].

## Open questions
- Is the target model **SmolLM2-1.7B** or a **4B coding model** [S2], [S3]?
- Is the **6-week backorder** for the Helio Compute Module acceptable, given that the NovaBoard X1 ships in 2 weeks [S1]?
- Which minimum RAM figure should be trusted for a 4B model: **3 GB** or **4 GB**, since the source pack reports a direct disagreement [S3]?
- Is the difference between **15 W** and **25 W** important for the home server deployment [S1]?