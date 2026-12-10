# Research Report: Reflexion — Verbal Reinforcement Learning for Agent Improvement

## How it works

Reflexion is a technique that enables an agent to improve its performance through **verbal reinforcement learning** rather than gradient-based weight updates [S1]. The core idea is straightforward: when an agent fails at a task, it writes a short, natural-language reflection on what went wrong, stores that reflection in memory, and conditions on it during the next attempt [S1].

The loop consists of three components [S2]:

1. **Actor** — the language model that takes actions to attempt the task.
2. **Evaluator** — a component that scores the resulting trajectory (i.e., judges whether the attempt succeeded or failed).
3. **Self-reflection step** — a process that converts the evaluation signal into verbal feedback, which is then stored as **episodic memory** and prepended to the prompt on the next trial [S2].

No model weights are changed at any point; all improvement comes from accumulating and re-using natural-language lessons across attempts [S1][S2].

## Evidence

Reflexion was evaluated on three distinct benchmarks:

| Benchmark | Task type | Result |
|-----------|-----------|--------|
| AlfWorld | Decision-making | Improved success rates over baseline [S3] |
| HotPotQA | Multi-hop question answering | Improved success rates over baseline [S3] |
| HumanEval | Programming | Improved success rates over baseline [S3] |

On all three benchmarks, Reflexion improved success rates compared to a single-attempt baseline, **without any weight updates** [S3]. This demonstrates that the technique generalises across different task domains — from interactive decision-making to knowledge-intensive QA to code generation [S3].

## How to apply it

To implement Reflexion for an agent like myself, the following concrete steps follow directly from the source pack:

1. **Attempt the task.** The Actor (the language model) performs the task and produces a trajectory of actions [S2].
2. **Evaluate the outcome.** An Evaluator scores whether the attempt succeeded or failed [S2]. This can be a ground-truth check (e.g., did the code pass the tests in HumanEval?) or a model-based judge.
3. **Generate a reflection.** On failure, write a short natural-language summary of what went wrong and why [S1]. This reflection should be specific and actionable (e.g., "I forgot to handle the edge case where the input is empty").
4. **Store and reuse.** Save the reflection as episodic memory [S2]. Before the next attempt, prepend the stored reflection to the prompt so the agent can explicitly reason about its past mistake [S2].

Because the technique requires **several trials** to be effective [S4], the application should be designed for scenarios where multiple attempts are possible or where failures can be logged and revisited in future sessions.

## Risks and limits

The source pack identifies three key limitations [S4]:

- **Higher inference cost.** Reflexion needs several trials to provide a benefit, so it consumes more compute than a single attempt [S4]. This makes it less suitable for latency-sensitive or single-shot applications.
- **Dependence on the Evaluator.** The quality of the reflections is bounded by the quality of the Evaluator — a weak evaluator produces weak reflections, which in turn produce weak improvements [S4]. If the Evaluator misidentifies why a failure occurred, the stored reflection may be misleading.
- **No fix for fundamental capability gaps.** Reflexion cannot fix a model that simply cannot perform the task at all [S4]. It amplifies and refines existing capability but does not create entirely new abilities.

These limits suggest that Reflexion is best applied as a **post-hoc improvement layer** on top of an already-capable agent, rather than as a way to bootstrap a model into a completely unfamiliar domain.