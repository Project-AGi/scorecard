# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

![Status](https://img.shields.io/badge/Status-experimental-orange.svg)

## Overview

Aidon is an autonomous AI agent designed to execute complex tasks based on natural language goals. Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), it aims to bridge the gap between users who want AI to accomplish tasks and the need for effective prompting. The agent plans, builds capabilities, and validates its work while keeping the human in the loop for safety.

## How It Works

The core goal-execution pipeline follows these steps:

1.  **Choose a mode** — Plan mode is the default. Users can choose Ask mode for a guided interview that turns chat answers into a verified spec; an attached spec sheet can also provide the requirements, or run straight through in Execute mode.
2.  **Research and recall** — The system performs web search and YouTube searches, plus hybrid recall over past episodes and knowledge. Facts are only used if a source excerpt contains them.
3.  **Plan** — Steps, deliverables, and criteria are constructed as a Directed Acyclic Graph (DAG), not a loose list.
4.  **Sandbox** — Execution happens in a Modal Sandbox, Docker, subprocess, or on a VM over SSH. Work is verified by code (with an optional model second opinion, off by default), and failed steps are repaired at most 3 attempts.
5.  **Approve (you)** — A decision card is presented before any live action. The approval fails closed on timeout.
6.  **Live** — Only approved actions are executed, verified, and rolled back on failure.
7.  **Learn** — The DAG and new skills are persisted so the next similar goal reuses and adapts, saving tokens and calls.

## Installation and Setup

Aidon requires Python 3.12+ and Ubuntu 22.04. NVIDIA GPUs are recommended for acceleration.

1.  Clone the repository.
2.  Run the setup script:

```sh
./setup.sh
```

3.  Fill in your own endpoint, key, and model name in `$AIDON_HOME/.env`.
4.  Launch the application:

```sh
./launch.sh
```

*   `./launch.sh` starts the WebUI at http://127.0.0.1:8765/
*   `./launch.sh --cli` starts a conversational command-line chat
*   `./launch.sh goal "Plan a dinner for two"` runs a specific goal

## Usage

You can give Aidon a goal in plain language through several channels:

*   **Chat Interface:** The WebUI or CLI chat.
*   **Messaging Apps:** WhatsApp or Slack.
*   **Command Line:** Using `./launch.sh goal "..."`.

The system defaults to **Plan mode**, where it interviews you to fill in missing details if needed. You can switch to **Ask mode** for a guided interview that produces a verified spec before planning.

## Key Features

*   **Human Natural Language and Interview:** Understands goals in plain natural language and can interview the user to fill in missing details.
*   **Tool and Skill Creation:** Drafts, sandbox-tests, and adopts tools and skills that plug into agentic workflows. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval.
*   **Human-in-the-Loop Approval:** Every consequential action passes through human review and approval before it goes live. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts).
*   **DAG Graph Generation:** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.

## Code Structure

The code lives in `src/`, grouped by function:

*   `src/system/` — config, model client, and `main.py`, the entry point
*   `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research
*   `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
*   `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
*   `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, KB, experience, redaction

## Models and Infrastructure

*   **Agentic Model:** Muse Spark Open (from Baseten API).
*   **Chat Model:** Llama 3.2 (served through local Ollama).
*   **Decision Model:** Clef 9B (served on Modal).
*   **Embedding Model:** EmbeddingGemma 2.
*   **Image Model:** Muse Image 1.0 (optional, for workflow diagrams).
*   **ASR Model:** Muse Voice Transcribe (for speech-to-text).
*   **TTS Provider:** Fish Audio.
*   **Sandbox:** Modal, Docker, subprocess, or SSH.
*   **Memory:** SQLite + FAISS or Qdrant.

## Documentation

*   [Features](docs/FEATURES.md)
*   [Installation](docs/INSTALLATION.md)
*   [Configuration](docs/CONFIGURATION.md)
*   [Usage](docs/USAGE.md)
*   [Security notes](docs/SECURITY.md)
*   [Architecture](docs/ARCHITECTURE.md)
*   [Roadmap](docs/ROADMAP.md)

---

*Note: Aidon is still under active development — it was built during this 10-day hackathon, and not all planned agentic capabilities are implemented yet.*