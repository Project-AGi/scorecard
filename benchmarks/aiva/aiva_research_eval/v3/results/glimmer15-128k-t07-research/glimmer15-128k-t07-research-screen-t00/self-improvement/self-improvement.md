## How it works

Reflexion is a framework for verbal reinforcement learning: an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1].

The loop has three parts [S2]:

1. **Actor** — the language model that takes actions.
2. **Evaluator** — scores the resulting trajectory.
3. **Self-reflection** — turns the evaluation into verbal feedback.

The reflection is stored as episodic memory and prepended to the next trial [S2]. This allows improvement across trials without changing the model's weights [S1].

## Evidence

Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3].

It improved success rates over the baseline on all three [S3]. The improvement was achieved without any weight updates [S3], consistent with the verbal, memory-based approach described in [S1].

The source pack does not provide numerical success rates for the baseline or for Reflexion, so no specific percentages can be reported from these sources.

## How to apply it

1. **Run an initial attempt** with the Actor, letting the language model take actions on the task [S2].
2. **Evaluate the trajectory** with an Evaluator that scores the resulting attempt [S2].
3. **Generate a reflection** that turns the evaluation into verbal feedback on what went wrong [S2].
4. **Store the reflection as episodic memory** and prepend it to the next trial [S2].
5. **Repeat for several trials**, since Reflexion needs several trials to help [S4].

Apply this as a trial-by-trial loop rather than a single attempt, and do not rely on weight updates — the mechanism is the stored verbal reflection used on the next attempt [S1].

## Risks and limits

- **Higher inference cost:** Reflexion needs several trials to help, so it costs more inference than a single attempt [S4].
- **Dependence on Evaluator quality:** Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. The Evaluator should therefore be as reliable as possible before applying the loop.
- **Not a fix for incapable models:** It does not fix a model that cannot perform the task at all [S4].