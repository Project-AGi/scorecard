# Aidon

**Aidon** is an autonomous AI agent for safe, verifiable goal execution. You give it one goal in plain language — in the web UI, on WhatsApp or Slack, or on the command line — and it works out the rest: it researches, plans, runs the work in a sandbox, checks the results with code, asks you for approval before anything goes live, and remembers what it did so the next similar goal is cheaper.

It exists to close a simple gap. Many people want to use AI to accomplish complex tasks but don't know how to write effective prompts or how to guide an AI through the necessary steps. Aidon lets you state the goal and lets the agent figure out the workflow, while trying to spend as little time and as few tokens as possible.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It is licensed Apache-2.0 and is explicitly **experimental**: not all planned agentic capabilities are implemented yet, and components are still being tested as features are added.

---

## How it works

### The pieces

Aidon is a single Python application that you run on your own machine or server. There is no central Aidon-hosted service.

- **Model layer** (`src/system/model_client.py`) — one `ModelClient` interface with several implementations: an HTTP client for OpenAI-style endpoints, a native client for Ollama's chat API, a Meta Model API client, and a `FakeClient` for testing. The agentic reasoning model is Muse Spark Open served from Baseten; a local Ollama serving Llama 3.2 handles lightweight conversational turns; Clef 9B (served on Modal) handles compact routing and ranking decisions such as intent routing and workflow selection.
- **Configuration** (`src/system/config.py`) — a `Config` object loaded from the environment and a `.env` file under the Aidon home directory (`$AIDON_HOME`).
- **Runtime wiring** (`src/system/runtime.py`) — builds the memory, governor, sandbox, approval gate, and researcher used by a run, and is shared by the CLI and service startup.
- **Goal loop** (`src/agentic/loop.py`) — the `GoalRunner`, which composes planning, execution, verification, approval, and learning.
- **Memory** (`src/memory/`) — SQLite plus optional FAISS, or Qdrant, with EmbeddingGemma 2 embeddings loaded locally through Sentence Transformers and PyTorch.
- **Capabilities** (`src/capabilities/`) — sandbox and execution backends, tools, plugins and skills, search, voice, image generation, and integrations.
- **Interfaces** (`src/interface/`) — WebUI, messaging (WhatsApp, Slack), a v1 API, MCP, triggers, scheduler, and the approval gate.

### The goal-execution pipeline

**1. Choose a mode.** Plan mode is the default. Ask mode runs a guided interview that turns your chat answers into a verified spec. An attached spec sheet can supply the requirements directly, and Execute mode runs straight through without planning ceremony.

**2. Research and recall.** Aidon can search the web and YouTube, and it does hybrid recall over past episodes and stored knowledge. Facts are only accepted when a source excerpt actually contains them — not from model assertion alone.

**3. Plan.** The agent produces steps, deliverables, and acceptance criteria, structured as a directed acyclic graph rather than a loose list, so it knows what depends on what and what "done" means for each step.

**4. Sandbox.** Work executes in a sandbox — Modal Sandbox, Docker, a local subprocess, or a VM over SSH — with resource limits. Results are verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, and at most 3 attempts are made.

**5. Approve (you).** Before any live action, you get one decision card. It fails closed on timeout: no answer means no live action.

**6. Live.** Only the approved actions execute. The results are verified again, and the run rolls back on failure.

**7. Learn.** The DAG and any new skills are persisted, so the next similar goal can be recalled and adapted instead of re-planned from scratch, saving tokens and calls.

---

## Installation and setup

**What you need**

- Python 3.12+ (the project is documented against Ubuntu 22.04).
- An API endpoint, key, and model name for your agentic model (Muse Spark Open via Baseten in the demo setup).
- Optional, depending on what you want to use:
  - Ollama serving Llama 3.2 for local conversational turns.
  - Modal for the remote sandbox and the Clef inference endpoint.
  - Docker for local sandboxed execution.
  - Meta Model API for Muse Image 1.0 and Muse Voice Transcribe; SAM for segmentation in video editing.
  - Fish Audio for text-to-speech.
  - Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for those features; Playwright MCP for browser automation.
  - FFmpeg and Pillow for video and image processing.

**Getting started**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

The same run is available directly through Python:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

The repository also ships a `docker/` directory with a Dockerfile and an opt-in desktop demo launcher, and a single `compose.yaml` with standard, development, desktop, and clean-home profiles.

**Where your data goes.** Keys stay in your local Aidon configuration, outside this repository. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution. Integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to those providers. Local model, memory, and sandbox options keep their data on your machine.

---

## Usage

**Ways to talk to Aidon**

- The **WebUI**, at `http://127.0.0.1:8765/` after `./launch.sh`.
- **Command-line chat**, via `./launch.sh --cli`.
- **WhatsApp or Slack**, where the same conversation works and approvals can be given by replying `approve` or `reject`.
- **One-shot command line**, via `./launch.sh goal "..."` or `python -m src.system.main goal "..."`.

**What happens after you give a goal**

In Plan mode, Aidon researches and recalls relevant context, then builds a DAG of steps with deliverables and acceptance criteria. In Ask mode, an interview fills in missing details and produces a verified spec before planning; you can also attach a spec sheet to supply requirements. Execution happens in the sandbox first, is verified by code, and failed steps are repaired up to 3 attempts. When the plan is ready to touch the outside world, you receive a single decision card — approve or reject it, or let it time out and it fails closed. Approved work then runs live, is verified, and rolls back on failure. Finally, the DAG and any new skills are stored for reuse.

Aidon can also draft new tools and skills for itself. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval — after which its tools are usable immediately in the current run and in every later goal. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

---

## Key features

- **Natural language and interview as input.** State a goal in plain language, or be interviewed to fill in missing details, so people without programming or AI experience can drive an autonomous agent by talking to it.
- **Self-built tools and skills.** Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche ones tailored to your own task.
- **Human-in-the-loop decisions.** Every consequential action passes through human review before it goes live, with verification and rollback on failure. The approval card fails closed on timeout.
- **DAG workflows.** Plans are graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.
- **Sandboxed execution with multiple backends.** Modal Sandbox, Docker, local subprocess, or a VM over SSH, with resource limits and an isolation check.
- **Code-based verification.** Deliverables are checked by code against criteria; an optional model verifier can provide a second opinion and is off by default.
- **Memory and recall.** SQLite plus optional FAISS, or Qdrant, with EmbeddingGemma 2 embeddings, hybrid dense/sparse retrieval, retention pruning, and promotion of useful episodic memory. Set `AIDON_MEMORY_BACKEND` to force a backend.
- **Budgets and governance.** File-based caps on calls, tokens, and learns, failing closed.
- **Optional multimodal and voice features.** Muse Image 1.0 for image generation and editing (approval-gated and credit-aware), Muse Voice Transcribe for speech-to-text, Fish Audio for text-to-speech, and SAM for segmentation in video editing.
- **Integrations.** Web search, YouTube search/metadata/transcripts, Gmail, Slack, GitHub, Playwright MCP browser automation, charts, documents and office output, and one-way social publishing to Threads and Instagram.

---

## Where the code lives

Code is grouped under `src/`, not flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point.
- `src/memory/` — memory stores, embeddings, records, entity graph, knowledge base, experience, redaction.
- `src/agentic/` — the goal loop, DAG, adaptation, interview, validation, budgets, trace, research.
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video.
- `src/social/` — one-way social publishing and YouTube support.

---

## Further reading

The repository documents itself in more depth:

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams.
- `docs/INSTALLATION.md` — prerequisites, setup, and launch.
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home.
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- `docs/SECURITY.md` — trust boundaries and safe operation.
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries.
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon.

Aidon is still under active development. Some ideas in the roadmap — such as procedural 3D game-asset generation beyond primitives, a dedicated live toolset, and deterministic plan validation — are direction only, with small parts of the first two already present.