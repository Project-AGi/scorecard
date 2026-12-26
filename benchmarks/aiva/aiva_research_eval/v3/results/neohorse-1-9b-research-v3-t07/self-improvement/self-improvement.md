## How it works

Reflexion is a framework for verbal reinforcement learning in which an agent improves by reflecting on its failures in natural language rather than by updating its weights [S1]. The process consists of a loop with three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that converts the evaluation into verbal feedback [S2]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory as episodic memory, and prepends it to the next trial before acting again [S1][S2].

## Evidence

Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming). It improved success rates over the baseline on all three, without any weight updates [S3].

## How to apply it

To apply Reflexion, set up the three-component loop: deploy an Actor model to take actions, attach an Evaluator to score each trajectory, and implement a self-reflection step that generates verbal feedback from the evaluation and stores it as episodic memory for the next attempt [S2]. The agent should then prepend each stored reflection to its context before the next trial, allowing it to learn from past failures without modifying model weights [S1]. Because the technique requires multiple trials to be effective, it should be applied in settings where repeated attempts are feasible [S4].

## Risks and limits

Reflexion requires several trials to help, so it costs more inference than a single attempt [S4]. Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. It does not fix a model that cannot perform the task at all [S4].