# 🤖 Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Give Aidon a goal in plain language — in chat, on WhatsApp or Slack, or on the command line — and it plans, executes, verifies, and learns, with a human approval gate before anything goes live.

## What Aidon is

Aidon is an autonomous agent built for the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). Many people want to use AI for complex tasks but don't know how to write effective prompts or guide an agent through the steps. Aidon bridges that gap: you state a goal in natural language, and the agent figures out the workflow — plans it as a DAG, executes it in a sandbox, verifies the work by code, asks for approval before any live action, and persists what it learns so similar goals reuse and adapt earlier workflows.

## How it works

The goal-execution pipeline, from goal to completion:

1. **Choose a mode** — Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec; an attached spec sheet can also provide the requirements; Execute mode runs straight through.
2. **Research and recall** — web search and YouTube, plus hybrid recall over past episodes and knowledge (facts only when a source excerpt contains them).
3. **Plan** — steps, deliverables, and acceptance criteria, represented as a directed acyclic graph (DAG), not a loose list.
4. **Sandbox** — execute in Modal Sandbox, Docker, subprocess, or a VM over SSH; verify by code (with an optional model second opinion, off by default); repair only failed steps, at most 3 attempts.
5. **Approve** — one decision card before any live action, fail-closed on timeout.
6. **Live** — execute only what was approved, verify, rollback on failure.
7. **Learn** — persist the DAG and new skills, so the next similar goal reuses and adapts past workflows, saving tokens and calls.

## Installation and setup

Prerequisites: Python 3.12+, Ubuntu 22.04 (per the project badges), with a model endpoint/key and model name filled in `$AIDON_HOME/.env`. The project is experimental and under active development.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run it directly:

```sh
python -m src.system.main goal "..."
```

## Usage

- **WebUI**: `./launch.sh` serves the WebUI at http://127.0.0.1:8765/.
- **Command line**: `./launch.sh --cli` for conversational chat, or `./launch.sh goal "..."` for a one-shot goal.
- **Messaging**: goals can be given in chat on WhatsApp or Slack; approvals can also be given by replying approve or reject on WhatsApp or Slack.
- **Spec sheet**: in Ask mode the agent interviews you and produces a verified spec; an attached spec sheet can also provide the requirements.
- **Modes**: Plan (default), Ask (guided interview → verified spec), Execute (straight through).

## Key features

- **Natural-language goals** — goals in plain language, in chat, on WhatsApp/Slack, or on the command line; Ask mode interviews the user to fill in missing details.
- **DAG-based planning** — plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means.
- **Sandbox execution with verification** — work runs in an isolated workdir (Modal Sandbox, Docker, subprocess, or SSH VM), verified by code, with at most 3 repair attempts per failed step; an optional model second opinion is off by default.
- **Human-in-the-loop approval** — every consequential action passes one decision card before going live, fail-closed on timeout; work is never live until proven.
- **Tools/skills creation** — drafts, sandbox-tests, scans for unsafe patterns, and adopts tools and skills on human approval; skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Memory and recall** — hybrid recall over past episodes and knowledge (SQLite + FAISS, or Qdrant; EmbeddingGemma embeddings), with DAG adaptation to similar goals.
- **Workflow learning** — eligible successful workflows are saved and recalled/adapted to similar goals, reducing repeated planning work.

## Models and stack

- **Main agentic model**: Muse Spark Open (Baseten API) — goal understanding, interviewing, plan/DAG construction, recall/adaptation, repair, verification.
- **Optional image model**: Muse Image 1.0 — images/diagrams for workflows that need them, generation approval-gated and credit-aware.
- **Optional speech-to-text**: Muse Voice Transcribe — speak to the agent instead of typing.
- **Front-end chat**: local Ollama serving Llama 3.2 for lightweight conversational turns.
- **Decision model**: Clef 9B (Modal-served) for compact routing/ranking decisions.
- **Embedding model**: Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch, with SQLite+FAISS (or Qdrant) as the store.
- **Speech output**: Fish Audio (TTS).
- **Sandbox/inference hosting**: Modal; local execution also supports Bubblewrap and Docker, plus SSH to a VM.
- **Optional integrations**: Tavily/SearXNG (web search), YouTube Data API, Gmail API, Slack API, Playwright MCP, Three.js/three-vrm (optional 3D avatar), FFmpeg and Pillow.

Aidon has no central hosted service: run the app and WebUI on your own computer or server. Local model, memory, and sandbox options keep data on that machine; if you select Modal, the configured sandbox workdir is sent to Modal, and integrations such as Fish Audio, Gmail, or Slack send only the data needed for that feature.

## Repository layout

Code lives in `src/`, grouped by role: `src/system/` (config, model client, entry point), `src/memory/` (SQLite+FAISS/Qdrant stores, embeddings, entity graph, KB, experience, redaction), `src/agentic/` (goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research), `src/interface/` (WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), `src/capabilities/` (sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video), `src/social/` (Threads/Instagram publishing, YouTube search/metadata/transcripts). `docker/` holds the Dockerfile and launcher; `compose.yaml` holds the Docker Compose profiles.

See `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md` for more detail.