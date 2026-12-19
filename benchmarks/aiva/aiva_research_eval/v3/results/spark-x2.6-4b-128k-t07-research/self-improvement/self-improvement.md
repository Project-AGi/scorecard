## How it works

Reflexion is a framework for verbal reinforcement learning in which an agent improves by reflecting on its failures in natural language rather than by updating its weights [S1]. The loop has three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback [S2].

After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1]. The reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence

Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming). It improved success rates over the baseline on all three, without any weight updates [S3].

## How to apply it

To apply this technique, follow the three-part loop: use the language model as the Actor, run an Evaluator that scores the resulting trajectory, and then perform a self-reflection step that converts the evaluation into verbal feedback [S2]. After a failed attempt, write a short reflection on what went wrong, store it in episodic memory, and prepend it to the next trial [S1].

Begin with a benchmark such as AlfWorld, HotPotQA, or HumanEval, where Reflexion demonstrated improvement over baseline without weight updates [S3]. Maintain the reflection in memory so it is available on subsequent trials [S2].

## Risks and limits

Reflexion requires several trials to help, so it costs more inference than a single attempt [S4]. Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. It does not fix a model that cannot perform the task at all [S4].