# Aidon: Safe, Verifiable Autonomous Goal Execution Via DAG-Based Planning and Human-in-the-Loop Verification

## Abstract

Aidon is an autonomous AI agent designed for safe, verifiable goal execution through a rigorous planning and verification pipeline. Given a goal in plain language, Aidon constructs a Directed Acyclic Graph (DAG) of steps, executing tasks within isolated sandboxes—such as Modal, Docker, or local VMs—to ensure isolation and safety. A core innovation is the human-in-the-loop approval gate (`ApprovalGate`) that precedes any live action, ensuring the agent does not outrun its owner’s consent before execution. The system supports self-improvement by allowing the agent to draft, sandbox-test, and adopt new tools and skills based on user specification. Memory is maintained via hybrid retrieval (SQLite, FAISS, Qdrant) for experience reuse. Implemented during the Meta Global AI Developer Hackathon (2026), Aidon prioritizes verifiable outputs over raw generation, utilizing Meta’s Muse and Llama model families for reasoning and interfacing. This paper describes the architecture, workflow, and design constraints of the Aidon codebase snapshot (commit 5ecbbdec, 2026-11-04).

## Introduction

Many users possess complex tasks in natural language but lack the prompt-engineering proficiency required to guide standard AI models through multi-step workflows. Aidon addresses this gap by acting as an autonomous agent that translates user intent into executable workflows. The project was built during a ten-day hackathon (October 26 – November 4, 2026), focusing on safety, verification, and human oversight.

The primary objective of Aidon is to allow non-technical users to drive an agent simply by talking to it, whether via chat, Slack, or command line. The system handles goal understanding, planning into a dependency graph, sandboxed execution, and human approval before live deployment. By representing plans as DAGs with explicit deliverables and acceptance criteria, and by enforcing sandbox isolation with fallback verification, Aidon aims to keep autonomy bounded by user consent and verified state.

## Related Work

Aidon aligns with the broader body of work on autonomous agents and agentic workflows. While many systems generate loose lists of tasks, Aidon explicitly models workflows as Directed Acyclic Graphs (DAGs) to handle dependencies and parallel execution. Unlike systems that execute all tokens autonomously, Aidon integrates an `ApprovalGate` to enforce human-in-the-loop decision-making, specifically for live actions. It also distinguishes itself through a tool/plugin lifecycle (candidate → validated → trusted), ensuring capabilities are verified in a sandbox before being adopted for later use.

## Method / Architecture

The Aidon workflow proceeds from the user’s goal to completion in the following steps, implemented in the `src/` directory.

1.  **Goal Intake and Memory**
    The system accepts natural-language goals via CLI, WebUI, or messaging (WhatsApp/Slack). It queries `src/memory/memory.py` to recall relevant past episodes or knowledge. The `src/system/main.py` entry point routes the input to the `GoalRunner` class in `src/agentic/loop.py`.

2.  **Specification and Research (Ask Mode)**
    Users may optionally choose “Ask Mode,” which triggers a guided interview to verify the specification. The `src/agentic/interview.py` module handles this dialogue, producing a `Spec`. Researchers may also run web searches using the `src/agentic/research.py` module, which fetches facts from sources like YouTube or web search APIs.

3.  **DAG Planning**
    The agent plans the goal into a DAG executed by `src/agentic/dag.py`. Each node represents a step with its own deliverables and dependencies. Plan creation occurs in `src/agentic/planning.py` using the `Muse Spark Open` reasoning model.

4.  **Sandboxed Execution and Repair**
    Steps are executed in isolated environments. `src/capabilities/sandbox.py` manages sandboxes using Modal, Docker, subprocess, or remote SSH. Failed steps are repaired automatically, with a limit of at most three attempts (`MAX_ATTEMPTS` in `run_types.py`). Verification logic in `src/agentic/verify.py` checks deliverables against criteria.

5.  **Human Approval**
    Before any live action (e.g., sending a message or deploying code), the `src/interface/approval.py` module presents the user with a card. The system fails closed on timeout or if the user rejects the decision.

6.  **Live Execution and Learning**
    Upon approval, the plan runs live. Successful workflows are stored as DAGs in `src/agentic/dag_store.py`. The system can adapt these stored DAGs to future goals, reducing repeat planning work.

## Evaluation

Based on the provided snapshot and README, Aidon demonstrates four primary capabilities:

1.  **Natural Language Interface:** Users input goals in plain text via chat, command line, or APIs.
2.  **Self-Growth:** The agent can draft, sandbox-test, and adopt new tools and skills. A plugin directory with manifest and module files is scanned for safe patterns before adoption.
3.  **Human-in-the-Loop:** Every consequential action passes through human review (`ApprovalGate`). Nothing unproven goes live; work runs in a sandbox first.
4.  **DAG Generation:** Plans represent directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria.

The system integrates with Meta model APIs (Muse Spark, Muse Image, Muse Voice) for reasoning, transcription, and rendering tasks, supported by local storage (SQLite, FAISS, Qdrant).

## Limitations

The current snapshot (commit 5ecbbdec, 2026-11-04) represents an experimental release built during a hackathon. Consequently:

1.  **Feature Completeness:** Future items on the roadmap (procedural 3D game-asset generation, dedicated live toolset, stronger sandbox backend, deterministic plan validation) are ideas only and may not be implemented in the repository.
2.  **Sandbox Backend:** While Bubblewrap is the default, a Tier-2 backend for enhanced isolation is described as a spike/not fully realized.
3.  **Model Reliance:** The system depends on external APIs (Baseten, Meta, Modal) and the enabled configuration.
4.  **No Hosted Service:** There is no central Aidon-hosted service; the entire application, including memory and local models, must be provisioned by the user.

## Conclusion

Aidon presents a structured approach to autonomous goal execution that emphasizes safety and verifiability. By combining DAG-based planning with sandboxed execution and human approval gates, it ensures that the agent’s autonomy remains consistent with the user’s intent and oversight. While still under development, the snapshot demonstrates the core loop of planning, verification, and learning essential for a robust agentic system.

## References

1.  **Aidon README**: Project overview, setup instructions, and feature descriptions.
2.  **Aidon Repository (commit 5ecbbdec)**: Source code snapshot, including `src/` module structure and signatures.
3.  **`src/system/main.py`**: Command-line entry point and initialization logic.
4.  **`src/agentic/loop.py`**: `GoalRunner` class that orchestrates the goal execution lifecycle.
5.  **`src/agentic/dag.py`**: `DAG` and `DAGNode` classes for workflow representation.
6.  **`src/capabilities/sandbox.py`**: `Sandbox` class for isolated execution.
7.  **`src/interface/approval.py`**: `ApprovalGate` implementation for human decision making.
8.  **`src/agentic/verify.py`**: `verify_plan` and validation logic for deliverables.
9.  **`src/agentic/interview.py`**: `InterviewRunner` for guided goal specification.
10. **`src/memory/memory.py`**: Hybrid memory store (SQLite, FAISS, Qdrant) for episodic and knowledge retention.