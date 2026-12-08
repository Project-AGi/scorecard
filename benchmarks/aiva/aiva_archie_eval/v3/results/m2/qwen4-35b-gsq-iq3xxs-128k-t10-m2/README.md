# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon takes a goal written in plain language and carries it through to completion: it works out what has to be done, builds the plan as a dependency graph, runs the work in an isolated sandbox, checks the results by code, asks a human to approve anything that goes live, and then keeps the workflow and any new skills so the next similar goal starts from what it already knows.

You talk to it in the web UI, on WhatsApp or Slack, or on the command line. Nothing has to be written as a prompt-engineering exercise: Aidon is meant to plan the workflow itself, using as little time and as few tokens as it can, while a human still decides the consequential actions.

Aidon is Apache-2.0 licensed, runs on Python 3.12+ (Ubuntu 22.04 is the documented environment), and exposes an experimental API surface. It has **no central Aidon-hosted service** — you run the app and the web UI on your own computer or server, and the local model, memory, and sandbox options keep their data there. If you choose Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data those features need to their providers. Model keys stay in your local Aidon configuration, outside the repository.

## Why it exists

Aidon was built for the Meta Global AI Developer Hackathon (the whole codebase was written between October 26 and November 4, 2026) to solve a simple problem: many people want AI to handle complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. The answer was to let AI work out the workflow itself, while keeping verification and human approval in the loop.

## How it works: the goal-execution pipeline

**Choosing a mode.** When a goal arrives, Aidon first decides how to handle it. Plan mode is the default. You can instead choose Ask mode, which runs a guided conversation that fills in missing details and turns your chat answers into a verified specification (a spec sheet Aidon can store and later reuse). Requirements can also come from an attached spec sheet, or the goal can be run straight through in Execute mode. Interviewing happens in chat rather than in cards, and a previous specification can be prefilled when a new goal is related to an old one.

**Research and recall.** Before planning, Aidon gathers ground truth instead of relying on model assertions. It can search the web and YouTube, and it performs hybrid recall over past episodes and stored knowledge. A fact is only used if a source excerpt actually contains it; fetched pages become sources attached to a research report, and a deeper research pass is available when the goal needs it.

**Planning.** The goal, the spec, the research, recalled experience, failure lessons, and any trusted skills are combined into a plan of steps with deliverables and acceptance criteria — structured as a directed acyclic graph rather than a loose list. The DAG records what each step depends on, so the agent knows what must happen before what else, and what "done" means for every step. Plans can be checked and re-planned, and a fast model tier can be used for lightweight phases to keep costs down.

**Sandbox execution and verification.** Work is executed in an isolated environment — a Modal Sandbox, Docker, a local subprocess, or a VM over SSH; bubblewrap provides isolation for local runs when it is available. The sandbox bounds a run by working directory, timeout, memory, process count, file size, and CPU seconds, with optional network access. Only the sandbox tools are executed directly by the loop, and every deliverable is verified by code that reads the produced files (text, PDF and Office content, ledger totals, currency and item criteria). An optional model second opinion on verification exists but is off by default. Nothing is re-done wholesale: only failed steps are repaired, with at most 3 attempts.

**Approval — the human decides.** Before any live action, Aidon presents one decision card and waits. The gate can carry a timeout policy and **fails closed** on timeout, so an unanswered approval means nothing goes live. You can also approve or reject by replying `approve` or `reject` on WhatsApp or Slack.

**Live execution.** Only what you approved is then executed for real. The live run is verified again and, if it fails, rolled back.

**Learning.** A successful run is persisted: the DAG is saved to Aidon's file-based DAG library and new skills are recorded. The next similar goal recalls the stored workflow and adapts it — generalising the saved steps, instantiating them for the new goal, and adjusting the tools and skills involved — instead of planning from scratch, which saves tokens and model calls. Eligible workflows can be inspected and edited, and an idle learn cycle can consolidate the skill library, subject to caps and a per-day learn limit.

Throughout a run, a governor enforces file-based caps on model calls, tokens, and learnings (following the same fail-closed rule), while budgets, elapsed-time tracking, and a trace record what was spent and what happened.

## Installation and setup

Prerequisites: Python 3.12+ on Ubuntu 22.04 (or an equivalent Linux machine), and one model endpoint configured in `.env`. Docker and Modal are optional: Docker is used for local containerised execution and for the desktop demo launcher, Modal provides the configured remote sandbox and the decision-model inference endpoint. Ollama serves the local front-end chat model. Optional integrations (web search providers, YouTube/Gmail/Slack APIs, Fish Audio, Playwright MCP, FFmpeg, Pillow) need their own credentials or local install when used.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from `$AIDON_HOME/.env`. The home directory holds your configuration plus Aidon's memory, deliverables, DAG library, and plugin/skill files, and is created on startup. `AIDON_MEMORY_BACKEND` lets you force a memory backend (`sqlite`, `sqlite-faiss`, or `qdrant`); by default an existing/configured Qdrant store is preserved, otherwise SQLite+FAISS is preferred, falling back to Qdrant and then plain SQLite. The `docker/` directory contains the Dockerfile and build ignore rules plus the opt-in desktop demo launcher, and `compose.yaml` is the single Docker Compose file with standard, development, desktop, and clean-home profiles.

## Usage

There are several equivalent ways to give Aidon a goal:

- **Web UI** — `./launch.sh` opens the interface at `http://127.0.0.1:8765/`, where you can chat, watch and control runs, and work with the DAG editor and settings pages.
- **Messaging** — the same conversation is available on WhatsApp or Slack; approvals are answered there by replying `approve` or `reject`.
- **Command line** — `./launch.sh --cli` gives a conversational chat, and `./launch.sh goal "Plan a dinner for two"` runs a goal directly. The equivalent module invocation is:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

There is also a v1 HTTP API and an MCP interface, plus triggers and a scheduler for goals that should not depend on you typing them in.

After the goal is submitted, Aidon picks its mode, researches and recalls what it already knows, plans the steps and criteria, runs them in the sandbox, verifies the deliverables by code, repairs only the steps that failed, and then asks for your approval before doing anything live. Once approved, it executes and verifies the live actions, rolls back on failure, and reports the run — including run stats and the trace — before storing the resulting workflow and skills.

## Key features

- **Natural language and interview as the input.** Goals in plain language, with an optional guided interview (Ask mode) that produces a verified spec, or an attached spec sheet as the source of requirements — so people without programming experience can drive the agent by talking to it.
- **Growing its own capabilities.** Aidon drafts tools and skills, tests them in the sandbox, scans them for unsafe patterns, and adopts them only on human approval. An adopted plugin is a directory with a manifest and module files whose tools become usable immediately in the current run and in every later goal. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **A human in the loop.** Every consequential action passes through a review-and-approval card before going live, with verification and rollback on failure; the approval gate fails closed on timeout.
- **Verifiable verification.** Deliverables are checked by code that reads real output files, with criteria derived from the goal (budget and currency totals, requested items, exact required content). Repairs target only failed steps, capped at 3 attempts.
- **DAG workflows.** Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Saved DAGs can be recalled, composed, adapted to similar goals, edited, and reviewed; execution supports parallelism and crash-resume checkpoints.
- **Sourced research.** Web and YouTube research with cached pages and allow-listed fetching, where facts are used only when a source excerpt contains them.
- **Hybrid memory and knowledge.** Episodic conversation memory, stored knowledge, an entity graph, and recalls that fuse dense vectors with keyword/sparse search. Google EmbeddingGemma 2 embeds text and images locally through Sentence Transformers and PyTorch, over SQLite, SQLite+FAISS, or Qdrant, with redaction and retention rules applied.
- **Sandboxed execution with resource limits.** Modal Sandbox, Docker, subprocess, or a remote VM over SSH, under bounded time, memory, processes, file size, and CPU seconds, with optional network access.
- **Budgets, governance, and traces.** Per-conversation caps on model calls, tokens, and learnings fail closed, and runs are timed, budgeted, and traced.
- **Speech, images, and media.** Muse Voice Transcribe handles speech-to-text so you can speak to the agent; Fish Audio provides speech output; Muse Image 1.0 generates and edits images only when a workflow needs one, with generation approval-gated and credit-aware; SAM provides segmentation for video editing, with FFmpeg and Pillow doing the processing.
- **Publication and integrations.** One-way social publishing to Threads and Instagram, YouTube search, metadata and transcripts, plus GitHub, Gmail, Playwright MCP browser automation, charts, Unity output, and an optional 3D avatar viewer.

## Models and services

Meta models power the agent: **Muse Spark Open** (via Baseten API) is the reasoning engine for goal understanding, interviewing, plan and DAG construction, recall and adaptation, repair, and verification; **Muse Image 1.0** produces workflow images as a tool; **Muse Voice Transcribe** handles speech-to-text; and **SAM** segments video. **Llama 3.2**, served locally through Ollama, handles the front-end conversational turns, keeping the more expensive agentic calls focused on planning and tool work. **Clef 9B** (served by Modal) makes compact routing and ranking decisions such as intent routing and workflow selection; model IDs are configurable. Supporting pieces include EmbeddingGemma 2 for embeddings, Fish Audio for text-to-speech, and Tavily or SearXNG for web search.

## Where the code lives

Everything is under `src/`, grouped rather than flat:

- `src/system/` — configuration, model clients and routing, runtime construction, and `main.py`, the entry point
- `src/agentic/` — the goal loop, planning, DAGs and adaptation, verification, research, budgets, traces, and the learn cycle
- `src/interface/` — Web UI, messaging (WhatsApp/Slack), v1 API, MCP, approvals, triggers, scheduler, and run control
- `src/capabilities/` — sandbox and execution, tools, plugins and skills, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video
- `src/memory/` — memory and knowledge stores, embeddings, entity graph, extraction, retention, and redaction
- `src/social/` — one-way social publishing plus YouTube search, metadata, and transcripts

A `FakeClient` model and the demo entry point let the agent run without a live endpoint, which is useful when exploring the pipeline.

## Status and further reading

Aidon is still under active development, and not all planned agentic capabilities are implemented yet — the roadmap explicitly separates what is built, what is demoed, and what is post-hackathon idea only (such as arbitrary 3D game-asset meshes, a dedicated live toolset, deterministic cross-file plan validation, and a biological simulation layer).

Detailed guides live in `docs/`: `FEATURES.md` (the four hackathon capabilities and workflow diagrams), `INSTALLATION.md`, `CONFIGURATION.md`, `USAGE.md`, `SECURITY.md` (trust boundaries), `ARCHITECTURE.md` (run order, components, storage), and `ROADMAP.md`. The project is also documented on DeepWiki.