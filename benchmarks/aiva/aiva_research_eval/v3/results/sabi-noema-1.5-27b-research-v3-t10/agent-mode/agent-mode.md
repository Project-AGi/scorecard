## Answer

If the priority is immediate deployment as a home server for a local language model, the NovaBoard X1 is the safer choice: it ships in 2 weeks, uses 15 W, and has 8 GB LPDDR4 [S1]. It can support the smaller local models described in the source pack, including SmolLM2-1.7B, which needs 2 GB RAM and is suitable for a home assistant [S2]. If the user can accept a 6-week backorder and wants more compute headroom for a 4B model or coding-oriented workloads, the Helio Compute Module is the stronger board: it has a 12 TOPS NPU, 16 GB LPDDR5, and draws 25 W [S1]. A 4B model is better for coding but slower on edge hardware, and the source pack contains a disagreement about its minimum RAM: one source says 3 GB is enough, while another says 4 GB is required [S3]. A 70B model should not be considered for this home-server use case because it is cloud-only and cannot run on a home server [S4].

## Evidence

- NovaBoard X1 is listed with 6 TOPS NPU on the datasheet, 8 TOPS per an independent review, 8 GB LPDDR4, 15 W power, $89 price, and 2-week shipping [S1].  
- Helio Compute Module is listed with 12 TOPS NPU, 16 GB LPDDR5, 25 W power, $149 price, and 6-week backordered shipping [S1].  
- SmolLM2-135M has 135 million parameters, runs on 1 GB RAM, handles simple text tasks, and does not handle complex reasoning [S2].  
- SmolLM2-1.7B has 1.7 billion parameters, needs 2 GB RAM, reasons better than the 135M model, and suits a home assistant [S2].  
- A 4B model needs 4 GB RAM in one account, is better for coding, and is slower on edge hardware; another source claims it runs well on 3 GB, creating a direct disagreement about minimum RAM [S3].  
- A 70B model is cloud-only, requires a data centre, and cannot run on a home server, so it should not be recommended for edge use [S4].

## Briefing

The decision should be driven by two constraints: model class and delivery timeline. If the target is a home-assistant-style local model, SmolLM2-1.7B is the relevant class because it needs only 2 GB RAM and is explicitly suited to a home assistant [S2]. Both boards have enough RAM for that model: NovaBoard X1 has 8 GB and Helio has 16 GB [S1]. In that case, NovaBoard X1 is the practical recommendation because it is available in 2 weeks and has lower power draw [S1].

If the target is a 4B model for coding, the source pack says the workload is better suited to a 4B model but slower on edge hardware [S3]. Both boards have more than the disputed 3 GB or 4 GB minimum RAM [S1][S3], so RAM is not the limiting factor; the more important difference is NPU performance and availability. Helio offers 12 TOPS versus NovaBoard’s 6 TOPS datasheet value or 8 TOPS independent-review value, but it is backordered for 6 weeks [S1]. Therefore, Helio is the recommendation only if the user values stronger inference capability over immediate availability.

The 70B model should be excluded from consideration: it is explicitly not for edge use and cannot run on a home server [S4].

A reasonable implementation plan is: use NovaBoard X1 now for a 1.7B home-assistant model; revisit Helio if a 4B coding model becomes the priority and the backorder is acceptable.

## Open questions

- Is the intended workload a 1.7B home-assistant model or a 4B coding model, because that changes whether immediate availability or stronger compute is more important [S2][S3]?  
- Can the user accept the Helio 6-week backorder, or is the NovaBoard 2-week delivery a hard requirement [S1]?  
- Which account of 4B model minimum RAM should be used for capacity planning: 3 GB or 4 GB [S3]?  
- Does the 8 TOPS independent-review figure for NovaBoard X1 provide enough performance for the intended model, or is the datasheet 6 TOPS value the conservative planning basis [S1]?