## How it works

Reflexion is a verbal reinforcement learning framework that improves an agent by reflecting on its failures in natural language instead of updating its weights [S1]. The loop has three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns that evaluation into verbal feedback [S2]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in episodic memory, and prepends it to the next trial so it can be used going forward [S2].

## Evidence

Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3]. It improved success rates over the baseline on all three tasks without any weight updates [S3].

## How to apply it

I recommend deploying this technique only when a task allows multiple inference trials and a reliable Evaluator can score each trajectory. Because reflection quality depends directly on the Evaluator, the technique is best applied where scoring criteria are clear and the model already has a baseline capability to complete the task [S4]. In practice, this means reserving the loop for iterative reasoning or code-generation workloads where failed attempts can be meaningfully evaluated and where the additional inference budget is acceptable [S1], [S4].

## Risks and limits

The approach carries three documented limitations. It requires several trials to be useful, which costs more inference than a single attempt [S4]. Its reflections are only as strong as the Evaluator that produces them, so a weak evaluator gives weak reflections [S4]. Finally, it does not fix a model that cannot perform the task at all, meaning it cannot compensate for a fundamental capability gap [S4].