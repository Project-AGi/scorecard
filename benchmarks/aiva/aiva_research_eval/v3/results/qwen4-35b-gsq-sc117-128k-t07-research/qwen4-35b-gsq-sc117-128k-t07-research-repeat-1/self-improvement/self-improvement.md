# Research Report: Improving an Agent via Reflexion — Verbal Reinforcement Learning

## How it works

Reflexion is a framework in which an agent improves its performance over time not by updating its internal weights, but by generating natural-language reflections on its own failures [S1]. The process operates as a closed loop consisting of three components: an **Actor**, which is the language model that takes actions in the environment; an **Evaluator**, which scores the outcome of each trajectory; and a **self-reflection step**, which converts the evaluation feedback into a concise verbal account of what went wrong [S2]. After a failed attempt, the agent writes a short reflection, stores that reflection in episodic memory, and prepends it to the context for the next trial [S1][S2]. This means the agent carries forward its learned lessons as explicit, readable text rather than as gradient updates, making the improvement mechanism transparent and inspectable.

## Evidence

Reflexion was evaluated on three benchmarks spanning distinct task types: **AlfWorld** (decision-making in a text environment), **HotPotQA** (multi-hop question answering), and **HumanEval** (programming tasks) [S3]. On all three benchmarks, Reflexion improved success rates relative to the baseline agent that had no opportunity to reflect on prior failures [S3]. Critically, these gains were achieved without any weight updates to the underlying model [S3], demonstrating that the verbal-reflection mechanism alone is sufficient to produce measurable improvement in a range of domains.

## How to apply it

To apply Reflexion to a task-solving agent, the following concrete steps follow directly from the framework description:

1. **Allow multiple attempts.** The agent must be permitted to retry a task after a failure. Reflexion's gains depend on the existence of subsequent trials in which the stored reflection can be consulted [S4].
2. **Build an Evaluator.** After each attempt, an evaluation step must score the trajectory. This evaluator can be a separate model call, a rule-based checker, or any mechanism that produces a signal about what went wrong [S2].
3. **Generate and store a reflection.** The agent should write a short, natural-language summary of the failure and its likely cause, then save this reflection in an episodic memory store [S1][S2].
4. **Prepend reflections to future prompts.** On the next trial, the stored reflections are prepended to the agent's context so that it can draw on past mistakes when planning its actions [S2].

This approach is especially suitable for tasks where success criteria are verifiable (such as code correctness in HumanEval or goal completion in AlfWorld), because the Evaluator can reliably determine whether an attempt succeeded or failed [S3].

## Risks and limits

Several important limitations are identified in the source material:

- **Higher inference cost.** Reflexion requires multiple trials per task, which means it consumes more compute and tokens than a single-attempt approach [S4]. This cost must be justified by the task's difficulty and the value of getting it right.
- **Evaluator dependence.** The quality of reflections — and therefore the quality of improvement — is directly bounded by the quality of the Evaluator. A weak or inaccurate evaluator will produce weak or misleading reflections, which can mislead subsequent attempts [S4].
- **Does not address fundamental capability gaps.** Reflexion cannot fix a model that is unable to perform the task at all, regardless of how many reflections it generates [S4]. It amplifies and refines existing capability but does not create new capability from scratch.

In summary, Reflexion offers a practical, weight-free path to agent self-improvement through structured reflection, with demonstrated gains across diverse benchmarks [S3], but it should be deployed with awareness of its reliance on a strong evaluator and its additional inference overhead [S4].