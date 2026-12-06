# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution

## Abstract
Aidon is an autonomous AI agent designed for safe and verifiable goal execution. It enables users to express complex tasks in natural language, which the agent then decomposes into a Directed Acyclic Graph (DAG) of executable steps. The system prioritizes safety through a verification loop: steps are executed in isolated sandboxes, results are checked against acceptance criteria, and only failed steps are repaired. Crucially, Aidon operates with a human-in-the-loop approval gate before any live action, ensuring autonomy never outruns owner consent. Post-execution, successful workflows are persisted as reusable DAGs, and new tools or skills are adopted only after sandbox testing and human approval. This paper describes the architecture, workflow, and safety mechanisms of Aidon, based on its development during the Meta Global AI Developer Hackathon.

## Introduction
Many users desire to leverage AI for complex, multi-step tasks but lack the expertise to guide the process or ensure outcomes are safe. Existing autonomous agents often lack rigorous verification and human oversight, risking unintended actions or unreliable results. Aidon addresses this by providing a structured pipeline that bridges natural language input with verified execution.

The primary contributions of this work are:
1. A goal-execution pipeline that transforms natural language into a verifiable DAG.
2. A sandboxed execution environment with repair mechanisms and verification criteria.
3. A human-in-the-loop approval system that prevents unauthorized live actions.
4. A capability growth mechanism where tools and skills are adopted through testing and approval.

## Related Work
Autonomous agent research has evolved from simple chatbots to tool-using systems that can plan and act. Approaches utilizing Chain-of-Thought (CoT) prompting have improved reasoning, while tool-use frameworks allow agents to interact with external APIs. Safety-focused agents often incorporate human feedback loops or sandboxed execution to mitigate risks. Aidon integrates these concepts into a unified system, emphasizing verifiable deliverables and persistent workflow learning. It distinguishes itself by representing plans as DAGs rather than linear lists, enabling dependency tracking and reuse.

## Method / Architecture
The Aidon architecture is organized into core modules within the `src/` directory. The goal execution flow proceeds as follows:

### 1. Goal Intake and Specification
Users provide goals via chat, command line, or messaging interfaces. The system supports two modes: **Plan mode** (default) and **Ask mode**. In Ask mode, an `InterviewRunner` ([src/agentic/interview.py](src/agentic/interview.py)) conducts a guided conversation to produce a verified specification ([src/agentic/spec.py](src/agentic/spec.py)). This specification serves as the ground truth for subsequent steps.

### 2. Research and Recall
Before planning, the agent conducts research. A `Researcher` ([src/agentic/research.py](src/agentic/research.py)) performs web searches and accesses YouTube data. For memory retrieval, the system uses a hybrid vector store ([src/memory/stores.py](src/memory/stores.py)) combining SQLite, FAISS, and Qdrant. An `Embedder` ([src/memory/embedder.py](src/memory/embedder.py)) generates embeddings using Google EmbeddingGemma 2, allowing the agent to recall past episodes and knowledge relevant to the current goal.

### 3. Planning and DAG Construction
The core planning logic resides in `PlanningMixin` ([src/agentic/planning.py](src/agentic/planning.py)). It generates a plan represented as a `DAG` ([src/agentic/dag.py](src/agentic/dag.py)). Each node in the DAG contains a task, dependencies, deliverables, and acceptance criteria. This structure ensures the agent understands what depends on what and defines "done" for each step.

### 4. Sandbox Execution and Verification
The `GoalRunner` ([src/agentic/loop.py](src/agentic/loop.py)) orchestrates execution. Steps are run in a `Sandbox` ([src/capabilities/sandbox.py](src/capabilities/sandbox.py)), which provides isolation via Modal, Docker, Bubblewrap, or SSH. The `verify` module ([src/agentic/verify.py](src/agentic/verify.py)) checks results against criteria (e.g., budget counts, content exactness) before marking a step complete. Failed steps are repaired, with a maximum of three attempts allowed.

### 5. Human Approval
Before any action that affects the user's environment (live execution), the `ApprovalGate` ([src/interface/approval.py](src/interface/approval.py)) presents a decision card to the user. The system fails closed on timeout. This ensures no unproven work goes live without owner consent.

### 6. Learning and Persistence
Upon successful completion, the DAG is saved to a file-based store ([src/agentic/dag_store.py](src/agentic/dag_store.py)). The `learn_cycle` ([src/agentic/learn_cycle.py](src/agentic/learn_cycle.py)) processes new skills and tools. Plugins ([src/capabilities/plugins.py](src/capabilities/plugins.py)) are tested in the sandbox, scanned for unsafe patterns, and adopted only after human approval.

## Evaluation
Aidon was developed during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It is currently in an experimental status. The system demonstrates the four capabilities outlined in its documentation:
*   **Natural Language Goal Intake:** Users can drive the agent via chat or voice without programming experience.
*   **Capability Growth:** The agent can draft, test, and adopt new tools.
*   **Human-in-the-Loop:** All consequential actions require approval.
*   **DAG Workflows:** Workflows are saved as graphs and can be recalled for similar goals.

The snapshot does not provide benchmark numbers, accuracy figures, or speed claims. Performance is dependent on the underlying infrastructure, such as Modal for sandboxing and Baseten for model inference. The system uses Meta models (Muse Spark Open, Llama 3.2, Muse Image 1.0) alongside supporting services (Fish Audio, Clef 9B, EmbeddingGemma 2).

## Limitations
Based on the snapshot documentation, Aidon has several limitations:
*   **Procedural 3D Generation:** While primitives exist, generating arbitrary 3D game assets (e.g., crates, swords) is not yet supported.
*   **Live Toolset:** Individual live tools exist (e.g., YouTube, webcam), but a dedicated live toolset subsystem is not yet implemented.
*   **Sandbox Backend:** A Tier-2 backend for stronger isolation is a spike and not fully implemented; Bubblewrap remains the default.
*   **Deterministic Validation:** A canonical plan format with a cross-file validator is not yet complete.
*   **Development Status:** The code is under active development; not all planned agentic capabilities are implemented.

## Conclusion
Aidon presents a framework for autonomous goal execution that balances automation with safety. By using DAG-based planning, sandboxed execution, and strict human approval gates, it mitigates the risks associated with uncontrolled AI agents. The ability to learn from successful runs and persist workflows offers a path toward increasing efficiency over time. While still experimental, it demonstrates a viable approach to verifiable AI task completion.

## References
1.  OppaAI/Aidon Repository. Pinned snapshot, commit 5ecbbdec (2026-11-04).
2.  README. "Autonomous AI agent for safe, verifiable goal execution."
3.  `src/agentic/loop.py`. GoalRunner class and main loop logic.
4.  `src/agentic/dag.py`. DAG and DAGNode classes for workflow representation.
5.  `src/capabilities/sandbox.py`. Sandbox interface for isolated execution.
6.  `src/interface/approval.py`. ApprovalGate and Decision logic.
7.  `src/memory/memory.py`. Memory framework and storage adapters.
8.  `docs/FEATURES.md`. Hackathon capabilities and workflow diagrams.
9.  `docs/ARCHITECTURE.md`. Run order, components, and security boundaries.