# Aidon: An Autonomous AI Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent designed for safe, verifiable goal execution. Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon enables users to define complex tasks in plain natural language across chat, command-line, or messaging interfaces. The system operates through a structured pipeline: it interviews users to verify specifications, researches facts with sources, constructs plans as directed acyclic graphs (DAGs), executes steps in isolated sandboxes, and requires human approval before live actions. Aidon supports dynamic tool creation and learning from past workflows, persisting successful DAGs for future reuse. It leverages Meta models (Muse Spark Open, Llama 3.2) alongside infrastructure like Modal, Docker, and vector stores (SQLite/FAISS/Qdrant). This paper describes the architecture, workflow, and safety mechanisms of Aidon, highlighting its approach to balancing automation with human oversight.

## 1. Introduction

Many users desire AI assistance for complex tasks but lack the expertise to write effective prompts or guide an AI through necessary steps. Aidon addresses this gap by enabling users to express goals in natural language while the agent plans, builds the capabilities it needs, and validates its work. The core problem is the tension between agent autonomy and user safety; users want the agent to "do the rest" without risking unverified actions.

Aidon contributes a goal-execution pipeline that integrates planning, sandboxing, and human-in-the-loop approval. Unlike systems that execute tools directly, Aidon represents plans as DAGs with dependencies and deliverables. It ensures that nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired. This paper details the system's architecture, drawing from the source code snapshot and documentation available in the repository.

## 2. Related Work

Autonomous agents have evolved from simple conversational interfaces to complex workflow orchestrators. Existing approaches often rely on loose lists of steps or direct tool invocation without rigorous verification. Aidon relates to this body of work by introducing a DAG-based planning representation and a mandatory approval gate for live actions. It also incorporates a learning cycle where successful workflows are saved and adapted, reducing repeated planning work. While other systems may focus on specific domains, Aidon aims for general goal execution with a focus on safety and verifiability.

## 3. Method and Architecture

Aidon’s architecture is modular, with code organized in `src/` across `agentic`, `capabilities`, `interface`, `memory`, `system`, and `social` directories. The goal-execution flow proceeds as follows:

### 3.1 Input and Mode Selection
Users provide a goal in plain language via chat, WhatsApp, Slack, or the command line. Aidon chooses a mode:
*   **Plan Mode (Default):** The agent plans and executes.
*   **Ask Mode:** A guided interview produces a verified specification sheet before planning.
*   **Execute Mode:** Runs straight through without interview.

### 3.2 Research and Recall
The system performs real research using web search and YouTube, ensuring facts are sourced. It also utilizes hybrid recall over past episodes and knowledge via vector stores (SQLite + FAISS or Qdrant). The `Researcher` class fetches URLs and compiles reports with sources.

### 3.3 Planning
Plans are constructed as Directed Acyclic Graphs (DAGs) rather than loose lists. The `DAG` class manages nodes with dependencies, deliverables, and acceptance criteria. The `PlanningMixin` in `src/agentic/planning.py` handles plan construction and research replanning.

### 3.4 Sandboxing and Verification
Steps are executed in isolated environments. The `Sandbox` class supports Modal, Docker, subprocess, or VM over SSH. Execution is verified by code, with an optional model second opinion. Failed steps are repaired at most three times.

### 3.5 Human Approval
Before any live action, a decision card is presented to the user. The `ApprovalGate` in `src/interface/approval.py` handles this interaction. The system fails closed on timeout, and approvals can be given by replying "approve" or "reject" on messaging platforms.

### 3.6 Live Execution and Learning
Only approved steps are executed live. Upon completion, the DAG and new skills are persisted. The `DagStore` saves eligible successful workflows, which can be recalled and adapted to similar goals in the future.

### 3.7 Model Stack
*   **Reasoning:** Muse Spark Open (via Baseten API).
*   **Front-end:** Llama 3.2 (local Ollama).
*   **Decision:** Clef 9B (Modal).
*   **Embedding:** EmbeddingGemma 2 (local).
*   **Vision/ASR:** Muse Image 1.0, Muse Voice Transcribe.

## 4. Evaluation

Based on the provided snapshot, Aidon demonstrates four primary capabilities:
1.  **Human Natural Language and Interview as source input:** Understands goals in plain natural language and can interview the user to fill in missing details.
2.  **Grows its own capabilities with tools/skills creation:** Drafts, sandbox-tests, and adopts tools and skills. A tool plugin is tested in the sandbox, scanned for unsafe patterns, and adopted only on human approval.
3.  **Keeps a human in the loop for decision:** Every consequential action passes through human review and approval before it goes live.
4.  **DAG graph generation of workflows after successful runs:** Plans are represented as DAGs, and eligible successful workflows are saved and recalled.

The system is currently in an experimental status. The snapshot does not provide benchmark numbers, accuracy figures, or speed claims.

## 5. Limitations

The snapshot explicitly notes several limitations and areas under development:
*   **Experimental Status:** The project was built during a 10-day hackathon and is not fully complete.
*   **Procedural 3D Game-Asset Generation:** Cube, sphere, and cylinder primitives exist, but arbitrary mesh generation is not yet functional.
*   **Dedicated Live Toolset:** Individual live tools exist, but a dedicated live toolset as a subsystem distinct from sandbox tools is not yet built.
*   **Sandbox Backend:** A Tier-2 backend behind the isolation seam is a spike; bubblewrap stays default.
*   **Deterministic Plan Validation:** A canonical plan format plus a cross-file validator is not yet fully implemented.
*   **Biological Simulation Layer:** Ideas for bio-inspired neural circuits are listed as future research questions, not implemented features.

## 6. Conclusion

Aidon presents a framework for autonomous AI agents that prioritizes safety and verifiability. By combining DAG-based planning, sandboxed execution, and mandatory human approval, it allows users to delegate complex tasks without sacrificing control. The system learns from past runs, adapting workflows to reduce future token usage and planning effort. While currently experimental, it establishes a foundation for safe, goal-oriented agent execution.

## 7. References

1.  **Aidon README:** Overview of capabilities, models, and quickstart instructions.
2.  **Aidon Source Tree:** Snapshot of `src/` layout and file signatures (commit 5ecbbdec, 2026-11-04).
3.  **Aidon Architecture:** Documentation on run order, components, storage, and security boundaries.
4.  **Aidon Features:** Documentation on the four hackathon capabilities and workflow diagrams.
5.  **Aidon Security Notes:** Documentation on trust boundaries and safe operation.
6.  **DeepWiki:** External documentation site for Aidon.
7.  **GitHub Repository:** https://github.com/OppaAI/Aidon.