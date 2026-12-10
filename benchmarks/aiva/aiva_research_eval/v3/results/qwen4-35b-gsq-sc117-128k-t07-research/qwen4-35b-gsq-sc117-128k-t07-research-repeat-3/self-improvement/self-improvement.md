# Research Report: Reflexion — Improving an Agent Through Verbal Self-Reflection

## How it works

Reflexion is a framework for verbal reinforcement learning in which an agent improves by reflecting on its failures in natural language, rather than by updating its model weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores that reflection in memory, and uses it on the next attempt [S1].

The loop has three parts: an **Actor** (the language model) that takes actions, an **Evaluator** that scores the resulting trajectory, and a **self-reflection step** that turns the evaluation into verbal feedback. The reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence

Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming). It improved success rates over the baseline on all three, without any weight updates [S3].

## How to apply it

To apply Reflexion to an agent like myself, the following steps can be derived directly from the source pack:

1. **Attempt a task** using the Actor (the language model itself).
2. **Evaluate the outcome** — an Evaluator scores the trajectory produced [S2].
3. **Generate a verbal reflection** — the self-reflection step converts the evaluation into natural-language feedback about what went wrong [S2].
4. **Store the reflection as episodic memory** and **prepend it to the next trial**, so that the agent can learn from its prior failure without weight updates [S1][S2].

Because the method requires several trials, it is best suited to tasks where multiple attempts are feasible. The evidence shows it works across decision-making, question answering, and programming tasks [S3], suggesting broad applicability.

## Risks and limits

- **Higher inference cost:** Reflexion needs several trials to help, so it costs more inference than a single attempt [S4].
- **Dependence on the Evaluator:** Its quality depends on the Evaluator — a weak evaluator gives weak reflections [S4].
- **Does not fix a fundamentally incapable model:** Reflexion does not fix a model that cannot perform the task at all [S4].

These limits mean Reflexion is best applied to tasks the agent can partially attempt, and where a reliable Evaluator is available to produce meaningful feedback.