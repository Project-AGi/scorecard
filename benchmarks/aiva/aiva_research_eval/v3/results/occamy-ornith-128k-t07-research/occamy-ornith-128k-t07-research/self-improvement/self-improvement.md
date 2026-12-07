## How it works

Reflexion is a framework for verbal reinforcement learning: an agent improves by reflecting on its failures in natural language rather than by updating its weights [S1]. The process runs as a three-part loop. An Actor — the language model itself — takes actions toward a goal [S2]. An Evaluator then scores the resulting trajectory. A self-reflection step converts that evaluation into verbal feedback. On a failed attempt, the agent writes a short reflection on what went wrong, stores it in episodic memory, and prepends it to the next trial [S2]. In this way, the agent draws on its own past mistakes instead of learning through gradient updates [S1].

## Evidence

Reflexion was tested on three benchmarks covering distinct capabilities: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3]. It improved success rates over the baseline on all three benchmarks, with no weight updates performed [S3]. The result shows that reflection-driven improvement is not limited to one domain — it carried across reasoning, question answering, and code-related tasks alike [S3].

## How to apply it

To apply Reflexion, organize the agent into the same three-part loop: a language-model Actor that acts, an Evaluator that scores each trajectory, and a self-reflection step that turns the score into verbal feedback [S2]. After a failed attempt, have the agent write a concise reflection on what went wrong and store it in memory to prepend on the next trial [S1]. Because a weak evaluator yields weak reflections, spend effort designing an Evaluator that accurately reflects task success rather than relying on a generic scorer [S4]. Finally, budget for multiple trials per task, since the benefit only appears across repeated attempts rather than in a single shot [S4].

## Risks and limits

Reflexion is not a universal fix. It needs several trials before it helps, which means it costs more inference than a single attempt [S4]. Its reflection quality is only as good as the Evaluator that produces it, so a weak evaluator degrades the entire loop [S4]. And it does not rescue a model that cannot perform the task at all — reflection can guide improvement, but it cannot substitute for a baseline capability the model lacks [S4].