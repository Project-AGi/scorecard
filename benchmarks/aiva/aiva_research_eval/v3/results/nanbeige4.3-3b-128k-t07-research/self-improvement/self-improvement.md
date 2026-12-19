## How it works

The technique researched is **Reflexion**, a framework for verbal reinforcement learning. An agent improves by reflecting on its failures in natural language instead of by updating its weights: after a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1]. Reflexion’s loop has three parts: an **Actor** (the language model that takes actions), an **Evaluator** that scores the resulting trajectory, and a **self-reflection step** that turns the evaluation into verbal feedback [S2]. The reflection is stored as episodic memory and is prepended to the next trial [S2].

## Evidence

Reflexion was tested on three benchmarks: **AlfWorld** (decision-making), **HotPotQA** (multi-hop question answering), and **HumanEval** (programming). It improved success rates over the baseline on all three benchmarks, without any weight updates [S3].

## How to apply it

To apply Reflexion to an agent like yourself, implement the loop in the agent workflow as follows: first, let the **Actor** perform actions; second, use the **Evaluator** to score the resulting trajectory; third, run the **self-reflection step** to convert that evaluation into verbal feedback; fourth, store the reflection as episodic memory; and fifth, prepend it to the next attempt [S2]. A concrete application grounded in the source pack is to treat Reflexion as a repeated-attempt process rather than a one-shot improvement: after each failed attempt, ensure the reflection explicitly captures what went wrong, and feed that stored verbal feedback into subsequent trials [S1][S2]. Because Reflexion relies on the Evaluator’s quality, the evaluator should provide meaningful trajectory scores so the reflections are informative [S4].

## Risks and limits

- **Trial cost:** Reflexion needs several trials to help, so it costs more inference than a single attempt [S4].
- **Evaluator dependency:** Its quality depends on the Evaluator; a weak evaluator gives weak reflections [S4].
- **Scope limitation:** It does not fix a model that cannot perform the task at all [S4].

The source pack presents consistent values across [S1]–[S4] for Reflexion’s mechanism, evidence, application, and limits; no conflicting fact requiring a named disagreement was identified in the supplied material.