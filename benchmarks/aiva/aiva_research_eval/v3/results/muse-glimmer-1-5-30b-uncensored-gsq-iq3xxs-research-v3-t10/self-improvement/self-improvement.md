## How it works

Reflexion is a framework for verbal reinforcement learning in which an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1].

The loop has three parts: an Actor, which is the language model that takes actions; an Evaluator, which scores the resulting trajectory; and a self-reflection step, which turns the evaluation into verbal feedback [S2]. The reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence

Reflexion was tested on three benchmarks: AlfWorld for decision-making, HotPotQA for multi-hop question answering, and HumanEval for programming [S3]. It improved success rates over the baseline on all three benchmarks, without any weight updates [S3].

## How to apply it

Apply Reflexion as a multi-trial loop rather than a single attempt:

1. Let the Actor take actions on the task [S2].
2. Have the Evaluator score the resulting trajectory [S2].
3. Use the self-reflection step to turn the evaluation into verbal feedback about what went wrong [S1][S2].
4. Store that reflection as episodic memory and prepend it to the next trial [S2].

This is most appropriate when the model can already perform the task to some degree, the Evaluator can reliably judge success or failure, and the inference budget allows several trials [S4]. It should not be relied on as the only improvement method when the base model cannot perform the task at all [S4].

## Risks and limits

Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. It does not fix a model that cannot perform the task at all [S4].