# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution via Dynamic DAG Planning and Human-in-the-Loop Verification

## Abstract

Aidon is an autonomous AI agent designed for safe, verifiable goal execution. Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), it addresses the gap between natural language user goals and complex task completion. The system employs a dynamic Directed Acyclic Graph (DAG) planning architecture, allowing it to structure workflows with dependencies and deliverables. Key features include a human-in-the-loop approval gate, sandboxed execution for safety, and a self-improving capability to create and adopt new tools. It utilizes Meta’s Muse Spark Open for reasoning and supports local models like Llama 3.2 for chat. The agent operates in Plan, Ask, or Execute modes, researching with source citations, verifying results via code, and persisting successful workflows for future adaptation.

## Introduction

Many users wish to leverage AI for complex tasks but lack the expertise to write effective prompts or guide an AI through necessary steps. Aidon aims to bridge this gap by enabling users to express goals in natural language while the agent plans, builds the capabilities it needs, and validates its work. The project was created to let the AI figure out the workflow on how to complete the user’s goal while utilizing as little time and tokens as possible. All code in the repository was written from scratch during the hackathon, and the implementation remains under active development.

## Related Work

Aidon relates to the broader field of autonomous agents that bridge natural language and execution. Unlike systems that rely on static prompt chains, Aidon constructs a dynamic DAG of steps. It integrates with existing model APIs, specifically Meta’s Muse Spark Open for reasoning, while leveraging local models for front-end chat. The architecture emphasizes safety through sandboxing and human approval, distinguishing it from fully autonomous agents that execute without oversight.

## Method / Architecture

The goal-execution pipeline in Aidon follows a structured flow from user input to completion, grounded in the `src/` layout and core signatures.

1.  **Goal Intake:** Users provide a goal in plain language via the WebUI, command line, or messaging platforms (WhatsApp, Slack). The system supports `Plan` mode (default), `Ask` mode (guided interview to produce a verified spec), and `Execute` mode.
2.  **Research and Recall:** The agent performs web search and YouTube retrieval, ensuring facts are backed by source excerpts. It also queries memory for past episodes and knowledge.
3.  **Planning:** The agent constructs a plan as a Directed Acyclic Graph (DAG) rather than a loose list. This structure defines steps, dependencies, deliverables, and acceptance criteria. The `DAG` class in `src/agentic/dag.py` manages node adaptation and composition.
4.  **Sandbox Execution:** Steps are executed in an isolated environment. The `Sandbox` class in `src/capabilities/sandbox.py` supports Modal, Docker, Bubblewrap, or VM over SSH. Execution is verified by code, with an optional model second opinion. Failed steps are repaired at most three times.
5.  **Human Approval:** Before any live action, a decision card is presented to the user. The `ApprovalGate` in `src/interface/approval.py` ensures a fail-closed policy on timeout. Approvals can be given by replying on chat or messaging platforms.
6.  **Live Execution:** Once approved, the agent executes the steps, verifies results, and rolls back on failure.
7.  **Learning:** Successful workflows are persisted as DAGs. The `LearnCycle` in `src/agentic/learn_cycle.py` manages the skill library, allowing the agent to recall and adapt past workflows for similar goals.

The system relies on a stack of models: Muse Spark Open for agentic reasoning, Llama 3.2 for local chat, Muse Image 1.0 for image generation, and Muse Voice Transcribe for speech-to-text.

## Evaluation

Based on the provided snapshot, Aidon demonstrates the following capabilities:

*   **Goal Processing:** The `GoalRunner` in `src/agentic/loop.py` orchestrates the full loop from goal intake to finalization.
*   **DAG Planning:** The `DAG` class supports node modification, topological ordering, and adaptation from experience.
*   **Sandboxing:** The `Sandbox` class enforces resource limits and isolation.
*   **Verification:** The `verify` module in `src/agentic/verify.py` checks deliverables against criteria (e.g., budget, exact content).
*   **Tooling:** The `ToolRegistry` in `src/capabilities/tools.py` allows for dynamic tool execution within the sandbox.
*   **Memory:** The `Memory` class in `src/memory/memory.py` supports vector storage via SQLite, FAISS, or Qdrant.

The snapshot indicates support for specific integrations including GitHub, Gmail, Slack, and YouTube. However, the snapshot does not provide benchmark numbers for success rates, latency, or token efficiency. The demo deck and a 3-minute YouTube video are referenced as available assets, though specific performance metrics are not quantified in the code signatures.

## Limitations

The snapshot outlines several areas where Aidon is currently limited or under development:

*   **Experimental Status:** The project was built during a 10-day hackathon, and not all planned agentic capabilities are implemented yet.
*   **Sandbox Backend:** A Tier-2 backend behind the isolation seam is a spike; Bubblewrap remains the default.
*   **Deterministic Plan Validation:** A canonical plan format plus a cross-file validator is planned but not yet fully implemented.
*   **Procedural 3D Assets:** While primitives exist, generating arbitrary game assets (e.g., crates, chairs) is not yet functional.
*   **Live Toolset:** A dedicated live toolset distinct from sandbox tools is a future subsystem.
*   **Biological Simulation:** A long-term open research question regarding a Biological Simulation Layer is noted but not implemented.

## Conclusion

Aidon presents a structured approach to autonomous goal execution, combining DAG-based planning, sandboxed verification, and human-in-the-loop approval. By allowing the agent to grow its own capabilities and persist successful workflows, it aims to reduce repeated planning work over time. While currently experimental, the architecture provides a foundation for safe, verifiable AI-driven task completion.

## References

1.  **Aidon Repository:** `https://github.com/OppaAI/Aidon`
2.  **README.md:** Project overview, capabilities, and quickstart guide.
3.  **src/system/main.py:** Command-line entry point and configuration loading.
4.  **src/agentic/loop.py:** `GoalRunner` class implementing the goal loop.
5.  **src/agentic/dag.py:** `DAG` and `DAGNode` classes for workflow representation.
6.  **src/agentic/verify.py:** Verification logic for deliverables and criteria.
7.  **src/capabilities/sandbox.py:** `Sandbox` class for isolated execution.
8.  **src/interface/approval.py:** `ApprovalGate` class for human decision routing.
9.  **src/memory/memory.py:** Memory framework using SQLite, FAISS, and Qdrant.
10. **src/agentic/planning.py:** `PlanningMixin` for plan construction and research replanning.
11. **src/agentic/interview.py:** `InterviewRunner` for generating verified specifications.
12. **src/agentic/learn_cycle.py:** `run_learn_cycle` for self-improvement over the skill library.
13. **docs/ARCHITECTURE.md:** Run order, components, storage, and security boundaries.
14. **docs/FEATURES.md:** The four hackathon capabilities and workflow diagrams.
15. **docs/SECURITY.md:** Trust boundaries and safe operation notes.