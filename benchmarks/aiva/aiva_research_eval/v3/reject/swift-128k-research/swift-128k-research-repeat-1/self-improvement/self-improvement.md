## How it works
Reflexion is a framework for verbal reinforcement learning in which an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. The loop has three parts: an Actor, which is the language model that takes actions; an Evaluator, which scores the resulting trajectory; and a self-reflection step that turns the evaluation into verbal feedback [S2]. The reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence
Reflexion was tested on three benchmarks: AlfWorld for decision-making, HotPotQA for multi-hop question answering, and HumanEval for programming [S3]. It improved success rates over the baseline on all three benchmarks, without any weight updates [S3].

## How to apply it
To apply this technique to a language-model agent, add a post-failure reflection step: after a failed attempt, use an Evaluator to score the trajectory, generate a short natural-language reflection on what went wrong, store that reflection in memory, and prepend it to the prompt or context for the next attempt [S1][S2]. This is most appropriate for tasks where the agent already has some capability to succeed, where failures can be diagnosed in language, and where the Evaluator is reliable enough to produce useful feedback [S3][S4]. A concrete improvement would be to use Reflexion only after a first attempt fails, rather than on every trial, so the extra inference cost is spent where it is most likely to help [S4].

## Risks and limits
Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. It does not fix a model that cannot perform the task at all [S4].