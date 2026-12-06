# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

## Overview

Aidon is an autonomous AI agent designed to help you accomplish complex tasks using natural language. It bridges the gap for users who want to use AI to complete work without needing to write effective prompts or guide the AI through every step. You give Aidon one goal, and it plans, builds the capabilities it needs, and validates its work.

Aidon is still under active development; it was built during a hackathon, and some planned agentic capabilities are not yet implemented.

## How it works

The goal-execution pipeline flows from your input to completion through the following steps:

1.  **Choose a mode** — Plan mode is the default. You can choose Ask mode for a guided interview that turns chat answers into a verified spec, or run straight through in Execute mode.
2.  **Research and recall** — Aidon performs web search and YouTube lookups, plus hybrid recall over past episodes and knowledge, ensuring facts are sourced.
3.  **Plan** — It constructs steps, deliverables, and criteria as a Directed Acyclic Graph (DAG), not a loose list.
4.  **Sandbox** — Execution happens in an isolated environment (Modal, Docker, etc.). It verifies by code, repairs only failed steps (at most 3 attempts), and runs in a sandbox first.
5.  **Approve (you)** — Before any live action, you receive one decision card. It fails closed on timeout, and approvals can be given by replying `approve` or `reject`.
6.  **Live** — It executes only what was approved, verifies results, and rolls back on failure.
7.  **Learn** — The DAG and new skills are persisted, so the next similar goal can reuse and adapt the workflow.

## Installation and setup

Aidon requires Python 3.12+ and is designed for Ubuntu 22.04. It runs locally on your computer or server.

1.  Clone the repository.
2.  Run the setup script:
    ```bash
    ./setup.sh
    ```
3.  Configure your environment by filling in your endpoint, key, and model name in `AIDON_HOME/.env`.
4.  Launch the application:
    ```bash
    ./launch.sh
    ```
    This starts the WebUI at `http://127.0.0.1:8765/`.

## Usage

You can interact with Aidon via the WebUI, command line, WhatsApp, or Slack.

*   **WebUI:** Access the interface at the port launched by `./launch.sh`.
*   **Command Line:**
    *   Start conversational chat:
        ```bash
        ./launch.sh --cli
        ```
    *   Run a goal directly:
        ```bash
        ./launch.sh goal "Plan a dinner for two"
        ```

In all modes, you can express goals in plain natural language. Aidon will interview you if needed to fill in missing details, or follow an attached spec sheet.

## Key features

*   **Human Natural Language and Interview as source input** — Understands goals in plain natural language and can interview the user to fill in missing details. Users can drive the agent simply by talking to it without programming experience.
*   **Grows its own capabilities with tools/skills creation** — Drafting, sandbox-testing, and adopting tools and skills that plug into its agentic workflows. Tools are tested in the sandbox first and adopted only on human approval.
*   **Keeps a human in the loop for decision** — Every consequential action passes through human review before going live. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and failed steps are repaired.
*   **DAG graph generation of workflows after successful runs** — Plans are represented as directed acyclic graphs with dependencies and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.