# Aidon

## Overview

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it one goal in plain language — it does the rest.

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon bridges that gap: you express a goal in natural language, and the agent plans, builds the capabilities it needs, and validates its work before anything goes live.

Aidon was built for the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and is still under active development — not all planned agentic capabilities are implemented yet. There is no central Aidon-hosted service: run the app and WebUI on your own computer or server, with local model, memory, and sandbox options keeping their data on that machine.

## How It Works

Aidon follows a goal-execution pipeline from your goal to completion:

1. **Choose a mode.** Plan mode is the default. Choose Ask mode for a guided interview that turns chat answers into a verified spec; an attached spec sheet can also provide the requirements, or run straight through in Execute mode.
2. **Research and recall.** Aidon does web search and YouTube research, plus hybrid recall over past episodes and knowledge. Facts are only accepted if a source excerpt contains them.
3. **Plan.** Aidon creates steps, deliverables, and acceptance criteria as a directed acyclic graph (DAG) — not a loose list — so it knows what depends on what and what "done" means for each step.
4. **Sandbox.** It executes in Modal Sandbox, Docker, subprocess, or on a VM over SSH, verifies the results by code (with an optional model second opinion, off by default), and repairs only failed steps, at most 3 attempts.
5. **Approve (you).** One decision card is presented before any live action. The approval fails closed on timeout, so nothing unproven goes live without your consent.
6. **Live.** Only what was approved is executed live, then verified, with rollback on failure.
7. **Learn.** The DAG and new skills are persisted, so the next similar goal reuses and adapts them, saving tokens and calls.

## Installation and Setup

Aidon requires Python 3.12+ and is shown for Ubuntu 22.04, with Docker and Modal available for sandbox execution. Run the setup script, then fill in your own endpoint, key, and model name in `$AIDON_HOME/.env`, then launch it:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run it directly from the source:

```sh
python -m src.system.main goal "..."
```

## Usage

Give Aidon a goal in plain language in chat, on WhatsApp or Slack, or on the command line. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

After you give a goal, Aidon follows the pipeline above: it chooses a mode (Plan by default, Ask for a guided interview producing a verified spec, or Execute to run straight through), researches and recalls relevant past work, builds a DAG plan, tests it in a sandbox and verifies it by code, asks for your approval before any live action, executes only what you approved, verifies the result and rolls back on failure, then learns from the run so similar goals can reuse and adapt the saved workflow.

Approvals can also be given by replying approve or reject on WhatsApp or Slack.

## Key Features

- **Natural language and interview input.** Understands goals in plain natural language and can interview the user to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it.
- **Grows its own capabilities.** Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Human in the loop.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent's autonomy never outruns its owner's consent. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the approval card itself fails closed on timeout.
- **DAG workflows that are recalled and adapted.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.
- **Memory.** SQLite + FAISS, with Qdrant as an option, stores memory points and metadata. EmbeddingGemma 2 turns text and images into dense embedding vectors, and automatic selection preserves an existing/configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite. Set `AIDON_MEMORY_BACKEND` to force a backend.
- **Models and services.** Muse Spark Open (from the Baseten API) is the reasoning engine for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Llama 3.2, served through local Ollama, handles the front-end chat experience. Muse Image 1.0 generates and edits images and diagrams when a workflow needs them, Muse Voice Transcribe provides speech-to-text, SAM handles segmentation for video editing, Clef 9B handles compact routing and ranking decisions, and Fish Audio provides text-to-speech.
- **Execution environments.** Modal runs the configured remote sandbox and Clef inference service; for local execution Aidon also supports Bubblewrap and Docker, and an SSH connection can target a VM the owner already operates.

## Project Layout

Code lives in `src/`, grouped, not flat:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, KB, experience, redaction
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts
- `docker/` — Dockerfile, build ignore rules, and the opt-in desktop demo launcher
- `compose.yaml` — the single Docker Compose file, with standard, development, desktop, and clean-home profiles