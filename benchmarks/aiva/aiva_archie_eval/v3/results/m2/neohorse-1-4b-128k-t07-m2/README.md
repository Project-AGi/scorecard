# Aidon — Autonomous AI Agent for Safe, Verifiable Goal Execution

Aidon is an autonomous AI agent that lets you give it one goal in plain language, and it handles the rest: planning, research, capability acquisition, sandboxed execution, and human-approved live action. It was built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) to bridge the gap between people who want AI to accomplish complex tasks and the difficulty of writing effective prompts or guiding an AI through necessary steps.

Aidon plans workflows as directed acyclic graphs (DAGs), executes work in isolated sandboxes, requires your approval before any live action, and learns from successful runs so similar future goals can reuse and adapt past work.

---

## How It Works

When you give Aidon a goal, it follows this pipeline:

1. **Choose a mode.** Plan mode is default. You can choose Ask mode for a guided interview that turns your chat answers into a verified spec sheet, or provide an attached spec sheet directly, or run straight through in Execute mode.
2. **Research and recall.** Aidon performs web search and YouTube research, plus hybrid recall over past episodes and knowledge. Facts are included only if a source excerpt contains them.
3. **Plan.** Aidon constructs a plan as a DAG (directed acyclic graph) of steps with dependencies, deliverables, and acceptance criteria, rather than a loose list. It can recall and adapt past workflows to similar goals.
4. **Sandbox.** Aidon executes each step in an isolated environment: Modal Sandbox, Docker, a subprocess, or on a VM over SSH. It verifies results by code, with an optional model-based second opinion (off by default). Failed steps are repaired at most 3 times; the approval card fails closed on timeout.
5. **Approve (you).** Before any live action, Aidon presents a decision card. You must approve or reject it. You can reply `approve` or `reject` on WhatsApp or Slack, or approve in the WebUI.
6. **Live.** Only after approval does Aidon execute the live action, verify the result, and rollback on failure.
7. **Learn.** Successful workflows are saved as DAGs. New tools and skills progress through a candidate → validated → trusted lifecycle. Trusted skills enter plan prompts, and past experiences are adapted for similar future goals, saving tokens and API calls.

---

## Installation and Setup

Aidon runs on Ubuntu 22.04 with Python 3.12+. It uses Modal for cloud compute, Docker or Bubblewrap for local sandboxing, and stores data locally.

```sh
./setup.sh
```

Fill in your endpoint, API key, and model name in `$AIDON_HOME/.env`.

```sh
./launch.sh            # Start the WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # Start conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Alternatively, run from the command line directly:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

---

## Usage

### Give Aidon a Goal

You can give Aidon a goal in plain natural language through any of these interfaces:

- **WebUI** — The primary interactive interface at `http://127.0.0.1:8765/`.
- **Chat / WhatsApp / Slack** — Send a goal message directly to the agent.
- **Command line** — Use `./launch.sh goal "..."` or `python -m src.system.main goal "..."`.

### What Happens After

Aidon will interview you if details are missing (in Ask mode), research the topic, build a DAG-based plan, run it in a sandbox, present an approval card for any live action, and execute only after you approve. It then saves the successful workflow so similar future goals can adapt from it.

---

## Key Features

### Human Natural Language and Interview as Source Input

Aidon understands goals in plain natural language and can interview you to fill in missing details. Plan mode is default; Ask mode provides a guided interview that produces a verified spec sheet. The same conversation works in the WebUI, on WhatsApp, on Slack, or on the command line.

### Grows Its Own Capabilities with Tools and Skills

Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only after your approval. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Keeps a Human in the Loop for Decision

Every consequential action passes through your review and approval before it goes live. The approval card fails closed on timeout, and you can approve or reject by replying `approve` or `reject` on WhatsApp or Slack. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts).

### DAG Graph Generation of Workflows

Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. This lets Aidon know what depends on what and what "done" means for each step. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

---

## Models and Stack

### Meta Models

- **Muse Spark Open** (from Baseten API) — The reasoning engine: goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results.
- **Muse Image 1.0** — Generates and edits images and diagrams for workflows that need them, as a tool, not as the agent. Generation is approval-gated and credit-aware.
- **Muse Voice Transcribe** — Speech-to-text that lets you speak to the agent in natural language instead of typing.
- **Llama 3.2** (via local Ollama) — Handles the front-end chat experience for lightweight conversational turns.
- **Clef 9B** (via Modal) — Handles compact routing and ranking decisions, including intent routing and workflow selection.
- **EmbeddingGemma 2** — Embedding model for knowledge retrieval.
- **SAM** — Segmentation model for video editing.
- **Fish Audio** — Text-to-speech provider.

### Supporting Stack

- **Local Ollama** — Serves Llama 3.2 for front-end chat.
- **Modal** — Runs the remote sandbox and Clef inference service.
- **Sandbox options** — Modal Sandbox, Docker, Bubblewrap, or SSH to a VM you operate.
- **Memory** — SQLite + FAISS (preferred) or Qdrant for vector stores, with EmbeddingGemma 2 for embeddings.
- **Speech output** — Fish Audio for TTS; Muse Voice Transcribe for ASR.
- **Optional integrations** — Tavily or SearXNG for web search; YouTube Data API, Gmail API, Slack API; Playwright MCP for browser automation; FFmpeg and Pillow for media processing. These require their own local configuration or credentials.

Aidon has no central hosted service: run the app and WebUI on your own computer or server. Data stays local unless you explicitly select Modal or another remote service.

---

## Source Layout

All code lives in `src/`, grouped by concern:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS / Qdrant memory stores, embeddings, application records
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, image, video
- `src/social/` — one-way social publishing (Threads, Instagram), YouTube search, metadata, transcripts
- `docker/` — Dockerfile, build ignore rules, and the opt-in desktop demo launcher
- `compose.yaml` — Docker Compose with standard, development, desktop, and clean-home profiles

Run it with `python -m src.system.main goal "..."` or `./launch.sh goal "..."`.