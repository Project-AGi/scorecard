# How it works

Reflexion is a framework for verbal reinforcement learning that enables an agent to improve by reflecting on its failures in natural language rather than by updating its weights [S1]. The process consists of three parts: an Actor (the language model) that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that converts the evaluation into verbal feedback [S2]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1]. The reflection is stored as episodic memory and prepended to the next trial [S2].

# Evidence

Reflexion was tested on three benchmarks: AlfWorld (decision-making), HotPotQA (multi-hop question answering), and HumanEval (programming). It improved success rates over the baseline on all three, without any weight updates [S3]. The framework relies on the quality of the Evaluator, as a weak evaluator generates weak reflections [S4]. Additionally, Reflexion requires several trials to provide beneficial feedback, which increases the inference cost compared to a single attempt [S4].

# How to apply it

To apply Reflexion, an agent should follow the three-part loop: after performing an action, evaluate the outcome using a dedicated Evaluator, then generate a verbal reflection describing the failure. Store this reflection in memory and prepend it to the prompt for the next trial [S2]. This iterative process allows the agent to learn from past mistakes without modifying its underlying weights [S1].

# Risks and limits

Reflexion cannot fix a model that is fundamentally unable to perform the task [S4]. Because it depends on multiple trials to yield improvement, it incurs higher inference costs than a single attempt [S4]. Furthermore, the effectiveness of the method is directly tied to the quality of the Evaluator; a weak evaluator leads to ineffective reflections [S4].