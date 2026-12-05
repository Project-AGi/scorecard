# 🤖 Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Give Aidon a goal in plain language, in chat, on WhatsApp or Slack, or on the command line. Aidon will plan, execute, verify, and learn, keeping you in control of every consequential action.

## Overview

Aidon bridges the gap between users who want to use AI to accomplish complex tasks and the effort required to guide an AI through the necessary steps. Instead of you writing prompts, Aidon figures out the workflow. It uses natural language understanding to interpret your goal, constructs a verifiable plan, executes tasks in isolation, and seeks your approval before taking live actions. It is designed to run on your local machine or in the cloud, with memory and models configured via a simple `.env` file.

## How It Works

The goal-execution pipeline follows a structured flow from input to completion:

1.  **Choose a Mode**: You can run in **Plan mode** (default) for standard execution, **Ask mode** for a guided interview that produces a verified spec before planning, or **Execute mode** to run straight through.
2.  **Research and Recall**: Aidon searches the web and YouTube, and performs hybrid recall over past episodes and knowledge to ensure facts are grounded in source excerpts.
3.  **Plan**: It constructs steps, deliverables, and acceptance criteria as a Directed Acyclic Graph (DAG), rather than a loose list. This ensures the agent knows what depends on what.
4.  **Sandbox**: Execution happens in a sandbox environment (Modal, Docker, subprocess, or VM over SSH). Code verifies results, and failed steps are repaired automatically (at most 3 attempts).
5.  **Approve**: A single decision card is presented before any live action. The system fails closed on timeout, requiring explicit approval or a reply of `approve`.
6.  **Live**: Only approved steps execute. Results are verified, and rollbacks occur on failure.
7.  **Learn**: The DAG and any new skills are persisted. Future similar goals can recall and adapt these workflows, saving tokens and calls.

## Installation and Setup

Aidon requires a Python environment (3.12+), preferably on Ubuntu 22.04. It supports NVIDIA acceleration and works with Docker or Modal sandboxes.

1.  **Clone the repository**.
2.  **Run the setup script** to initialize dependencies:
    ```sh
    ./setup.sh
    ```
3.  **Configure your environment**. Fill in your endpoint, API key, and model name in `AIDON_HOME/.env`.
4.  **Launch the application**.

## Usage

Aidon can be driven via the WebUI, command line, or messaging platforms like WhatsApp and Slack.

### Command Line
Start the WebUI interface:
```sh
./launch.sh
```
Run a goal directly in the CLI:
```sh
./launch.sh --cli
./launch.sh goal "Plan a dinner for two"
```

### WebUI
The WebUI provides a chat interface at `http://127.0.0.1:8765/` where you can manage runs, view DAGs, and configure settings.

### Messaging
You can connect Aidon to WhatsApp or Slack for conversational interaction. The same conversation logic applies regardless of the interface.

## Key Features

### Human Natural Language and Interview
Aidon understands goals in plain natural language. If details are missing, it can interview you to fill them in. Plan mode is the default, but you can choose Ask mode for a guided interview that produces a verified spec before planning.

### Grows Its Own Capabilities
The agent drafts, tests, and adopts tools and skills. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. Skills follow a candidate → validated → trusted lifecycle.

### Keeps a Human in the Loop
Every consequential action passes through human review and approval before it goes live. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired. The approval card fails closed on timeout.

### DAG Graph Generation of Workflows
Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

## Models and Infrastructure

Aidon leverages a hybrid stack of models and services:

-   **Reasoning Engine**: Muse Spark Open (from Baseten API) handles goal understanding, planning, and workflow adaptation.
-   **Front-end Chat**: Local Ollama serving Llama 3.2 handles lightweight conversational turns.
-   **Decision Model**: Clef 9B handles routing and ranking decisions.
-   **Memory**: Google EmbeddingGemma 2 turns text into vectors, stored in SQLite + FAISS or Qdrant.
-   **Execution**: Sandbox environments include Modal, Docker, Bubblewrap, or SSH VMs.
-   **Vision & Voice**: Muse Image 1.0 for diagrams, Muse Voice Transcribe for speech-to-text, and Fish Audio for text-to-speech.

All keys and configuration remain in your local `AIDON_HOME` directory. Aidon has no central hosted service; run the app and WebUI on your own computer or server.