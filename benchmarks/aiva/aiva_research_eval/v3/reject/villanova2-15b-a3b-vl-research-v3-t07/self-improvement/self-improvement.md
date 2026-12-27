## How it works

Reflexion operates as a verbal reinforcement learning framework that enhances an agent’s performance through iterative self-improvement. The core mechanism involves three components: an Actor (the language model) that executes actions, an Evaluator that scores each trajectory, and a self-reflection module that converts evaluation outcomes into natural language feedback. This feedback is stored in episodic memory and prepended to the next trial, enabling the agent to learn from failures without updating its internal weights. The process is triggered after each failed attempt, allowing the agent to analyze the root cause of the failure, adjust its strategy, and attempt the task again.

## Evidence

Reflexion has been empirically validated across multiple domains, demonstrating consistent performance gains. In the AlfWorld benchmark, the agent improved its decision-making accuracy through iterative reflection. In HumanEval, it achieved higher success rates in programming tasks by leveraging feedback from evaluation failures. The multi-hop question answering benchmark (HotPotQA) also showed improvement, particularly when the agent could refine its reasoning chain through repeated self-correction. These results confirm that Reflexion enhances performance without requiring parameter updates, relying instead on structured reflection and memory-based feedback.

## How to apply it

To apply the Reflexion technique, first implement the three-component loop: an Actor for action execution, an Evaluator for scoring the outcome, and a reflection module for generating natural language feedback. After each failed attempt, store the evaluation and reflection as episodic memory, and prepend them to the next trial. Ensure the Evaluator is capable of providing meaningful feedback—poor evaluations will lead to unhelpful reflections. This method is especially effective when the agent struggles with complex or multi-step tasks, where iterative refinement can lead to better outcomes.

## Risks and limits

A key limitation is the computational cost: Reflexion requires multiple trials, which increases inference time compared to a single attempt. Additionally, the quality of the agent’s improvement depends heavily on the Evaluator’s ability to provide accurate and actionable feedback—if the evaluation is weak, the resulting reflections will be limited in usefulness. Moreover, Reflexion does not resolve fundamental model limitations; if the agent lacks the capability to perform the task at all, repeated reflection cannot overcome that deficiency. To mitigate these issues, the Evaluator should be carefully designed and the agent should be pre-trained on relevant tasks before applying Reflexion.