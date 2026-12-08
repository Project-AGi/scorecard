# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

## Overview

Aidon is an autonomous agent that executes complex goals in plain natural language. Instead of requiring users to write effective prompts or guide the AI step-by-step, Aidon plans the workflow, builds necessary capabilities, and validates its own work. It is designed for users without programming experience who want to drive an autonomous agent simply by talking to it.

Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon runs locally or in the cloud. It keeps the human in the loop for critical decisions, ensuring that nothing unproven goes live.

## How it Works

The goal-execution pipeline follows a structured flow from input to learning, orchestrated by the `GoalRunner` class in `src/agentic/loop.py`.

1.  **Input & Mode Selection**
    The user provides a goal via the command line, WebUI, or messaging platform. The system defaults to **Plan mode**, but users can select **Ask mode** to engage in a guided interview (managed by `InterviewRunner` in `src/agentic/interview.py`) that produces a verified `Spec` (`src/agentic/spec.py`).

2.  **Research & Recall**
    A `Researcher` (`src/agentic/research.py`) performs web and YouTube searches, returning facts with source excerpts. It also queries the local memory store (`src/memory/memory.py`) for relevant past experiences and knowledge.

3.  **Planning (DAG Generation)**
    The `PlanningMixin` (`src/agentic/planning.py`) constructs a Directed Acyclic Graph (`DAG` in `src/agentic/dag.py`). Unlike a loose list, this DAG defines steps, dependencies, deliverables, and acceptance criteria.

4.  **Sandbox Execution**
    The `DAGExecutor` (`src/agentic/dag_executor.py`) runs steps inside an isolated `Sandbox` (`src/capabilities/sandbox.py`). The sandbox supports Modal, Docker, subprocess, or SSH backends. Failed steps are repaired automatically up to three times.

5.  **Verification**
    Before moving to live execution, `verify_plan` (`src/agentic/verify.py`) checks deliverables against criteria using code verification.

6.  **Human Approval**
    The `ApprovalGate` (`src/interface/approval.py`) presents a decision card. If the user approves, the workflow proceeds. If approved via reply on WhatsApp or Slack, the system respects that decision. The gate fails closed on timeout.

7.  **Live Execution & Learning**
    Once approved, actions execute in the live environment. Upon successful completion, the `DagStore` (`src/agentic/dag_store.py`) persists the DAG for reuse, and new skills are added to the library via `PluginRegistry` (`src/capabilities/plugins.py`).

## Installation and Setup

To run Aidon, ensure your environment meets the Python 3.12+ and Ubuntu 22.04 requirements.

1.  **Clone & Setup**
    Run the setup script to initialize dependencies.
    ```bash
    ./setup.sh
    ```

2.  **Configure Environment**
    Fill in your API keys and model endpoints in the `.env` file located in `$AIDON_HOME`.
    ```bash
    # Example .env configuration
    AIDON_HOME=/path/to/aidon_home
    # Meta API Key, Baseten Endpoint, etc.
    ```

3.  **Launch**
    Start the WebUI or CLI.
    ```bash
    ./launch.sh            # Starts WebUI at http://127.0.0.1:8765/
    ./launch.sh --cli      # Starts conversational command-line chat
    ```

## Usage

Aidon accepts goals through multiple channels:

*   **Command Line:** Run `./launch.sh goal "Plan a dinner for two"`.
*   **WebUI:** Visit `http://127.0.0.1:8765/` to chat in a browser.
*   **Messaging:** Connect via Slack or WhatsApp for conversational interaction.

**Modes:**
*   **Plan Mode:** Default. The agent plans and executes autonomously.
*   **Ask Mode:** The agent interviews the user to create a verified specification before planning.
*   **Execute Mode:** Runs straight through without interview or spec generation.

**Approval:**
During the workflow, you will receive a decision card. You can approve or reject actions by replying `approve` or `reject` in the chat interface.

## Key Features

*   **Natural Language & Interview:** Understands goals in plain language and can interview users to fill in missing details, captured in `src/agentic/interview.py`.
*   **Capability Growth:** Drafts, tests, and adopts tools and skills via the plugin system (`src/capabilities/plugins.py`). New skills follow a candidate → validated → trusted lifecycle.
*   **Human-in-the-Loop:** Every consequential action passes through `src/interface/approval.py` for review before going live, with rollback on failure.
*   **DAG Workflows:** Plans are represented as Directed Acyclic Graphs (`src/agentic/dag.py`), ensuring dependencies and deliverables are clearly defined.
*   **Sandboxed Execution:** Runs in isolated environments (`src/capabilities/sandbox.py`) using Modal, Docker, or subprocess, with verification before live deployment.
*   **Memory & Recall:** Uses SQLite, FAISS, and Qdrant (`src/memory/stores.py`) to retain episodic memories and recall them for future planning.
*   **Meta Model Integration:** Leverages Muse Spark Open for reasoning (`src/system/model_client.py`), Llama 3.2 for local chat, and optional Muse Image/Voice models.