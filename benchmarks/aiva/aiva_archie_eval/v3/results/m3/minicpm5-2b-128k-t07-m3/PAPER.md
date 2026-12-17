# Aidon: An Autonomous AI Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent designed to execute complex goals safely and verifiably. Users provide goals in natural language, and Aidon automatically plans, builds capabilities, and validates its work. The agent operates in a human-in-the-loop manner, requiring approval before any live action and rolling back on failure. After successful runs, Aidon generates directed acyclic graphs (DAGs) of workflows, enabling reuse and adaptation for similar goals. Built during the Meta Global AI Developer Hackathon, Aidon integrates Meta's Muse Spark for reasoning, optional Muse Image and Voice Transcribe, and supporting models for memory, sandboxing, and decision routing. The paper describes Aidon's architecture, method, and limitations based on the provided codebase snapshot.

## Introduction

Aidon addresses a common problem: users want to use AI for complex tasks without knowing how to write effective prompts or guide an AI through necessary steps. Aidon bridges this gap by allowing users to express goals in natural language, while the agent plans, builds capabilities, and validates its work. The system was developed during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development.

## Related Work

Aidon builds on earlier approaches to autonomous agents that automate goal execution. However, the provided snapshot does not detail comparisons with other systems such as AuRoRA, CNC, TIC, or HRM. The paper focuses solely on Aidon's capabilities and architecture as described in the codebase.

## Method / Architecture

Aidon follows a goal-execution pipeline:

1. **Mode Selection**: The agent chooses between Plan mode (default) and Ask mode for guided interviews that produce a verified spec.
2. **Research and Recall**: Web search and YouTube are used, with hybrid recall over past episodes and knowledge.
3. **Planning**: Steps, deliverables, and criteria are constructed as a DAG, not a loose list.
4. **Sandbox**: Execution occurs in Modal Sandbox, Docker, subprocess, or VM over SSH. Verification is performed by code, with an optional model second opinion. Failed steps are repaired at most three times.
5. **Approval**: A human decision card is presented before any live action; the system fails closed on timeout.
6. **Live Execution**: Only approved steps are executed, verified, and rolled back on failure.
7. **Learning**: DAGs and new skills are persisted, enabling reuse and adaptation for similar goals.

The agentic loop is implemented in `src/agentic/loop.py`, with components such as planning, DAG construction, execution, verification, and approval. Supporting infrastructure includes memory stores, sandbox execution, and a tool/plugin system.

## Evaluation

The snapshot does not provide benchmark numbers, accuracy figures, or speed claims. The agent's capabilities are described by the README and source tree. Evaluation would require running Aidon on real tasks, but no such measurements are given in the provided codebase.

## Limitations

The snapshot indicates that Aidon is still under active development. Not all planned agentic capabilities are implemented yet. The paper does not specify limitations in terms of specific features, but the roadmap lists future work, including procedural 3D game-asset generation, a dedicated live toolset, stronger sandbox backend, deterministic plan validation, and a biological simulation layer.

## Conclusion

Aidon is an autonomous AI agent that enables safe, verifiable goal execution through planning, sandboxing, human approval, and DAG-based workflow generation. The system was built during the Meta Global AI Developer Hackathon and represents a novel approach to automating complex task execution. Further development is needed to expand its capabilities and improve reliability.

## References

- Aidon repository: https://github.com/OppaAI/Aidon
- README: https://github.com/OppaAI/Aidon/blob/main/README.md
- Source tree: src/ directory structure as documented in the snapshot.
- Architecture documentation: https://github.com/OppaAI/Aidon/blob/main/docs/ARCHITECTURE.md