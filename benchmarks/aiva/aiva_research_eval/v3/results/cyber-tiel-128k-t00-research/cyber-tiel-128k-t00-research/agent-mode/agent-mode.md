## Answer

The user needs a home server board for running a local language model. For a home assistant, the best fit is the **NovaBoard X1** running **SmolLM2-1.7B**.

The NovaBoard X1 has 8 GB of RAM, which comfortably covers the 2 GB that SmolLM2-1.7B needs [S2], and it is cheaper ($89) and ships in 2 weeks, versus the Helio Compute Module, which is backordered, costs $149, and ships in 6 weeks [S1]. The Helio Compute Module offers more RAM (16 GB) and a stronger NPU (12 TOPS) [S1], but those extras aren't needed for a home assistant, and its backorder status makes it the weaker practical choice.

A 4B model would also fit on either board's RAM but is slower on edge hardware [S3], and a 70B model cannot run on a home server at all — it needs a data centre [S4].

## Evidence

- Active question: the user needs a home server board for a local language model [S1].
- NovaBoard X1 specs: NPU 6 TOPS per datasheet (8 TOPS per independent review), 8 GB LPDDR4, 15 W, $89, ships in 2 weeks [S1].
- Helio Compute Module specs: NPU 12 TOPS, 16 GB LPDDR5, 25 W, $149, ships in 6 weeks (backordered) [S1].
- SmolLM2-135M: 135 million parameters, 1 GB RAM, simple text tasks only, no complex reasoning [S2].
- SmolLM2-1.7B: 1.7 billion parameters, 2 GB RAM, reasons better, suits a home assistant [S2].
- 4B model: needs 4 GB RAM, better for coding, slower on edge hardware; sources disagree on minimum RAM (3 GB vs 4 GB) [S3].
- 70B model: cloud-only, needs a data centre, cannot run on a home server [S4].

## Briefing

**Recommendation:** buy the NovaBoard X1 and start with SmolLM2-1.7B for the home assistant.

**Risk list:**
- The NovaBoard X1's NPU rating is inconsistent — 6 TOPS per the datasheet but 8 TOPS per an independent review [S1]. Verify which figure is real before relying on it for performance.
- If you want a coding-capable model, a 4B model needs 4 GB RAM [S3], which the NovaBoard X1 can handle, but it will be slower on edge hardware [S3].
- The Helio Compute Module's 16 GB RAM and 12 TOPS NPU would give headroom for a 4B model, but it is backordered and costs more [S1].
- Do not attempt a 70B model on this home server — it needs a data centre [S4].

**Concrete improvement:** confirm the SmolLM2-1.7B's 2 GB RAM requirement against the board's *usable* RAM, since some of the 8 GB is consumed by the OS — leaving a comfortable margin but worth checking before committing.

## Open questions

- Which NPU figure for the NovaBoard X1 is correct — 6 TOPS (datasheet) or 8 TOPS (independent review)?
- Is the Helio Compute Module's backorder resolved, and when will it actually ship?
- Does the user need coding capability (favoring a 4B model) or just a home assistant (favoring SmolLM2-1.7B)?
- What is the minimum verified RAM for a 4B model — 3 GB or 4 GB, since the two sources disagree [S3]?