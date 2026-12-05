# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution via Dynamic DAG Planning

## Abstract

Aidon is an autonomous AI agent designed to execute complex user goals in natural language without requiring programming expertise. Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon bridges the gap between user intent and task completion by autonomously planning, executing, and verifying workflows. The system utilizes a dynamic Directed Acyclic Graph (DAG) to represent tasks, dependencies, and deliverables. Execution occurs within isolated sandboxes, with a mandatory human-in-the-loop approval gate before live actions. Aidon supports capability growth through tool and skill creation, and it persists successful workflows for future adaptation. This paper describes the architecture, flow, and capabilities of Aidon based on its source code snapshot.

## 1. Introduction

Many users wish to leverage artificial intelligence to accomplish complex tasks but lack the ability to write effective prompts or guide an AI through necessary steps. Aidon addresses this problem by enabling users to express goals in plain natural language while the agent plans, builds the capabilities it needs, and validates its work. The system is designed to keep a human in the loop for decision-making, ensuring that autonomy never outruns owner consent.

This paper presents Aidon as a research artifact derived from a pinned snapshot of its codebase. We describe the goal-execution pipeline, the sandboxed execution environment, the verification mechanisms, and the learning cycle that allows the agent to grow its capabilities over time.

## 2. Related Work

Aidon operates within the broader field of autonomous agents. Prior approaches often rely on static tool sets or lack rigorous verification before execution. Aidon distinguishes itself through its use of a dynamic DAG for workflow representation, its emphasis on sandboxed execution for safety, and its requirement for human approval on consequential actions. The system integrates large language models for reasoning and planning, alongside specialized models for vision and speech, within a structured execution framework.

## 3. Method and Architecture

The Aidon architecture follows a linear flow from goal intake to completion and learning. The core logic is encapsulated in the `GoalRunner` class within `src/agentic/loop.py`. The pipeline consists of the following stages:

### 3.1 Goal Intake and Specification
Users provide goals via chat, command line, or messaging platforms. Aidon supports two primary modes:
*   **Plan Mode:** The default mode where the agent plans directly.
*   **Ask Mode:** A guided interview that produces a verified specification before planning.

The `InterviewRunner` class (`src/agentic/interview.py`) manages the interview process, while the `Spec` class (`src/agentic/spec.py`) represents the verified goal specification.

### 3.2 Research and Recall
Before planning, the agent may conduct research. The `Researcher` class (`src/agentic/research.py`) performs web searches and YouTube lookups, returning facts with source excerpts rather than model assertions. The system also supports hybrid recall over past episodes and knowledge using the `Memory` class (`src/memory/memory.py`), which utilizes SQLite, FAISS, or Qdrant for vector storage.

### 3.3 Planning and DAG Construction
Aidon constructs plans as Directed Acyclic Graphs (DAGs) rather than loose lists. The `DAG` class (`src/agentic/dag.py`) represents nodes with dependencies, deliverables, and acceptance criteria. The `PlanningMixin` (`src/agentic/planning.py`) handles plan construction and research replanning. Successful workflows are saved to the `DagStore` (`src/agentic/dag_store.py`) and can be recalled and adapted for similar goals via `adapt_experience` (`src/agentic/adapt.py`).

### 3.4 Sandbox Execution
To ensure safety, code execution occurs in an isolated environment. The `Sandbox` class (`src/capabilities/sandbox.py`) supports Modal, Docker, Bubblewrap, or SSH backends. The `DAGExecutor` (`src/agentic/dag_executor.py`) manages the execution of DAG nodes, supporting crash-resume checkpoints.

### 3.5 Verification
Verification is evidence-based, not assertion-based. The `verify_plan` function (`src/agentic/verify.py`) checks deliverables against criteria. Failed steps are repaired automatically, with a maximum of three attempts.

### 3.6 Human Approval
Before any live action, the `ApprovalGate` (`src/interface/approval.py`) presents a decision card to the user. The system fails closed on timeout. Approvals can be given via the interface or by replying "approve" or "reject" on connected messaging platforms.

### 3.7 Live Execution and Learning
Once approved, actions are executed live. Upon completion, the DAG and any new skills are persisted. The `learn_cycle` (`src/agentic/learn_cycle.py`) runs an idle self-improvement cycle over the skill library.

## 4. Evaluation

Based on the provided snapshot, Aidon demonstrates the following capabilities:

*   **Natural Language Input:** The system understands goals in plain language and can interview users to fill in missing details.
*   **Capability Growth:** Aidon can draft, sandbox-test, and adopt new tools and skills. A tool plugin is a directory with a manifest and module files, tested in the sandbox before adoption.
*   **Human-in-the-Loop:** Every consequential action passes through human review. Work runs in a sandbox first, is verified by code, and only failed steps are repaired.
*   **DAG Workflow Generation:** Plans are represented as DAGs. Eligible successful workflows are saved and can be recalled and adapted.

The system utilizes the following models and services:
*   **Agentic Reasoning:** Muse Spark Open (via Baseten API).
*   **Chat Interface:** Llama 3.2 (via local Ollama).
*   **Speech-to-Text:** Muse Voice Transcribe.
*   **Image Generation:** Muse Image 1.0.
*   **Decision Routing:** Clef 9B (via Modal).
*   **Embeddings:** EmbeddingGemma 2.
*   **Memory:** SQLite + FAISS or Qdrant.

## 5. Limitations

The snapshot indicates that Aidon is under active development and experimental. Several limitations are documented:

*   **Incomplete Features:** Not all planned agentic capabilities are implemented. For example, procedural 3D game-asset generation is not yet functional for arbitrary meshes.
*   **Live Toolset:** A dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet exist.
*   **Sandbox Backend:** While Bubblewrap is the default, a Tier-2 backend for stronger isolation is a spike and not fully implemented.
*   **Deterministic Validation:** A canonical plan format plus a cross-file validator is not yet in place.
*   **Performance:** No benchmark numbers, accuracy figures, or speed claims are provided in the snapshot.

## 6. Conclusion

Aidon presents a framework for safe, verifiable autonomous goal execution. By combining dynamic DAG planning, sandboxed execution, and mandatory human approval, it aims to reduce the risk of autonomous agents while increasing accessibility for non-technical users. The system's ability to learn from past runs and grow its toolset offers a path toward more capable long-term agents. Future work includes strengthening sandbox isolation, implementing deterministic plan validation, and expanding the live toolset.

## References

1.  **Aidon README:** Overview of project goals, hackathon context, and capabilities.
2.  **Aidon Source Tree:** `src/` layout and file signatures (commit 5ecbbdec, 2026-11-04).
3.  **Aidon Core Structure:** Signatures of flow-critical files including `loop.py`, `dag.py`, `sandbox.py`, and `approval.py`.
4.  **Aidon Documentation:** Guides on features, installation, configuration, usage, security, and architecture.
5.  **Aidon Repository:** https://github.com/OppaAI/Aidon