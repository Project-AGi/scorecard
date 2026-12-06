## How it works
Reflexion is a framework for verbal reinforcement learning where an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. The loop consists of an Actor that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback [S2]. The reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence
Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3]. It improved success rates over the baseline on all three, without any weight updates [S3].

## How to apply it
After a failed attempt, the agent writes a short reflection on what went wrong and stores it in memory [S1]. This stored reflection is then used on the next attempt [S1]. To implement this, the reflection must be prepended to the next trial so the Actor can utilize the feedback [S2].

## Risks and limits
Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. Its quality depends on the Evaluator, meaning a weak evaluator gives weak reflections [S4]. Additionally, it does not fix a model that cannot perform the task at all [S4].