## How it works

The technique is called **Reflexion**. It is a framework for verbal reinforcement learning: rather than updating a model's weights after each attempt, the agent improves by writing short, natural-language reflections on what went wrong after a failed attempt, storing those reflections in memory, and consulting them on the next attempt [S1]. Concretely, the loop has three components:

1. An **Actor** — the language model that takes actions in the environment.
2. An **Evaluator** — a component that scores the resulting trajectory.
3. A **self-reflection step** — this turns the evaluation into verbal feedback. The reflection is stored as episodic memory and prepended to the next trial so the Actor can benefit from it [S2].

The entire improvement cycle therefore works through language and memory alone; no gradient updates are required.

## Evidence

Reflexion was tested on three benchmarks: **AlfWorld** (decision-making), **HotPotQA** (multi-hop question answering), and **HumanEval** (programming). On all three it improved success rates over the baseline without any weight updates [S3]. This demonstrates that the method generalises across different task types, though the source pack does not report the magnitude of the improvements in detail.

## How to apply it

Based on the source pack, applying Reflexion involves setting up the three-part loop described in [S2]:

- **Actor**: use your existing model to perform the task as usual.
- **Evaluator**: design or select a mechanism that can score the trajectory produced by the Actor. The quality of reflections — and therefore the quality of improvement — depends directly on the Evaluator [S4], so invest effort here first.
- **Reflection and memory**: after a failed attempt, generate a brief verbal reflection on what went wrong, store it as episodic memory, and prepend it to the prompt for the next trial [S1][S2].

Plan for **multiple trials** per task: Reflexion needs several attempts before the stored reflections become useful, which means the approach costs more inference than a single attempt [S4]. Budget inference time and API costs accordingly.

## Risks and limits

The source pack names several limitations:

- **Inference cost**: because the method relies on multiple trials, it is more expensive than a single-pass approach [S4].
- **Evaluator dependency**: a weak Evaluator produces weak reflections, which caps the benefit of the method [S4]. Poor evaluation signals will therefore degrade, rather than improve, performance over trials.
- **Ceiling on capability**: Reflexion cannot fix a model that fundamentally cannot perform the task at all [S4]. It helps the model improve its execution of tasks it already has some ability on, but it does not add new capabilities.

These limits suggest that Reflexion is best applied where the base model is close to competent but makes consistent, correctable errors — not where the task requires knowledge or skills entirely absent from the model.