# 🤖 Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

## Overview

Aidon is an autonomous AI agent built for safe, verifiable goal execution. In plain language: you give it a goal in everyday language, and it figures out the workflow, builds any capabilities it is missing, checks its own work against concrete criteria, waits for your approval before doing anything irreversible, and remembers successful patterns for next time.

It exists to close the gap between people who want to use AI to accomplish complex, multi-step tasks and the friction of writing perfect prompts or manually micromanaging each step. Rather than relying on a model to simply assert an answer, Aidon materializes reasoning into an isolated, code-verified workflow that keeps a human in the decision seat. It is built in Python (3.12+), runs on your own machine or server with no central hosted service, and was created during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It is currently experimental and under active development.

## How It Works

The goal-execution pipeline runs as a closed loop from your request through to a verified, persisted result:

1. **Intake and mode selection** — You provide a goal through any supported interface. Aidon defaults to **Plan mode**, which builds a workflow from the goal alone. **Ask mode** runs a guided interview first, turning your chat answers into a verified specification sheet, and **Execute mode** runs straight through for configured goals.
2. **Research and recall** — Aidon gathers facts needed for the goal using web search and YouTube, combined with hybrid recall across past conversations and stored knowledge. Facts are only drawn from source excerpts that actually contain them, rather than from model assertion.
3. **Planning as a DAG** — The goal, research, and any verified spec are converted into a directed acyclic graph (DAG) of steps. Every step carries a deliverable and acceptance criteria, and dependencies are explicit. If a similar goal exists in memory, Aidon recalls and adapts that workflow instead of planning from scratch.
4. **Sandbox execution** — The DAG runs inside an isolated sandbox. The backend can be a local subprocess/Bubblewrap/Docker environment, a remote Modal Sandbox, or a VM over SSH. Each step is verified by code, with an optional model second opinion available but off by default. Only failed steps are repaired, up to three attempts, and the executor supports crash-resume checkpoints.
5. **Human approval** — Before any consequential live action, Aidon presents a single decision card. The card fails closed on timeout, so nothing unproven goes live automatically. You can accept or reject directly from the chat interface.
6. **Live execution** — Only the approved actions execute in the live environment. Actions are verified as they run, and failures trigger a rollback.
7. **Learning and persistence** — After completion, successful workflows are saved as DAGs alongside any newly drafted tools or skills. Episodic and knowledge memory are updated, so future similar goals reuse and adapt existing plans to save tokens and calls. A conversation-level governor enforces call, token, and learning caps, and an idle self-improvement cycle organizes the skill library over time.

## Installation & Setup

Aidon runs locally on your computer or server. The simplest path is the included setup script, followed by your own environment configuration.

**Requirements and supported backing services**

- Python 3.12+ and Ubuntu 22.04 (also runnable via Docker)
- `ollama` for local front-end chat (Llama 3.2)
- Model API credentials for agentic reasoning and optional image/voice features (Baseten-hosted Meta models)
- Optional decision routing and remote sandbox via Modal
- Optional TTS via Fish Audio
- Embeddings via Sentence Transformers + PyTorch (EmbeddingGemma 2), with SQLite + FAISS as the preferred store and Qdrant as an optional fallback
- Optional web search via Tavily or SearXNG

No central Aidon-hosted service is required. Keys and configuration live in your local Aidon home directory, and local model, memory, and sandbox options keep all data on your machine.

**Setup commands**

```sh
# Clone the repository, then:
./setup.sh

# Create your environment configuration (endpoint, API keys, model names):
#   $AIDON_HOME/.env

# Start the WebUI at http://127.0.0.1:8765/
./launch.sh

# Or run a conversational command-line session
./launch.sh --cli

# Alternative: run directly through Python
python -m src.system.main goal "..."
```

A `compose.yaml` is included with standard, development, desktop, and clean-home profiles for Docker-based operation.

## Usage

**Talking to Aidon** — You can interact through the local WebUI, the conversational CLI, or messaging platforms WhatsApp and Slack. You can also submit a goal directly from the command line.

```sh
./launch.sh goal "Plan a dinner for two"
```

**What happens after you give a goal** — Upon receiving a goal, Aidon selects the configured mode, researches the request, and generates a DAG plan with deliverables and acceptance criteria. It then executes the plan inside a sandbox, verifying each step by code and repairing failures automatically up to three times. Before any live action, it pauses for your approval on a single decision card, which fails closed if you do not respond in time. Once approved, it runs the live actions, verifies them, and rolls back on failure. Finally, it persists successful workflows and any new skills for future runs.

**Approval on messaging platforms** — When prompted, you can reply `approve` or `reject` directly in WhatsApp or Slack to gate live actions without switching interfaces.

**Run control and budgets** — Ongoing runs can be interrupted through run control, and a governor caps calls, tokens, and skill-learn attempts per conversation to keep resource usebounded.

## Key Features

**Natural language and interview input** — Drive the agent by speaking or typing a goal in plain language. Plan mode works immediately, while Ask mode interviews you to fill in missing details and produce a verified spec sheet. The same conversation flows across the WebUI, CLI, WhatsApp, and Slack.

**Self-growing capability system** — Aidon can draft, sandbox