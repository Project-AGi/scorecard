## How it works
Reflexion improves an agent without changing its weights: after a failed attempt, the agent writes a short natural-language reflection on what went wrong, stores that reflection in memory, and uses it on the next attempt [S1]. The loop has three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback [S2]. The reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence
Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3]. It improved success rates over the baseline on all three, with no weight updates [S3]. The improvement is tied to the reflection-and-memory mechanism rather than to parameter changes [S1][S2].

## How to apply it
For an agent like this one, run the same loop: let the Actor attempt the task, score the resulting trajectory with an Evaluator, convert the evaluation into a short verbal reflection on what went wrong, store that reflection as episodic memory, and prepend it to the next trial [S2]. Repeat across several trials rather than expecting one failed attempt to fix the model by itself [S4]. Keep the reflection focused on the failure mode, because the quality of the next attempt depends on the quality of the feedback [S4].

## Risks and limits
Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. It does not fix a model that cannot perform the task at all [S4]. The evidence in the pack is limited to the three named benchmarks and the reported improvement over baseline; it does not provide a universal guarantee for every task or model [S3][S4].