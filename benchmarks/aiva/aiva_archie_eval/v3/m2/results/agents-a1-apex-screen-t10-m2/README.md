# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

## Overview

Aidon is an autonomous AI agent designed to help you accomplish complex tasks using natural language. Instead of writing precise prompts, you simply state your goal, and Aidon plans, builds the necessary capabilities, and validates its work. It is built for safety, keeping a human in the loop for all consequential actions, and supports local or remote execution modes.

## How It Works

Once you provide a goal, Aidon follows a structured pipeline to ensure safety and verifiability:

1.  **Input and Mode Selection** - You can provide a goal in chat, on the command line, or via messaging platforms. Aidon defaults to **Plan mode**, where it creates a workflow. You can choose **Ask mode** for a guided interview to verify requirements, or **Execute mode** to run directly.
2.  **Research and Recall** - The agent searches the web and YouTube, and recalls relevant past episodes or knowledge from its local memory stores before planning.
3.  **Planning** - It constructs a Directed Acyclic Graph (DAG) outlining steps, deliverables, and acceptance criteria, rather than a loose list.
4.  **Sandbox Execution** - Plans are executed in an isolated environment (Modal Sandbox, Docker, Bubblewrap, or SSH) to prevent side effects.
5.  **Verification** - Code is run to verify results. Failed steps are repaired automatically, up to three times.
6.  **Human Approval** - Before any live action goes out (e.g., posting social media), a decision card is presented. The system fails closed on timeout.
7.  **Live Execution** - Approved actions run. Failures trigger a rollback.
8.  **Learning** - Successful workflows and new skills are stored, allowing the agent to recall and adapt them for future similar goals.

## Installation and Setup

To run Aidon, you need Python 3.12 or newer on Ubuntu 22.04 (or a similar Linux environment).

1.  Clone the repository and enter the project directory.
2.  Run the setup script:

```sh
./setup.sh
```

3.  Configure your environment variables. You must edit the `.env` file located in `$AIDON_HOME` to include necessary API keys (e.g., for Meta models, search, and cloud execution).
4.  Launch the application:

```sh
./launch.sh
```

This starts the WebUI at `http://127.0.0.1:8765/`. You can also run it in the command line (`./launch.sh --cli`) or pass a specific goal directly (`./launch.sh goal "..."`).

## Usage

Aidon interacts with you through several interfaces. You can start a new session with a goal statement.

*   **WebUI:** Access the browser interface at port 8765 after launching.
*   **Command Line:** Use the `--cli` flag for conversational terminal chat.
*   **Direct Goal:** Execute immediately with `./launch.sh goal "Your plan here"`.

**Modes:**
*   **Plan Mode:** The default. The agent plans the workflow for you.
*   **Ask Mode:** Useful for complex requirements; it interviews you to produce a verified specification before planning.
*   **Execute Mode:** Skips planning and executes directly based on the provided spec.

## Key Features

*   **Natural Language as Source Input** - Gives goals in plain text, with interview capabilities to clarify missing details.
*   **Tool and Skill Creation** - Drafts, tests, and adopts new tools that plug into its workflows. New skills enter a candidate lifecycle, verified and trusted before use.
*   **Human-in-the-Loop Approval** - Every consequential action passes through human review and approval. Nothing goes live without consent.
*   **DAG Workflow Generation** - Plans are stored as direct acyclic graphs of steps with dependencies, enabling the agent to recall and adapt successful workflows for future goals.
*   **Safe Sandbox Execution** - Runs tasks in isolated environments (Modal, Docker, Bubblewrap) to prevent system damage, with rollback on failure.
*   **Verifiable Results** - Relies on code verification rather than model assertions to confirm deliverables.

## Models and Infrastructure

Aidon leverages Meta models for core reasoning and media:
*   **Muse Spark Open** (Baseten API) handles agentic reasoning and planning.
*   **Llama 3.2** (Local Ollama) handles front-end chat.
*   **Muse Image 1.0** and **Muse Voice Transcribe** support image generation and speech-to-text.
*   **Clef 9B** (Modal) handles compact routing decisions.

Memory is stored locally using SQLite with optional FAISS or Qdrant for vector embeddings. Cloud execution is handled via Modal Sandboxes.

## Repository Structure

Code is organized in the `src/` directory, not flat.
*   `src/system/`: Configuration, CLI entry point, model clients.
*   `src/agentic/`: Goal loop, DAG management, planning, verification, learning.
*   `src/interface/`: WebUI, messaging, approval gates, API.
*   `src/capabilities/`: Sandbox, tools, plugins, search, voice, webchat.
*   `src/memory/`: Storage, embedding, retention, entity graph.

*Note: Aidon is experimental and under development.*