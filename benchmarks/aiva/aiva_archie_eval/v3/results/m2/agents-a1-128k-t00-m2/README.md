# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an autonomous AI agent that enables users to accomplish complex tasks using plain natural language. It bridges the gap for people who may not know how to write effective prompts or guide an AI through necessary steps. Instead of writing code or managing workflows manually, you give Aidon a goal, and it plans, builds the capabilities it needs, and validates its work. It runs locally or in the cloud, keeping your data on your machine unless you opt into cloud services like Modal.

## How it works

The goal-execution pipeline follows a structured flow from input to completion:

1.  **Mode Selection:** You can choose Plan mode (default), Ask mode for a guided interview to create a verified spec, or Execute mode.
2.  **Research and Recall:** The agent performs web searches and YouTube lookups, plus hybrid recall over past episodes and knowledge.
3.  **Planning:** It constructs a plan represented as a Directed Acyclic Graph (DAG) with steps, deliverables, and acceptance criteria.
4.  **Sandbox Execution:** The plan is executed in an isolated environment (Modal Sandbox, Docker, subprocess, or VM over SSH). Code verifies the results, and failed steps are repaired automatically (at most 3 attempts).
5.  **Human Approval:** Before any live action, a decision card is presented to you. The system fails closed on timeout.
6.  **Live Execution:** Only approved actions are executed. Verification occurs, and rollbacks happen on failure.
7.  **Learning:** Successful workflows are saved as DAGs and new skills are persisted, allowing the agent to reuse and adapt them for similar goals in the future.

## Installation and setup

To run Aidon, you need Python 3.12+ and an Ubuntu 22.04 environment (or compatible). NVIDIA acceleration is supported.

1.  Clone the repository.
2.  Run the setup script:
    ```sh
    ./setup.sh
    ```
3.  Configure your environment by filling in your endpoint, key, and model name in `$AIDON_HOME/.env`.
4.  Launch the application:
    ```sh
    ./launch.sh
    ```
    This starts the WebUI at `http://127.0.0.1:8765/`.

## Usage

You can interact with Aidon through the WebUI, the command line, or messaging platforms like WhatsApp and Slack.

*   **WebUI:** Open `http://127.0.0.1:8765/` in your browser.
*   **Command Line:** Run the launcher with a goal directly:
    ```sh
    ./launch.sh goal "Plan a dinner for two"
    ```
*   **CLI Chat:** Start a conversational session:
    ```sh
    ./launch.sh --cli
    ```

After giving a goal, the agent will research, plan, and execute within the sandbox. You will receive a decision card to approve live actions before they are finalized.

## Key features

*   **Natural Language and Interview Input:** Understands goals in plain language and can interview you to fill in missing details. Plan mode is the default, but Ask mode provides a guided interview for a verified spec.
*   **Capability Growth:** The agent drafts, tests, and adopts tools and skills that plug into its workflows. Tools are tested in the sandbox and scanned for unsafe patterns before adoption.
*   **Human-in-the-Loop:** Every consequential action passes through human review and approval. Nothing unproven goes live; work runs in a sandbox first.
*   **DAG Workflow Generation:** Plans are represented as directed acyclic graphs of steps with dependencies. Eligible successful workflows are saved and can be recalled and adapted to similar goals.