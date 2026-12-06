# Aidon: A Safe, Verifiable Autonomous Agent for Natural Language Goal Execution

**Abstract**

Aidon is an autonomous AI agent designed to bridge the gap between natural language goal specification and safe, verifiable task execution. Developed during a focused development cycle in late 2026, Aidon operates on a pipeline where users express goals in plain language (Plan mode) or via a guided interview (Ask mode). The system constructs a Directed Acyclic Graph (DAG) representing the plan, steps, deliverables, and acceptance criteria. Execution occurs within isolated sandboxes, with verification performed against code and deliverables. Crucially, Aidon employs a human-in-the-loop approval gate before any live actions are taken, ensuring accountability. Failed steps are repaired with a limited number of attempts, and successful workflows are persisted for reuse. Powered by Meta models (Muse Spark Open, Llama 3.2) and supporting infrastructure such as Modal, Docker, and SQLite-based storage, Aidon demonstrates a commitment to safety and empirical verification over purely heuristic execution.

## 1. Introduction

The proliferation of Large Language Models has enabled agents capable of reasoning and tool use, yet moving users from idea to execution often requires prompt engineering expertise or exposes a "black box" trust gap. Aidon addresses this by treating goal execution as a structured engineering problem rather than a conversation. The core problem is how to allow a non-technical user to drive an autonomous agent that performs complex tasks while maintaining verifiable safety standards.

Aidon contributes a goal-execution architecture that prioritizes safety and reusability. Key contributions include:
1. **Natural Language and Interview Input:** Users can specify goals via chat, WhatsApp, Slack, or command line. An optional interview flow generates a verified specification sheet.
2. **DAG-Based Planning:** Plans are represented as Directed Acyclic Graphs with explicit dependencies, deliverables, and acceptance criteria, distinguishing them from loose task lists.
3. **Sandboxed Execution and Verification:** Code and commands run in isolated environments (Modal, Docker, SSH). Verification logic affirms deliverables before the plan is marked complete.
4. **Human-in-the-Loop Decision Making:** A decision gate requires explicit human approval before live actions occur, failing closed on timeout.

This paper describes the architecture, capabilities, and current scope of Aidon based on the source snapshot from November 4, 2026.

## 2. Related Work

Autonomous agents generally fall into two categories: those optimized for open-ended web navigation and those optimized for safe, structured environment control. Early systems often relied on single-pass execution without intermediate verification. Aidon aligns with safe-RL and formal verification research by enforcing isolation and step-wise validation. While other frameworks focus on throughput, Aidon's design emphasizes trust boundaries and human oversight, utilizing a combination of reasoning models (Muse Spark Open) and local lightweight models (Llama 3.2) to manage cost and latency within the conversational interface.

## 3. Method / Architecture

Aidon’s operation follows a strict loop from goal intake to persistence. The architecture is modular, with core logic residing in `src/agentic/` and capabilities in `src/capabilities/`.

### 3.1 Goal Intake and Specification
The entry point is `src/system/main.py`, which parses the CLI or initializes the WebUI. The system defaults to **Plan Mode**. Alternatively, users may select **Ask Mode**, invoking `src/agentic/interview.py` (`InterviewRunner`). This phase conducts a guided interview to fill in missing details, producing a `Spec` object (`src/agentic/spec.py`). The specification is verified against a template before planning begins. Attachments can also provide requirements directly.

### 3.2 Research and Recall
Prior to planning, Aidon performs research. `src/agentic/research.py` (`Researcher`) handles web search (via Tavily or SearXNG) and YouTube queries, requiring source excerpts for any factual claims. Parallel retrieval is supported, and results are cached (`Researcher` configuration parameters). This information informs the planning phase but is treated as external input rather than model assertion.

### 3.3 Planning and DAG Construction
The `PlanningMixin` (`src/agentic/planning.py`) generates a plan as a DAG object (`src/agentic/dag.py`). Each `DAGNode` represents a step with arguments, deliverables, and dependencies. This structure ensures the agent understands dependencies (e.g., "install dependency" must precede "run script"). `src/agentic/adapt.py` allows the system to adapt previously successful DAGs to new goals, reducing repeated planning work. The DAG is not a static list; it can be modified by the agent, but structural integrity is maintained.

### 3.4 Sandboxed Execution and Verification
Execution is coordinated by `src/agentic/dag_executor.py` (`DAGExecutor`). Steps are run inside `src/capabilities/sandbox.py` (`Sandbox`). Supported backends include Modal, Docker, Bubblewrap, and SSH. Resource limits are applied to prevent system exhaustion.
Verification is performed by `src/agentic/verify.py`. A `verify_plan` function checks if deliverables meet acceptance criteria (e.g., checking if a budget was correctly spent). If verification fails, `src/agentic/plan_run.py` attempts to repair the step, limited to three attempts (`MAX_ATTEMPTS`).

### 3.5 Human-in-the-Loop Approval
Before any live, irreversible action, the `interface/approval.py` (`ApprovalGate`) presents a decision card to the user. This mechanism is configurable (timeout policies, approval methods via WhatsApp/Slack). The system fails closed on timeout, meaning unapproved actions do not proceed.

### 3.6 Learning and Storage
Once a plan runs successfully, the workflow is persisted. `src/agentic/dag_store.py` (`DagStore`) saves the DAG and associated memory data. The `src/agentic/learn_cycle.py` manages `src/capabilities/skill_lifecycle.py`, allowing the agent to draft, test, and adopt new tools or skills. These skills follow a lifecycle of "candidate" to "validated" to "trusted," entering the planning prompts only upon approval.

## 4. Evaluation

Aidon is an experimental system built from scratch between October 26 and November 4, 2026. The codebase is not yet production-grade, and several capabilities are in flux.

### 4.1 Documented Capabilities
*   **Multi-modal Input:** The system supports text, voice (via Muse Voice Transcribe), and image inputs (Muse Image 1.0).
*   **Local and Remote Execution:** Users may run the agent locally or use `src/` installed on a remote `Modal` server.
*   **Tool Installation and Plugin System:** New tools can be defined as directories with manifests. `src/capabilities/plugins.py` handles scanning, testing in the sandbox, and adoption.
*   **DAG Workflow Recalling:** Successful workflows are stored and can be recalled for similar goals.

### 4.2 Testing and Verification
The system includes a built-in verification step `verify.py`. However, specific benchmark numbers regarding success rates or repair speed are not available in the snapshot. The system is designed to verify deliverables using code checks rather than relying solely on model output.

### 4.3 Interface Availability
WebUI access is configurable via `src/system/cli_webui.py`. The standard setup serves the interface at `http://127.0.0.1:8765/`. A demo deck exists at `demo/assets/index.html`.

## 5. Limitations

Based on the pinned snapshot, the following limitations are explicit:

1.  **Development Status:** The project is "experimental" and "under active development." Components are "still under development."
2.  **Missing Post-Hackathon Features:** Features listed under the "Future" section of the README (e.g., Procedural 3D game-asset generation, Dedicated live toolset, Stronger sandbox backend) do not exist in the repository.
3.  **Model Constraints:** The reasoning is handled primarily by `Muse Spark Open` via Baseten. While `Llama 3.2` handles lightweight turns, reliance on specific model capabilities (e.g., `Muse Image 1.0`) is external dependency-bound.
4.  **Memory Backend:** The memory system uses SQLite + FAISS or Qdrant. While it supports hybrid ranking (`_hybrid_search`), the snapshot indicates the backend selection falls back between options (`SQtiteFaissStore`, `QdrantStore`), potentially affecting retrieval performance if not explicitly configured.
5.  **Sandbox Scope:** While the sandbox supports file, SQLite, and FAISS isolation, the `sandbox.py` is defaulting to `bubblewrap` until probes suggest otherwise.

No claims of benchmark performance, latency, or accuracy rates are present in the source code or documentation snapshots.

## 6. Conclusion

Aidon presents a framework for autonomous agents that prioritizes verification and human oversight. By structuring plans as graphs, isolating execution, and enforcing manual approval gates, it reduces the risk associated with unmonitored agentic behavior. The system demonstrates how agentic workflows can integrate with modern inference pipelines (Meta models, Modal) while retaining a manageable fallback architecture for local execution. Future work, as outlined in the project repository, presumably focuses on expanding the skill library and refining the sandbox backend.

## 7. References

1. OppaAI. (2026). *Aidon: Autonomous AI agent for safe, verifiable goal execution*. GitHub Repository. https://github.com/OppaAI/Aidon
2. OppaAI. (2026). *README.md*, Aidon Project Root.
3. OppaAI. (2026). *src/system/main.py*, Command line entry point.
4. OppaAI. (2026). *src/agentic/loop.py*, GoalRunner and core execution loop.
5. OppaAI. (2026). *src/agentic/dag.py*, Adaptive DAG implementation.
6. OppaAI. (2026). *src/capabilities/sandbox.py*, Sandbox execution logic.
7. OppaAI. (2026). *src/interface/approval.py*, Human-in-the-loop approval gate.
8. OppaAI. (2026). *src/agentic/verify.py*, Evidence-based verification logic.
9. Meta. (2026). *Muse Spark Open*, Agentic model API (via Baseten).
10. Meta. (2026). *Llama 3.2*, Front-end model (via Ollama).
11. Google. (2026). *EmbeddingGemma 2*, Embedding model for memory.
12. DeepWiki. *Aidon Documentation*. https://deepwiki.com/OppaAI/Aidon