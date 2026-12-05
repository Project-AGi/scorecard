# Aidon: Autonomous Goal Execution with Verifiable Workflows and Human-in-the-Loop Safety

## Abstract

Aidon is an autonomous AI agent designed to execute complex goals in natural language without requiring user prompt engineering. Built as an experimental project for the Meta Global AI Developer Hackathon, Aidon bridges the gap between user intent and reliable execution. The system operates through a multi-stage pipeline: it accepts goals via chat or command line, optionally interviews the user to generate a verified specification, and constructs a directed acyclic graph (DAG) of workflow steps. Execution occurs in isolated sandboxes with code verification and rollback capabilities. A critical feature is the human-in-the-loop approval gate, ensuring no live action proceeds without consent. Aidon leverages Meta models like Muse Spark Open for reasoning, alongside auxiliary services for memory, search, and media. The agent also supports growing its own capabilities by creating and adopting tools through a safe sandbox process. While under active development, Aidon demonstrates a framework for safe, verifiable, and adaptable agentic work.

## Introduction

Many users wish to leverage artificial intelligence to accomplish complex tasks but lack the expertise to write effective prompts or guide an AI through necessary steps. This friction limits the utility of autonomous agents in practical settings. Aidon addresses this by automating the workflow generation process. Instead of the user defining the steps, the agent plans, builds the capabilities it needs, and validates its work.

The primary contribution of Aidon is a goal-execution pipeline that prioritizes safety and verifiability. It combines natural language understanding with structured planning, isolating execution environments to prevent unintended side effects. By placing a human in the loop for decision-making and allowing the agent to grow its toolset safely, Aidon enables non-technical users to achieve results while maintaining control over the process. The implementation was developed during the Meta Global AI Developer Hackathon (October 26–November 4, 2026) and remains under active development.

## Related Work

Aidon relates to the broader field of autonomous agents, which typically focus on either high-level planning or low-level tool use. Existing approaches often lack rigorous verification before execution or rely on unstructured task lists. Aidon differentiates itself by representing plans as directed acyclic graphs (DAGs) with explicit dependencies, deliverables, and acceptance criteria. Furthermore, while many agents execute code directly, Aidon mandates sandboxed execution and requires human approval for consequential actions, addressing safety concerns common in agent literature. This work builds on concepts of verified execution and sandboxed environments without adopting external systems such as AuRoRA or CNC.

## Method / Architecture

Aidon’s architecture follows a linear flow from goal intake to completion, implemented across the `src/` directory. The process consists of the following steps:

1.  **Goal Intake and Mode Selection**
    Users provide goals via the WebUI, CLI, WhatsApp, or Slack. The system determines the operational mode: *Plan mode* (default), *Ask mode* (guided interview), or *Execute mode*. In Ask mode, the `InterviewRunner` (`src/agentic/interview.py`) questions the user to produce a verified specification (`src/agentic/spec.py`).

2.  **Research and Recall**
    Before planning, the agent conducts research using web search and YouTube APIs, alongside hybrid recall over past episodes and knowledge stored in memory. This ensures plans are grounded in facts with sources rather than model assertions (`src/agentic/research.py`).

3.  **Plan Construction**
    The agent generates a plan represented as a DAG. The `DAG` class (`src/agentic/dag.py`) manages nodes with dependencies and deliverables. This structure allows the system to know what depends on what and what constitutes "done" for each step. Plans are constructed using `src/agentic/planning.py` and `src/agentic/dag_executor.py`.

4.  **Sandbox Execution**
    Steps are executed in isolated environments. The `Sandbox` class (`src/capabilities/sandbox.py`) supports Modal, Docker, Bubblewrap, or SSH backends. This isolation ensures that work runs safely before any live action.

5.  **Verification and Repair**
    After execution, results are verified by code. An optional model verifier can provide a second opinion. Failed steps are repaired automatically, with a limit of three attempts (`src/agentic/plan_run.py`).

6.  **Human Approval**
    Before any live action, the system presents a decision card via the `ApprovalGate` (`src/interface/approval.py`). This gate fails closed on timeout. Users can approve or reject via chat reply, ensuring autonomy never outruns consent.

7.  **Live Execution and Learning**
    Only approved actions proceed to live execution. Upon completion, the DAG and any new skills are persisted. The `DagStore` (`src/agentic/dag_store.py`) allows successful workflows to be recalled and adapted for similar future goals.

The agent utilizes a stack of models including Muse Spark Open for reasoning, Muse Image 1.0 for media, and Llama 3.2 for front-end chat. Memory is handled by SQLite, FAISS, or Qdrant with EmbeddingGemma 2 for vectorization.

## Evaluation

Based on the provided snapshot, Aidon demonstrates four core capabilities:

1.  **Natural Language and Interview Input:** The system understands plain language and can interview users to fill missing details, supporting chat, command line, and messaging platforms.
2.  **Capability Growth:** Aidon drafts, sandbox-tests, and adopts tools and skills. Plugins are scanned for unsafe patterns and adopted only on human approval.
3.  **Human-in-the-Loop Decision:** Every consequential action passes through human review. The system verifies work in a sandbox, repairs failed steps (max 3 attempts), and approves live actions via a decision card.
4.  **DAG Workflow Generation:** Plans are DAGs of steps, enabling dependency tracking and later recall or adaptation of successful workflows.

The project includes a local demo deck and a quickstart script. However, the snapshot explicitly notes that Aidon is experimental and under active development, with components continuing to be tested.

## Limitations

The current snapshot reveals several limitations:

*   **Implementation Status:** Not all planned agentic capabilities are implemented. Items listed in the roadmap, such as procedural 3D game-asset generation and a dedicated live toolset subsystem, are not yet present.
*   **Sandbox Backend:** A Tier-2 sandbox backend is currently a spike; Bubblewrap remains the default until probes suggest otherwise.
*   **Deterministic Validation:** A canonical plan format plus cross-file validator for plan, ledger, and deliverables is not yet fully realized.
*   **Biological Simulation:** Long-term research into biological simulation layers is conceptual and not implemented.
*   **External Dependencies:** The system relies on external APIs (Baseten, Meta, Modal, etc.) which require configuration and may have latency or availability constraints.

## Conclusion

Aidon provides a framework for autonomous agents to execute complex goals safely and verifiably. By combining DAG-based planning, sandboxed execution, and human-in-the-loop approval, it allows users to drive autonomous workflows through natural language while minimizing risk. The system’s ability to grow its own capabilities and recall past workflows offers a path toward reducing repetition and token usage over time. While the current implementation is experimental, it establishes a foundation for safe agentic automation.

## References

1.  **Aidon README**: Project description, capabilities, and stack overview (OppaAI/Aidon, commit 5ecbbdec, 2026-11-04).
2.  **Aidon Source Tree**: `src/` layout and core structure signatures, including `src/agentic/loop.py`, `src/agentic/dag.py`, `src/capabilities/sandbox.py`, and `src/interface/approval.py`.
3.  **Aidon Documentation**: Guides for Features, Installation, Configuration, Usage, Security, and Architecture found in `docs/`.
4.  **Meta Global AI Developer Hackathon**: Context for the development timeline (October 26–November 4, 2026).
5.  **Aidon Repository**: https://github.com/OppaAI/Aidon.