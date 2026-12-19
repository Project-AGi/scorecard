## How it works

Reflexion is a framework for verbal reinforcement learning: an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1].

The loop has three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback [S2]. The reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence

Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3]. It improved success rates over the baseline on all three, without any weight updates [S3].

The source pack does not give numerical success rates for these benchmarks, so no specific percentages are claimed here.

## How to apply it

1. Run the task as the Actor, taking actions and producing a trajectory [S2].
2. Score that trajectory with an Evaluator [S2]. The quality of the next step depends on this evaluation, so use the strongest available evaluator for the task.
3. If the attempt fails, write a short self-reflection in natural language on what went wrong, based on the evaluation [S1][S2].
4. Store the reflection as episodic memory [S2].
5. Prepend the stored reflection to the next trial and retry the task [S2].

Repeat this cycle over several trials, as the benefit comes from using prior reflections rather than from a single attempt [S1][S4].

## Risks and limits

Reflexion needs several trials to help, so it costs more inference than a single attempt [S4].

Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4].

It does not fix a model that cannot perform the task at all [S4].