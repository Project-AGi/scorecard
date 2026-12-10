# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an experimental agent you talk to in plain language. You give it one goal — "plan a dinner for two", "make a chart of these numbers", "edit this video" — and Aidon works out the steps itself, runs them in a sandbox, checks its own work with code, asks you before anything goes live, and remembers what it did so the next similar goal is cheaper and faster.

It exists because most people who want AI to do complex things for them don't know how to write effective prompts or how to walk an AI through the necessary steps. Aidon's answer is to let the AI figure out the workflow for the user's goal, using as little time and as few tokens as it can, while keeping a human in the loop for every consequential decision.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development: not all planned agentic capabilities are implemented yet.

---

## How it works: the goal-execution pipeline

A single goal moves through a fixed sequence of stages. Each stage either produces something the next stage needs, or stops the run.

### 1. Choose a mode

Aidon supports several ways of taking in a goal:

- **Plan mode (default).** You state the goal and Aidon plans and executes it.
- **Ask mode.** A guided interview in chat. Aidon asks questions, fills in missing details, and turns your answers into a **verified spec** before any planning happens. The interview can prefill from a previous, related goal so you don't repeat yourself.
- **Attached spec sheet.** You can supply a spec sheet instead of being interviewed; its requirements are parsed and used directly.
- **Execute mode.** Runs straight through, with no interview step.

The spec is a structured object that can be verified before use, and it can be rendered as a Markdown sheet you can read and edit.

### 2. Research and recall

Before planning, Aidon gathers context from two directions:

- **Research.** Web search and YouTube, with facts accepted only when a source excerpt actually contains them — not model assertions. Sources are kept as structured records, and a research report is produced for the planner.
- **Recall.** Hybrid retrieval over past episodes and stored knowledge, using dense embeddings plus keyword/sparse matching. Recalled material is used as context, not as trusted fact.

### 3. Plan — as a DAG, not a loose list

The agentic model builds a plan of **steps**, each with a **deliverable** and **acceptance criteria**, arranged as a **directed acyclic graph** with explicit dependencies. The graph knows what depends on what, what order steps can run in (topological order, computed levels), and what "done" means for each step. The plan can be re-planned when research or failures change the picture, and it can be composed from more than one graph when a goal needs joining.

### 4. Sandbox execution and verification

Steps run in an isolated environment: **Modal Sandbox, Docker, a local subprocess, or a VM over SSH**. The sandbox applies resource limits (memory, processes, file size, CPU seconds) and can be told whether network access is allowed.

Results are then **verified by code**, not by assertion: deliverables are read back from the workdir, text is extracted from PDFs, office documents and binary files, and each acceptance criterion is checked. Budget, shopping-item, and exact-content criteria are checked against the actual files. An optional model second opinion exists but is **off by default**.

Only **failed steps are repaired**, and repair is capped at **3 attempts**.

### 5. Approval — you decide

Before any live action, Aidon presents **one decision card** and waits. The approval gate **fails closed on a timeout**: no answer means no live action. You can also approve or reject by replying `approve` or `reject` on WhatsApp or Slack.

### 6. Live execution

Only the approved actions run. Aidon executes them, verifies the outcome, and **rolls back on failure**. Nothing unproven goes live: work is sandboxed first, verified by code, and repaired only where it failed.

### 7. Learn

After a successful run, the DAG and any new skills are persisted. The next similar goal can **recall and adapt** the saved workflow instead of re-planning from scratch — saving tokens and model calls. Adaptation generalizes the saved nodes and re-instantiates them for the new goal rather than replaying it blindly.

Throughout the run, a **governor** enforces file-based caps on model calls, tokens, and learns, and fails closed. Execution checkpoints let a run resume after a crash, and a trace records what happened.

---

## Installation and setup

**What you need**

- Python 3.12+ (Ubuntu 22.04 is the reference environment; NVIDIA acceleration is supported)
- An API endpoint, key, and model name for your agentic model
- Optional: Docker, Modal, Ollama, and the individual integrations you want to use

**Getting started**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from a `.env` file inside the Aidon home directory (`$AIDON_HOME`). Keys stay in your local Aidon configuration, outside this repository.

There is no central Aidon-hosted service: you run the app and the WebUI on your own computer or server. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to their providers.

A `docker/` directory and a single `compose.yaml` are included, with standard, development, desktop, and clean-home profiles.

---

## Usage

**Ways to talk to Aidon**

- **WebUI** — start it with `./launch.sh` and open `http://127.0.0.1:8765/`
- **Command line** — `./launch.sh --cli` for conversational chat, or pass a goal directly
- **WhatsApp and Slack** — the same conversation, including approvals by reply
- **v1 API and MCP** — programmatic surfaces for driving Aidon

**Giving it a goal**

```sh
./launch.sh goal "Plan a dinner for two"
# or, equivalently:
python -m src.system.main goal "Plan a dinner for two"
```

**What happens after that**

Aidon selects a mode, researches and recalls relevant context, builds a DAG plan with deliverables and acceptance criteria, executes it in the sandbox, verifies the results by code, repairs only the failed steps (up to 3 attempts), and then presents a single approval card before anything live. Once you approve, it executes the approved actions, verifies them, and rolls back on failure. Finally it persists the DAG and any new skills so the next similar goal can reuse and adapt them.

You can also attach a spec sheet to supply requirements up front, or use Ask mode to be interviewed into a verified spec before planning.

---

## Key features

- **Natural language and interview as input.** Goals are expressed in plain language; Ask mode runs a guided interview that produces a verified spec, so people without programming or AI experience can drive an autonomous agent by talking to it.
- **Grows its own capabilities.** Aidon can draft tools and skills, test them in the sandbox, and adopt them. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval — after which its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Human in the loop.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. The approval card fails closed on timeout.
- **DAG workflows.** Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.
- **Verification by code.** Deliverables are read back and checked against criteria; an optional model verifier can be enabled but is off by default.
- **Sandboxed execution.** Modal Sandbox, Docker, local subprocess, or a VM over SSH, with resource limits and an explicit isolation requirement.
- **Memory and retrieval.** SQLite with optional FAISS indexes, or Qdrant, with automatic backend selection and `AIDON_MEMORY_BACKEND` to force one. Embeddings come from Google EmbeddingGemma 2, loaded locally. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled.
- **Budgets and governance.** File-based caps on calls, tokens, and learns, failing closed, plus an idle self-improvement cycle over the skill library.
- **Capability surface.** Search, voice (speech-to-text and text-to-speech), image generation and editing, charts, documents and office output, video processing with SAM segmentation, GitHub and email tools, browser automation via Playwright MCP, Unity, webcam/live, and one-way social publishing to Threads and Instagram plus YouTube search, metadata, and transcripts.

---

## Models and supporting services

**Meta models**

- **Muse Spark Open** (Baseten API) — the reasoning engine: goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down.
- **Muse Image 1.0** — generates and edits images and diagrams for workflows that need them, through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware.
- **Muse Voice Transcribe** — speech-to-text, so you can speak to the agent instead of typing.
- **SAM** — segmentation, for video editing.

**Non-Meta components**

- **Front-end chat:** local Ollama serving Llama 3.2 handles lightweight conversational turns, keeping the more expensive agentic calls focused on planning and tool work. Ollama's native chat API is supported and the model choice is configurable.
- **Decision model:** Clef 9B handles compact routing and ranking decisions, including intent routing and workflow selection. The model ID is configurable; Modal serves the Clef inference endpoint.
- **Speech output:** Fish Audio provides text-to-speech.
- **Execution and hosting:** Modal runs the configured remote sandbox and the Clef inference service. Bubblewrap and Docker are supported for local execution, and an SSH connection can target a VM you already operate.
- **Optional integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API; Playwright MCP for browser automation; Three.js and three-vrm for the optional 3D avatar viewer; FFmpeg and Pillow for video and image processing. Each requires its own local configuration or credentials when used.

---

## Project layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant stores, embeddings, application records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing (Threads, Instagram) plus YouTube search, metadata, and transcripts

Developers can run the agent directly with `python -m src.system.main goal "..."`. The model client exposes one interface with HTTP and native (Ollama) implementations behind it, plus a stub client used by the CLI entry point.

---

## Status and further reading

Aidon is experimental. It was built during a 10-day hackathon, and components continue to be tested as features are added and deployed. Post-hackathon directions — including procedural 3D game-asset generation, a dedicated live toolset, a stronger sandbox backend, deterministic plan validation, and a biological simulation layer — are ideas only and are not implemented in this repository.

For more detail, see the guides in `docs/`:

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon