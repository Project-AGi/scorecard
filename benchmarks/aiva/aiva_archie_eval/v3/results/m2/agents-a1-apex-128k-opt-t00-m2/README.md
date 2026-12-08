# 🤖 Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

## Overview

Aidon is an autonomous AI agent designed to help users accomplish complex tasks using plain natural language. Instead of requiring users to write effective prompts or guide the AI through every step, Aidon plans, builds the capabilities it needs, and validates its work. It bridges the gap between a user's goal and completion by handling the workflow, execution, and verification internally.

Built for the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon showcases four core capabilities: understanding natural language goals, growing its own capabilities with tools, keeping a human in the loop for decisions, and generating DAG workflows that can be reused.

## How it Works

The goal-execution pipeline follows a structured flow from input to completion:

1.  **Input & Mode Selection:** The user provides a goal in plain language via the WebUI, command line, or messaging platforms (WhatsApp, Slack). The system defaults to **Plan mode**, but users can choose **Ask mode** for a guided interview to create a verified spec, or **Execute mode** to run straight through.
2.  **Research & Recall:** The agent performs web search and YouTube lookups, alongside hybrid recall over past episodes and knowledge bases (SQLite, FAISS, or Qdrant).
3.  **Planning:** Steps, deliverables, and acceptance criteria are structured as a Directed Acyclic Graph (DAG), ensuring dependencies and "done" states are clear.
4.  **Sandbox Execution:** The plan runs in an isolated environment (Modal Sandbox, Docker, subprocess, or VM over SSH). Code verifies the results, and failed steps are repaired automatically (at most 3 attempts).
5.  **Human Approval:** Before any live action, a decision card is presented to the user. The system fails closed on timeout, and approvals can be given via reply or the interface.
6.  **Live Execution:** Only approved steps execute live. The system verifies results and rolls back on failure.
7.  **Learning:** Successful workflows (DAGs) and new skills are persisted. Future similar goals can recall and adapt these workflows, reducing repeated planning work.

## Installation and Setup

To run Aidon, ensure you have Python 3.12+ and Ubuntu 22.04 (or compatible environment). NVIDIA acceleration is supported but optional.

1.  Clone the repository.
2.  Run the setup script to initialize dependencies.
3.  Configure your environment variables (endpoint, key, model name) in `$AIDON_HOME/.env`.
4.  Launch the application.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

## Usage

Users can interact with Aidon through several interfaces:
*   **WebUI:** Accessible at `http://127.0.0.1:8765/` after launching.
*   **Command Line:** Use `./launch.sh` followed by the goal string.
*   **Messaging:** Connect via WhatsApp or Slack for conversational input.

Once a goal is given, the agent processes it through the pipeline described above. You can monitor progress, review the DAG, and approve live actions via the approval gate.

## Key Features

*   **Natural Language & Interview:** Understands goals in plain language and can interview the user to fill in missing details. Plan mode is default; Ask mode produces a verified spec.
*   **Capability Growth:** Drafts, sandbox-tests, and adopts tools and skills. Plugins are scanned for safety and adopted only on human approval.
*   **Human-in-the-Loop:** Every consequential action passes through human review. Nothing unproven goes live; work runs in a sandbox first.
*   **DAG Workflow Generation:** Plans are represented as DAGs of steps with dependencies. Eligible successful workflows are saved and adapted for future goals.

## Models & Stack

*   **Agentic Model:** Muse Spark Open (Baseten API).
*   **Front-end:** Llama 3.2 (Local Ollama).
*   **Decision Model:** Clef 9B (Modal).
*   **Memory:** SQLite + FAISS → Qdrant.
*   **Sandbox:** Modal, Docker, Bubblewrap, SSH.

## Layout

The codebase is structured under `src/`:
*   `src/system/`: Entry point, config, model client.
*   `src/memory/`: Memory stores, embeddings, entity graph.
*   `src/agentic/`: Goal loop, DAG, planning, verification.
*   `src/interface/`: WebUI, messaging, approval, API.
*   `src/capabilities/`: Sandbox, tools, plugins, search, voice.
*   `src/social/`: Social publishing and YouTube integration.

## Future

Post-hackathon plans include procedural 3D game-asset generation, a dedicated live toolset, stronger sandbox backends, deterministic plan validation, and biological simulation layers.