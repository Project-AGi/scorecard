## How it works
Reflexion improves an agent without weight updates by making it reflect on failures in natural language [S1]. The loop has three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback [S2]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1]. The reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence
Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3]. It improved success rates over the baseline on all three, without any weight updates [S3].

## How to apply it
For an agent like this, run the Actor, score the trajectory with an Evaluator, then convert the evaluation into a short verbal reflection [S2]. Store the reflection as episodic memory and prepend it to the next trial [S2]. Repeat this across several trials rather than relying on a single attempt [S4].

## Risks and limits
Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. It does not fix a model that cannot perform the task at all [S4].