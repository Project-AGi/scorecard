# Aidon: An Autonomous AI Agent for Safe, Verifiable Goal Execution via Dynamic DAG Planning and Human-in-the-Loop Verification

## Abstract

Aidon is an autonomous AI agent designed to execute complex user goals in natural language without requiring programming expertise. Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon operates by converting user intent into a directed acyclic graph (DAG) of executable steps. The system employs a hybrid memory architecture (SQLite, FAISS, Qdrant) for retrieval-augmented generation and utilizes Meta's Muse Spark Open model for agentic reasoning. Key features include sandboxed execution for safety, a human-in-the-loop approval gate before live actions, and a capability growth mechanism where tools and skills are tested, validated, and adopted. This paper describes the architecture, workflow, and current capabilities of Aidon based on its source code snapshot.

## Introduction

Many users wish to leverage artificial intelligence to accomplish complex tasks but lack the technical skills to write effective prompts or guide an AI through necessary steps. Aidon addresses this gap by enabling users to express goals in plain natural language while the agent autonomously plans, builds necessary capabilities, and validates its work. The system aims to bridge the gap between user intent and execution by minimizing time and token usage while maintaining safety.

Aidon was created as an experimental project during the Meta Global AI Developer Hackathon. It functions as a standalone application with no central hosted service, allowing users to run the agent on their own hardware. The core contribution is a goal-execution pipeline that integrates planning, sandboxed verification, human approval, and iterative learning into a single workflow.

## Related Work

Aidon relates to the broader field of autonomous agents and planning systems. Like other agentic frameworks, it relies on large language models for reasoning and decision-making. However, it distinguishes itself through a strict verification pipeline that requires human approval before live actions and a DAG-based representation of workflows rather than loose task lists. The system also incorporates a sandbox environment to isolate execution, aligning with safety-focused approaches in agent development. Unlike systems that rely solely on model assertions, Aidon emphasizes evidence-based verification and source-cited research.

## Method / Architecture

The Aidon workflow proceeds from user input to completion through a defined sequence of phases. The architecture is organized into four primary directories: `src/system/`, `src/agentic/`, `src/capabilities/`, and `src/memory/`.

### Input and Mode Selection
Users provide goals via chat, command line, WhatsApp, or Slack. Aidon supports three modes:
1.  **Plan Mode (Default):** The agent plans the workflow based on the goal.
2.  **Ask Mode:** A guided interview that produces a verified specification sheet before planning.
3.  **Execute Mode:** Runs straight through without interview or planning.

### Research and Recall
Before planning, the system performs research using web search and YouTube data. It also performs hybrid recall over past episodes and knowledge bases. The memory system uses Google EmbeddingGemma 2 for dense vectors, stored in SQLite with FAISS or Qdrant, ensuring facts are only used if a source excerpt contains them.

### Planning and DAG Construction
The planning phase generates a Directed Acyclic Graph (DAG) of steps. Each node in the DAG contains dependencies, deliverables, and acceptance criteria. This structure allows the agent to understand what depends on what and defines "done" for each step. The `dag.py` module handles DAG manipulation, including adaptation of saved workflows to new goals.

### Sandbox Execution and Verification
Steps are executed in a sandbox environment. Supported backends include Modal Sandbox, Docker, subprocess, or VM over SSH. The sandbox isolates execution and applies resource limits. Verification is performed by code, with an optional model second opinion. Failed steps are repaired at most three times.

### Human Approval
Before any live action, a decision card is presented to the user. The system fails closed on timeout. Approvals can be given by replying "approve" or "reject" on messaging platforms.

### Learning and Adaptation
After successful runs, the DAG and new skills are persisted. The `adapt.py` module allows the agent to recall and adapt past workflows to similar goals, reducing repeated planning work. Skills follow a candidate → validated → trusted lifecycle, with only trusted skills entering plan prompts.

### Model Stack
The system utilizes several models:
*   **Muse Spark Open:** The reasoning engine for goal understanding, interviewing, plan construction, and repair.
*   **Llama 3.2:** Served locally via Ollama for front-end chat experience.
*   **Clef 9B:** Handles compact routing and ranking decisions.
*   **Muse Image 1.0:** Generates and edits images for workflows requiring them.
*   **Muse Voice Transcribe:** Handles speech-to-text.
*   **SAM:** Used for segmentation in video editing.

## Evaluation

Based on the provided snapshot, Aidon demonstrates the following capabilities:
*   **Natural Language Understanding:** It understands goals in plain natural language and can interview users to fill in missing details.
*   **Tool and Skill Creation:** It can draft, sandbox-test, and adopt tools and skills. A tool plugin is a directory with a manifest and module files, tested in the sandbox before adoption.
*   **Human-in-the-Loop:** Every consequential action passes through human review and approval.
*   **DAG Workflow Generation:** Plans are represented as DAGs with dependencies and deliverables.
*   **Sandboxed Execution:** Code runs in isolated environments (Modal, Docker, etc.) before live deployment.

The snapshot does not provide benchmark numbers, accuracy figures, or speed claims. The project is explicitly marked as experimental, and not all planned agentic capabilities are implemented.

## Limitations

Aidon is under active development and has several limitations grounded in the snapshot:
*   **Incomplete Implementation:** Not all planned agentic capabilities are implemented. The codebase was written during a 10-day hackathon.
*   **Future Features:** Items such as procedural 3D game-asset generation, a dedicated live toolset, and a Tier-2 sandbox backend are ideas only and not in the repository.
*   **Validation:** Deterministic plan validation (a canonical plan format plus cross-file validator) is not yet built.
*   **Sandbox Backend:** Bubblewrap stays default until probes say otherwise; a stronger sandbox backend is a spike.
*   **No Central Service:** The system requires local configuration for keys and models; it does not host a central service.

## Conclusion

Aidon presents a framework for safe, verifiable autonomous goal execution. By combining DAG-based planning, sandboxed verification, and human-in-the-loop approval, it aims to allow users to accomplish complex tasks without programming expertise. While currently experimental and built during a hackathon, the architecture supports capability growth and workflow adaptation, laying groundwork for future development.

## References

1.  OppaAI/Aidon Repository. README.md. Commit 5ecbbdec, 2026-11-04.
2.  OppaAI/Aidon. `src/agentic/loop.py`. GoalRunner class and run loop.
3.  OppaAI/Aidon. `src/agentic/dag.py`. DAG class and adaptation logic.
4.  OppaAI/Aidon. `src/agentic/planning.py`. PlanningMixin and research replanning.
5.  OppaAI/Aidon. `src/capabilities/sandbox.py`. Sandbox class and isolation.
6.  OppaAI/Aidon. `src/memory/memory.py`. Memory and knowledge framework.
7.  OppaAI/Aidon. `src/system/main.py`. Command line entry point.
8.  OppaAI/Aidon. `docs/FEATURES.md`. Hackathon capabilities and workflow diagrams.
9.  OppaAI/Aidon. `docs/ARCHITECTURE.md`. Run order, components, and storage.
10. OppaAI/Aidon. `docs/SECURITY.md`. Trust boundaries and safe operation.