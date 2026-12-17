# Aidon: A Safe and Verifiable Autonomous Agent Framework for Goal Execution

## Abstract

Aidon is an autonomous AI agent framework designed to bridge the gap between natural language goal specification and reliable, verifiable execution. Built for safe operation, the system enables users to define complex tasks in plain language while maintaining strict control over actions through a human-in-the-loop approval process. The core architecture decomposes the goal into a Directed Acyclic Graph (DAG) of steps, executes them within isolated sandboxes, and verifies results using evidence-based criteria. The framework supports dynamic capability growth, allowing the agent to adopt new tools and skills after verification. By integrating memory systems, research capabilities, and adaptive planning, Aidon aims to reduce the token and time costs associated with manual prompt engineering while ensuring that only approved actions are performed live.

## Introduction

Many users wish to leverage AI for complex task automation but lack the expertise to craft effective prompts or manage multi-step workflows. Traditional approaches often require explicit instruction or struggle with uncertainty. Aidon addresses this by automating the planning and execution pipeline. The system accepts a goal in natural language and automatically determines the necessary workflow, utilizing research, planning, and sandboxed execution to ensure safety. The project was developed during a hackathon to demonstrate four key capabilities: natural language input, capability growth, human-in-the-loop safety, and workflow learning. This paper outlines the architecture and operational flow of Aidon, describing how it manages the lifecycle from goal intake to learning.

## Related Work

Autonomous agents have been explored extensively, ranging from simple chatbots to complex systems that utilize tools and search. Existing frameworks often focus on tool usage or planning without prioritizing safety verification or persistent learning. Some approaches rely on external memory systems, while others utilize reinforcement learning for decision-making. Aidon differs by emphasizing a verified execution path where every consequential action requires explicit human approval before live deployment. It also integrates a plugin system for skill acquisition that is tested in a sandbox before adoption.

## Method / Architecture

Aidon operates through a goal loop managed by the `GoalRunner` class in `src/agentic/loop.py`. The process follows a distinct sequence:

1.  **Input and Mode Selection:** The agent accepts goals via chat, command line, or messaging interfaces. It defaults to Plan mode but can operate in Ask mode to conduct a guided interview, producing a verified specification.
2.  **Research and Recall:** The system performs web search and utilizes hybrid memory recall to gather facts and context, ensuring that all claims are sourced.
3.  **Planning:** The agent constructs a plan as a DAG. Nodes represent steps with dependencies, deliverables, and acceptance criteria. The `DAG` class in `src/agentic/dag.py` manages the graph structure, allowing for adaptation based on past experiences.
4.  **Sandbox Execution:** Steps are executed in an isolated environment (Modal Sandbox, Docker, or SSH). The `Sandbox` class in `src/capabilities/sandbox.py` ensures resource limits are enforced.
5.  **Verification:** Before a plan is approved, it is verified using evidence-based checks, such as budget criteria or content matching, implemented in `src/agentic/verify.py`.
6.  **Approval:** A human-in-the-loop gate (`ApprovalGate` in `src/interface/approval.py`) requires explicit consent before any live action occurs. The gate fails closed on timeout.
7.  **Live Execution:** Approved steps are executed in the live environment.
8.  **Learning:** Successful workflows are saved to memory, and the DAG is adapted for future similar goals. The `learn_cycle` in `src/agentic/learn_cycle.py` manages the accumulation of skills and experiences.

The system supports a variety of models, including `Muse Spark Open` for reasoning, `Llama 3.2` for chat, and `Clef 9B` for decision routing. Memory is stored in SQLite with optional FAISS or Qdrant vector stores.

## Evaluation

Aidon is currently in an experimental state, developed during a ten-day hackathon. The snapshot does not provide quantitative benchmark numbers, accuracy figures, or speed claims. The framework successfully demonstrates the ability to plan tasks, execute commands in sandboxed environments, and verify deliverables. It supports integration with various tools and models, including image generation and speech-to-text. However, the system's performance under load, token efficiency, and robustness across diverse task types have not been formally measured in the provided documentation. The codebase is structured to support future scaling and optimization.

## Limitations

The snapshot indicates several limitations and areas for future development. The system is not yet fully implemented in all planned capabilities; for instance, procedural 3D game-asset generation and a dedicated live toolset are identified as future work. The sandbox backend is currently basic, and a stronger isolation layer is noted as a goal. Deterministic plan validation is not yet fully realized. Furthermore, the system relies on external services (e.g., Modal, Baseten, Meta APIs) which may require configuration and credentials. The codebase is still under active development, and not all intended features are present in the current version.

## Conclusion

Aidon presents a framework for autonomous goal execution that prioritizes safety and verifiability. By combining natural language understanding, DAG-based planning, sandboxed execution, and human approval, it aims to make AI automation accessible without sacrificing control. The architecture is modular, allowing for the integration of new tools and the adaptation of past workflows. While still experimental, the project demonstrates a viable path toward safe agentic behavior.

## References

- Aidon Repository (Commit 5ecbbdec, 2026-11-04). README and documentation.
- Aidon Source Tree (src/). Directory structure and file signatures.
- `src/agentic/loop.py`: GoalRunner implementation.
- `src/agentic/dag.py`: DAG node and graph management.
- `src/agentic/verify.py`: Verification logic.
- `src/capabilities/sandbox.py`: Sandbox execution.
- `src/interface/approval.py`: Human-in-the-loop gate.
- `src/memory/memory.py`: Memory and knowledge storage.
- `docs/FEATURES.md`: Documentation of the four hackathon capabilities.
- `docs/ARCHITECTURE.md`: Architecture details and run order.