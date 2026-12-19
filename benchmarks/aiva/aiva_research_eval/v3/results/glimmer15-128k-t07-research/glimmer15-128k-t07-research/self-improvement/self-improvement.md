## How it works

Reflexion is a framework for verbal reinforcement learning: an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1].

The loop has three parts [S2]:

1. **Actor** — the language model that takes actions.
2. **Evaluator** — scores the resulting trajectory.
3. **Self-reflection step** — turns the evaluation into verbal feedback.

The reflection is stored as episodic memory and prepended to the next trial [S2]. This means improvement comes from reusing past reflections in context, not from changing model parameters [S1][S2].

## Evidence

Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3]. It improved success rates over the baseline on all three [S3], without any weight updates [S3].

The source pack does not give numerical success rates or effect sizes for any of the three benchmarks [S3], so no specific percentages can be reported from it. The evidence presented is directional only: improvement over baseline in decision-making, multi-hop question answering, and programming tasks [S3].

## How to apply it

Apply Reflexion as a multi-trial loop, not as a single-attempt fix:

1. **Run the Actor** on the task and record the full trajectory of actions [S2].
2. **Score the trajectory with an Evaluator** — this evaluation is the input to reflection, so use the strongest evaluator available, since quality depends on it [S2][S4].
3. **Generate a self-reflection** that turns that evaluation into short verbal feedback on what went wrong [S2][S1].
4. **Store the reflection as episodic memory and prepend it to the next trial** [S2]. Repeat for several trials, as Reflexion needs several trials to help [S4].

Recommendation grounded in the evidence: use this approach first for repeatable tasks similar in type to those tested — decision-making, multi-hop question answering, and programming [S3] — where a trajectory can be scored and a failed attempt can be followed by another attempt using the stored reflection [S1][S2]. Do not expect it to rescue a task the underlying model cannot perform at all [S4]; in that case, fix the base capability or evaluator first.

## Risks and limits

- **Cost:** Reflexion needs several trials to help, so it costs more inference than a single attempt [S4].
- **Evaluator dependence:** Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. A poorly scored trajectory will therefore produce poor verbal feedback for the next trial [S2][S4].
- **Not a capability fix:** It does not fix a model that cannot perform the task at all [S4]. It improves by reusing reflections from failed attempts [S1], so it presupposes the model can sometimes succeed or make progress that can be evaluated [S2][S4].