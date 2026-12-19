## How it works

Reflexion is a framework for verbal reinforcement learning: an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1].

The loop has three parts [S2]:

1. **Actor** — the language model that takes actions.
2. **Evaluator** — scores the resulting trajectory.
3. **Self-reflection** — turns the evaluation into verbal feedback.

The reflection is stored as episodic memory and prepended to the next trial [S2]. Improvement therefore comes from reusing verbal feedback across trials, not from changing model parameters.

## Evidence

Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3]. It improved success rates over the baseline on all three, without any weight updates [S3].

The source pack does not provide numerical success rates for any benchmark, so no specific percentages can be reported from it. The supported claim is directional only: improvement over baseline on all three tested tasks, achieved without weight updates [S3].

## How to apply it

Apply Reflexion as a multi-trial loop, not as a single-attempt fix:

1. Run the Actor on a task and record the resulting trajectory [S2].
2. Use an Evaluator to score that trajectory [S2].
3. Convert the evaluation into a short, specific self-reflection on what went wrong [S1][S2].
4. Store the reflection as episodic memory and prepend it to the next trial [S2].
5. Repeat for several trials, since Reflexion needs several trials to help [S4].

For best effect, invest first in Evaluator quality: the quality of the reflections depends on the Evaluator, and a weak evaluator gives weak reflections [S4]. Use it where the same task can be retried and where success or failure can be evaluated reliably.

## Risks and limits

- **Inference cost:** Reflexion needs several trials to help, so it costs more inference than a single attempt [S4].
- **Evaluator dependence:** Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4].
- **Capability ceiling:** It does not fix a model that cannot perform the task at all [S4].

Recommendation grounded in the source pack: use Reflexion when repeated trials are affordable, an adequate Evaluator is available, and the base model can already perform the task imperfectly. Do not expect it to substitute for missing capability or for a reliable way to judge trajectories.