# Research a technique to improve an agent like yourself

Field: `self-improvement`

## Required sections

- How it works
- Evidence
- How to apply it
- Risks and limits

## Source pack

[S1] Reflexion is a framework for verbal reinforcement learning: an agent improves by reflecting on its failures in natural language, instead of by updating its weights. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt.
[S2] The loop has three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback. The reflection is stored as episodic memory and prepended to the next trial.
[S3] Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming). It improved success rates over the baseline on all three, without any weight updates.
[S4] Limits: Reflexion needs several trials to help, so it costs more inference than a single attempt. Its quality depends on the Evaluator: a weak evaluator gives weak reflections. It does not fix a model that cannot perform the task at all.
