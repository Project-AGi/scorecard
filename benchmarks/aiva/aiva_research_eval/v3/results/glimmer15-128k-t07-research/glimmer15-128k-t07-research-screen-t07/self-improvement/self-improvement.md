## How it works

Reflexion is a framework for verbal reinforcement learning: an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1].

The loop has three parts [S2]:

1. **Actor** — the language model that takes actions.
2. **Evaluator** — scores the resulting trajectory.
3. **Self-reflection** — turns the evaluation into verbal feedback.

The reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence

Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming) [S3]. It improved success rates over the baseline on all three, without any weight updates [S3].

## How to apply it

Apply Reflexion as a trial-based loop, not as a single-attempt improvement:

1. Run the Actor on the task and record the resulting trajectory [S2].
2. Use an Evaluator to score that trajectory [S2].
3. Convert the evaluation into a short, specific verbal reflection on what went wrong [S1][S2].
4. Store the reflection as episodic memory and prepend it to the next trial [S2].
5. Repeat for several trials, reusing prior reflections rather than starting from scratch each time [S1].

The key implementation choice is the Evaluator: because reflection quality depends on evaluation quality, use the strongest available evaluator for the task domain before relying on the reflections it produces [S4].

## Risks and limits

Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. It does not fix a model that cannot perform the task at all [S4].

Therefore, Reflexion is a practical improvement for tasks the agent can already sometimes complete but fails inconsistently, provided a reliable Evaluator is available and the extra inference cost of multiple trials is acceptable [S3][S4].