## How it works

Reflexion is a framework for verbal reinforcement learning: an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1].

The loop has three parts [S2]:

1. **Actor** — the language model that takes actions.
2. **Evaluator** — scores the resulting trajectory.
3. **Self-reflection step** — turns the evaluation into verbal feedback.

The reflection is stored as episodic memory and prepended to the next trial [S2]. This means improvement comes from reusing verbal feedback across attempts, not from changing model weights [S1][S3].

## Evidence

Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3]. It improved success rates over the baseline on all three [S3].

The improvement was achieved without any weight updates [S3], which supports the core claim that verbal reflection stored and reused on later trials can improve performance [S1][S2].

The source pack does not give numerical success rates, effect sizes, or trial counts for these benchmarks, so the evidence here is directional — improvement over baseline on all three tested tasks — rather than quantified [S3].

## How to apply it

Apply Reflexion as a multi-trial loop, not a single-attempt fix:

1. **Run a trial** with the Actor and record the full trajectory [S2].
2. **Evaluate it** with an Evaluator that scores whether the trajectory succeeded and where it went wrong [S2][S4].
3. **Write a short verbal reflection** on what went wrong, based on that evaluation [S1][S2].
4. **Store the reflection as episodic memory** and prepend it to the next trial so the Actor can use it [S2].
5. **Repeat for several trials**, since Reflexion needs several trials to help [S4].

Recommendation: use it when the task can be attempted repeatedly, the outcome can be evaluated reliably, and the extra inference cost is acceptable [S4]. Prioritise a strong Evaluator before scaling trials, because a weak evaluator gives weak reflections [S4].

## Risks and limits

- **Inference cost:** Reflexion needs several trials to help, so it costs more inference than a single attempt [S4].
- **Evaluator dependence:** Its quality depends on the Evaluator; a weak evaluator gives weak reflections [S4]. Poor evaluation therefore limits the value of the stored memory prepended to the next trial [S2].
- **Not a capability fix:** It does not fix a model that cannot perform the task at all [S4]. Reflection can guide a capable model toward a better attempt, but the source pack does not claim it creates the underlying ability from scratch [S1][S4].