# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

[![Repo](https://img.shields.io/badge/Repo-OppaAI%2FAidon-D9578C)](https://github.com/OppaAI/Aidon)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
![Status](https://img.shields.io/badge/Status-experimental-orange.svg)

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Ubuntu](https://img.shields.io/badge/Ubuntu-22.04-E95420?logo=ubuntu&logoColor=white)](https://ubuntu.com/)
[![NVIDIA](https://img.shields.io/badge/NVIDIA-accelerated-76B900?logo=nvidia&logoColor=white)](https://www.nvidia.com/)
[![Sandbox](https://img.shields.io/badge/Sandbox-Modal%20%7C%20Docker-2496ED?logo=docker&logoColor=white)](https://modal.com/products/sandboxes)
[![Docker](https://img.shields.io/badge/Docker-supported-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Memory](https://img.shields.io/badge/Memory-SQLite%20%2B%20FAISS%20%E2%86%92%20Qdrant-8E75B2)](https://github.com/facebookresearch/faiss)

---

Aidon is an autonomous AI agent designed to execute complex tasks safely and verifiably. It allows users to achieve goals in plain natural language without needing to write prompts or manage workflows manually. By combining agentic reasoning with sandboxed execution and human oversight, Aidon ensures that work is verified, safe, and reversible.

---

## Overview

Aidon was created to solve the problem of users wanting to use AI for complex tasks but lacking the technical expertise to guide the process. It bridges this gap by enabling users to express their goals in natural language while the agent plans, builds the capabilities it needs, and validates its work.

All code in this repository was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). The implementation is still under development, with components continuing to be tested as more features are added and deployed.

## How It Works

The goal-execution pipeline moves from user input to verified completion through the following steps:

1.  **Goal Intake:** You provide a goal in plain language. This works in chat, on WhatsApp or Slack, or on the command line.
2.  **Mode Selection:** Aidon defaults to **Plan mode**. You can choose **Ask mode** for a guided interview that produces a verified specification before planning, or **Execute mode** to run straight through.
3.  **Research and Recall:** The agent performs web search and YouTube research, plus hybrid recall over past episodes and knowledge. Facts are only used if a source excerpt contains them.
4.  **Planning:** Steps, deliverables, and acceptance criteria are generated as a Directed Acyclic Graph (DAG), not a loose list. This ensures the agent knows what depends on what.
5.  **Sandbox Execution:** The plan is executed in an isolated environment (Modal Sandbox, Docker, Bubblewrap, or VM over SSH). Verification is performed by code (with an optional model second opinion). Failed steps are repaired automatically, with a maximum of three attempts.
6.  **Human Approval:** Before any live action, a decision card is presented to you. The system fails closed on timeout. Approvals can also be given by replying "approve" or "reject" on messaging platforms.
7.  **Live Execution:** Only what was approved is executed live. Results are verified, and rollbacks occur on failure.
8.  **Learning:** The DAG and new skills are persisted. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

## Installation and Setup

Aidon requires Python 3.12+ and runs on Ubuntu 22.04. It supports local execution or remote cloud compute via Modal.

1.  Clone the repository.
2.  Run the setup script to install dependencies.
3.  Configure your environment variables (API keys, endpoints, etc.) in the `.env` file located in your `AIDON_HOME` directory.
4.  Launch the application.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

## Usage

You can interact with Aidon in several ways:

*   **Command Line:** Run `./launch.sh goal "Your goal here"` to start immediately.
*   **WebUI:** Open `http://127.0.0.1:8765/` in your browser for a chat interface.
*   **Messaging:** Connect via WhatsApp or Slack to chat with the agent.

**Modes:**
*   **Plan Mode (Default):** The agent plans the workflow (DAG) and asks for your approval before execution.
*   **Ask Mode:** The agent interviews you to create a verified specification before planning.
*   **Execute Mode:** Runs the plan immediately without the interview step.

## Key Features

*   **Natural Language and Interview Input:** Understands goals in plain natural language. In Ask mode, it interviews you to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it.
*   **Grows Its Own Capabilities:** Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows. A tool plugin is scanned for unsafe patterns and adopted only