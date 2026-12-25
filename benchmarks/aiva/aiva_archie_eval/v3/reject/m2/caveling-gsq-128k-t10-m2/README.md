# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an autonomous agent you give one goal — in plain language — and it plans, executes, verifies, and approves work for you. It is built for the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), and is still experimental.

## What it does

- **Human natural language + interview as source input** — goals in plain language, in chat, on WhatsApp or Slack, or on the command line. Plan mode is the default; Ask mode runs a guided interview that produces a verified spec before planning, an attached spec sheet can also provide requirements, and Execute mode runs straight through.
- **Grows its own capabilities** — drafts, sandbox-tests, and adopts tools and skills plugging into the agentic workflow. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox, scanned for unsafe patterns, and adopted only on human approval. Skills follow candidate → validated → trusted; only trusted skills enter plan prompts.
- **Human in the loop** — every consequential action passes through human approval before going live, with verification and rollback on failure. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts). The approval card fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack.
- **DAG workflows** — plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful runs are saved as DAGs, recallable and adaptable to similar goals, reducing repeated planning work.

## How it works

1. **Choose a mode** — Plan mode is default; Ask mode interviews the user into a verified spec; an attached spec sheet can also supply the requirements; otherwise run straight through.
2. **Research and recall** — web search and YouTube, plus hybrid recall over past episodes and knowledge (facts used only if a source excerpt contains them).
3. **Plan** — steps, deliverables, and criteria as a DAG, not a loose list.
4. **Sandbox** — execute in Modal Sandbox, Docker, subprocess, or on a VM over SSH; verify by code (optional model second opinion, off by default); repair only failed steps, at most 3 attempts.
5. **Approve (you)** — one decision card before any live action, fail-closed on timeout.
6. **Live** — execute only what was approved, verify, rollback on failure.
7. **Learn** — persist the DAG and new skills so a similar later goal reuses and adapts, saving tokens and calls.

## Installation and setup

Prerequisites: Python 3.12+ and an Ubuntu 22.04-class environment. The main agentic model is Muse Spark Open (via Baseten); Llama 3.2 is served locally via Ollama for front-end chat; supporting models (Muse Image, Muse Voice Transcribe, SAM, EmbeddingGemma 2) and optional services (Modal, Fish Audio, Tavily/SearXNG, Supabase-style Qdrant or SQLite+FAISS memory) are configured via `.env`.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run directly:

```sh
python -m src.system.main goal "..."
```

## Usage

Give Aidon a goal in plain language — in chat, on WhatsApp or Slack, or on the command line. Plan mode is the default; Ask mode (a guided interview producing a verified spec) can be chosen, or an attached spec sheet can supply requirements. After the goal, Aidon researches and recalls, plans, executes in the sandbox, asks for approval, runs live, and learns.

Approvals can be given on chat or via approve/reject replies on WhatsApp or Slack. The WebUI, messaging surfaces, and CLI are all entrances to the same goal loop; the same conversation works across chat, WhatsApp, Slack, and the command line.

## Key features

- **Mode selection** — Plan (default), Ask (interview → verified spec), spec-sheet input, Execute.
- **Research and hybrid recall** — web search, YouTube, and past-episode/knowledge recall with source-excerpt grounding.
- **DAG planning** — dependencies, deliverables, acceptance criteria; plans validated, repaired, and executed per node, with crash-resume checkpoints.
- **Sandbox execution** — Modal, Docker, subprocess, or SSH VM; code verification; model second opinion optional; at most 3 repair attempts.
- **Human approval** — one fail-closed decision card per consequential action; approval via chat, WhatsApp, or Slack.
- **Tool/skill creation** — draft, test, scan, adopt on human approval; trusted skills enter plan prompts; skills follow candidate → validated → trusted lifecycle.
- **Memory** — SQLite + FAISS preferred (with Qdrant fallback, or plain SQLite), hybrid dense/sparse recall, retention decay; EmbeddingGemma 2 embeddings; `AIDON_MEMORY_BACKEND` forces a backend.
- **DAG learning** — successful runs saved; recalled and adapted to similar goals.
- **Optional models** — Muse Spark Open (agentic), Muse Image 1.0 (images/diagrams, approval-gated), Muse Voice Transcribe (speech-to-text), SAM (video segmentation), Llama 3.2 (front-end chat), Clef 9B (compact routing/decisions, via Modal).
- **Integrations** — Tavily or SearXNG web search, YouTube Data API, Gmail, Slack, Playwright MCP, Fish Audio TTS, FFmpeg/Pillow, Three.js.

## Layout

- `src/system/` — config, model client, `main.py` entry point
- `src/memory/` — SQLite+FAISS and Qdrant stores, EmbeddingGemma embeddings, kb/experience, redaction
- `src/agentic/` — goal loop, DAG, adapt, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools/plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way publishing (Threads/Instagram), YouTube search/metadata/transcripts

Run with `python -m src.system.main goal "..."` or `./launch.sh goal "..."`. The codebase is under active development; it was built during the October 26 – November 4, 2026 hackathon, and not all planned capabilities are implemented yet.