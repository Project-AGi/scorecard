## Options

Three edge compute boards are offered:

- **NovaBoard X1:** NPU 6 TOPS per datasheet (8 TOPS per independent review), 8 GB LPDDR4, 15 W, $89, ships in 2 weeks, 1-year warranty, community support only with no phone support. [S1]
- **Helio Compute Module:** NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered), 3-year warranty with phone support, and a vendor setup engineer for the first install. [S2]
- **Atlas SBC Pro:** NPU 10 TOPS, 8 GB LPDDR5, 20 W, $119, ships in 1 week, 2-year warranty, but with sparse documentation and several users reporting the setup guide is out of date. [S3]

All three boards run the same Linux image, all TOPS figures are measured at INT8 (so they are comparable), and all power figures are maximum draw. [S4]

## Comparison

- **Performance (NPU TOPS):** Helio leads at 12 TOPS, Atlas at 10 TOPS, and NovaBoard at 6 TOPS (datasheet) to 8 TOPS (independent review). [S1] [S2] [S3] [S4]
- **Memory:** Helio has 16 GB LPDDR5; both NovaBoard and Atlas have 8 GB, but NovaBoard uses LPDDR4 while Atlas uses LPDDR5. [S1] [S2] [S3]
- **Power (maximum draw):** NovaBoard draws the least at 15 W, Atlas at 20 W, and Helio the most at 25 W. [S1] [S2] [S3]
- **Price:** NovaBoard is cheapest at $89, Atlas at $119, Helio at $149. [S1] [S2] [S3]
- **Availability:** Atlas ships fastest at 1 week, NovaBoard in 2 weeks, and Helio slowest at 6 weeks and is currently backordered. [S1] [S2] [S3]
- **Support/warranty:** Helio offers the longest 3-year warranty with phone support and a setup engineer; Atlas offers a 2-year warranty but with sparse documentation and an out-of-date setup guide; NovaBoard offers a 1-year warranty with community support only and no phone support. [S1] [S2] [S3]

## Trade-offs

- **Cheapest and lowest power, but weakest NPU and least memory:** NovaBoard X1 at $89 and 15 W, but only 6–8 TOPS and 8 GB LPDDR4, plus community support only and a 1-year warranty. [S1]
- **Most powerful and most memory, but priciest, highest power, and slowest to ship:** Helio at $149, 25 W, 16 GB, 12 TOPS, 6-week backorder, though it includes phone support, a 3-year warranty, and a setup engineer. [S2]
- **Middle ground on price and power, but hampered by documentation quality:** Atlas at $119, 20 W, 10 TOPS, 8 GB LPDDR5, 1-week shipping, 2-year warranty, but sparse docs and an out-of-date setup guide. [S3]

## Recommendation

Recommend the **Atlas SBC Pro** as the best overall balance: it ships fastest (1 week), offers strong 10 TOPS performance and LPDDR5 memory at a mid price ($119), and carries a 2-year warranty. [S3] The main risk is the sparse documentation and out-of-date setup guide, so budget time for troubleshooting or factor in the cost of third-party help. [S3]

If immediate availability and a low price matter most and the workload is light, the **NovaBoard X1** is the budget/low-power pick. [S1] If raw performance and memory are the priority and you can tolerate a 6-week backorder, the **Helio Compute Module** is the choice, backed by phone support and a setup engineer. [S2]