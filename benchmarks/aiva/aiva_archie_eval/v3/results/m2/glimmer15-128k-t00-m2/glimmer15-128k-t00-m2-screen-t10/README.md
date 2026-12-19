# Aidon

## Overview

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it one goal in plain language — in chat, on WhatsApp or Slack, or on the command line — and Aidon plans the work, carries it out in a sandbox, verifies the results, and asks for your approval before anything goes live.

Aidon exists to bridge the gap between wanting an AI to accomplish complex tasks and knowing how to guide it step by step. Instead of requiring effective prompts or technical knowledge, the agent itself works out a workflow for the goal, builds or reuses the capabilities it needs, and validates its work before presenting it to you. It is still experimental and under active development.

## How It Works

Aidon follows the same goal-execution flow for each goal:

1. **Choose a mode.** Plan mode is the default. In Ask mode, Aidon interviews you in chat to fill in missing details and turns the answers into a verified spec before planning. You can also provide requirements through an attached spec sheet, or run straight through in Execute mode.

2. **Research and recall.** Aidon searches the web and YouTube for relevant information and recalls past episodes and knowledge from memory. Research facts are tied to source excerpts rather than treated as model assertions.

3. **Plan.** The goal becomes a directed acyclic graph (DAG) of steps — not a loose list. Each step has dependencies, deliverables, and acceptance criteria, so Aidon knows what depends on what and what "done" means for each step.

4. **Sandbox.** Work is executed in isolation — in a Modal Sandbox, Docker, a subprocess, or on a VM over SSH. Results are verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.

5. **Approve.** Before any live action, you get one decision card. Approvals can also be given by replying approve or reject on WhatsApp or Slack. The approval card fails closed on timeout, so an undecided action does not go live.

6. **Live.** Only the approved work is executed live, then verified again, with rollback on failure.

7. **Learn.** Successful workflows are saved as DAGs and new skills, so the next similar goal can recall and adapt a past workflow instead of starting from scratch, saving tokens and calls.

## Installation and Setup

Aidon runs on your own computer or server — there is no central Aidon-hosted service. It requires Python 3.12+ and is set up for Ubuntu 22.04. Optional backends include Docker and Modal for sandboxed execution, and local Ollama for the front-end chat model.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

After `./setup.sh`, edit `$AIDON_HOME/.env` with your model endpoint, API key, and model name, then start Aidon with `./launch.sh`. The WebUI is served at `http://127.0.0.1:8765/`, and a goal can also be run directly with `python -m src.system.main goal "..."`.

## Usage

Give Aidon a goal in plain language, in any of these ways:

- **WebUI** — start with `./launch.sh` and use the interface at `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for conversational chat, or `./launch.sh goal "Your goal here"` to run a goal directly.
- **Messaging** — talk to it on WhatsApp or Slack, where approvals can also be given by replying approve or reject.

```sh
./launch.sh goal "Plan a dinner for two"
```

After you submit a goal, Aidon follows the pipeline above: it chooses a mode (defaulting to Plan mode, or interviewing you in Ask mode to build a verified spec), researches and recalls relevant information, builds a DAG plan, executes it in a sandbox, verifies the results, and asks you to approve before anything goes live. Successful runs are saved so similar goals later can reuse and adapt them.

## Key Features

- **Natural language and interview input.** Goals are understood in plain language, and Ask mode interviews you to fill in missing details and produce a verified spec before planning — so people without programming or AI experience can drive the agent by talking to it.

- **Tools and skills it grows itself.** Aidon can draft new tools and skills, sandbox-test them, scan them for unsafe patterns, and adopt them only on human approval. A tool plugin is a directory with a manifest and module files; after adoption its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

- **Human in the loop for decisions.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, failed steps are repaired (at most 3 attempts), and the approval card fails closed on timeout.

- **DAG workflows that are learned and reused.** Plans are DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

- **Memory and recall.** Aidon keeps memory in SQLite with FAISS, with Qdrant as an alternative backend, using EmbeddingGemma 2 embeddings. Recall draws on past episodes and knowledge when planning.

- **Model and service stack.** The reasoning engine is Muse Spark Open, served through the Baseten API, for goal understanding, interviewing, plan and DAG construction, adapting past workflows, repairing failed steps, and verifying results. Llama 3.2, served locally through Ollama, handles lightweight front-end chat turns. Clef 9B handles compact routing and ranking decisions. Optional features include Muse Image 1.0 for images and diagrams, Muse Voice Transcribe for speech-to-text, Fish Audio for text-to-speech, and SAM for video segmentation.

## Layout

Code lives in `src/`, grouped by concern:

- `src/system/` — configuration, the model client, and `main.py`, the entry point.
- `src/agentic/` — the goal loop, DAG, planning, interview, research, validation, budgets, and trace.
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, embeddings, and knowledge.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, image, and other capabilities.
- `src/interface/` — WebUI, messaging, approval, v1 API, MCP, triggers, and run control.
- `src/social/` — one-way social publishing and YouTube search, metadata, and transcripts.