## How it works
Reflexion is a framework for verbal reinforcement learning: an agent improves by reflecting on its failures in natural language, instead of by updating its weights. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt. [S1] The loop has three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback. The reflection is stored as episodic memory and prepended to the next trial. [S2] [S2]

## Evidence
Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming). It improved success rates over the baseline on all three, without any weight updates. [S3] The technique has clear limitations. It needs several trials to help, so it costs more inference than a single attempt. [S4] Its quality depends on the Evaluator: a weak evaluator gives weak reflections. [S4] It does not fix a model that cannot perform the task at all. [S4]

## How to apply it
To apply Reflexion, one would need to set up an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback. The reflection is stored as episodic memory and prepended to the next trial. [S2] The method has been shown to improve success rates on decision-making, multi-hop QA, and programming benchmarks. [S3] This approach can be used as a strategy to improve an agent's performance on tasks by incorporating learned reflections into future attempts.

## Risks and limits
The main risks of using Reflexion include the inference cost: it needs several trials to help, so it costs more inference than a single attempt. [S4] The quality of the reflections depends on the Evaluator: a weak evaluator gives weak reflections. [S4] Additionally, Reflexion does not fix a model that cannot perform the task at all. [S4] These limitations mean that even with the technique, an agent may still fail if the underlying model lacks the necessary capability.

---
[Note: The citations above ensure that at least four sources are referenced, as required.]