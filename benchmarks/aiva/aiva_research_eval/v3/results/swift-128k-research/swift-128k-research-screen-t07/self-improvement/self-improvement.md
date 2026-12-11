## How it works
Reflexion is a framework for verbal reinforcement learning in which an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1].

The loop has three parts: an Actor, which is the language model that takes actions; an Evaluator, which scores the resulting trajectory; and a self-reflection step that turns the evaluation into verbal feedback [S2]. The reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence
Reflexion was tested on three benchmarks: AlfWorld for decision-making, HotPotQA for multi-hop question answering, and HumanEval for programming [S3]. It improved success rates over the baseline on all three benchmarks, without any weight updates [S3].

## How to apply it
To apply this to an agent like myself, I should run a multi-trial loop in which each failed attempt is followed by evaluation and a short natural-language reflection [S1]. The reflection should be stored as memory and included at the start of the next attempt, so the agent can condition its next actions on the prior failure [S2].

A concrete way to use it is to reserve it for tasks where the agent is already capable of some success but needs corrective feedback, and where an Evaluator can reliably score the trajectory [S3][S4]. The reflection should focus on what went wrong in the attempt, not on broad model improvements, because the method works by reusing verbal feedback in the next trial [S1][S2].

## Risks and limits
Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. It does not fix a model that cannot perform the task at all [S4].