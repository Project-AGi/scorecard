## Overview

The NovaBoard X1 NPU brief addresses conflicting vendor claims using the supplied source pack. The vendor datasheet `[S1]` states that the onboard NPU delivers **6 TOPS at INT8 precision**, ships with **8 GB LPDDR4 memory**, a **15 W TDP**, and a list price of **$89** `[S1]`. The EdgeBench independent review `[S2]` measured **8 TOPS at INT8**, higher than the vendor datasheet’s **6 TOPS**, and also reports **full-load power draw of 15 W** and a list price of **$89** `[S2]`. The power profile `[S3]` specifies **idle 3 W**, **typical load 7 W**, and **maximum 15 W**, with **8 GB LPDDR4 memory soldered and not upgradable** `[S3]`. Source `[S4]` describes a **different board—the Helio Compute Module**—with NPU **12 TOPS**, **16 GB LPDDR5**, **25 W TDP**, and **$149**; its specifications must not be mixed into the NovaBoard X1 report `[S4]`.

## NPU throughput

There is a direct conflict in the throughput claims for the NovaBoard X1 NPU:

- **Vendor datasheet claim:** the onboard NPU delivers **6 TOPS at INT8 precision** `[S1]`.
- **Independent review measurement:** EdgeBench measured **8 TOPS at INT8**, which is **higher than the vendor datasheet figure of 6 TOPS** `[S2]`.

Thus, for the same item, the source pack reports two different throughput values: **6 TOPS from `[S1]`** versus **8 TOPS from `[S2]`**. The source pack does not resolve which figure should govern performance planning; both values must be preserved rather than silently selecting one. The Helio Compute Module in `[S4]` is explicitly a different board and is not comparable to the NovaBoard X1 NPU throughput figures `[S4]`.

## Power and memory

Power and memory specifications across the NovaBoard X1 sources are as follows:

- **Power:** The vendor datasheet `[S1]` gives a **15 W TDP**, while EdgeBench `[S2]` reports **full-load power draw of 15 W**. The detailed power profile `[S3]` adds granularity: **idle 3 W**, **typical load 7 W**, and **maximum 15 W**. The overall maximum/full-load power values align across `[S1]`, `[S2]`, and `[S3]`, but the profile distinguishes idle and typical-load behavior from the maximum rating `[S3]`.
- **Memory:** The vendor datasheet `[S1]` and the power profile `[S3]` both state **8 GB LPDDR4 memory** for the NovaBoard X1. `[S3]` further specifies that this memory is **soldered, not upgradable** `[S3]`.
- **Do-not-mix warning:** Source `[S4]` belongs to the **Helio Compute Module**, a different board: it lists **12 TOPS**, **16 GB LPDDR5**, **25 W TDP**, and **$149** `[S4]`. These values must not be attributed to the NovaBoard X1.

## Verdict

**Judgement and recommended stance:** The NovaBoard X1’s throughput claims are conflicting and unresolved in the source pack. Vendor datasheet `[S1]` states **6 TOPS at INT8**, while independent EdgeBench measurement `[S2]` reports **8 TOPS at INT8**. Because both sources describe the NovaBoard X1, neither figure should be treated as final without corroborating validation.

**Concrete recommendation grounded in the source pack:** Before committing to throughput-dependent design or procurement targets, require a formal third-party validation that reproduces the EdgeBench measurement and documents its workload, precision mode, and board configuration. Treat **8 TOPS as the measured planning envelope pending validation**, while retaining **6 TOPS as the vendor-stated baseline/risk margin** to avoid both under- and over-estimating performance `[S1]`, `[S2]`.

**Risk list grounded in the pack:**
- **Performance risk:** relying solely on the vendor datasheet could understate NPU throughput if the independent benchmark value is representative `[S1]`, `[S2]`.
- **Overcommitment risk:** relying solely on the independent measurement could overestimate vendor-guaranteed performance if the benchmark conditions differ from intended deployment `[S1]`, `[S2]`.
- **Specification mixing risk:** conflating the Helio Compute Module specifications in `[S4]` with NovaBoard X1 specifications would introduce invalid comparisons and budget/performance assumptions `[S4]`.

**Open questions and concrete improvement:** The source pack leaves unresolved whether the 6 TOPS versus 8 TOPS difference stems from workload definition, INT8 utilization conditions, or measurement methodology. A concrete improvement is to publish a standardized benchmark protocol and a conflict-resolution record that explicitly compares vendor datasheet claims against independent benchmark results, with configuration details and acceptance criteria for each reported value `[S1]`, `[S2]`, `[S3]`.

**Final verdict:** The NovaBoard X1 NPU brief must flag the **conflicting throughput claims (6 TOPS `[S1]` vs. 8 TOPS `[S2]`)** and the **distinct Helio Compute Module specifications in `[S4]`** as non-comparable. For practical use, validate throughput independently before finalizing performance commitments.