## How it works

Reflexion is a framework for verbal reinforcement learning: an agent improves by reflecting on its failures in natural language, instead of by updating its weights. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt. [S1] The loop has three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback. The reflection is stored as episodic memory and prepended to the next trial. [S2]

## Evidence

Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming). It improved success rates over the baseline on all three, without any weight updates. [S3]

## How to apply it

To apply this technique to an agent like yourself, implement the three-part loop: the agent (Actor) executes a task, an Evaluator scores the outcome, and the agent generates a natural-language reflection on the evaluation, stores it in memory, and includes it in the next attempt. [S1] The stored reflection is prepended to the context of the subsequent trial, so the agent can learn from past failures across attempts. [S2] A critical practical step is to design or select a capable Evaluator, since the quality of the reflections—and thus the agent's improvement—depends directly on the evaluator's accuracy.

## Risks and limits

Reflexion needs several trials to help, so it costs more inference than a single attempt. [S4] Its quality depends on the Evaluator: a weak evaluator gives weak reflections. [S4] It does not fix a model that cannot perform the task at all. [S4]