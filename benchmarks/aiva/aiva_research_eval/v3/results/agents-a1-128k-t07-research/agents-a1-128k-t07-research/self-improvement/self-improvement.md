## How it works
Reflexion is a framework for verbal reinforcement learning where an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. The loop consists of an Actor that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback [S2]. This reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence
Reflexion was tested on three benchmarks including AlfWorld, HotPotQA, and HumanEval [S3]. It improved success rates over the baseline on all three without any weight updates [S3].

## How to apply it
To apply this technique, the agent writes a short reflection on what went wrong after a failed attempt [S1]. This reflection is stored in memory and used on the next attempt [S1]. The process requires an Evaluator to score the trajectory to generate the verbal feedback [S2].

## Risks and limits
A limitation is that Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. Its quality depends on the Evaluator, meaning a weak evaluator gives weak reflections [S4]. Additionally, it does not fix a model that cannot perform the task at all [S4].