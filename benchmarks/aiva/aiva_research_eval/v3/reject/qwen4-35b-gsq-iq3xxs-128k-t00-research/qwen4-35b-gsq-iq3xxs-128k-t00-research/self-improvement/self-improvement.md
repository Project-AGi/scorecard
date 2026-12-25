## How it works

The technique is **Reflexion**, a framework for *verbal* reinforcement learning: the agent improves by reflecting on its failures in natural language rather than by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores that reflection in memory, and uses it on the next attempt [S1].

The loop has three named parts [S2]:

- an **Actor** — the language model that takes actions;
- an **Evaluator** — which scores the resulting trajectory;
- a **self-reflection step** — which turns that evaluation into verbal feedback.

The reflection is stored as episodic memory and prepended to the next trial [S2]. So the "learning" happens entirely in the prompt/memory channel: the same model, with a different and better-informed context, gets another go [S1].

## Evidence

Reflexion was tested on three benchmarks: **AlfWorld** (decision-making), **HotPotQA** (multi-hop question answering), and **HumanEval** (programming). It improved success rates over the baseline on all three, with no weight updates [S3]. That spread across decision-making, retrieval/reasoning, and code generation is the strongest thing in the pack: the gain is not tied to one task family.

Two caveats are stated as part of the evidence rather than as separate findings. First, the method needs several trials to help, so it costs more inference than a single attempt [S4]. Second, its quality depends on the Evaluator — a weak evaluator gives weak reflections [S4].

The four sources do not conflict on any shared fact: [S1] and [S2] describe the mechanism at different levels of detail (the memory-and-retry loop versus the Actor/Evaluator/reflection decomposition) and are consistent with each other, and [S3] and [S4] supply the positive result and its limits respectively. No numbers beyond "improved success rates" are given in the pack, so no effect sizes should be quoted.

## How to apply it

A concrete recipe, grounded in the pack:

1. **Separate the roles.** Run an Actor that takes actions, an Evaluator that scores the trajectory, and a reflection step that converts the score into verbal feedback [S2]. Do not collapse the Evaluator into the Actor if you want usable feedback.
2. **Make the reflection short and specific.** The unit of improvement is a short written reflection on what went wrong, not a long post-mortem [S1].
3. **Persist it as episodic memory and prepend it to the next trial** [S2]. The reflection must actually reach the next attempt's context, or the loop does nothing.
4. **Budget for retries.** Plan for several trials per task, since one attempt is not enough for the method to help [S4].
5. **Invest in the Evaluator first.** Because a weak evaluator yields weak reflections [S4], the highest-leverage improvement is a sharper scoring signal — a verifiable check where one exists (as in the programming benchmark, HumanEval [S3]) rather than a vague judgement.

**Recommendation.** Adopt Reflexion where the task is retryable and the failure signal is cheap to score — the three tested domains (decision-making, multi-hop QA, programming) are the closest analogues in the pack [S3]. Skip it where a single attempt is all you can afford, since the extra inference cost is the method's main price [S4].

## Risks and limits

- **Inference cost.** Several trials are needed for the method to help, so it costs more inference than a single attempt [S4]. This is a real budget line, not a rounding error.
- **Evaluator dependence.** Quality tracks the Evaluator: a weak evaluator gives weak reflections [S4]. A bad score produces a bad reflection, which is then prepended to the next trial [S2] and can mislead rather than correct.
- **No rescue for impossible tasks.** Reflexion does not fix a model that cannot perform the task at all [S4]. It sharpens an attempt that is already in reach; it does not add missing capability.
- **Evidence scope.** The reported gains are on three benchmarks [S3]; the pack gives no effect sizes and no results outside those three domains, so transfer to other tasks is an inference, not a documented fact.
- **No visual evidence in this pack.** The source pack is text-only — no photos or field notes accompany it — so nothing here is supported by inspection of an image, and every claim above traces to [S1]–[S4].