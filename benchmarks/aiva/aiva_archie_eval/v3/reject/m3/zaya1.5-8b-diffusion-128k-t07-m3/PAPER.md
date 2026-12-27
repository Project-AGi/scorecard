# Aidon: An Autonomous AI Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent that executes user-defined goals given in natural language, orchestrating a mode-driven pipeline that includes planning as a directed acyclic graph, research and recall, sandbox execution with verification and limited repair, human approval before execution, and learning from outcomes. It integrates tools and skills within a gated adoption process, enabling safe goal execution while keeping humans in the loop for consequential actions. Aidon bridges the gap between natural language goals and actionable workflows, supporting flexibility across environments and facilitating adaptive reuse of learned workflows.

## Introduction

The challenge lies in many users wanting AI to perform complex tasks but lacking guidance on writing effective prompts or navigating multi-step processes. Aidon addresses this by letting the AI itself figure out the workflow needed to complete a user goal, using minimal time and tokens. It enables natural language interaction via chat, messaging, or command line, and structures execution as a graph of steps to reason about dependencies. The system emphasizes safety, verification, and human oversight, ensuring that actions are approved and verified before execution. Aidon was developed during a hackathon with an open codebase, under active development, and focuses on safe, verifiable goal execution.

## Related Work

Existing approaches to autonomous agents may focus on executing predefined tasks or operating without explicit verification, or handling goals through explicit instructions. Aidon differs by embedding planning, execution, verification, and human approval directly into a continuous pipeline that processes natural language goals. It relates to ideas of autonomous agents that plan and execute, but adds safeguards such as sandbox isolation, code verification, and approval gates. The system builds on supporting models and services (e.g., Meta models, local backends) but remains under development. The paper describes the architecture and behavior from the provided snapshot without referencing external real papers.

## Method / Architecture

The goal-execution pipeline from the user's goal to completion proceeds as follows:

1. **Mode selection**: Choose between Plan mode (default) or Ask mode (guided interview to produce a verified spec). The agent can also run in Execute mode with a provided spec sheet.

2. **Research and recall**: Conduct web search (via tools like Tavily or SearXNG) and YouTube analysis, plus hybrid recall over past episodes and knowledge base (facts from source excerpts).

3. **Plan**: Represent the goal execution as a directed acyclic graph (DAG) of steps, including deliverables, acceptance criteria, and dependencies. The planning phase uses the planning mixin, considering research context and failure lessons.

4. **Sandbox execution**: Execute the plan steps in an isolated environment (e.g., Modal Sandbox, Docker, subprocess, VM over SSH). The execution is verified by code (with optional model verifier), and failed steps can be repaired up to a maximum of 3 attempts. The sandbox uses resource limits and isolation as configured.

5. **Human approval**: Before any live action, the user reviews and approves or rejects a decision card. The gate is fail-closed on timeout; approvals can be given via chat, WhatsApp, or Slack. Only actions consistent with the approved plan execute.

6. **Live execution**: Execute only the actions that were approved, verifying results and implementing rollback on failure. The execution respects the DAG and dependencies.

7. **Learning**: Persist the DAG and any new skills or tools adopted into memory; the next similar goal can reuse and adapt using the learned workflow, reducing token and call usage.

Additional capabilities include tool and skill adoption through plugins (with testing, scanning, and human approval), supporting research, scheduling, triggers, and result delivery, but the core pipeline is as above. The system uses a decision approval gate (ApprovalGate) and various mixins for plan execution, plan run, and run finalization.

## Evaluation

Aidon enables users to express goals in plain language and follows a structured pipeline to plan, research, execute, verify, and learn. It supports execution modes (Plan, Ask, Execute) and various environments (local via Ollama, sandbox in Modal, Docker, or VM). The agent can recall past episodes and use knowledge from memory with retrieval (embedding, vector stores). It handles tool use and skill creation within a plugin acceptance process, subject to human approval. The pipeline ensures verification (by code) and limited repair (max 3 attempts) before execution. The system also generates DAG graphs of workflows for reuse and adaptation. However, evaluation metrics are not provided in the snapshot; claims about accuracy or performance cannot be made. Aidon can handle goals given in natural language across interfaces (chat, messaging, CLI) but relies on human approval and sandbox verification for safety.

## Limitations

Aidon is under active development and some planned features are not yet implemented. Limitations include procedural 3D asset generation, stronger sandbox backends, deterministic plan validation, and biological simulation layers as ideas for the future. The system relies on tool adoption and plugin testing, which may require additional configuration; some integrations (e.g., web search, YouTube, Gmail, Slack) require their own configuration and credentials. The memory system supports SQLite+FAISS or Qdrant with fallback, but backend choice is configurable; performance and exact behavior under load are not detailed. The agent operates in a sandbox first for safety, with verification by code and optional model verification; execution is limited to what is approved, and rollback is possible on failure. The approval process is fail-closed on timeout, and human decisions are required before live actions. The codebase was built from scratch during a hackathon and may have incomplete implementations.

## Conclusion

Aidon introduces an autonomous AI agent that executes goals in natural language through a unified pipeline of planning (as DAG), research, sandbox execution with verification and repair, human approval, execution, and learning. It emphasizes safety, human oversight, and adaptive reuse of workflows. The agent bridges the gap for users by allowing goal expression in plain language and orchestrating an end-to-end execution process with safety checks and learning mechanisms. The system is still under development, with certain future features pending.

## References

- Aidon README (provided snapshot, https://github.com/OppaAI/Aidon)
- Source tree layout (src/) as described in the snapshot
- Architecture documentation: docs/ARCHITECTURE.md
- Roadmap documentation: docs/ROADMAP.md
- Features guide: docs/FEATURES.md
- Installation guide: docs/INSTALLATION.md
- Usage guide: docs/USAGE.md
- Configuration: docs/CONFIGURATION.md
- Security notes: docs/SECURITY.md

---