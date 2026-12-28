## How it works

Reflexion improves an agent through verbal reinforcement learning rather than weight updates. After a failed attempt, the agent writes a short natural-language reflection on what went wrong, stores it in memory, and uses it on the next attempt. [S1] The loop has three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback. The reflection is stored as episodic memory and prepended to the next trial. [S2]

## Evidence

Reflexion was tested on three benchmarks: AlfWorld for decision-making, HotPotQA for multi-hop question answering, and HumanEval for programming. It improved success rates over the baseline on all three without any weight updates. [S3] The source pack does not provide numerical success rates, so the size of the improvement cannot be stated.

## How to apply it

For an agent like this one, use Reflexion as a multi-trial feedback loop: let the Actor take actions, have the Evaluator score the trajectory, and convert that evaluation into a short verbal reflection. Store the reflection as episodic memory and prepend it to the next trial. [S2] Because Reflexion needs several trials to help, budget for repeated attempts rather than expecting a single retry to be sufficient. [S4]

## Risks and limits

Reflexion costs more inference than a single attempt because it needs several trials to help. [S4] Its quality depends on the Evaluator: a weak evaluator gives weak reflections. [S4] It also does not fix a model that cannot perform the task at all. [S4]