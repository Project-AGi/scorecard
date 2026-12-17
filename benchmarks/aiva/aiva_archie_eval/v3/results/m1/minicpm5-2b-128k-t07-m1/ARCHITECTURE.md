# Architecture

Aidon is an autonomous AI agent that takes a goal expressed in natural language and executes it end-to-end. The architecture is organized around a goal loop that iterates through planning, sandboxed execution, verification, human approval, and learning. The system is modular, with components grouped under `system`, `memory`, `agentic`, `interface`, and `capabilities`. The main entry point is `src/system/main.py`, which delegates to the goal loop in `src/agentic/loop.py`.

The architecture separates concerns deliberately. The `memory` module stores conversation history, knowledge base, entity graph, and user experience. The `agentic` module handles the core goal loop, including planning, DAG construction, execution, validation, and learning. The `interface` module provides the WebUI, messaging channels, and approval gates. The `capabilities` module manages sandbox execution, tools, plugins, and various external integrations like GitHub, email, voice, and image generation. This separation allows each component to be tested and maintained independently.

Aidon uses a hybrid memory backend with SQLite + FAISS as the preferred option, falling back to Qdrant and plain SQLite if needed. The memory system includes an embedding layer using Google EmbeddingGemma 2, with optional FastEmbed/SPLADE for learned sparse retrieval. The system also maintains a governor that enforces budget constraints and fail-closed behavior on timeout.

The approval gate is a critical safety mechanism. Before any live action is executed, the human must explicitly approve the plan through an `ApprovalGate` in `src/interface/approval.py`. The gate fails closed on timeout, ensuring that the agent never proceeds without human consent. After approval, the agent executes the plan in a sandboxed environment, verifies deliverables against criteria, and learns from the run to improve future workflows.

The system also supports a DAG-based workflow representation, allowing the agent to adapt saved workflows to new goals by comparing similarity and generalizing nodes. This enables Aidon to recall and adapt past successful runs, reducing repeated planning effort over time.

# Diagram

```mermaid
flowchart TD
    A[User Goal Input] --> B{Mode Selection}
    B -->|Plan| C[Research & Recall]
    B -->|Ask| D[Interview to Spec]
    C --> E[Plan: DAG]
    D --> E
    E --> F{Sandbox Execution}
    F --> G[Verify Deliverables]
    G --> H{Approval Gate}
    H -->|Approve| I[Live Execution]
    H -->|Reject| F
    I --> J[Learn: Persist DAG & Skills]
    J --> K[Next Goal]
```

# How it works

Aidon starts by receiving a goal through the CLI, WebUI, messaging channels, or command line. The system immediately selects a mode: Plan mode is the default, while Ask mode conducts a guided interview to produce a verified specification. After mode selection, the agent performs research and recall, drawing from past episodes, knowledge base, and web sources with source attribution.

The research phase ensures that facts are grounded in sources rather than model assertions. If an attached spec sheet is provided, it is parsed directly. Otherwise, the agent generates a plan as a Directed Acyclic Graph (DAG) of steps, deliverables, and acceptance criteria. The plan is validated for budget and criteria compliance before execution.

The agent then runs the plan in an isolated sandbox environment. Execution can target Modal Sandbox, Docker, subprocess, or a VM over SSH. Each step is verified for correctness by code, with an optional second opinion from a model off by default. Failed steps can be repaired up to three times. On timeout, the approval gate fails closed, preventing any live action.

Only after explicit human approval does the agent proceed to live execution. The approval gate accepts an `approve` or `reject` decision. After live execution, the agent verifies deliverables against the plan criteria and learns from the run. The DAG and any new skills or plugins are persisted for future recall and adaptation.

Aidon also supports a self-improvement cycle that runs over the skill library daily, consolidating skills and retiring unused ones. The system's governor enforces budget limits and prevents runaway execution. This combination of safety controls and adaptive learning makes Aidon suitable for complex, multi-step goal execution while maintaining human oversight.