# Aidon: Safe, Verifiable, and Adaptive Autonomous Goal Execution

**Abstract**

Aidon is an autonomous AI agent designed to execute user goals in plain natural language with a focus on safety, verification, and adaptability. Built during a hackathon period from October 26 to November 4, 2026, the system bridges the gap between high-level user intent and executable workflows. Unlike standard conversational agents, Aidon decomposes goals into directed acyclic graphs (DAGs) of steps with explicit deliverables and acceptance criteria. Its execution pipeline isolates actions in a sandbox environment, verifies results via code-based checks, and requires human approval before live deployment. The system supports a self-improving capability through a plugin and skill lifecycle that allows tools to be drafted, tested, and adopted over time. This paper describes the architecture, the goal-to-completion pipeline, and the current capabilities and limitations of the Aidon codebase as of the November 4, 2026 snapshot.

## Introduction

Many users possess clear goals but lack the technical expertise to guide an AI agent through the necessary steps to achieve them. While existing autonomous agents often rely on fixed prompts or sequential loops, they can lack structural rigor, safety isolation, and long-term adaptability. Aidon addresses these limitations by introducing a workflow-centric approach to autonomous execution.

The primary contribution of Aidon is a closed-loop agent architecture that integrates planning, verification, human-in-the-loop decision-making, and capability growth. Key technical innovations include:
1.  **DAG-based Planning:** Workflows are represented as directed acyclic graphs rather than linear lists, allowing the system to understand dependencies and parallelize steps.
2.  **Sandboxed Execution:** A modular sandbox backend (Modal, Docker, Bubblewrap) isolates code execution to prevent side effects until verification and approval.
3.  **Human Oversight:** An `ApprovalGate` ensures every consequential action passes through a human decision card before going live.
4.  **Adaptive Learning:** Successful workflows are persisted as DAGs, and new skills are adopted into a trusted library to reduce future planning overhead.

## Related Work

Autonomous agents in recent literature generally distinguish between planning phases and execution phases. Early agents focused on single-step tool usage, while more recent systems employ hierarchical planning or multi-agent swarms. Aidon aligns with safety-conscious agent frameworks that emphasize isolation and verification. The use of DAGs for workflow dependency management is common in distributed systems, but its application to LLM-driven agent planning is a distinct area of development. Furthermore, the concept of "growing its own capabilities" via a sandboxed plugin lifecycle echoes software engineering practices in extensible systems, adapted here for agentic tool discovery. This work situates itself within the broader context of verifiable autonomous systems, distinguishing itself through explicit DAG storage and the dual-mode interview/planning interface.

## Method / Architecture

The Aidon architecture is grounded in the `src/` layout, with core logic defined in `src/agentic/loop.py`, `src/agentic/dag.py`, and `src/capabilities/sandbox.py`. The goal-execution pipeline proceeds through the following steps:

**1. Intake and Specification**
The user provides a goal in natural language via the WebUI, CLI, or messaging interfaces. The system supports two modes:
*   **Plan Mode:** Default mode where the agent proceeds directly to planning.
*   **Ask Mode:** An interview process managed by the `InterviewRunner` in `src/agentic/interview.py`. The agent asks clarifying questions to produce a verified specification (`Spec` object in `src/agentic/spec.py`).

**2. Research and Recall**
Before planning, the system performs research. The `Researcher` class (`src/agentic/research.py`) queries web sources and YouTube, ensuring facts are accompanied by source excerpts. Memory retrieval is handled by the `Memory` class (`src/memory/memory.py`), which supports hybrid retrieval using SQLite, FAISS, or Qdrant backends with EmbeddingGemma 2 vectorizers.

**3. DAG Planning**
The `PlanningMixin` in `src/agentic/planning.py` constructs a plan. The `DAG` class (`src/agentic/dag.py`) represents the plan as a graph of `DAGNode` objects, where each node tracks dependencies, deliverables, and acceptance criteria. The `GoalRunner` (`src/agentic/loop.py`) coordinates this process, utilizing the `Muse Spark Open` model for reasoning.

**4. Sandbox Execution and Verification**
Steps are executed within a `Sandbox` (`src/capabilities/sandbox.py`). The sandbox supports multiple backends (Modal, Docker, subprocess) and enforces resource limits. After execution, the `verify` module (`src/agentic/verify.py`) checks deliverables against criteria (e.g., budget totals, file contents). Failed steps are repaired automatically with a maximum of three attempts.

**5. Human Approval**
The `ApprovalGate` (`src/interface/approval.py`) presents a decision card to the user for any live action. The system is designed to fail-closed on timeout. Approval can be given via the WebUI or by replying to messages on platforms like WhatsApp or Slack.

**6. Live Execution and Learning**
Once approved, the `DAGExecutor` (`src/agentic/dag_executor.py`) runs the live steps. Upon completion, the workflow is stored via `DagStore` (`src/agentic/dag_store.py`). The `LearnCycle` (`src/agentic/learn_cycle.py`) runs in the background to consolidate skills from the `SkillLibrary` (`src/capabilities/skill_library.py`).

**Supporting Models**
The system uses `Muse Spark Open` for primary agentic reasoning, `Llama 3.2` (via Ollama) for local front-end chat, and `Clef 9B` for decision routing. Optional `Muse Image 1.0` handles image generation, and `Muse Voice Transcribe` handles speech-to-text.

## Evaluation

The evaluation of Aidon is grounded in the provided snapshot (commit 5ecbbdec, 2026-11-04). The snapshot confirms the existence of core components but provides no aggregate benchmark numbers or performance metrics.

**Capabilities Confirmed in Snapshot**
*   **Workflow Generation:** The `DAG` class and `dag_store` confirm the ability to generate, save, and recall workflows.
*   **Sandboxing:** The `Sandbox` class confirms isolated execution with resource limits (memory, CPU, network).
*   **Verification:** The `verify` module confirms code-based criteria checking for deliverables.
*   **Approval:** The `ApprovalGate` confirms the human-in-the-loop requirement.
*   **Memory:** The `Memory` class confirms vector and relational storage for episodic and knowledge data.
*   **Tool Lifecycle:** The `PluginRegistry` and `skill_lifecycle` confirm the ability to adopt new tools after sandbox testing.

**Performance Metrics**
The snapshot includes a `benchmark.py` file in `src/agentic/`, indicating that metrics are tracked, but the snapshot itself does not report specific accuracy figures, speed benchmarks, or token usage statistics. Therefore, quantitative performance claims are not documented in this release.

**Demonstration**
The repository includes a standalone `demo/assets/index.html` deck. A YouTube video referenced in the README is noted as "coming soon," suggesting visual validation of the interface is in progress.

## Limitations

Based on the `README` and the `src/` signatures, several limitations are explicitly acknowledged in the "Future — post-hackathon" section:

*   **3D Asset Generation:** While primitives exist, procedural generation of arbitrary game assets (e.g., chairs, swords) is not yet functional.
*   **Live Toolset:** A dedicated subsystem for live tools (distinct from sandbox tools) is planned but not yet implemented.
*   **Sandbox Backend:** A Tier-2 backend for stronger isolation is a "spike" to be implemented; Bubblewrap remains the default.
*   **Plan Validation:** Deterministic validation of a canonical plan format is a future requirement to ensure plan, ledger, and deliverables agree by code.
*   **Biological Simulation:** A long-term research direction involving bio-inspired neural circuits and reinforcement learning is noted as "not built yet."
*   **Model Dependency:** The core reasoning relies on `Muse Spark Open` from Baseten. While `Llama 3.2` handles local chat, the heavy planning logic depends on the external API.

## Conclusion

Aidon presents a structured approach to autonomous goal execution, emphasizing safety and verifiability over raw throughput. By representing workflows as DAGs, executing in sandboxes, and gating live actions through human approval, the agent ensures that autonomy does not outrune consent. While the system is experimental and built during a short timeframe, the architecture supports continuous learning through skill adoption and workflow reuse. Future iterations aim to strengthen the sandbox backend, expand live tool capabilities, and explore deeper biological simulation layers.

## References

1.  **Aidon Repository:** `OppaAI/Aidon` (GitHub). Snapshot commit `5ecbbdec` (2026-11-04).
2.  **README:** Project overview, hackathon dates, and capabilities.
3.  **`src/agentic/loop.py`:** `GoalRunner` class implementing the core execute loop.
4.  **`src/agentic/dag.py`:** `DAG` and `DAGNode` classes for workflow representation.
5.  **`src/capabilities/sandbox.py`:** `Sandbox` class for isolated execution.
6.  **`src/interface/approval.py`:** `ApprovalGate` class for human decision routing.
7.  **`src/memory/memory.py`:** `Memory` class for vector and relational storage.
8.  **`src/agentic/spec.py`:** `Spec` class for verified goal specifications.
9.  **`src/agentic/interview.py`:** `InterviewRunner` for guided specification gathering.
10. **`src/agentic/verify.py`:** Verification functions for deliverables and criteria.
11. **`docs/ARCHITECTURE.md`:** Run order, components, and storage boundaries.
12. **`docs/FEATURES.md`:** Documentation of the four hackathon capabilities.
13. **`src/system/main.py`:** Entry point for CLI and WebUI launch.
14. **`src/system/config.py`:** `Config` class for environment and project configuration.
15. **`src/agentic/learn_cycle.py`:** Background self-improvement logic for skills.
16. **`src/capabilities/plugins.py`:** `PluginRegistry` for tool and skill lifecycle.
17. **`src/memory/stores.py`:** Store implementations (`SQLiteStore`, `SQLiteFaissStore`, `QdrantStore`).
18. **`src/system/model_client.py`:** `ModelClient` interface for LLM abstraction.
19. **`src/agentic/planning.py`:** `PlanningMixin` for DAG construction and replanning.
20. **`src/agentic/adapt.py`:** Logic for adapting saved workflows to new goals.