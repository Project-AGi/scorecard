# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an experimental, hackathon-built agent that takes a single goal in plain language and works toward it: it chooses a mode, researches and recalls, plans as a DAG, executes in a sandbox, asks you to approve before anything live happens, executes only what was approved, and learns from the run so the next similar goal reuses and adapts the workflow.

## Overview

Many people want to use AI to accomplish complex tasks but don't know how to write effective prompts or guide an agent through the steps. Aidon bridges that gap: you express a goal in natural language — in chat, on WhatsApp or Slack, or on the command line — and the agent figures out the workflow, builds the capabilities it needs, and validates its work.

The project showcases four capabilities:

- **Human natural language and interview as source input** — goals are understood in plain language, and the agent can interview the user to fill in missing details. Plan mode is the default; Ask mode runs a guided interview that produces a verified spec before planning. The same conversation works in chat, on WhatsApp or Slack, or on the command line.
- **Grows its own capabilities with tools/skills creation** — drafting, sandbox-testing, and adopting tools and skills that plug into its agentic workflows, including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Keeps a human in the loop for decision** — every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the approval card itself fails closed on timeout, and approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.
- **DAG graph generation of workflows after successful runs** — plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

## How it works

The goal-execution pipeline, from the user's goal to completion:

1. **Choose a mode.** Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec; an attached spec sheet can also provide the requirements; Execute mode runs straight through.
2. **Research and recall.** Web search and YouTube, plus hybrid recall over past episodes and knowledge — facts are used only if a source excerpt contains them.
3. **Plan.** Steps, deliverables, and criteria are constructed as a DAG, not a loose list.
4. **Sandbox.** Execute in Modal Sandbox, Docker, subprocess, or on a VM over SSH. Verify by code (with an optional model second opinion, off by default). Only failed steps are repaired, at most 3 attempts.
5. **Approve (you).** One decision card before any live action, fail-closed on timeout.
6. **Live.** Execute only what was approved, verify, and roll back on failure.
7. **Learn.** Persist the DAG and new skills, so the next similar goal reuses and adapts, saving tokens and calls.

## Installation and setup

Aidon requires Python 3.12+ and runs on Ubuntu 22.04 with NVIDIA-accelerated hardware in the demo setup. It is experimental and under active development.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
```

The `.env` in the Aidon home holds the endpoint, key, and model name. The repository also ships a Dockerfile, build ignore rules, and an opt-in desktop demo launcher under `docker/`, plus a single `compose.yaml` with standard, development, desktop, and clean-home profiles.

## Usage

```sh
./launch.sh goal "Plan a dinner for two"
./launch.sh --cli      # conversational command-line chat
```

You can also run the CLI directly:

```sh
python -m src.system.main goal "..."
```

The same conversation works in chat, on WhatsApp or Slack, or on the command line. After you give a goal, Aidon chooses a mode, researches and recalls, plans as a DAG, executes in the sandbox, and stops at an approval card before any live action. Approvals can be given by replying "approve" or "reject" on WhatsApp or Slack.

## Key features

- **Natural-language goals and interview mode** — plain-language goals, with a guided interview that produces a verified spec before planning; Plan mode is the default, Execute mode runs straight through.
- **DAG-based planning** — plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria.
- **Sandbox execution with verification** — Modal Sandbox, Docker, subprocess, or VM over SSH; code-based verification (optional model second opinion, off by default); repair of only failed steps, at most 3 attempts.
- **Human-in-the-loop approval** — one decision card before any live action, fail-closed on timeout, with rollback on failure.
- **Tool and skill creation** — drafting, sandbox-testing, scanning for unsafe patterns, and adoption only on human approval; skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Memory and recall** — SQLite + FAISS (with Qdrant fallback), EmbeddingGemma 2 embeddings, hybrid recall over past episodes and knowledge.
- **Workflow recall and adaptation** — successful workflows are saved as DAGs and recalled and adapted to similar goals.
- **Budgets and governor** — file-based caps, fail-closed.
- **Messaging and interfaces** — WebUI, WhatsApp, Slack, v1 API, MCP, triggers, scheduler, run control.
- **Voice and images** — Muse Voice Transcribe for speech-to-text; Muse Image 1.0 for image generation/editing, approval-gated and credit-aware; Fish Audio for text-to-speech.
- **Research** — web search (Tavily or SearXNG) and YouTube, with facts only from source excerpts.

## Models and supporting stack

- **Main agentic model:** Muse Spark Open, from Baseten API — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Speech:** Muse Voice Transcribe (speech-to-text only).
- **Images:** Muse Image 1.0, as a tool, not as the agent.
- **Segmentation:** SAM, via the Meta Model API Responses API.
- **Front-end chat:** local Ollama serving Llama 3.2 for lightweight conversational turns.
- **Decision model:** Clef 9B (Modal) for compact routing and ranking decisions.
- **Embedding model:** Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch.
- **Speech output:** Fish Audio (text-to-speech).
- **Sandbox and inference hosting:** Modal runs the configured remote sandbox and Clef inference service; local execution also supports Bubblewrap and Docker, and an SSH connection can target a VM the owner already operates.

## Layout

Code lives in `src/`, grouped, not flat:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, KB, experience, redaction
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts

`src/` itself has no modules at the top level, only `__init__.py` and the groups.

## Guides

- [Features](docs/FEATURES.md) — the four hackathon capabilities and Mermaid workflow diagrams.
- [Installation](docs/INSTALLATION.md) — prerequisites, setup, and launch.
- [Configuration](docs/CONFIGURATION.md) — models, `.env`, and the Aidon home.
- [Usage](docs/USAGE.md) — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- [Security notes](docs/SECURITY.md) — trust boundaries and safe operation.
- [Architecture](docs/ARCHITECTURE.md) — run order, components, storage, and security boundaries.
- [Roadmap](docs/ROADMAP.md) — what is built, what is not built yet, and what is post-hackathon.

## Caveats

Aidon is experimental and under active development — it was built during the Meta Global AI Developer Hackathon (October 26–November 4, 2026), and not all planned agentic capabilities are implemented yet. The demo uses Meta's Model API at runtime for Muse Spark reasoning and optional Muse Image and transcription, alongside the supporting services listed above. Aidon has no central Aidon-hosted service: run the app and WebUI on your own computer or server. Local model, memory, and sandbox options keep their data on that machine; if you select Modal, the configured sandbox workdir is sent to Modal for remote execution, and integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers. Keys remain in your local Aidon configuration, outside this repository.