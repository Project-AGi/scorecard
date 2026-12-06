# Aidon

## Overview

Aidon is an autonomous AI agent designed for safe, verifiable goal execution. It allows users to express complex tasks in plain natural language, and the agent handles the workflow, planning, execution, and verification. Built during the Meta Global AI Developer Hackathon, Aidon bridges the gap between user intent and task completion by figuring out the necessary steps itself while minimizing time and token usage.

## How it Works

The goal-execution pipeline follows a structured flow from user input to completion:

1.  **Input and Mode Selection:** The user provides a goal via chat, command line, or messaging platforms (WhatsApp/Slack). Aidon defaults to **Plan mode**, but users can choose **Ask mode** for a guided interview to create a verified specification, or **Execute mode** to run straight through.
2.  **Research and Recall:** The agent performs web searches and YouTube lookups, alongside hybrid recall over past episodes and knowledge. Facts are only used if a source excerpt contains them.
3.  **Planning:** Aidon constructs a Directed Acyclic Graph (DAG) of steps, defining deliverables and acceptance criteria for each step, rather than a loose list.
4.  **Sandboxing:** Steps are executed in an isolated environment (Modal Sandbox, Docker, subprocess, or VM over SSH). Code verifies the results. Failed steps are repaired automatically, with a maximum of 3 attempts.
5.  **Human Approval:** Before any live action, a decision card is presented to the user. The system fails closed on timeout. Approvals can be given by replying "approve" or "reject" on supported messaging platforms.
6.  **Live Execution:** Only approved actions are executed. Results are verified, and rollbacks occur on failure.
7.  **Learning:** Successful workflows (DAGs) and new skills are persisted. Future similar goals can recall and adapt these workflows, saving tokens and calls.

## Installation and Setup

To run Aidon, you need Python 3.12+ and Ubuntu 22.04. NVIDIA acceleration is supported. You can run locally or use cloud compute via Modal.

1.  Clone the repository.
2.  Run the setup script to install dependencies.
3.  Configure your environment variables in `$AIDON_HOME/.env` (endpoint, key, and model name).
4.  Launch the application.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

## Usage

Aidon can be interacted with in several ways:

*   **WebUI:** Access the interface at `http://127.0.0.1:8765/` after launching.
*   **Command Line:** Use `./launch.sh --cli` for a conversational chat interface.
*   **Direct Goal:** Pass a goal directly to the launcher: `./launch.sh goal "..."`.
*   **Messaging:** The same conversation logic works on WhatsApp or Slack.

Once a goal is given, Aidon manages the research, planning, sandboxing, and approval process described in the "How it Works" section.

## Key Features

*   **Natural Language and Interview Input:** Understands goals in plain natural language and can interview the user to fill in missing details. Plan mode is the default; Ask mode produces a verified spec before planning.
*   **Grows Its Own Capabilities:** Drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows. A tool plugin is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval.
*   **Keeps a Human in the Loop:** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first.
*   **DAG Graph Generation:** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.

## Models and Infrastructure

Aidon uses a combination of Meta models and supporting services:

*   **Agentic Model:** Muse Spark Open (from Baseten API) for reasoning, planning, and tool work.
*   **Front-end Chat:** Llama 3.2, served through local Ollama.
*   **Decision Model:** Clef 9B (served via Modal) for routing and ranking.
*   **Embedding Model:** EmbeddingGemma 2 (local) for memory and recall.
*   **Speech-to-Text:** Muse Voice Transcribe.
*   **Image Model:** Muse Image 1.0 (optional, for workflows requiring images).
*   **Segmentation:** SAM (for video editing).
*   **TTS:** Fish Audio.
*   **Sandbox:** Modal, Docker, Bubblewrap, or SSH.
*   **Memory:** SQLite + FAISS (preferred) or Qdrant.