## Options

- **NovaBoard X1:** $89, 8 GB LPDDR4, 15 W, and a disputed NPU rating of **6 TOPS per the datasheet versus 8 TOPS per the independent review**. It ships in 2 weeks, has a 1-year warranty, community support only, and no phone support. [S1]
- **Helio Compute Module:** $149, 12 TOPS, 16 GB LPDDR5, and 25 W. It ships in 6 weeks because it is backordered. Its 3-year warranty includes phone support, and the vendor provides a setup engineer for the first install. [S2]
- **Atlas SBC Pro:** $119, 10 TOPS, 8 GB LPDDR5, and 20 W. It ships in 1 week and has a 2-year warranty, but documentation is sparse and several users report that its setup guide is out of date. [S3]

## Comparison

All three boards run the same Linux image. Their TOPS figures are measured at INT8, making them comparable, and their power figures represent maximum draw. [S4]

- **Compute and memory:** Helio has the highest listed NPU throughput and memory capacity; Atlas is next at 10 TOPS with 8 GB, while NovaBoard’s listed NPU rating ranges from 6 to 8 TOPS with 8 GB. [S1] [S2] [S3] [S4]
- **Cost and power:** NovaBoard is the cheapest and has the lowest maximum draw, Atlas is mid-priced at 20 W, and Helio is the most expensive at 25 W. [S1] [S2] [S3] [S4]
- **Delivery and support:** Atlas has the shortest shipping time, NovaBoard ships in 2 weeks, and Helio requires a 6-week wait. Helio has the strongest listed support package, while NovaBoard relies on community support and Atlas faces documented setup-guide concerns. [S1] [S2] [S3]
- **Unresolved disagreement:** The NovaBoard datasheet reports **6 TOPS**, but the independent review reports **8 TOPS**; both values should be retained rather than treating either as an agreed rating. [S1]

## Trade-offs

Helio offers the highest throughput, largest memory capacity, phone support, and longest warranty, but costs the most, has the highest maximum power draw, and has the longest delivery delay. Atlas offers faster shipping and a lower price, but its sparse documentation and outdated setup guide create setup risk. NovaBoard offers the lowest price and power draw, but its unresolved NPU discrepancy, shorter warranty, and lack of phone support limit its support and certainty. [S1] [S2] [S3]

## Recommendation

Recommend the **Helio Compute Module** when the six-week lead time is acceptable: its 12 TOPS, 16 GB memory, 3-year warranty, phone support, and vendor-provided first-install setup engineer provide the most complete combination of capacity and support. Accept its $149 price and 25 W maximum draw as the cost of those benefits. If immediate availability matters more, choose **Atlas SBC Pro**, but require a verified current setup procedure before deployment because of its documented documentation problems. [S2] [S3]