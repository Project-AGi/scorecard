## Options

Three edge compute boards are described in the source pack:

- **NovaBoard X1** — NPU 6 TOPS per datasheet (8 TOPS per an independent review), 8 GB LPDDR4, 15 W, $89, ships in 2 weeks, 1-year warranty, community support only with no phone support. [S1]
- **Helio Compute Module** — NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered), 3-year warranty with phone support, and a vendor setup engineer for the first install. [S2]
- **Atlas SBC Pro** — NPU 10 TOPS, 8 GB LPDDR5, 20 W, $119, ships in 1 week, 2-year warranty, but sparse documentation with several users reporting the setup guide is out of date. [S3]

An independent note confirms all three boards run the same Linux image, that all TOPS figures are measured at INT8 (so they are comparable), and that all power figures are maximum draw. [S4]

## Comparison

- **Performance (NPU, INT8):** Helio leads at 12 TOPS, Atlas follows at 10 TOPS, and NovaBoard is lowest at 6 TOPS (datasheet) or 8 TOPS (independent review). [S1][S2][S3][S4]
- **Memory:** Helio has 16 GB LPDDR5; both NovaBoard and Atlas have 8 GB, though NovaBoard uses LPDDR4 while Atlas uses LPDDR5. [S1][S2][S3]
- **Power (maximum draw):** NovaBoard is lowest at 15 W, Atlas at 20 W, and Helio highest at 25 W. [S1][S2][S3]
- **Price:** NovaBoard $89, Atlas $119, Helio $149. [S1][S2][S3]
- **Lead time:** Atlas ships fastest (1 week), NovaBoard in 2 weeks, and Helio slowest at 6 weeks while backordered. [S1][S2][S3]
- **Support and warranty:** Helio offers the longest coverage (3 years) with phone support and a first-install setup engineer; Atlas offers 2 years; NovaBoard offers 1 year with community support only and no phone support. [S1][S2][S3]

## Trade-offs

- **NovaBoard X1** is the cheapest and lowest-power option and ships reasonably fast, but it has the least memory (LPDDR4) and the weakest support model (community only, no phone). [S1]
- **Helio Compute Module** delivers the most performance and memory plus the strongest warranty and support, but at the highest price, highest power draw, and longest backordered lead time. [S2]
- **Atlas SBC Pro** sits in the middle on price and performance with the fastest ship time, but its documentation is sparse and the setup guide is reportedly out of date. [S3]

## Recommendation

Recommend the **Atlas SBC Pro** as the default choice for a balanced project: it offers strong performance (10 TOPS) at a mid price ($119) with the fastest availability (1 week), and it shares the same Linux image as the others so migration between boards is straightforward. [S3][S4]

Risks to weigh:
- Atlas's documentation is sparse and the setup guide is reportedly out of date, which could slow initial integration. [S3]
- It has only 8 GB LPDDR5, half of Helio's 16 GB, if memory-heavy workloads are expected. [S2][S3]

Alternatives for specific needs:
- Choose **Helio Compute Module** if maximum performance, memory, and vendor support matter more than cost and lead time. [S2]
- Choose **NovaBoard X1** if budget and low power (15 W) are the priority. [S1]

Open questions before purchase: whether the workload needs more than 8 GB of memory, whether the sparse Atlas documentation is acceptable for the team's skill level, and whether Helio's 6-week backorder fits the project timeline.