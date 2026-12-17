# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an autonomous AI agent that enables users to give a goal in plain language and have the agent plan, execute, verify, and adapt. It addresses the problem of people wanting to use AI for complex tasks without knowing how to write effective prompts or guide an AI through steps. Aidon bridges that gap by allowing users to express goals in natural language while the agent plans the workflow, builds necessary capabilities, and validates its work.

## Overview

Aidon lets you talk to an AI agent about anything from planning a dinner for two to building a custom tool. The agent will:

1. **Understand your goal** in plain language.
2. **Research and recall** relevant information from the internet and past conversations.
3. **Plan** the steps needed to accomplish your goal as a directed acyclic graph (DAG), with deliverables and acceptance criteria.
4. **Execute** the plan in an isolated sandbox environment, verifying results by code.
5. **Require human approval** before any live actions, with fail-closed safety.
6. **Verify and rollback** on failure.
7. **Learn** from successful runs by persisting workflows and skills for future use.

This approach keeps AI agentic tasks safe, efficient, and user-controlled.

## How It Works

The goal-execution pipeline follows these steps:

1. **Choose a mode** — Plan mode is default. Ask mode provides a guided interview that turns chat answers into a verified spec.
2. **Research and recall** — Web search, YouTube, and hybrid recall over past episodes and knowledge.
3. **Plan** — Steps, deliverables, and criteria as a DAG, not a loose list.
4. **Sandbox** — Execute in Modal Sandbox, Docker, subprocess, or VM over SSH. Verify by code (with optional model second opinion). Repair only failed steps, at most 3 attempts.
5. **Approve (you)** — One decision card before any live action. Fails closed on timeout.
6. **Live** — Execute only what was approved, verify, rollback on failure.
7. **Learn** — Persist the DAG and new skills, so the next similar goal reuses and adapts, saving tokens and calls.

## Installation and Setup

To run Aidon, follow these steps:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Aidon requires Python 3.12+ and supports Ubuntu 22.04, NVIDIA GPUs, Modal sandboxes, Docker, and a SQLite/FAISS/Qdrant memory backend.

## Usage

You can give Aidon a goal in several ways:

- **WebUI** — Launch with `./launch.sh` and access the web interface at `http://127.0.0.1:8765/`.
- **Command-line chat** — Use `./launch.sh --cli` for conversational command-line interaction.
- **Messaging** — Talk to Aidon via chat, WhatsApp, Slack, or on the command line.

When you give Aidon a goal, it will:

1. Choose a mode (Plan or Ask).
2. Research and recall relevant information.
3. Plan the steps as a DAG.
4. Sandbox-execute the plan, verifying by code.
5. Present a human approval card before any live actions.
6. Execute only approved steps, verifying results.
7. Persist the workflow for future reuse.

## Key Features

- **Human Natural Language and Interview as source input** — Understands goals in plain language and can interview the user to fill in missing details. Plan mode is default; Ask mode provides a guided interview that produces a verified spec.
- **Grows its own capabilities with tools/skills creation** — Drafting, sandbox-testing, and adopting tools and skills that plug into agentic workflows. Tools are tested first, scanned for unsafe patterns, and adopted only on human approval.
- **Keeps a human in the loop for decision** — Every consequential action passes through human review and approval. Work runs in a sandbox first, is verified by code, and failed steps are repaired (at most 3 attempts). Approval cards fail closed on timeout.
- **DAG graph generation of workflows after successful runs** — Plans are represented as directed acyclic graphs with dependencies, deliverables, and acceptance criteria. Eligible workflows are saved and can be recalled and adapted to similar goals.

## Further Reading

- [Features](docs/FEATURES.md) — the four hackathon capabilities and Mermaid workflow diagrams.
- [Installation](docs/INSTALLATION.md) — prerequisites, setup, and launch.
- [Configuration](docs/CONFIGURATION.md) — models, `.env`, and the Aidon home.
- [Usage](docs/USAGE.md) — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- [Security notes](docs/SECURITY.md) — trust boundaries and safe operation.
- [Architecture](docs/ARCHITECTURE.md) — run order, components, storage, and security boundaries.
- [Roadmap](docs/ROADMAP.md) — what is built, what is not built yet, and what is post-hackathon.