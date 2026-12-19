# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon lets a person give a goal in plain language and have the agent plan, execute, verify, and learn from that work — with a human approval step before anything consequential goes live. It is designed so that people without programming or AI experience can drive an autonomous agent simply by talking to it.

Aidon is experimental and under active development. It was built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and not all planned agentic capabilities are implemented yet.

## Overview

Aidon takes a goal stated in natural language — in chat, on WhatsApp or Slack, or on the command line — and turns it into a structured plan, executes it safely, checks the results by code, and saves successful workflows so similar goals can reuse them later.

The main ideas behind Aidon are:

- **Talk to it, do not prompt-engineer it.** Aidon understands goals in plain language and can interview the user to fill in missing details.
- **Plan before acting.** Work is represented as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria.
- **Prove it before going live.** Work runs in a sandbox first, is verified by code, and only failed steps are repaired.
- **Keep a human in the loop.** Consequential actions pass through human review and approval before they go live.
- **Grow capabilities over time.** Successful runs can be saved and adapted, and tools and skills can be drafted, tested, and adopted through approval.

## How It Works

Aidon follows a goal-execution pipeline from the user's goal to completion:

1. **Choose a mode.** Plan mode is the default. In Plan mode, Aidon plans from the goal. Ask mode runs a guided interview that turns chat answers into a verified spec before planning. A spec sheet can also provide the requirements, or the goal can run straight through in Execute mode.
2. **Research and recall.** Aidon can use web search and YouTube, and recall past episodes and knowledge. Facts are expected to come from source excerpts, not model assertion alone.
3. **Plan as a DAG.** Aidon builds a plan of steps, deliverables, and acceptance criteria as a directed acyclic graph, so dependencies and what “done” means for each step are explicit. Past successful workflows can be recalled and adapted to a similar goal instead of planning from scratch.
4. **Execute in a sandbox.** Steps run in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — before any live action.
5. **Verify by code.** Results are checked against the plan’s criteria by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.
6. **Approve before going live.** One decision card is shown before any live action. The approval card fails closed on timeout, meaning no approval is assumed. Approvals can also be given by replying approve or reject on WhatsApp or Slack.
7. **Execute live, verify, and roll back on failure.** Only approved work is executed live, then verified again. On failure, Aidon rolls back.
8. **Learn.** The DAG and new skills are persisted, so the next similar goal can reuse and adapt them, saving tokens and calls.

## Installation and Setup

Aidon runs on your own computer or server; there is no central Aidon-hosted service. The project targets Python 3.12+ and Ubuntu 22.04, with Docker and Modal support for sandboxing and inference hosting.

To install and start Aidon:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

After `./setup.sh`, fill in your own endpoint, key, and model name in `$AIDON_HOME/.env` before launching. Optional integrations such as web search, YouTube, Gmail, Slack, Fish Audio, and Modal require their own local configuration or credentials when used.

## Usage

Give Aidon a goal in plain language. The ways to talk to it include:

- **WebUI** — `./launch.sh` opens the WebUI at `http://127.0.0.1:8765/`.
- **Command-line chat** — `./launch.sh --cli` starts conversational command-line chat.
- **Direct goal command** — `./launch.sh goal "Plan a dinner for two"` runs a goal directly. The same entry point is available as `python -m src.system.main goal "..."`.
- **Messaging** — the same conversation works on WhatsApp or Slack.

After giving a goal, Aidon follows the pipeline above: it chooses a mode (Plan by default, Ask for a guided interview to a verified spec, or Execute), researches and recalls relevant past work, builds a DAG plan, executes it in a sandbox, verifies the results by code, asks for approval before any live action, executes only what was approved, and then persists the successful workflow for reuse.

## Key Features

### Natural language and interview input

Aidon understands goals in plain natural language and can interview the user to fill in missing details, so people without programming or AI experience can drive it by talking. Plan mode is the default; Ask mode produces a verified spec before planning, and an attached spec sheet can also provide the requirements.

### DAG planning, recall, and adaptation

Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Sandbox execution and code verification

Work runs in a sandbox first — Modal Sandbox, Docker, subprocess, or a VM over SSH — and is verified by code. Only failed steps are repaired, at most 3 attempts, with an optional model second opinion that is off by default.

### Human approval before live actions

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. The approval card fails closed on timeout, and approvals can also be given by replying approve or reject on WhatsApp or Slack.

### Tools and skills that Aidon can grow

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche ones tailored to a user’s task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Memory and recall

Aidon keeps memory in SQLite + FAISS, with Qdrant as an alternative backend, using Google EmbeddingGemma 2 for embeddings. This supports recall over past episodes and knowledge during planning.

### Models and supporting services

- **Muse Spark Open** (via Baseten API) — the reasoning engine for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Llama 3.2** served through local Ollama — handles the front-end chat experience.
- **Clef 9B** (served via Modal) — handles compact routing and ranking decisions, including intent routing and workflow selection.
- **Muse Image 1.0** — generates and edits images and diagrams for workflows that need them, with generation approval-gated and credit-aware.
- **Muse Voice Transcribe** — speech-to-text so users can speak to the agent in natural language.
- **Fish Audio** — text-to-speech output.
- **SAM** — segmentation model for video editing workflows, via the Meta Model API Responses API.

## Project Layout

Code lives in `src/`, grouped by responsibility:

- `src/system/` — config, model client, and `main.py`, the entry point.
- `src/agentic/` — goal loop, DAG, adaptation, interview, validation, budgets, trace, and research.
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, embeddings, knowledge base, experience, and redaction.
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Playwright MCP, SAM, and video.
- `src/social/` — one-way social publishing and YouTube search, metadata, and transcripts.

Further documentation is available in `docs/`: `FEATURES.md`, `INSTALLATION.md`, `CONFIGURATION.md`, `USAGE.md`, `SECURITY.md`, `ARCHITECTURE.md`, and `ROADMAP.md`.