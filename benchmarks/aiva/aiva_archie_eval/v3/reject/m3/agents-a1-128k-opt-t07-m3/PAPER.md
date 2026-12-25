# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution via Adaptive DAG Planning

## Abstract

Aidon is an autonomous AI agent designed for safe and verifiable goal execution. It enables users to define complex tasks in natural language, which the agent then decomposes into a Directed Acyclic Graph (DAG) of workflow steps. Unlike traditional chat-based agents, Aidon employs a sandboxed execution environment, code verification, and a human-in-the-loop approval gate before any live action is taken. The system supports multiple interaction modes, including a guided interview to refine specifications, and grows its capabilities through a plugin and skill lifecycle that undergoes security scanning and testing. Powered primarily by the Muse Spark Open model via Baseten, with supporting infrastructure for memory, search, and execution, Aidon aims to bridge the gap between user intent and reliable agent action.

## Introduction

Many users wish to utilize AI to accomplish complex tasks but lack the expertise to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by enabling users to express goals in natural language while the agent plans, builds the capabilities it needs, and validates its work. The project was initiated during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) to showcase capabilities in natural language understanding, capability growth, human-in-the-loop decision making, and workflow learning.

Aidon operates under the assumption that autonomy should never outrun consent. Consequently, it implements a verification pipeline where work runs in a sandbox, is verified by code, and requires human approval before live execution. This paper describes the architecture, workflow, and capabilities of Aidon as presented in the repository snapshot.

## Related Work

Aidon operates within the broader field of autonomous agents. While many frameworks focus on open-ended interaction or single-step tool use, Aidon emphasizes structured planning via Directed Acyclic Graphs (DAGs) and strict safety boundaries. It shares conceptual similarities with other agentic systems that employ sandboxing and human oversight, yet it distinguishes itself through its explicit focus on goal decomposition, capability acquisition via plugins, and the persistence of workflow graphs for future reuse.

## Method / Architecture

The Aidon goal-execution pipeline proceeds through the following ordered steps, from user input to completion.

### 1. Input and Mode Selection
Users provide goals via chat, command line, or messaging platforms (e.g., WhatsApp, Slack). Aidon allows selection of operational modes:
*   **Plan mode (Default):** The agent plans a workflow based on the goal.
*   **Ask mode:** A guided interview fills in missing details to produce a verified specification.
*   **Execute mode:** Runs straight through without interview.

### 2. Research and Recall
Before planning, the system performs research and recall. This includes web search, YouTube retrieval, and hybrid recall over past episodes and knowledge. The system retrieves facts only if a source excerpt contains them.

### 3. Planning and DAG Generation
The agent constructs a plan represented as a Directed Acyclic Graph (DAG). Each node represents a step with dependencies, deliverables, and acceptance criteria. This structure allows the agent to understand what depends on what and what "done" means for each step.

### 4. Sandbox Execution and Verification
Plans are executed in an isolated environment. Supported sandboxes include Modal, Docker, subprocess, or VM over SSH. Verification occurs by code, with an optional model second opinion (off by default). Only failed steps are repaired, with a limit of three attempts per step.

### 5. Human Approval
A decision card is presented before any live action. The system fails closed on timeout. Approvals can be given by replying `approve` or `reject` on messaging platforms.

### 6. Live Execution and Rollback
Only approved steps are executed live. The system verifies the outcome and rolls back on failure.

### 7. Learning and Adaptation
Successful workflows are saved as DAGs. The agent learns from these runs to recall and adapt them to similar goals, reducing repeated planning work. The system also maintains a skill library where plugins and tools are tested in the sandbox, scanned for unsafe patterns, and adopted only on human approval.

### Supporting Models and Infrastructure
*   **Reasoning Engine:** Muse Spark Open (via Baseten API) handles goal understanding, interviewing, plan construction, and repair.
*   **Decision Model:** Clef 9B (served via Modal) handles routing and workflow selection.
*   **Memory:** Google EmbeddingGemma 2 embeddings stored in SQLite, FAISS, or Qdrant.
*   **Front-end:** Llama 3.2 (via Ollama) handles local conversational turns.
*   **Multimodal:** Muse Image 1.0 for diagrams, Muse Voice Transcribe for speech-to-text, SAM for segmentation.

## Evaluation

Based on the provided snapshot, Aidon demonstrates the following capabilities:

*   **Goal Execution:** The `GoalRunner` class orchestrates the plan-execute-verify cycle. The `DAGExecutor` manages crash-resume checkpoints.
*   **Sandboxing:** The `Sandbox` class supports isolated execution with resource limits (memory, CPU, file size).
*   **Approval Gate:** The `ApprovalGate` class manages human decisions, ensuring fail-closed behavior on timeout.
*   **Memory and Recall:** The `Memory` class supports recording and recalling episodic and semantic data using hybrid search (dense and sparse).
*   **Plugin System:** The `PluginRegistry` allows for the adoption of new tools and skills. The `PluginScan` module checks for unsafe patterns before adoption.
*   **Research:** The `Researcher` class fetches URLs and compiles reports with sources.
*   **Verification:** The `Verifier` module checks deliverables against criteria (e.g., budget currency, exact content).

It is noted that the demo uses Meta's Model API at runtime. The system is explicitly marked as experimental and under active development.

## Limitations

The snapshot reveals several limitations and areas under development:

*   **Experimental Status:** The repository notes that the implementation is still under development and not all planned agentic capabilities are implemented.
*   **Procedural 3D Asset Generation:** The snapshot lists "Procedural 3D game-asset generation" as a post-hackathon idea; arbitrary mesh generation is not yet usable.
*   **Dedicated Live Toolset:** A dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet exist.
*   **Deterministic Plan Validation:** A canonical plan format plus cross-file validator is not yet implemented.
*   **Sandbox Backend:** While Modal is used, a Tier-2 backend behind the isolation seam is not fully probed or deployed.
*   **Model Dependencies:** The system relies on specific model endpoints (e.g., Baseten for Muse Spark, Modal for Clef), which may affect portability.

## Conclusion

Aidon presents a novel approach to autonomous agents by combining DAG-based planning with strict safety controls. By enforcing sandboxed execution, human approval gates, and verifiable code checks, the agent ensures that its autonomy never exceeds owner consent. The ability to learn from successful DAGs and grow its own capabilities through a secure plugin system allows Aidon to adapt to user needs over time. While still experimental, the architecture lays a foundation for safe, verifiable goal execution in natural language.

## References

1.  **Aidon README** — Project overview, capabilities, and quickstart instructions.
2.  **Aidon Source Tree** — Repository layout and `src/` module structure.
3.  **Aidon Core Structure (v1 Snapshot)** — Signatures of flow-critical files including `main.py`, `loop.py`, `dag.py`, `sandbox.py`, and `approval.py`.
4.  **Aidon Architecture Document** — Run order, components, storage, and security boundaries.
5.  **Aidon Features Document** — Descriptions of the four hackathon capabilities and workflow diagrams.
6.  **Aidon Repository** — GitHub repository at `https://github.com/OppaAI/Aidon`.