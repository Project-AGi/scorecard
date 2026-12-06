## How it works

Reflexion is a framework for verbal reinforcement learning in which an agent improves by reflecting on its failures in natural language, rather than by updating its model weights [S1]. The process follows a three-part loop. First, an Actor — the language model itself — takes actions toward a goal [S2]. Next, an Evaluator scores the resulting trajectory. Finally, a self-reflection step converts that evaluation into verbal feedback: the agent writes a short reflection on what went wrong, stores it as episodic memory, and prepends it to the next trial [S2]. In this way, the agent's past mistakes become a reusable resource that guides subsequent attempts [S1].

## Evidence

Reflexion was evaluated on three benchmarks spanning different domains: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3]. Across all three, the framework improved success rates over the baseline without performing any weight updates [S3]. This shows the improvement comes from the reflection mechanism itself rather than from training the model's weights.

## How to apply it

To apply Reflexion, assemble the three-part loop: an Actor that generates action trajectories, an Evaluator that scores each trajectory, and a self-reflection step that produces verbal feedback from that evaluation [S2]. After a failed attempt, capture the agent's reflection on what went wrong and store it in memory so it can be prepended to the next trial [S1]. Because the reflections are only as good as the feedback they are built from, invest in a strong Evaluator that can accurately score trajectories [S2].

## Risks and limits

Reflexion requires multiple trials before it helps, which means it incurs more inference cost than a single attempt [S4]. The quality of the reflections depends directly on the Evaluator: a weak evaluator produces weak reflections [S4]. Additionally, Reflexion does not fix a model that cannot perform the task at all [S4]. Practitioners should therefore reserve it for tasks where the model can attempt and fail productively, rather than expecting it to confer a base capability the model lacks.