# Aidon: An Autonomous AI Agent for Safe, Verifiable Goal Execution via Dynamic DAG Workflows

## Abstract

Aidon is an experimental autonomous AI agent designed to execute user goals in natural language while maintaining safety and verifiability. Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon employs a directed acyclic graph (DAG) representation of workflows to manage dependencies and deliverables. The system supports natural language input via chat, CLI, or messaging platforms, and can interview users to refine specifications. It executes tasks in isolated sandboxes, verifies outcomes via code, and requires human approval before live actions. Aidon also features a self-improvement loop, allowing it to grow its capability library by adopting new tools and skills. This paper describes the architecture, operational flow, and design decisions of Aidon, highlighting its approach to safe autonomy and human-in-the-loop verification.

## Introduction

Many individuals wish to leverage AI for complex task completion but lack the expertise required to write effective prompts or guide an AI through intermediate steps. Existing autonomous agent systems often prioritize speed over safety, risking unverified actions or hallucinated results. Aidon addresses this gap by enabling users to express goals in plain natural language while the agent plans, builds necessary capabilities, and validates its work.

The primary contribution of Aidon is a workflow that bridges natural language intent with executable, verifiable actions. Unlike standard chat interfaces, Aidon structures its planning as a DAG of steps with explicit dependencies and acceptance criteria. It integrates a sandboxed execution environment to test operations safely and implements a human-in-the-loop approval gate before any live action is taken. Furthermore, Aidon learns from successful runs, persisting DAGs and skills to reduce future planning overhead. This paper details the system architecture, the goal-execution pipeline, and the current capabilities and limitations of the Aidon codebase.

## Related Work

Aidon operates within the broader field of autonomous AI agents. Related approaches generally focus on large language model (LLM) reasoning, retrieval-augmented generation (RAG) for context, and tool use for action. While many agents rely on linear task lists, Aidon distinguishes itself through DAG-based planning, which allows for dependency management and parallel execution. Other systems emphasize sandboxing to prevent unsafe code execution; Aidon adopts this by default, utilizing isolated environments such as Docker or Modal sandboxes. Additionally, while some agents operate fully autonomously, Aidon prioritizes a "human in the loop" model where consequential decisions require explicit user consent. This work aligns with research emphasizing safety and verification in agentic systems but focuses specifically on the implementation of a DAG-driven, verifiable execution loop.

## Method: Architecture and Workflow

The goal-execution pipeline in Aidon proceeds from user intent to completion through a series of defined stages. The system is implemented in Python and relies on a combination of local and remote model inference.

### Input and Specification

Users provide goals via chat, the command line, WhatsApp, or Slack. Aidon supports three modes:
1.  **Plan Mode (Default):** The agent plans the workflow directly.
2.  **Ask Mode:** The agent conducts a guided interview to produce a verified specification before planning.
3.  **Execute Mode:** The agent runs a pre-existing spec or plan.

If a spec sheet is attached, it can be parsed to provide requirements. The system can also interview the user to fill in missing details, ensuring the goal is well-defined before planning begins.

### Research and Recall

Before planning, the system may perform research. This includes web search and YouTube lookups, as well as hybrid recall over past episodes and knowledge stored in a vector database. The system retrieves facts only if a source excerpt contains them, avoiding model assertions without evidence.

### Planning and DAG Construction

Aidon constructs plans as Directed Acyclic Graphs (DAGs). A DAG represents steps as nodes with dependencies, deliverables, and acceptance criteria. This structure allows the agent to understand what depends on what and defines what "done" means for each step. The planning engine uses the Muse Spark Open model (via Baseten API) for reasoning, while lightweight phases may use a fast model tier to manage costs.

### Sandbox and Verification

Steps are executed in a sandboxed environment. Supported sandboxes include Modal, Docker, subprocesses, or VMs over SSH. The environment enforces resource limits and isolation. Code verification occurs after execution; an optional model second opinion can be used, though it is off by default. Failed steps are repaired automatically, with a maximum of three attempts per step.

### Human Approval

Before any live action is taken, a decision card is presented to the user. The policy is fail-closed on timeout. Approvals can be given by replying "approve" or "reject" on connected platforms like WhatsApp or Slack. This ensures the agent's autonomy never outruns the owner's consent.

### Live Execution and Learning

Only approved steps are executed live. If an execution fails, the system attempts to rollback. Upon successful completion, the DAG and any new skills or tools are persisted. Future similar goals can recall and adapt these saved workflows, reducing token usage and planning time.

### Supporting Infrastructure

*   **Models:** The main agentic reasoning uses Muse Spark Open. For speech-to-text, Muse Voice Transcribe is used. For image generation, Muse Image 1.0 is available as a tool. Llama 3.2, served via local Ollama, handles the front-end chat experience. Clef 9B handles decision routing and ranking. EmbeddingGemma 2 powers the vector store.
*   **Memory:** The system uses SQLite, FAISS, or Qdrant for vector storage. Embeddings are generated locally via Sentence Transformers.
*   **Execution:** Sandbox workloads are sent to Modal for remote execution or run locally via Docker/Bubblewrap.

## Evaluation

Based on the current snapshot of the codebase, Aidon demonstrates the following capabilities:

*   **Natural Language Interface:** The system understands goals in plain language and supports conversation across chat, Slack, WhatsApp, and the command line.
*   **Capability Growth:** Aidon can draft, sandbox-test, and adopt new tools and skills. Plugins are scanned for unsafe patterns and adopted only upon human approval.
*   **Human-in-the-Loop:** Every consequential action passes through human review. The approval gate fails closed on timeout.
*   **DAG Workflow Generation:** Successful workflows are saved as DAGs and can be recalled and adapted to similar goals.

The system is configured to use Meta's Muse models for reasoning and optional multimodal features. It supports both local and remote execution backends.

## Limitations

The snapshot indicates that Aidon is under active development and was built during a 10-day hackathon. Several planned capabilities are not yet implemented:

*   **Procedural 3D Asset Generation:** While primitives exist, the agent cannot yet generate arbitrary game assets like crates or swords.
*   **Dedicated Live Toolset:** A dedicated subsystem for live tools, distinct from sandbox tools, is not yet built.
*   **Sandbox Backend Strength:** The Tier-2 sandbox backend is currently a spike; Bubblewrap remains the default isolation method.
*   **Deterministic Plan Validation:** A canonical plan format plus a cross-file validator for plan, ledger, and deliverables agreement by code is not fully implemented.
*   **Biological Simulation Layer:** The concept of a biological simulation layer with a fruit fly connectome is listed as a future research question, not a current feature.

Additionally, the system relies on external configuration for credentials (e.g., API keys for Gmail, Slack, or Meta models), which must be managed by the user outside the repository.

## Conclusion

Aidon presents a framework for autonomous AI agents that prioritizes safety, verification, and human oversight. By representing workflows as DAGs and enforcing sandboxed execution with human approval gates, it mitigates common risks associated with autonomous agents. The system's ability to learn from past runs and grow its toolset offers a path toward more efficient long-term operation. While the codebase is experimental and many advanced features are post-hackathon goals, the core loop of plan, sandbox, verify, approve, and learn provides a robust foundation for safe agentic execution.

## References

1.  **Aidon Repository:** OppaAI/Aidon. GitHub repository snapshot, commit 5ecbbdec, 2026-11-04.
2.  **Aidon README:** Project description, hackathon context, and feature overview.
3.  **Aidon Architecture Docs:** `docs/ARCHITECTURE.md` — Run order, components, storage, and security boundaries.
4.  **DeepWiki:** `https://deepwiki.com/OppaAI/Aidon` — Documentation portal.
5.  **Aidon Feature Guide:** `docs/FEATURES.md` — The four hackathon capabilities and workflow diagrams.
6.  **Aidon Usage Guide:** `docs/USAGE.md` — WebUI, messaging, core loop, and configuration.