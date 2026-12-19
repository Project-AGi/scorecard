## How it works

Reflexion is a framework for verbal reinforcement learning: an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1].

The loop has three parts [S2]:

1. **Actor** — the language model that takes actions.
2. **Evaluator** — scores the resulting trajectory.
3. **Self-reflection step** — turns the evaluation into verbal feedback.

The reflection is stored as episodic memory and prepended to the next trial [S2]. This makes the improvement verbal and trial-based, rather than a change to model weights [S1][S2].

## Evidence

Reflexion was tested on three benchmarks [S3]:

- **AlfWorld** — decision-making
- **HotPotQA** — multi-hop question answering
- **HumanEval** — programming

It improved success rates over the baseline on all three, without any weight updates [S3]. The source pack does not give numerical success rates or effect sizes for these benchmarks, so the evidence available here supports the direction of improvement across the three tested domains, but not the magnitude of improvement in any one domain [S3].

## How to apply it

Apply Reflexion as a multi-trial loop, not as a single-attempt prompt addition:

1. **Run the Actor on the task** and record the trajectory of actions taken [S2].
2. **Have an Evaluator score that trajectory** [S2]. The quality of this step matters: a weak evaluator gives weak reflections [S4], so use the strongest available evaluator for the task before relying on the reflection.
3. **Generate a self-reflection** that turns the evaluation into verbal feedback on what went wrong [S2].
4. **Store the reflection as episodic memory and prepend it to the next trial** [S2]. After a failed attempt, use the stored reflection on the next attempt rather than starting from scratch [S1].
5. **Repeat for several trials** — Reflexion needs several trials to help [S4].

Use it where the task is performable by the model in the first place and where there is inference budget for multiple attempts, since it costs more inference than a single attempt [S4]. Do not expect it to rescue a task the model cannot perform at all [S4].

## Risks and limits

- **Inference cost:** Reflexion needs several trials to help, so it costs more inference than a single attempt [S4].
- **Evaluator dependence:** Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. If the Evaluator mis-scores a trajectory, the resulting reflection is likely to misdirect the next trial.
- **Limited to performable tasks:** It does not fix a model that cannot perform the task at all [S4]. The reflection mechanism improves on prior attempts; it is not presented in the source pack as a way to add a missing underlying capability.