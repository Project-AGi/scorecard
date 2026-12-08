# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an autonomous agent built for the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). You give it one goal in plain language — in chat, on WhatsApp or Slack, or on the command line — and it plans, executes, verifies, and learns. It is still under active development.

## What it does

- **Human natural language and interview as source input** — goals in plain language; an interview mode fills in missing details so people without programming or AI experience can drive the agent. Plan mode is the default; Ask mode produces a verified spec before planning; an attached spec sheet can also provide requirements; Execute mode runs straight through.
- **Grows its own capabilities** — drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows. A tool plugin is a directory with a manifest and module files: tested in the sandbox first, scanned for unsafe patterns, adopted only on human approval, then usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts.
- **Keeps a human in the loop** — every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts). The approval card fails closed on timeout; approvals can also be given by replying approve or reject on WhatsApp or Slack.
- **DAG graph generation of workflows** — plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

## How it works

1. **Choose a mode** — Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec; an attached spec sheet can also provide the requirements; Execute mode runs straight through.
2. **Research and recall** — web search and YouTube, plus hybrid recall over past episodes and knowledge; facts only if a source excerpt contains them.
3. **Plan** — steps, deliverables, and criteria, as a DAG, not a loose list.
4. **Sandbox** — execute in Modal Sandbox, Docker, subprocess, or on a VM over SSH; verify by code (with an optional model second opinion, off by default); repair only failed steps, at most 3 attempts.
5. **Approve (you)** — one decision card before any live action, fail-closed on timeout.
6. **Live** — execute only what was approved, verify, rollback on failure.
7. **Learn** — persist the DAG and new skills, so the next similar goal reuses and adapts, saving tokens and calls.

## Installation and setup

Prerequisites: Python 3.12+, Ubuntu 22.04 (per the project badges), and an NVIDIA-accelerated environment for the configured models.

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

Give Aidon a goal in plain language, in chat, on WhatsApp or Slack, or on the command line. After that, Aidon chooses a mode, researches and recalls, plans as a DAG, executes in a sandbox, asks for approval, runs live, and learns.

## Key features

- **Goal-driven planning** — plans are DAGs of steps with dependencies, deliverables, and acceptance criteria.
- **Sandboxed execution** — Modal Sandbox, Docker, subprocess, or SSH VM backends; verification by code; at most 3 repair attempts per failed step.
- **Human approval gate** — one decision card before any live action; fails closed on timeout; approvals via WhatsApp/Slack replies.
- **Memory and recall** — SQLite + FAISS (or Qdrant) memory stores with EmbeddingGemma 2 embeddings; hybrid recall over past episodes and knowledge.
- **Tool and skill creation** — plugins drafted, sandbox-tested, scanned, and adopted on human approval; skills follow a candidate → validated → trusted lifecycle.
- **Workflow reuse** — successful DAGs are saved and recalled/adapted to similar goals.
- **Research** — web search and YouTube, with facts only from source excerpts.
- **Optional image and speech** — Muse Image 1.0 for images/diagrams (approval-gated, credit-aware); Muse Voice Transcribe for speech-to-text.

## Models and supporting stack

- **Main agentic model:** Muse Spark Open (Baseten API) — goal understanding, interviewing, plan and DAG construction, recall/adapt, repair, verification. Lightweight phases can use a fast model tier.
- **Front-end chat:** local Ollama serving Llama 3.2 for lightweight conversational turns.
- **Decision model:** Clef 9B (Modal) for compact routing and ranking decisions.
- **Embedding model:** Google EmbeddingGemma 2 (`google/embeddinggemma-2`), loaded locally via Sentence Transformers and PyTorch.
- **Speech output:** Fish Audio (TTS).
- **Segmentation:** SAM, via the Meta Model API Responses API.
- **Sandbox and inference hosting:** Modal; local execution also supports Bubblewrap and Docker; SSH can target a VM the owner operates.
- **Optional integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, Slack API; Playwright MCP for browser automation; Three.js and three-vrm for the optional 3D avatar viewer; FFmpeg and Pillow for video/image processing.

## Layout

Code lives in `src/`, grouped, not flat:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, KB, experience, redaction
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts

`docker/` holds the Dockerfile, build ignore rules, and the opt-in desktop demo launcher; `compose.yaml` is the single Docker Compose file with standard, development, desktop, and clean-home profiles.

## Notes

Aidon has no central Aidon-hosted service: run the app and WebUI on your own computer or server. Local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers. Keys remain in your local Aidon configuration, outside this repository.

Aidon is still under active development — it was built during this 10-day hackathon, and not all planned agentic capabilities are implemented yet.