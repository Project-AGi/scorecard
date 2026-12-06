# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

## Overview

Aidon is an autonomous AI agent designed to help users accomplish complex tasks using natural language. Instead of requiring users to write detailed prompts or guide every step, Aidon plans its own workflow, builds necessary capabilities, and validates its work before taking action. It runs entirely on your local machine or server, keeping data private, though it can leverage remote inference models via API keys.

The project was built for the Meta Global AI Developer Hackathon. It uses Meta models for agentic reasoning and optional image/speech features, alongside local services for memory and decision routing. Aidon is experimental and under active development.

## How it Works

The goal-execution pipeline follows a strict flow from user input to completion, ensuring safety and verification at every stage:

1.  **Goal Input:** You provide a goal in plain language via the command line, WebUI, or chat platforms like WhatsApp or Slack.
2.  **Mode Selection:** The default is **Plan mode**, which autonomously constructs a workflow. You can choose **Ask mode** for a guided interview to create a verified specification before planning, or **Execute mode** to run a pre-defined spec.
3.  **Research and Recall:** The agent performs web searches and YouTube lookups, and retrieves relevant past episodes and knowledge to inform its plan.
4.  **Planning:** A workflow is constructed as a Directed Acyclic Graph (DAG) of steps with dependencies, deliverables, and acceptance criteria.
5.  **Sandbox Execution:** Steps are executed in an isolated environment (Modal Sandbox, Docker, or local VM). Code verifies the results, and failed steps are repaired automatically (up to 3 attempts).
6.  **Human Approval:** Before any live action that affects the real world, a decision card is presented to you. The system fails closed if you do not respond in time.
7.  **Live Execution:** Only the actions you approved are executed. If verification fails during this phase, the system can rollback.
8.  **Learning:** Successful DAGs and new skills are persisted. Future similar goals can recall and adapt these workflows, saving tokens and computation.

## Installation and Setup

To run Aidon, you need Python 3.12+ and a compatible environment (Ubuntu 22.04 recommended). You will also need API keys for the models you wish to use, stored in a `.env` file.

1.  Clone the repository.
2.  Run the setup script to configure dependencies.
3.  Configure your environment variables.
4.  Launch the application.

```sh
./setup.sh
# Fill in your endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

## Usage

Aidon can be interacted with in several ways:

*   **Command Line:** Use the `./launch.sh` script with a goal string, or run `python -m src.system.main goal "..."`.
*   **WebUI:** Access the local interface at `http://127.0.0.1:8765/` after launching.
*   **Messaging:** Connect via WhatsApp or Slack to converse with the agent in natural language.
*   **Voice:** Use speech-to-text (Muse Voice Transcribe) to speak goals instead of typing, and text-to-speech (Fish Audio) for output.

## Key Features

*   **Natural Language Interface:** Understands goals in plain English. Supports chat, voice, and messaging platforms.
*   **Self-Improvement:** Drafts, tests, and adopts tools and skills in a sandbox. New capabilities are adopted only after human approval and safe testing.
*   **Human-in-the-Loop:** Every consequential action passes through a human review gate. Approvals can be given via the WebUI, CLI, or by replying to messages.
*   **DAG Workflows:** Plans are represented as Directed Acyclic Graphs with clear dependencies and acceptance criteria. Successful workflows are saved and adapted for future use.
*   **Safe Execution:** Code runs in a sandbox first (Modal, Docker, or VM). Verification is performed by code, and failed steps are repaired automatically.
*   **Hybrid Memory:** Uses SQLite, FAISS, and Qdrant to store memories, knowledge bases, and conversation history with dense and sparse retrieval.
*   **Local & Remote:** Keeps data local by default but supports remote inference for models like Muse Spark Open and Clef 9B.

## Supporting Models and Stack

*   **Reasoning:** Muse Spark Open (via Baseten API).
*   **Front-end Chat:** Llama 3.2 (local Ollama).
*   **Decision Routing:** Clef 9B (via Modal).
*   **Embeddings:** EmbeddingGemma 2 (local).
*   **Image:** Muse Image 1.0 (optional).
*   **Speech:** Muse Voice Transcribe (STT), Fish Audio (TTS).
*   **Execution:** Modal Sandbox, Docker, Bubblewrap.