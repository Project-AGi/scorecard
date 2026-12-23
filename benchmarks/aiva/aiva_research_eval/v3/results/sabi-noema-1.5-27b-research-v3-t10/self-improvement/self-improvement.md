## How it works

Reflexion is a framework for verbal reinforcement learning in which an agent improves by reflecting on its failures in natural language rather than by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1]. The loop consists of three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback [S2]. The reflection is stored as episodic memory and prepended to the prompt on the next trial [S2].

## Evidence

Reflexion was evaluated on three benchmarks: AlfWorld for decision-making, HotPotQA for multi-hop question answering, and HumanEval for programming [S3]. On all three it improved success rates over the baseline without any weight updates [S3].

## How to apply it

Structure the agent's workflow around the three-part loop: let the language model act as the Actor, score each trajectory with an Evaluator, and generate a self-reflection from that score [S2]. After every failed attempt, write a concise natural-language reflection describing what went wrong and store it as episodic memory so it can be prepended to the next trial [S1]. Because the method needs several trials before it produces a measurable gain, schedule multiple inference passes per task rather than expecting improvement on the first shot [S4].

## Risks and limits

The technique requires several trials to help, which means it costs more inference than a single attempt [S4]. Reflection quality is tightly coupled to the Evaluator: a weak evaluator yields weak reflections, degrading the whole learning loop [S4]. Finally, Reflexion does not fix a model that is fundamentally unable to perform the task at all [S4].