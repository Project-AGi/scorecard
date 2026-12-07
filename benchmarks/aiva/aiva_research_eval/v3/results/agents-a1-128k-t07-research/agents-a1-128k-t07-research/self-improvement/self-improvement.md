## How it works
Reflexion is a framework for verbal reinforcement learning where an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. The process follows a loop with three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback [S2]. The reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence
Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3]. It improved success rates over the baseline on all three, without any weight updates [S3].

## How to apply it
To apply this technique, the system must be designed to store reflections as episodic memory so they can be used on the next attempt [S2]. Success depends on having a strong Evaluator, as the quality of the reflection relies on this component [S2]. Furthermore, the technique should be applied with the expectation of running multiple trials, as Reflexion needs several attempts to help [S4].

## Risks and limits
A significant cost is that Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. The quality of the output depends on the Evaluator, meaning a weak evaluator gives weak reflections [S4]. Finally, the technique does not fix a model that cannot perform the task at all [S4].