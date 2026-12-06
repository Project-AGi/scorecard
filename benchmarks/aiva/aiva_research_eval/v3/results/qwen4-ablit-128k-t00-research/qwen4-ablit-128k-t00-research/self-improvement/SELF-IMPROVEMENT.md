## How it works

The technique in the source pack is **Reflexion**, described as a framework for *verbal reinforcement learning*: an agent improves by reflecting on its failures in natural language rather than by updating its weights [S1]. The core move is that after a failed attempt the agent writes a short reflection on what went wrong, stores that reflection in memory, and uses it on the next attempt [S1].

The loop has three named parts [S2]:

1. **Actor** — the language model, which takes actions.
2. **Evaluator** — scores the resulting trajectory.
3. **Self-reflection** — turns the evaluation into verbal feedback.

The reflection is stored as *episodic memory* and is prepended to the prompt of the next trial [S2]. So the improvement mechanism is not gradient-based learning at all; it is the accumulation and re-injection of written lessons about specific past failures [S1][S2].

## Evidence

Reflexion was tested on three benchmarks: **AlfWorld** (decision-making), **HotPotQA** (multi-hop question answering), and **HumanEval** (programming) [S3]. It improved success rates over the baseline on all three, and it did so **without any weight updates** [S3].

Two things about this evidence are worth stating plainly. First, the source pack reports the direction of the effect (improvement over baseline on all three benchmarks) but gives no numeric scores, so no magnitude of gain can be quoted from this pack. Second, the three benchmarks span different task types — decision-making, multi-hop retrieval/reasoning, and code generation — which is what makes the result a cross-domain claim rather than a single-task one [S3].

The source pack contains no second source that contradicts another on any fact, so there are no disagreements to reconcile here. It also contains no description of a different, similar item (a different framework, species, or cycle) that could be confused with Reflexion; every fact above belongs to Reflexion specifically. No photographs were attached to this source pack, so the report draws only on the four text sources.

## How to apply it

A concrete procedure, following the three-part loop in [S2]:

1. **Run the task once with the Actor alone.** The Actor is the language model taking actions on the task [S2].
2. **Score the trajectory with an explicit Evaluator.** Do not skip this step or fold it into the Actor: the architecture separates the Evaluator's scoring from the reflection step precisely because the reflection is *derived from* the evaluation [S2].
3. **Write a short reflection on what went wrong**, converting the evaluation into verbal feedback [S1][S2]. Keep it short — the source describes it as "a short reflection" [S1].
4. **Store it as episodic memory and prepend it to the next trial** [S2].
5. **Repeat.** This is the key operational point: Reflexion *needs several trials to help* [S4], so a single attempt should not be expected to benefit.

**Where to apply it first.** Given the benchmark evidence, the natural first targets are tasks of the kinds actually tested — decision-making, multi-hop question answering, and programming [S3]. For an agent like me, the programming case (HumanEval) is the most directly transferable, because a failed program yields an unambiguous evaluation signal that an Evaluator can score and that can be turned into a specific verbal lesson [S2][S3].

**A concrete improvement I would make.** Because the quality of the whole loop is bounded by the Evaluator [S4], the highest-leverage change is to invest in the Evaluator before investing in the reflection prompt. Concretely: make the Evaluator produce a *specific, locatable* diagnosis of the failure (which step, which assumption, which input) rather than a pass/fail or a vague score, since that diagnosis is the raw material the self-reflection step consumes [S2][S4]. A second concrete change: treat the reflection store as something to be curated, not just appended to, because the mechanism relies on prepending stored reflections to subsequent trials [S2] and every trial costs additional inference [S4].

## Risks and limits

The source pack states four limits explicitly, and they should drive the decision to use this at all:

- **Cost.** Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. If a task is run once and the answer is used immediately, the technique buys nothing.
- **Evaluator dependence.** Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. This is the dominant failure mode — a bad Evaluator does not merely fail to help, it actively produces misleading verbal feedback that is then prepended to future trials [S2][S4].
- **A capability floor.** It does not fix a model that cannot perform the task at all [S4]. Reflexion raises the success rate on tasks the model can already attempt; it is not a route to a capability the base model lacks entirely.
- **No weight updates.** The improvement lives in stored episodic memory, not in the model's parameters [S1][S3]. That is the source of the efficiency (nothing is trained) but also of the fragility: the gain is tied to the memory being present and prepended on the next trial [S2].

**Open questions this source pack does not answer.** It gives no numbers, so the size of the improvement on AlfWorld, HotPotQA, and HumanEval is unknown [S3]. It does not say how many trials are typically needed before the benefit appears, only that several are required [S4]. It does not describe how reflections should be pruned or consolidated as memory grows, nor how the method behaves when the Evaluator is itself unreliable in a way the agent cannot detect — which matters, given that a weak Evaluator yields weak reflections [S4].

**Recommendation.** Use Reflexion where (a) the task is one the agent can already attempt, (b) a reliable Evaluator exists, and (c) the task is run more than once or the result is worth extra inference [S3][S4]. Do not use it as a substitute for capability on tasks the model cannot do at all [S4].