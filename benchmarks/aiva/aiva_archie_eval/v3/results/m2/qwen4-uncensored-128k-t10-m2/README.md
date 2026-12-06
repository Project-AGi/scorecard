# 🤖 Aidon

**An autonomous AI agent for safe, verifiable goal execution.** You give Aidon one goal in plain language — in the browser, on WhatsApp or Slack, or on the command line — and it researches, plans, tests, and carries out the work, with a human approving the consequential parts before anything goes live.

*Status: experimental. Aidon was written from scratch during the Meta Global AI Developer Hackathon, 26 October – 4 November 2026, and is still under active development.*

---

## What Aidon is

Aidon exists because a lot of people want to use AI to finish real, multi-step tasks, but don't want to (or can't) write the prompts and drive the steps themselves. Instead of asking the user to define the workflow, Aidon tries to figure the workflow out on its own and use as little time and as few tokens as possible.

From the user's side, it behaves like a competent contractor you can talk to:

- You state a goal the way you'd say it to a person ("Plan a dinner for two").
- If anything important is missing, Aidon asks you — or walks you through a short interview that ends in a written, verified spec sheet.
- Aidon drafts the work as a graph of steps with dependencies, deliverables, and acceptance criteria, runs it in a sandbox, and checks its own output by inspecting the actual files.
- Before any consequential (live) action happens, you get one approval decision to make.
- After the run, the workflow and any new skills it learned are saved, so a similar goal next time is reused and adapted rather than planned from scratch.

Everything runs on your own machine or server. There is no Aidon-hosted service: the app, the WebUI, memory, and sandbox options keep their data locally. If you choose Modal for the sandbox, the configured sandbox workdir is sent to Modal; optional integrations (Fish Audio, Gmail, Slack, and so on) send what they need to their providers. API keys stay in your local Aidon configuration, outside the repository.

---

## How It Works

The flow below is the core loop in `src/agentic/loop.py` (`GoalRunner`), wired up from `src/system/main.py` and the runtime helpers in `src/system/runtime.py`.

### 1. Intake — choose a mode

A goal arrives from one of the surfaces (WebUI, CLI chat, WhatsApp, Slack) and Aidon picks how to handle it:

- **Plan mode** is the default. The goal goes straight to planning.
- **Ask mode** hands the goal to the interview runner (`src/agentic/interview.py`), which asks questions in chat until the missing details are filled in, then produces a `Spec` (`src/agentic/spec.py`) that is verified and rendered as a Markdown spec sheet.
- You can also **attach a spec sheet** yourself; it is parsed and loaded as the requirements.
- **Execute mode** runs straight through without interviewing.

Modes, question limits, and stop conditions are visible in the interview and mode-stop modules, and the interview can also be resumed.

### 2. Recall and research

Before planning, Aidon pulls in context. It performs **hybrid recall** over memory — past episodes, stored experiences, and knowledge-base facts — using dense embeddings plus keyword/sparse retrieval (`src/memory/`), and it can join in an entity graph for related entities. The rule it applies is that facts only count if a source excerpt actually contains them.

It can then do **real research**: web search (Tavily or SearXNG) and YouTube, fetched through the `Researcher` in `src/agentic/research.py`, with an allowlist, cache, and a `ResearchReport` that keeps facts tied to `Source` records. A deeper research path is available for research-heavy goals.

### 3. Plan — steps, deliverables, criteria, as a DAG

The planner (`src/agentic/planning.py`, `planner.py`) turns the goal, spec, memory context, and research context into a plan. If a similar past workflow is remembered, the saved DAG is **adapted** rather than replayed blind (`src/agentic/adapt.py`, `src/agentic/dag.py::adapt_dag`), substituting the parts of the old workflow that depend on the old goal's wording.

The plan is a **directed acyclic graph** (`src/agentic/dag.py`), not a loose list: each node has dependencies, a deliverable, and acceptance criteria. Aidon validates the graph, computes levels, and converts it to plan steps. The graph can be edited (add, remove, modify, reorder nodes) and is stored in a file-based DAG library (`src/agentic/dag_store.py`) that also backs the workflow editor screens in the WebUI. Model routing for compact decisions (intent routing, workflow selection) is handled by the Clef decision model.

### 4. Execute in the sandbox

Plan work first runs in an isolated environment, not on your live machine. The `Sandbox` class (`src/capabilities/sandbox.py`) runs a command in a confined workdir with memory, process, file-size, and CPU-second limits, and it says loudly when isolation could not be applied. Backends: **Modal Sandbox**, **Docker**, **subprocess/Bubblewrap** locally, or a **VM over SSH**.

Inside the sandbox, the loop calls tools through a `ToolRegistry` (`src/capabilities/tools.py`) — the only tools the loop executes directly — and through the plugin/skill registry for anything Aidon generated or adopted. Execution can run sequentially or across parallel workers, and the DAG executor (`src/agentic/dag_executor.py`) writes **checkpoints per node**, so an interrupted run can resume with partial results instead of starting over.

### 5. Verify by code, and repair only what failed

Verification is evidence, not assertion. `verify_plan` and the helpers in `src/agentic/verify.py` resolve deliverables inside the workdir and check each acceptance criterion by actually reading the artifacts — extracting text from PDFs, Office files, and binaries, checking ledger totals and currency amounts — as well as goal-specific checks. There is an optional **model second opinion** on verification, off by default.

If a step failed, only failed steps are repaired, with a hard cap of **3 attempts** per step (and a bounded number of research replans). Failure notes and failure lessons are recorded for later runs.

### 6. You approve before anything goes live

When the sandboxed plan is done and a live action is in play, the `ApprovalGate` (`src/interface/approval.py`) presents **one decision card**: kind, title, body, and a timeout. The gate can be driven from the WebUI, the CLI, WhatsApp, or Slack — on messaging surfaces you can simply reply `approve` or `reject`. The card **fails closed on timeout**: no approval, no live action. Reversible and irreversible plans are distinguished (`plan_is_reversible`), and there are pre-approval gates and run-control hooks around it.

### 7. Run live, then verify again

Live execution runs **only what was approved**. Steps that write files use versioned writes (`src/agentic/file_versions.py`) so a failure can be **rolled back**, results are verified again, and a report and delivery summary are produced.

### 8. Learn

Finally, the run is learned from: the DAG is saved to the library (and can be recalled and adapted for the next similar goal), new tools and skills are updated, episodes and knowledge are written to memory, run statistics and trace are recorded, and the idle learn cycle (`src/agentic/learn_cycle.py`) can consolidate the skill library between runs. The goal of all of this is explicit in the design: the next similar goal spends fewer tokens and fewer model calls.

Throughout, a **governor** (`src/agentic/governor.py`) and the budget modules enforce file-based caps on model calls, tokens, and learns per conversation, failing closed.

---

## Installation and Setup

### Requirements

- **Python 3.12+** (developed against Ubuntu 22.04; NVIDIA acceleration supported)
- An OpenAI-style **model endpoint, API key, and model name** for the main agentic model (Muse Spark Open, served from the Baseten API in the deployed setup)
- **Ollama** serving **Llama 3.2** for the front-end chat turns, if you want the configured lightweight conversational tier (Aidon uses Ollama's native chat API; the model is configurable)
- Optionally, for sandboxing: **Docker**, **Modal** (remote sandbox), or an SSH-accessible VM. Bubblewrap is the local isolation default.
- Optionally, for memory: **FAISS** (CPU) with SQLite, or **Qdrant**, or plain SQLite
- Optionally, for specific features, credentials of their own: Tavily or SearXNG (web search), YouTube Data API, Gmail API, Slack API, Fish Audio (text-to-speech)
- **FFmpeg** and **Pillow** for video and image processing; Playwright MCP for browser automation

### Quickstart

```sh
./setup.sh

# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh              # WebUI at http://127.0.0.1:8765/
./launch.sh --cli        # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Or run the CLI entry point directly:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

There is also a `docker/` directory with a Dockerfile and build rules, and a single `compose.yaml` with **standard**, **development**, **desktop**, and **clean-home** profiles.

### Configuration

Configuration is a `Config` dataclass (`src/system/config.py`) loaded from the environment and a `.env` file under `$AIDON_HOME` (`Config.load`, `default_home`, `load_dotenv`, `ensure_home`). The home directory holds your `.env`, memory stores, the DAG library, the skill/plugin registry, and governor counters; `workdir`, `library_dir`, and `ingest_path` are derived from it. Memory backend selection is automatic — an existing configured Qdrant store is preserved, otherwise SQLite+FAISS is preferred, falling back to Qdrant and then plain SQLite. Set `AIDON_MEMORY_BACKEND` to force a backend.

---

## Usage

### Ways to give Aidon a goal

- **WebUI** — the default browser experience at `http://127.0.0.1:8765/`, with pages for settings, capabilities, runs, workflows (including the DAG editor), and labs.
- **Command line** — `./launch.sh --cli` for a conversational chat session, or `goal "..."` for a single run.
- **WhatsApp** and **Slack** — the same conversation on a messaging surface, including approvals by reply.
- **A spec sheet** — attach one to supply requirements instead of answering an interview.
- **Programmatic surfaces** — a v1 HTTP API and an MCP server (plus MCP client and OAuth handling) live in `src/interface/`.

### What happens after you send a goal

Aidon picks a mode, recalls and researches, builds (or adapts) a DAG, runs it in the sandbox with verification and bounded repair, then — if a live action is in play — pauses on an approval card. You approve, it runs only the approved work live, verifies, and rolls back if a step fails. Then it writes the DAG, new skills, memory, and run statistics back to disk and reports the result.

### Approvals

One decision card per consequential action, `approve` / `reject` from the WebUI, CLI, WhatsApp, or Slack, and a hard fail-closed on timeout. Plugin adoption goes through the same kind of human gate.

---

## Key Features

- **Natural language as the interface.** Goals are expressed in plain language; the same conversation works in the WebUI, on WhatsApp or Slack, or on the CLI. No prompt engineering required to get started.
- **Guided interview and verified specs.** Ask mode fills in missing details conversationally and produces a verified `Spec` and Markdown spec sheet; attached spec sheets are parsed too.
- **DAG workflow generation.** Plans are graphs with dependencies, deliverables, and acceptance criteria, so Aidon knows what depends on what and what "done" means per step. Eligible successful runs are saved and later recalled and adapted to similar goals.
- **Human-in-the-loop approval.** A single fail-closed decision card before live actions, with verification and rollback on failure — autonomy never outruns consent.
- **Sandbox-first execution.** Modal Sandbox, Docker, Bubblewrap/subprocess, or SSH to your own VM, with resource limits and a loud signal when isolation is missing.
- **Verification by code.** Deliverables are opened and inspected (text extraction from PDF/Office/binary, ledger and currency checks), with an optional model second opinion that is off by default. Repair targets only failed steps, capped at 3 attempts.
- **Growing its own capabilities.** Tool plugins are directories with a manifest and module files: generated, sandbox-tested, scanned for unsafe patterns by the security rules, adopted only on human approval — usable in the current run and every later goal. Skills move through a **candidate → validated → trusted** lifecycle, and only trusted skills enter plan prompts.
- **Memory and retrieval.** EmbeddingGemma 2 embeddings with hybrid dense/sparse search over SQLite+FAISS or Qdrant, plus short-term conversation records, episodic memory, knowledge base, experiences, entity graph, retention/pruning, and redaction.
- **Researched facts.** Web and YouTube research with sources and claims, allowlists, caching, and a deep-research path — no unsourced model assertions.
- **Checkpointed, resumable DAG execution.** Per-node checkpoints and parallel workers, so runs can resume after a crash.
- **Budgets and governance.** File-based governor caps on calls, tokens, and learns per conversation, fail closed.
- **Multimodal, when it's useful.** Muse Image 1.0 for image and diagram generation (approval-gated, credit-aware, through the same key and endpoint as the chat model), Muse Voice Transcribe for speech-to-text, Fish Audio for speech out, and SAM for segmentation in video editing.
- **Optional integrations.** GitHub tools, Gmail read and mail rules, RSS, uploads, charts/documents/ebook/office generation, computer use and webcam, Playwright MCP browser automation, one-way Threads/Instagram publishing, YouTube search, metadata and transcripts, and an optional 3D avatar viewer (Three.js, three-vrm).

### The model stack at a glance

| Role | Model / service |
|---|---|
| Main agentic reasoning | Muse Spark Open (Baseten API) |
| Front-end chat | Llama 3.2 via local Ollama |
| Compact routing / workflow selection | Clef 9B (Modal-hosted endpoint) |
| Embeddings | EmbeddingGemma 2 (local, Sentence Transformers + PyTorch) |
| Images (optional) | Muse Image 1.0 |
| Speech-to-text | Muse Voice Transcribe |
| Segmentation (video editing) | SAM (Meta Model API Responses API) |
| Text-to-speech | Fish Audio |

---

## Where the Code Lives

Code is grouped, not flat, under `src/`:

- `src/system/` — configuration, the model client, CLI parsing, goal tools, runtime helpers, and `main.py`, the entry point
- `src/agentic/` — the goal loop, DAG and DAG execution, adaptation, interview and spec, planning, verification, budgets, trace, research
- `src/memory/` — memory framework, SQLite/FAISS and Qdrant stores, embedder, entity graph, KB, experience, redaction
- `src/interface/` — WebUI, messaging (WhatsApp, Slack), v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools/plugins/skills and scanning, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way Threads/Instagram publishing plus YouTube search, metadata, and transcripts
- `docker/` and `compose.yaml` — image build and the Docker Compose profiles

---

## Status and Where to Read More

Aidon was built in ten days during the hackathon and is still growing; not every planned agentic capability is implemented yet, and the roadmap documents what is built, what is not, and what is post-hackathon direction (including procedural 3D game-asset generation, a dedicated live toolset, a Tier-2 sandbox backend, deterministic plan validation, and a bio-inspired simulation layer).

- `docs/FEATURES.md` — the four hackathon capabilities and Mermaid workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, core loop, spec sheet, plugins, triggers, research, budgets, trace, v1 API, MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — built, not built, post-hackathon
- Learn more in depth via [DeepWiki](https://deepwiki.com/OppaAI/Aidon), or open the standalone intro deck at `demo/assets/index.html`