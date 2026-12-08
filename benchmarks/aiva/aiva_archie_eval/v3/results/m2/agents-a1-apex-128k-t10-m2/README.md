# Aidon

## Overview

**Aidon** is an autonomous AI agent for safe, verifiable goal execution. Built for the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), it bridges the gap for users who want to use AI for complex tasks but want to guide the workflow without intricate prompting.

Aidon runs locally or in the cloud, using Meta models for reasoning and execution alongside supporting services for memory and infrastructure. Its core mission is to take a goal in plain language, plan the steps via a DAG, test them in a sandbox, confirm with the human, and execute them with verification and rollback on failure. It grows its own capabilities by creating and adopting tools and skills while keeping a human in the loop for every decision.

## How it works

The system follows a defined goal-execution pipeline:

1.  **Goal Input & Mode Selection:** You provide a goal in natural language (via chat, CLI, WhatsApp, or Slack). The system defaults to **Plan Mode** (an open-ended plan), but you can choose **Ask Mode** to interview the agent for a verified spec, or **Execute Mode** to run a provided spec directly.
2.  **Research & Recall:** Aidon performs web search (via Tavily or SearXNG), YouTube search, and hybrid recall over past episodes and knowledge to ground its plan in facts.
3.  **Planning (DAG):** The agent converts the goal into a Directed Acyclic Graph (DAG) of steps, deliverables, and acceptance criteria rather than a loose list.
4.  **Sandbox Execution:** Steps are executed in an isolated environment (Modal Sandbox, Docker, Bubblewrap, or VM) before going live. Failed steps are repaired automatically (up to 3 attempts).
5.  **Human Approval:** Before any live action, a decision card is presented to the user. It **fails closed** on timeout, requiring explicit “approve” or “reject” confirmation.
6.  **Live Execution & Verification:** Only approved actions run in live mode. Results are verified by code; if they fail, the system rolls back.
7.  **Learning:** Successful workflows and new skills are persisted. Future plans can recall and adapt these DAGs to save tokens and reduce repeated work.

The models powering this pipeline include **Muse Spark Open** (reasoning), **Muse Image 1.0** (optional image gen), **Muse Voice Transcribe** (speech-to-text), and **Llama 3.2** (local chat interface).

## Installation and setup

To run Aidon, ensure you have **Python 3.12+**, **Ubuntu 22.04**, and optionally **Docker** or a **Modal** account configured.

1.  Clone the repository and run the setup script.
2.  Configure your environment variables in `$AIDON_HOME/.env`. This must include your API keys and model endpoints for Meta, Baseten, or Modal.
3.  Launch the interface.

Use the following commands to get started:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

## Usage

Aidon accepts input through multiple channels. You can talk to it in the WebUI (available at `127.0.0.1:8765`), via the command line, or through integrated messaging channels like WhatsApp and Slack.

*   **Plan Mode (Default):** You state a goal, and the agent plans, researches, and executes the path to completion.
*   **Ask Mode:** You interview the agent to define a verified specification before planning begins.
*   **Execute Mode:** You provide a spec sheet directly for the agent to run.

Once started, the agent manages the lifecycle of the task. It handles its own memory using **EmbeddingGemma 2** with **SQLite + FAISS** (or Qdrant) storage, maintains a code library for tools, and requests human approval for live state changes.

## Key Features

*   **Human Natural Language and Interview:** Understands goals in plain language and can interview the user via Ask Mode to fill in missing details, making it accessible to non-technical users.
*   **Grows its own capabilities:** Drafts, tests, and adopts tools and skills. A tool plugin is a directory with a manifest and modules, tested in the sandbox and adopted only on human approval.
*   **Keeps a human in the loop:** Every consequential action passes through an Approval Gate. The agent is verification-driven: work runs in a sandbox first, and only failed steps are repaired (at most 3 attempts).
*   **DAG graph generation of workflows:** Plans are represented as Directed Acyclic Graphs of steps with dependencies and deliverables. Eligible successful workflows are saved, recalled, and adapted for similar goals.