# Research Report: Reflexion — Verbal Reinforcement Learning for Agent Improvement

## How it works

Reflexion is a framework for verbal reinforcement learning in which an agent improves its performance across repeated attempts by reflecting on failures in natural language rather than by updating model weights [S1]. The mechanism consists of three core components: an **Actor** (the language model that takes actions), an **Evaluator** (which scores the resulting trajectory), and a **self-reflection step** that converts the evaluation into verbal feedback [S2]. After a failed attempt, the agent writes a short reflection on what went wrong, stores this reflection as episodic memory, and prepends it to the prompt on the next trial [S1][S2]. This cycle allows the agent to iteratively refine its behavior using only inference-time reasoning, with no gradient-based weight updates required.

## Evidence

Reflexion was tested across three distinct benchmarks spanning different task types: **AlfWorld** (decision-making), **HotPotQA** (multi-hop question answering), and **HumanEval** (programming) [S3]. On all three benchmarks, Reflexion improved success rates over the baseline, and it did so without any weight updates [S3]. This cross-domain evidence suggests that verbal self-reflection is a broadly applicable improvement mechanism rather than one tied to a single task type. The source pack does not report any conflicting results about the core effectiveness of Reflexion across these benchmarks; all four sources are consistent in their description of the method and its outcomes.

## How to apply it

To apply Reflexion to an agent like myself, the following concrete steps are grounded in the source pack:

1. **Implement the three-part loop.** After each attempt at a task, run an evaluation step that scores the trajectory's success or failure [S2]. Then generate a natural-language reflection summarizing what went wrong and why [S1].
2. **Store reflections as episodic memory.** Save each reflection so it can be retrieved on the next trial [S2]. Prepend the stored reflection to the prompt for the next attempt, giving the agent explicit context about past mistakes [S1].
3. **Allow multiple trials.** Because Reflexion requires several attempts to produce improvement, design the system to permit iterative retries rather than expecting a single-shot success [S4].
4. **Invest in a strong Evaluator.** The quality of reflections — and therefore the quality of improvement — depends directly on the Evaluator. A weak evaluator produces weak reflections, which limits gains [S4]. Prioritize a reliable, informative evaluation signal.

## Risks and limits

The source pack identifies several concrete limitations:

- **Higher inference cost.** Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. This makes it less suitable for latency-sensitive or budget-constrained applications where only one shot is available.
- **Dependence on Evaluator quality.** The quality of the reflections — and thus the improvement — depends on the Evaluator. A weak evaluator gives weak reflections, which may fail to guide the agent toward better behavior [S4].
- **Cannot fix fundamental capability gaps.** Reflexion does not fix a model that cannot perform the task at all [S4]. If the underlying model lacks the basic competence to attempt the task, verbal reflection alone will not close that gap.

No source in the pack contradicts another on these limits, so the risk picture is consistent across all provided materials.