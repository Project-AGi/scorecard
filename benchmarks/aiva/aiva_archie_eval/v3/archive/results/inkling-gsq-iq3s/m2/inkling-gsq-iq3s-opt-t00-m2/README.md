# Aidon

**Autonomous AI agent for safe, verifiable goal execution.** You give Aidon one goal in plain language — in chat, on WhatsApp or Slack, or on the command line — and it plans, builds the capabilities it needs, executes in a sandbox, verifies its work, asks you to approve before anything goes live, and learns from the run so the next similar goal is cheaper.

Aidon was built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It is experimental and under active development.

## Overview

Many people want to use AI to accomplish complex tasks but don't know how to write effective prompts or guide an AI through the necessary steps. Aidon bridges that gap: the user expresses a goal in natural language, and the agent figures out the workflow itself — planning, building tools and skills, validating its work, and keeping a human in the loop for every consequential action.

Aidon is not a single-purpose chatbot. It is a goal-execution pipeline with:

- A planner that turns a goal into a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria.
- A sandboxed executor that runs steps in isolation (Modal Sandbox, Docker, subprocess, or a VM over SSH).
- A verifier that checks deliverables by code, not by assertion.
- An approval gate that fails closed on timeout — nothing unproven goes live.
- A memory system (SQLite + FAISS, or Qdrant) that recalls past episodes and knowledge.
- A tool/skill creation system that drafts, sandbox-tests, scans, and adopts new capabilities on human approval.
- A workflow library that saves successful DAGs and adapts them to similar goals.

## How it works

The goal-execution pipeline, from a user's goal to completion:

1. **Choose a mode.** Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec before planning. An attached spec sheet can also provide the requirements. Execute mode runs straight through.
2. **Research and recall.** Aidon does web search and YouTube research, plus hybrid recall over past episodes and knowledge — facts only if a source excerpt contains them.
3. **Plan.** Aidon constructs steps, deliverables, and acceptance criteria as a DAG, not a loose list — so it knows what depends on what and what "done" means for each step.
4. **Sandbox.** Steps execute in an isolated workdir (Modal Sandbox, Docker, subprocess, or a VM over SSH). Work runs in the sandbox first, is verified by code (with an optional model second opinion, off by default), and only failed steps are repaired — at most 3 attempts.
5. **Approve (you).** One decision card before any live action. The approval card fails closed on timeout. Approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.
6. **Live.** Only what was approved executes live, then is verified, with rollback on failure.
7. **Learn.** The DAG and new skills are persisted, so the next similar goal reuses and adapts the saved workflow — reducing repeated planning work over time.

## Installation and setup

Requirements: Python 3.12+, Ubuntu 22.04 (per the project badges), and an NVIDIA-accelerated environment for the local models. Aidon supports Modal Sandbox, Docker, Bubblewrap, and SSH for execution.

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

The Aidon home (configuration, memory, workdir, library) is created by the setup/launch flow; keys live in your local Aidon configuration, outside this repository.

## Usage

Aidon can be talked to in several ways:

- **WebUI** — `./launch.sh` serves the web interface at `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for conversational chat, or `./launch.sh goal "..."` / `python -m src.system.main goal "..."` to hand it a goal directly.
- **Messaging** — WhatsApp or Slack, where the same conversation works and approvals can be given by replying "approve" or "reject".

After you give Aidon a goal, it chooses a mode (Plan by default; Ask for a guided interview that produces a verified spec; Execute to run straight through), researches and recalls, plans as a DAG, executes in the sandbox, verifies, asks you to approve, then runs live and learns.

## Key features

- **Natural-language goals and interview.** Plain-language goals, with an optional guided interview (Ask mode) that produces a verified spec before planning — so people without programming or AI experience can drive the agent by talking to it.
- **Tool and skill creation.** Aidon drafts, sandbox-tests, scans for unsafe patterns, and adopts tools and skills that plug into its agentic workflows — including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files; it is adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Human-in-the-loop approval.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts). The approval card fails closed on timeout.
- **DAG workflows.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.
- **Memory and recall.** SQLite + FAISS (preferred) or Qdrant stores memory points and metadata; EmbeddingGemma 2 turns text and images into dense embedding vectors. Hybrid recall over past episodes and knowledge, with facts only when a source excerpt contains them.
- **Research.** Web search and YouTube research, plus hybrid recall over past episodes and knowledge.
- **Sandboxed execution.** Modal Sandbox, Docker, subprocess, or a VM over SSH, with code-based verification and optional model second opinion (off by default).
- **Budgets, trace, and run control.** Governors and budgets cap calls/tokens/learns; a trace records the run; run control manages the pipeline.
- **Messaging and surfaces.** WhatsApp, Slack, WebUI, CLI, v1 API, MCP, triggers, and a scheduler.

## Models and stack

- **Main agentic model:** Muse Spark Open (from Baseten API) — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Images (optional):** Muse Image 1.0 — generates and edits images and diagrams, approval-gated and credit-aware.
- **Speech-to-text:** Muse Voice Transcribe — lets users speak to the agent instead of typing.
- **Segmentation (video editing):** SAM, via the Meta Model API Responses API.
- **Front-end chat:** local Ollama serving Llama 3.2 handles lightweight conversational turns.
- **Decision model:** Clef 9B (Modal-served) handles compact routing and ranking decisions.
- **Embeddings:** Google EmbeddingGemma 2 (`google/embeddinggemma-2`), loaded locally through Sentence Transformers and PyTorch.
- **Speech output:** Fish Audio (text-to-speech).
- **Sandbox/inference hosting:** Modal runs the configured remote sandbox and Clef inference service; local execution supports Bubblewrap and Docker, and SSH can target a VM the owner already operates.
- **Optional integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation; Three.js and three-vrm for the optional 3D avatar viewer; FFmpeg and Pillow for video and image processing.

Aidon has no central Aidon-hosted service: run the app and WebUI on your own computer or server. Local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers.

## Layout

Code lives in `src/`, grouped by concern:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, KB, experience, redaction
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing (Threads and Instagram), plus YouTube search, metadata, and transcripts

`docker/` holds the Dockerfile, build ignore rules, and the opt-in desktop demo launcher; `compose.yaml` is the single Docker Compose file with standard, development, desktop, and clean-home profiles.

## Status

Aidon is experimental and under active development. Not all planned agentic capabilities are implemented yet. The demo uses Meta's Model API at runtime for Muse Spark reasoning and optional Muse Image and transcription, alongside the supporting services listed above.