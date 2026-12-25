## How it works

The technique is **Reflexion**, a framework for *verbal* reinforcement learning: the agent improves by reflecting on its own failures in natural language rather than by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores that reflection in memory, and uses it on the next attempt [S1].

Concretely the loop has three parts [S2]:

1. **Actor** — the language model, which takes actions in the task environment.
2. **Evaluator** — a component that scores the resulting trajectory.
3. **Self-reflection** — a step that converts the Evaluator's score into verbal feedback.

The reflection is stored as *episodic memory* and prepended to the prompt on the next trial, so the next attempt begins with the accumulated lesson from the previous one [S2]. The key property is that nothing about the model's parameters changes: all improvement lives in the added text and the memory it produces [S1].

## Evidence

The technique was tested on three benchmarks spanning different task types: **AlfWorld** (decision making), **HotPotQA** (multi-hop question answering) and **HumanEval** (programming) [S3]. It improved success rates over the baseline on **all three**, and it did so with no weight updates [S3].

Two things should be said carefully about this evidence:

- The source pack states the direction of the effect ("improved success rates over the baseline") but reports **no numeric scores and no per-benchmark deltas**. This report therefore does not attribute any magnitude of improvement to any single benchmark.
- The sources do not disagree with each other on any shared fact: [S1], [S2] describe the mechanism and [S3] the evaluation, and [S4] the limits, so no conflict has to be adjudicated. The one place a naive reader might infer a contradiction — "it improves success rate" [S3] versus "it does not fix a model that cannot perform the task at all" [S4] — is not actually a conflict: the first is an observed average over trials, the second is a boundary condition.

The limits are stated explicitly in the pack and matter for any decision built on this evidence [S4]:

- Reflexion **needs several trials** to help, so it costs more inference than a single attempt [S4].
- Its quality **depends on the Evaluator** — a weak evaluator gives weak reflections [S4].
- It **does not fix a model that cannot perform the task at all** [S4].

## How to apply it

**Recommendation: adopt Reflexion only where all four conditions hold, and implement it as a wrapper around an existing actor rather than as a training step.**

The conditions follow directly from the mechanism and the stated limits:

1. **The task must be retryable.** No weights change, so all you get is another attempt with an extra paragraph in front of it [S1]; a single-shot deliverable (one message to a user, one final report) has nothing to iterate on.
2. **You need a working Evaluator.** Because "a weak evaluator gives weak reflections" [S4], the Evaluator is the bottleneck, not the Actor. If you cannot score a trajectory meaningfully, do not build this yet.
3. **You can afford extra inference.** Several trials are required before the effect appears [S4], so plan for a budget of roughly N × the single-attempt cost.
4. **The task is one the model can already partly do.** The method lifts success rates on tasks it is tested on (AlfWorld, HotPotQA, HumanEval) [S3] but does not create capability from nothing [S4].

**Concrete procedure**, mapping onto the three loop components [S2]:

- Implement the **Actor** as the unmodified model. Nothing in the pack suggests the Actor has to be trained or altered, which is what makes the technique cheap to try.
- Implement the **Evaluator** first and separately, as its own scoring step over a completed trajectory [S2]. Treat this as the highest-leverage engineering worksite: it is the component the reflection quality is proportional to [S4].
- On failure, generate **one short reflection** on what went wrong — short, because the whole payload is prepended to every subsequent trial [S1][S2].
- Persist the reflection as **episodic memory** and prepend it to the next trial's context [S2]. Do not rewrite the model or the base prompt with it; keep it as appended, dated experience so it can be removed.
- Set a **trial cap** in advance, since gains arrive over several attempts [S4], and stop at the cap rather than looping indefinitely.

**Best first targets from the pack:** decision-making, multi-hop QA, and programming tasks, since these are exactly the three settings with observed improvements [S3]. A good pilot is a programming task with a test-based scoring function (the HumanEval-style case [S3]), because a deterministic scorer is the strongest form of Evaluator available and lets you separate "is the loop working?" from "is my evaluator any good?".

## Risks and limits

- **Evaluator dependency is the dominant risk.** The reflection inherits the quality of the score it is built from; a weak evaluator yields weak reflections [S4], and because reflections are prepended to later trials [S2], a systematically bad Evaluator can poison every subsequent attempt rather than just one. Mitigation: build and sanity-check the Evaluator before the loop.
- **Cost is a real, not hypothetical, limit.** Several trials are needed before it helps, so inference cost rises with no gain on early attempts [S4].
- **No capability floor is raised.** A model that cannot perform the task at all is not fixed by this method [S4] — converting failures into text does not manufacture missing behaviour.
- **Memory quality is unbounded in the pack.** The sources specify that reflections are stored as episodic memory and prepended to the next trial [S2] but say nothing about how many reflections are kept, how they are selected, or what happens as memory accumulates. **Open question** to resolve before production use: what is the retention and pruning policy for stored reflections?
- **Unreported effect size.** Only the direction of improvement is available ("improved success rates over the baseline" on all three benchmarks) [S3]; no per-benchmark numbers appear in the source pack, so the report cannot promise a specific gain.
- **Cross-benchmark generalisation is asserted, not quantified.** The three benchmarks in the pack are decision making [AlfWorld], multi-hop QA [HotPotQA] and programming [HumanEval] [S3]; nothing in the pack supports a claim about performance on other task types.