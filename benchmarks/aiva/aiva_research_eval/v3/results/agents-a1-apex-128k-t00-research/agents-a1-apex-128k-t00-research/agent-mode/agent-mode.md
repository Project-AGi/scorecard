## Answer
For a local language model on a home server, a 70B model is not recommended because it needs a data centre and cannot run on a home server [S4]. Instead, the SmolLM2-1.7B is better suited for a home assistant as it reasons better than smaller models [S2]. Hardware options include the NovaBoard X1 or the Helio Compute Module, though availability differs [S1].

## Evidence
The NovaBoard X1 has an NPU of 6 TOPS per datasheet or 8 TOPS per independent review, 8 GB LPDDR4, and costs $89 [S1]. The Helio Compute Module offers 12 TOPS and 16 GB LPDDR5 for $149 [S1]. SmolLM2-135M requires 1 GB RAM but handles only simple text tasks [S2]. A 4B model is better for coding but slower on edge hardware [S3].

## Briefing
There is a conflict regarding the 4B model memory requirements; one source claims it runs well on 3 GB, while another says it needs 4 GB [S3]. For immediate deployment, the NovaBoard X1 is preferable as it ships in 2 weeks, unlike the Helio Compute Module which is backordered for 6 weeks [S1]. The 1.7B model requires 2 GB RAM, which fits within the 8 GB available on the NovaBoard X1 [S2].

## Open questions
It is uncertain which RAM specification is correct for the 4B model given the conflicting sources [S3]. Furthermore, the discrepancy between the datasheet and independent review for the NovaBoard X1 NPU speed remains unresolved [S1].