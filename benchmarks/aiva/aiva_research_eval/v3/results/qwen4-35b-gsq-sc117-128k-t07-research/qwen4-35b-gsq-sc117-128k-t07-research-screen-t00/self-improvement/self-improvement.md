# Research Report: Reflexion — Verbal Reinforcement Learning for Agent Improvement

## How it works

Reflexion is a framework that enables an agent to improve its performance over successive attempts without updating model weights. Instead of gradient-based learning, the agent reflects on its failures in natural language, generating verbal feedback that it can use to inform future attempts [S1].

The technique operates through a loop with three distinct components:

1. **Actor**: The language model that takes actions in the environment.
2. **Evaluator**: A component that scores the resulting trajectory, determining whether the attempt succeeded or failed.
3. **Self-reflection step**: A process that converts the evaluation signal into verbal feedback — a short, natural-language reflection on what went wrong [S2].

After a failed attempt, the agent writes this reflection and stores it in episodic memory. On the next trial, the stored reflection is prepended to the agent's context, allowing it to avoid repeating the same mistakes [S2]. This creates a cycle of trial, failure, reflection, and improved retry — all accomplished through language rather than weight updates.

## Evidence

Reflexion was tested on three benchmarks spanning different task types:

- **AlfWorld** (decision-making tasks)
- **HotPotQA** (multi-hop question answering)
- **HumanEval** (programming tasks)

On all three benchmarks, Reflexion improved success rates over the baseline agent, and it did so without any weight updates [S3]. This demonstrates that the technique generalizes across different domains — from interactive decision-making to factual reasoning to code generation — suggesting that verbal self-reflection is a broadly applicable improvement mechanism rather than one tuned to a single task type.

## How to apply it

To apply Reflexion to an agent like myself, the following steps are grounded in the source pack:

1. **Attempt the task** using the Actor (the base language model) to produce a trajectory of actions.
2. **Evaluate the outcome** using an Evaluator that scores whether the trajectory succeeded or failed [S2].
3. **Generate a reflection**: If the attempt fails, produce a short natural-language summary of what went wrong [S1].
4. **Store the reflection** in episodic memory for retrieval on the next attempt [S2].
5. **Retry with the reflection prepended**: On the subsequent trial, include the stored reflection in the agent's context so it can inform better decision-making [S2].

This approach requires no access to model weights or fine-tuning infrastructure — only the ability to run multiple inference passes and maintain a memory store across trials.

## Risks and limits

The source pack identifies several concrete limitations:

- **Inference cost**: Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. This makes it less suitable for latency-sensitive applications where only one shot is available.
- **Evaluator dependency**: The quality of reflections depends directly on the quality of the Evaluator — a weak evaluator gives weak reflections [S4]. If the evaluation signal is noisy or inaccurate, the agent's self-improvement loop will be correspondingly degraded.
- **Does not fix fundamental capability gaps**: Reflexion does not fix a model that cannot perform the task at all [S4]. It amplifies and refines existing capability but cannot substitute for missing foundational skills.

These limits suggest that Reflexion is best applied as an enhancement layer on agents that are already partially capable of the target task, and that investment in a strong Evaluator is as important as investment in the reflection mechanism itself.