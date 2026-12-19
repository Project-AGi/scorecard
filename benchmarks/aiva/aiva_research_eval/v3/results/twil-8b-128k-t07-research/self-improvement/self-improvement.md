## How it works
Reflexion is a framework for verbal reinforcement learning: an agent improves by reflecting on its failures in natural language, instead of by updating its weights. [S1] After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt. [S1] The loop consists of three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self‑reflection step that turns the evaluation into verbal feedback. [S2] The reflection is stored as episodic memory and prepended to the next trial. [S2]

## Evidence
Reflexion was tested on three benchmarks: AlfWorld (decision‑making), HotPotQA (multi‑hop question answering), and HumanEval (programming). It improved success rates over the baseline on all three, without any weight updates. [S3]

## How to apply it
When using Reflexion, first run the agent’s action with the Actor, then evaluate the resulting trajectory with an Evaluator. Based on the evaluation score, have the agent generate a short reflection describing what went wrong, store that reflection in episodic memory, and prepend it to the input of the next trial. This approach requires an Evaluator; a weak evaluator yields weak reflections, so choose a reliable evaluator. [S2][S4] Repeat this loop for several trials to allow the accumulated reflections to improve performance. [S1]

## Risks and limits
Reflexion needs several trials to help, so it costs more inference than a single attempt. [S4] Its quality depends on the Evaluator: a weak evaluator gives weak reflections. [S4] It does not fix a model that cannot perform the task at all. [S4] Because it does not update model weights, it may not address fundamental capacity limitations. [S1]