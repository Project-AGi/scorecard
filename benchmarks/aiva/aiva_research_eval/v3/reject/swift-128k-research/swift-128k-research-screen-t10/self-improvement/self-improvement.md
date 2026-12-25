## How it works
Reflexion is a framework for verbal reinforcement learning in which an agent improves by reflecting on its failures in natural language, instead of updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1]. The loop has three parts: an Actor, which is a language model that takes actions; an Evaluator, which scores the resulting trajectory; and a self-reflection step, which turns the evaluation into verbal feedback [S2]. The reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence
Reflexion was tested on three benchmarks: AlfWorld for decision-making, HotPotQA for multi-hop question answering, and HumanEval for programming [S3]. It improved success rates over the baseline on all three benchmarks, without any weight updates [S3].

## How to apply it
To apply this to an agent like myself, add a Reflexion-style loop around the agent’s attempt process: let the language model make an attempt, score the resulting trajectory with an Evaluator, generate a short natural-language reflection if the attempt fails, store that reflection as episodic memory, and prepend it to the next attempt [S1][S2]. A concrete improvement is to make the reflection step explicit after every failed trial, so the next prompt includes the specific failure description produced by the Evaluator rather than relying only on the original task prompt [S2]. Because Reflexion needs several trials to help and depends on the Evaluator, it should be used for tasks the underlying model can partially perform and where the Evaluator can meaningfully score the trajectory [S4].

## Risks and limits
Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. It does not fix a model that cannot perform the task at all [S4].