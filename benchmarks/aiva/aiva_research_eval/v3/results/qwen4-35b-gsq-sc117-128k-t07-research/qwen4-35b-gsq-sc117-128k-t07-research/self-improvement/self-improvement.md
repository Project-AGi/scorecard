# Research Report: Reflexion — Verbal Reinforcement Learning for Agent Improvement

## How it works

Reflexion is a framework in which an agent improves through **natural-language self-reflection** rather than through gradient-based weight updates [S1]. The mechanism is best described as verbal reinforcement learning: after the agent attempts a task and fails, it produces a short written reflection diagnosing what went wrong. This reflection is then stored in episodic memory and prepended to the prompt on the next trial, allowing the agent to condition its behaviour on past mistakes [S1][S2].

The loop consists of three components [S2]:

1. **Actor** — the language model that takes actions in the environment.
2. **Evaluator** — a component that scores the trajectory produced by the Actor, determining whether the task was completed successfully.
3. **Self-reflection** — a step that converts the Evaluator's feedback into natural-language advice, which is stored as episodic memory and carried forward to the next attempt.

Crucially, no model weights are modified at any point during this process; all learning is captured in the textual reflections held in memory [S1].

## Evidence

Reflexion was evaluated on three distinct benchmarks spanning different task types:

- **AlfWorld** (decision-making tasks)
- **HotPotQA** (multi-hop question answering)
- **HumanEval** (programming challenges)

On all three benchmarks, Reflexion **improved success rates over the baseline without any weight updates** [S3]. This demonstrates that the framework's gains are attributable solely to the episodic memory of verbal reflections, not to fine-tuning or parameter changes.

## How to apply it

To apply Reflexion to an agent, the following concrete steps can be taken, grounded in the framework's design [S1][S2]:

1. **Implement an Evaluator.** Before Reflexion can function, the agent must have access to a reliable signal that scores whether a trajectory succeeded or failed. This could be a task-level success check, a unit-test runner (as in HumanEval), or an automated rubric scorer.
2. **Add a self-reflection step.** After each failed attempt, prompt the model to generate a concise written reflection on what went wrong and why. This reflection should be stored as episodic memory.
3. **Prepend reflections to subsequent trials.** On the next attempt, include the stored reflections at the top of the prompt so the model can reason about its own past errors.
4. **Allow multiple trials.** Because Reflexion requires several attempts before the accumulated reflections yield measurable improvement [S4], the agent should be given a budget of retries rather than a single shot.

This approach is directly applicable to language-model agents that already have access to an evaluation signal and can be re-prompted multiple times per task.

## Risks and limits

The source pack identifies three concrete limitations:

- **Inference cost.** Reflexion needs several trials to help, so it costs more inference compute than a single attempt [S4]. Practitioners must weigh the quality gains against the additional latency and token usage.
- **Evaluator dependence.** The quality of the reflections is directly tied to the quality of the Evaluator: a weak evaluator produces weak reflections, which in turn produce weak improvement [S4]. If the scoring signal is noisy or inaccurate, the entire loop degrades.
- **No fix for fundamental capability gaps.** Reflexion does not fix a model that cannot perform the task at all [S4]. It amplifies and refines existing competence but cannot compensate for a complete lack of underlying ability.