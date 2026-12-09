# Aidon: Adaptive DAG Planning for Safe Autonomous Goal Execution

## Abstract

Aidon is an autonomous AI agent designed for safe, verifiable goal execution in natural language. Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon bridges the gap between user intent and complex task completion without requiring prompt engineering expertise. The system operates by converting user goals into verified specifications, constructing adaptive Directed Acyclic Graphs (DAGs) of workflow steps, and executing them within isolated sandboxes. A core contribution is the human-in-the-loop approval gate, which ensures no live action occurs without explicit consent. Aidon also features a capability growth mechanism, allowing it to draft, test, and adopt new tools and skills. This paper describes the architecture, the goal-execution pipeline, and the safety mechanisms grounded in the current codebase snapshot.

## Introduction

Many users wish to leverage AI for complex tasks but lack the technical knowledge to guide the process or write effective prompts. Aidon addresses this by enabling users to express goals in plain language, while the agent plans, builds necessary capabilities, and validates its work. The system aims to minimize time and token usage by reusing successful workflows and adapting them to new contexts.

The primary contributions of Aidon are:
1.  **Adaptive DAG Planning:** Plans are represented as directed acyclic graphs with dependencies, deliverables, and acceptance criteria, rather than loose lists.
2.  **Sandboxed Execution:** Work runs in isolated environments (Modal, Docker, Bubblewrap) before live deployment.
3.  **Human-in-the-Loop:** Every consequential action passes through a decision card; the system fails closed on timeout.
4.  **Capability Growth:** The agent can create, test, and adopt tools and skills tailored to the user's task.

## Related Work

Aidon operates within the domain of autonomous agents and agentic workflows. It relates to approaches that utilize Large Language Models (LLMs) for planning and tool use. Unlike systems that rely solely on model assertions, Aidon emphasizes evidence-based verification and sandbox isolation. The architecture draws on concepts from workflow management systems, where tasks are structured as graphs, and from human-computer interaction, where approval gates mediate autonomy. The implementation leverages Meta models for reasoning and supporting infrastructure for memory and execution, distinguishing it from generic chat interfaces.

## Method / Architecture

The Aidon goal-execution pipeline follows a structured flow from input to learning. The core logic resides in `src/agentic/loop.py` within the `GoalRunner` class.

### 1. Input and Specification
Users provide goals via chat, command line, or messaging platforms. Aidon supports two primary modes:
*   **Plan Mode (Default):** The agent plans directly based on the goal.
*   **Ask Mode:** An `InterviewRunner` (`src/agentic/interview.py`) conducts a guided interview to produce a verified specification (`Spec` class in `src/agentic/spec.py`).

### 2. Research and Recall
Before planning, the system performs research. A `Researcher` (`src/agentic/research.py`) fetches facts from the web and YouTube, ensuring claims are supported by source excerpts. The system also queries memory (`src/memory/memory.py`) for past episodes and knowledge, using hybrid retrieval over SQLite, FAISS, or Qdrant.

### 3. Planning
The `PlanningMixin` (`src/agentic/planning.py`) constructs a plan. Plans are represented as a `DAG` (`src/agentic/dag.py`), where nodes (`DAGNode`) represent steps with dependencies, deliverables, and acceptance criteria. This structure allows the agent to understand what depends on what and defines "done" for each step.

### 4. Sandbox Execution
Execution occurs in an isolated environment managed by the `Sandbox` class (`src/capabilities/sandbox.py`). Supported backends include Modal, Docker, Bubblewrap, and SSH. The system executes steps, verifies results by code, and repairs failed steps (at most 3 attempts). An optional model verifier can provide a second opinion.

### 5. Human Approval
Before any live action, an `ApprovalGate` (`src/interface/approval.py`) presents a decision card to the user. The policy is fail-closed on timeout. Approvals can be given via the interface or by replying "approve" or "reject" on connected messaging platforms.

### 6. Live Execution and Verification
Once approved, the `DAGExecutor` (`src/agentic/dag_executor.py`) runs the workflow. It supports crash-resume checkpoints. Upon completion, the system verifies deliverables against criteria (`src/agentic/verify.py`) and rolls back on failure.

### 7. Learning and Adaptation
Successful workflows are persisted in a DAG library (`src/agentic/dag_store.py`). The `adapt` module (`src/agentic/adapt.py`) generalizes these workflows for future similar goals. The agent also maintains a skill library (`src/agentic/skill_library.py`) where new tools and skills undergo a candidate → validated → trusted lifecycle.

### 8. Model Stack
The system utilizes a mix of models:
*   **Reasoning:** Muse Spark Open (via Baseten API).
*   **Front-end:** Llama 3.2 (via local Ollama).
*   **Decision:** Clef 9B (via Modal).
*   **Vision/ASR:** Muse Image 1.0, Muse Voice Transcribe, SAM.
*   **Embedding:** EmbeddingGemma 2.

## Evaluation

The snapshot provides a qualitative description of capabilities rather than quantitative benchmarks. Aidon demonstrates the following functional capabilities:

*   **Natural Language Input:** The system accepts goals in plain language across chat, WhatsApp, Slack, and CLI.
*   **Interview Mode:** The agent can interview the user to fill in missing details and produce a verified spec.
*   **Tool Creation:** The agent can draft, sandbox-test, and adopt new tools and skills.
*   **Human Approval:** The system enforces a human decision card before live actions.
*   **DAG Planning:** Plans are generated as directed acyclic graphs with dependencies.
*   **Sandboxing:** Execution is isolated via Modal, Docker, or local isolation.

No benchmark numbers, accuracy figures, or speed claims are reported in the snapshot. The system is described as "experimental" and "under active development." A demo deck is available in `demo/assets/index.html`.

## Limitations

Based on the snapshot, Aidon has several limitations:

1.  **Development Status:** The codebase was written during a 10-day hackathon and is not fully complete. Not all planned agentic capabilities are implemented.
2.  **Missing Features:**
    *   Procedural 3D game-asset generation is not yet functional for arbitrary meshes.
    *   A dedicated live toolset subsystem is not yet built.
    *   A Tier-2 sandbox backend is not yet deployed.
    *   Deterministic plan validation (canonical format plus cross-file validator) is not yet implemented.
3.  **Infrastructure Dependencies:** The system relies on external services (Baseten, Modal, Meta Model API) and local configurations (Ollama, Qdrant, SQLite).
4.  **Security Boundaries:** While sandboxing is used, the snapshot notes that trust boundaries and safe operation require careful configuration by the user.

## Conclusion

Aidon presents a framework for autonomous goal execution that prioritizes safety and verifiability. By combining adaptive DAG planning, sandboxed execution, and human-in-the-loop approval, the system allows users to delegate complex tasks without compromising control. The capability growth mechanism further extends the agent's utility over time. While currently experimental, the architecture provides a foundation for safe agentic workflows.

## References

1.  OppaAI/Aidon Repository. README.md. Commit 5ecbbdec, 2026-11-04.
2.  OppaAI/Aidon. `src/agentic/loop.py`. `GoalRunner` class.
3.  OppaAI/Aidon. `src/agentic/dag.py`. `DAG` and `DAGNode` classes.
4.  OppaAI/Aidon. `src/capabilities/sandbox.py`. `Sandbox` class.
5.  OppaAI/Aidon. `src/interface/approval.py`. `ApprovalGate` class.
6.  OppaAI/Aidon. `src/agentic/interview.py`. `InterviewRunner` class.
7.  OppaAI/Aidon. `src/agentic/planning.py`. `PlanningMixin` class.
8.  OppaAI/Aidon. `src/memory/memory.py`. `Memory` class.
9.  OppaAI/Aidon. `docs/ARCHITECTURE.md`.
10. OppaAI/Aidon. `docs/FEATURES.md`.
11. OppaAI/Aidon. `docs/SECURITY.md`.