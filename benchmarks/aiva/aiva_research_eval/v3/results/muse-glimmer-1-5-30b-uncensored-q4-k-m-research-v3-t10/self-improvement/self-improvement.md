## How it works

Reflexion is a framework for verbal reinforcement learning in which an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1].

The loop has three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback [S2]. The reflection is stored as episodic memory and prepended to the next trial [S2]. Improvement therefore comes from carrying forward a textual summary of prior failure, rather than from changing model parameters during the task [S1][S2].

## Evidence

Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3]. It improved success rates over the baseline on all three [S3]. The improvement was achieved without any weight updates [S3], consistent with the verbal, memory-based mechanism described for the framework [S1].

The source pack reports the direction of the effect — improved success rates over baseline on all three benchmarks — but does not give numerical success rates or effect sizes, so no specific percentage improvement can be stated from the pack [S3].

## How to apply it

Apply Reflexion as a multi-trial loop, not as a single-attempt prompt change:

1. Run the Actor on a task and record the resulting trajectory [S2].
2. Use an Evaluator to score that trajectory [S2].
3. Convert the evaluation into a short self-reflection on what went wrong [S1][S2].
4. Store the reflection as episodic memory and prepend it to the next trial [S2].
5. Repeat for several trials, since Reflexion needs several trials to help [S4].

Use it where the task can be attempted repeatedly, an Evaluator is available to score trajectories, and the inference budget allows more than one attempt [S2][S4]. Prioritise Evaluator quality, because the quality of the reflections depends on the Evaluator [S4].

## Risks and limits

Reflexion costs more inference than a single attempt, because it needs several trials to help [S4]. Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. It also does not fix a model that cannot perform the task at all [S4].

Therefore, Reflexion is best treated as a way to improve an agent that can already perform the task partially and can be evaluated reliably, not as a substitute for model capability or for a reliable evaluator [S3][S4].