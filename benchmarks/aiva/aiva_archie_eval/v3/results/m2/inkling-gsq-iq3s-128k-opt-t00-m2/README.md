# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon takes a goal in plain language — in chat, on WhatsApp or Slack, or on the command line — and carries it from intent to a verified result. It plans the work as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria, executes in an isolated sandbox, verifies the work by code, pauses for human approval before anything goes live, and learns from successful runs so the next similar goal reuses and adapts the workflow instead of replanning from scratch.

It exists for people who want to accomplish complex tasks with AI but don't know how to write effective prompts or guide an agent through the necessary steps. Aidon lets the agent figure out the workflow itself, using as little time and tokens as possible, while keeping a human in the loop for every consequential decision.

## How it works

The goal-execution pipeline, from a goal to completion:

1. **Choose a mode.** Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec before planning; an attached spec sheet can also supply the requirements; Execute mode runs straight through.
2. **Research and recall.** Web search and YouTube, plus hybrid recall over past episodes and knowledge — facts are used only when a source excerpt contains them.
3. **Plan.** Steps, deliverables, and criteria are constructed as a DAG, not a loose list, so the agent knows what depends on what and what "done" means for each step.
4. **Sandbox.** The plan executes in Modal Sandbox, Docker, subprocess, or on a VM over SSH. Work runs in the sandbox first; verification is by code (with an optional model second opinion, off by default); only failed steps are repaired, at most 3 attempts.
5. **Approve (you).** One decision card before any live action. The approval card fails closed on timeout, and approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.
6. **Live.** Only what was approved executes live, then is verified, with rollback on failure.
7. **Learn.** The DAG and new skills are persisted, so the next similar goal reuses and adapts the workflow — reducing repeated planning work over time.

Every consequential action passes through human review and approval before it goes live, so the agent's autonomy never outruns its owner's consent. Nothing unproven goes live.

## Installation and setup

Aidon requires Python 3.12+ and Ubuntu 22.04 (with NVIDIA acceleration for the local model stack). It is built for the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

The `.env` file lives in the Aidon home (`$AIDON_HOME`), outside the repository. Keys remain in your local Aidon configuration.

## Usage

You give Aidon a goal in plain language, in chat, on WhatsApp or Slack, or on the command line. After that, Aidon runs the pipeline described above: it chooses a mode, researches and recalls, plans as a DAG, executes in a sandbox, verifies by code, asks you to approve, executes live, and learns.

```sh
python -m src.system.main goal "..."
./launch.sh goal "..."
```

The WebUI is the default surface (`./launch.sh`), with a conversational command-line chat available via `./launch.sh --cli`. Messaging surfaces (WhatsApp, Slack) work the same way — the same conversation can be had in chat, on WhatsApp or Slack, or on the command line, and approvals can be given by replying approve or reject on WhatsApp or Slack.

## Key features

- **Natural-language goal input with interview.** Goals are understood in plain language; Ask mode interviews the user to fill in missing details and produces a verified spec before planning. Plan mode is the default; an attached spec sheet can also provide the requirements.
- **DAG-based planning.** Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria — not loose lists. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work.
- **Sandboxed execution with code verification.** Work runs in Modal Sandbox, Docker, subprocess, or on a VM over SSH, is verified by code (with an optional model second opinion, off by default), and only failed steps are repaired (at most 3 attempts).
- **Human-in-the-loop approval.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. The approval card fails closed on timeout.
- **Tool and skill creation.** Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Memory and recall.** Hybrid recall over past episodes and knowledge, backed by SQLite + FAISS (with Qdrant as an optional backend and plain SQLite as a fallback), plus an entity graph, knowledge base, experience store, and redaction.
- **Research.** Web search (Tavily or SearXNG) and YouTube, plus hybrid recall over past episodes and knowledge — facts only when a source excerpt contains them.
- **Voice and images.** Speech-to-text via Muse Voice Transcribe lets users speak to the agent instead of typing; Muse Image 1.0 generates and edits images and diagrams for workflows that need them, through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware.
- **Social publishing.** One-way social publishing (Threads and Instagram), plus YouTube search, metadata, and transcripts.
- **Triggers, scheduler, and MCP.** Triggers and a scheduler drive scheduled work; a v1 API and MCP server expose Aidon to external clients.
- **Governor and budgets.** File-based caps (calls, tokens, learns) that fail closed, plus budgets and trace for every run.

## Models and supporting stack

- **Main agentic model:** Muse Spark Open (Baseten API) — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Front-end chat:** Llama 3.2, served through local Ollama, handles lightweight conversational turns.
- **Decision model:** Clef 9B (Modal) handles compact routing and ranking decisions, including intent routing and workflow selection.
- **Embedding model:** Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch, turns text and images into dense embedding vectors.
- **Speech output:** Fish Audio provides text-to-speech.
- **Segmentation:** SAM, via the Meta Model API Responses API, for video editing.
- **Sandbox and inference hosting:** Modal runs the configured remote sandbox and Clef inference service; Bubblewrap and Docker are supported for local execution; SSH can target a VM the owner already operates.

Aidon has no central Aidon-hosted service: run the app and WebUI on your own computer or server. Local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers.

## Layout

Code lives in `src/`, grouped, not flat:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, KB, experience, redaction
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts

`docker/` holds the Dockerfile, build ignore rules, and the opt-in desktop demo launcher; `compose.yaml` is the single Docker Compose file with standard, development, desktop, and clean-home profiles.

## Status

Aidon is experimental and under active development — it was built during this 10-day hackathon, and not all planned agentic capabilities are implemented yet. See the repository's docs (`docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`) for the full picture.