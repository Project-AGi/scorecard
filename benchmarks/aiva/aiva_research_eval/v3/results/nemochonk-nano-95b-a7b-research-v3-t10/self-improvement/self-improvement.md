## How it works

Reflexion is a framework for “verbal reinforcement learning”: an agent improves by reflecting on its failures in natural language rather than by updating its weights. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt. [S1]

The loop has three parts: an **Actor**—the language model—takes actions, an **Evaluator** scores the resulting trajectory, and a self-reflection step converts the evaluation into verbal feedback. The reflection is stored as episodic memory and prepended to the next trial. [S2]

## Evidence

Reflexion was tested on three benchmarks: AlfWorld for decision-making, HotPotQA for multi-hop question answering, and HumanEval for programming. It improved success rates over the baseline on all three without any weight updates. [S3] The source pack does not provide numerical success rates, so it supports a qualitative improvement claim rather than a specific measured gain.

## How to apply it

Use Reflexion as a retry loop: let the Actor attempt the task, have the Evaluator score the trajectory, and generate a brief natural-language reflection describing what went wrong. Store that reflection as episodic memory, prepend it to the next trial, and repeat. [S1][S2] This supplies the agent with feedback on later attempts without changing its weights. [S1]

For a concrete application, check that the Evaluator can meaningfully score the task’s trajectory and that enough inference is available for several trials. Otherwise, the feedback may be weak or the benefits may not appear within a single attempt. [S4]

## Risks and limits

- **Additional inference cost:** Reflexion needs several trials to help, so it costs more inference than a single attempt. [S4]
- **Evaluator dependence:** Its quality depends on the Evaluator; a weak evaluator gives weak reflections. [S4] Before applying the technique, the evaluation process should therefore be checked for usefulness.
- **Capability limit:** Reflexion does not fix a model that cannot perform the task at all. [S4] Verbal reflection should not be expected to rescue a model without the underlying task capability.