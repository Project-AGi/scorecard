# Aidon

## Overview

Aidon is an autonomous AI agent that takes a single goal in plain language and works to complete it end to end — planning the steps, building any capabilities it needs, running work in an isolated sandbox, checking its own work, and asking you before doing anything consequential. It exists so people who don't know how to write prompts or break a task into steps can still drive an agent: you talk to it in natural language, and it figures out the workflow while using as little time and tokens as possible.

It is experimental, built from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), and still under active development — not all planned agentic capabilities are implemented yet.

Aidon has no central Aidon-hosted service: you run the app and its WebUI on your own computer or server.

## How it works

The core is a goal loop (`GoalRunner`) that runs from your goal to completion: plan, execute in a sandbox, verify, get your approval, act live, and learn. Below is the flow in order.

### 1. Choose a mode
When you give Aidon a goal, it first picks a mode:
- **Plan mode** (default) — research, plan, and execute toward your goal.
- **Ask mode** — a guided interview that turns your chat answers into a verified spec before any planning.
- **Execute mode** — run straight through.
An attached spec sheet can also supply the requirements directly.

### 2. Interview to a verified spec (Ask mode)
In Ask mode, an interview runner asks you questions in chat (not on cards) to fill in missing details, then produces a verified `Spec` and a Markdown spec sheet. If you attach a spec sheet, it is parsed and used to prefill the spec.

### 3. Research and recall
Before planning, Aidon gathers facts: web search and YouTube, plus a hybrid recall over your past episodes and stored knowledge. Facts are only used when a source excerpt actually contains them — this is "facts with sources, not model assertions."

### 4. Plan as a DAG
The goal becomes a plan represented as a directed acyclic graph (DAG) of steps, each with dependencies, a deliverable, and acceptance criteria — not a loose list. Aidon can recall eligible past workflows and adapt them to your new goal instead of replaying them blindly.

### 5. Sandbox execution with code verification
The plan runs inside a sandbox — an isolated working directory executed via Modal Sandbox, Docker, a local subprocess, or a VM over SSH. The DAG executor runs steps (with crash-resume checkpoints) and verifies results by code. An optional model "second opinion" on verification is off by default. Only failed steps are repaired, at most 3 attempts.

### 6. Approve (you)
Before any live action, you get a single decision card. The approval gate fails closed on timeout, so nothing unproven goes live if you don't respond. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

### 7. Live execution
Only what you approved is executed live, then verified; on failure it rolls back.

### 8. Learn
Successful runs persist the DAG and any new skills, so a later similar goal can reuse and adapt them, saving tokens and calls. An idle self-improvement cycle also works over the skill library.

Throughout, a governor applies file-based caps (calls, tokens, learns) and fails closed.

## Installation and setup

Requirements and tooling (from the project badges and docs):
- Python 3.12+
- Ubuntu 22.04 (target OS)
- Docker (for local sandbox execution)
- Optional: a Modal account for remote sandbox/inference, Ollama for the local front-end chat model, and the various API keys for the models and integrations listed below.

Setup and launch:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run the entry point directly:

```sh
python -m src.system.main goal "..."
```

Configuration is loaded from the environment and a `.env` file under your Aidon home (`$AIDON_HOME`). Keys stay in your local Aidon configuration, outside this repository. You can force a memory backend with `AIDON_MEMORY_BACKEND`.

## Usage

You can talk to Aidon from the WebUI chat, on WhatsApp, on Slack, or from the command line — the same conversation works across all of them.

Give it a goal in natural language, then choose how to proceed:

```sh
# Plan mode (default): research, plan, sandbox, verify, approve, act
./launch.sh goal "Plan a dinner for two"

# Ask mode: interview you into a verified spec before planning
./launch.sh --cli

# Attach a spec sheet to supply requirements directly
./launch.sh goal "..." --spec SPEC.md
```

After you give a goal, Aidon runs the pipeline above: it may interview you (Ask mode), research with sources, build a DAG plan, execute in a sandbox with code verification, pause for your approval, act live, and finally learn from the run.

## Key features

- **Natural language and interview input** — Give goals in plain language; in Ask mode an interview fills in missing details and produces a verified spec before planning. The same conversation works in chat, on WhatsApp or Slack, or on the command line.
- **Self-growing capabilities** — Aidon drafts tools and skills, sandbox-tests them, scans them for unsafe patterns, and adopts them only on human approval. A tool plugin is a directory with a manifest and module files; skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Human in the loop for decision** — Every consequential action passes through a single approval card before it goes live, with code verification and rollback on failure. The approval gate fails closed on timeout, and at most 3 repair attempts are made for failed steps.
- **DAG workflows that learn** — Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning.
- **Sandboxed, verifiable execution** — Work runs in an isolated sandbox (Modal, Docker, subprocess, or VM over SSH) and is verified by code, with an optional model second opinion that is off by default.
- **Memory and recall** — A hybrid memory framework (SQLite + FAISS, or Qdrant) with EmbeddingGemma 2 embeddings supports recall over past episodes and knowledge.
- **Budgets and governance** — A governor applies file-based caps on calls, tokens, and learns and fails closed.
- **Research with sources** — Web search and YouTube research returns facts tied to source excerpts rather than model assertions.

## Models and supporting stack

- **Main agentic model:** Muse Spark Open, from the Baseten API (goal understanding, interviewing, plan and DAG construction, recall and adaptation, repair, verification).
- **Speech-to-text:** Muse Voice Transcribe, when voice is on.
- **Images, optional:** Muse Image 1.0, as a tool, with generation approval-gated and credit-aware.
- **Segmentation, for video editing:** SAM, via the Meta Model API Responses API.
- **Front-end chat:** Local Ollama serving Llama 3.2 for lightweight conversational turns.
- **Decision model:** Clef 9B, served by Modal, for compact routing and ranking.
- **Embedding model and vector store:** Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch; memory uses SQLite + FAISS or Qdrant.
- **Speech output:** Fish Audio text-to-speech.
- **Execution hosting:** Modal for remote sandbox and inference; Bubblewrap and Docker for local execution; an SSH connection can target a VM.
- **Optional integrations:** Tavily or SearXNG for web search; YouTube, Gmail, and Slack APIs; Playwright MCP; Three.js and three-vrm for an optional 3D avatar viewer; FFmpeg and Pillow for video and image processing.

## Project layout

Code lives in `src/`, grouped, not flat:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — goal loop, DAG, adapt, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, image, video, and more
- `src/social/` — one-way social publishing plus YouTube search, metadata, and transcripts
- `docker/` — Dockerfile and the opt-in desktop demo launcher
- `compose.yaml` — the Docker Compose file, with standard, development, desktop, and clean-home profiles

## Future

The README lists post-hackathon ideas for direction (for example, procedural 3D game-asset generation, a dedicated live toolset, a stronger sandbox backend, deterministic plan validation, and a biological simulation layer). These are ideas only; the full items are not in this repository, and only small parts of the first two exist.