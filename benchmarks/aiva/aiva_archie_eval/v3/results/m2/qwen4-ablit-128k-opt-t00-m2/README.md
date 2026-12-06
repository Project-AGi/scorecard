# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is a self-hosted agent you talk to in plain language. You give it one goal — "plan a dinner for two", "build me a chart of these numbers", "edit this video" — and Aidon works out the workflow itself: it asks you whatever it needs to know, researches, writes a plan, runs the work in a sandbox, checks the results with code, asks you to approve anything that goes live, and remembers what it learned so the next similar goal is cheaper and faster.

It exists because most people who want AI to do complex things don't know how to write the prompts or sequence the steps. Aidon moves that work from the human to the agent, while keeping a human in the loop for the decisions that matter.

- **Repo:** `OppaAI/Aidon` · **License:** Apache-2.0 · **Status:** experimental, under active development
- **Built:** October 26 – November 4, 2026, for the Meta Global AI Developer Hackathon
- **Hosting:** there is no central Aidon-hosted service. You run the app and the WebUI on your own computer or server; keys stay in your local Aidon configuration, outside the repository.

---

## How it works: the goal-execution pipeline

Aidon's core loop lives in `src/agentic/loop.py` (`GoalRunner`), which composes planning, execution, verification, approval, and learning mixins. From the moment you hand it a goal to the moment it reports back, the flow is:

**0. You reach it through a surface.** The entry point is `src/system/main.py`, which parses the command line (`cli_parser`), starts the WebUI (`cli_webui`), or runs a single goal. The same conversation is also reachable over WhatsApp and Slack (`src/interface/whatsapp.py`, `slack_inbound.py`, `slack_polling.py`), through a v1 HTTP API (`src/interface/v1.py`), and through MCP (`src/interface/mcp_server.py`, `mcp_client.py`). Runtime pieces — memory, governor, sandbox, web researcher, approval gate — are constructed by shared helpers in `src/system/runtime.py`, so the CLI and the service start the same way.

**1. It chooses a mode.** Plan mode is the default: you state a goal and Aidon plans and runs it. Ask mode is a guided interview (`src/agentic/interview.py`) that turns your chat answers into a verified specification before any planning happens. You can also attach a spec sheet, which supplies the requirements directly (`Spec.parse_spec_sheet`), or run straight through in Execute mode.

**2. It interviews you and verifies the spec.** In Ask mode, `InterviewRunner` asks questions in chat, prefills what it already knows from memory or a previous goal, and fills in the placeholders of the spec template. The result is a `Spec` object that is checked by `Spec.verify()` and rendered back to you as a Markdown spec sheet, so requirements, budget, and deliverables are agreed before work starts.

**3. It researches and recalls.** Before planning, Aidon gathers context two ways. Research (`src/agentic/research.py`) fetches real sources — web search (Tavily or SearXNG when configured) and YouTube — and records facts only when a source excerpt actually contains them; a `ResearchReport` carries the claims and their `Source` links. Recall (`src/memory/memory.py`) does hybrid retrieval over past episodes and stored knowledge, mixing dense and sparse ranking, so prior work on a similar goal can inform the plan.

**4. It plans as a DAG, not a list.** `PlanningMixin._plan` produces steps with deliverables and acceptance criteria, structured as a directed acyclic graph (`src/agentic/dag.py`). Each `DAGNode` knows its dependencies, its deliverable, and its criteria; the graph is validated (`DAG.validate`, `validate_strict`), ordered topologically, and levelled so independent steps can run in parallel. If research contradicts the plan, `_research_and_replan` revises it.

**5. It executes in a sandbox and verifies by code.** Steps run through `src/capabilities/sandbox.py`, which executes a command in an isolated workdir with resource limits (memory, processes, file size, CPU seconds), optional network access, and an isolation requirement. Backends include Modal Sandbox, Docker, a local subprocess, Bubblewrap, or a VM you reach over SSH. Tools available to the loop are registered in `src/capabilities/tools.py` and confined to the workdir. When a step produces a deliverable, `src/agentic/verify.py` checks it with code — reading the file, extracting text from PDFs, Office documents, and binaries, checking ledger totals and currency, and testing each acceptance criterion. An optional model second opinion exists but is off by default. Only failed steps are repaired, and only up to three attempts.

**6. You approve before anything goes live.** `src/interface/approval.py` presents a single decision card (`ApprovalGate.ask`) before any consequential or live action. The gate fails closed on timeout: no answer means no action. On WhatsApp or Slack you can approve or reject by replying `approve` or `reject`.

**7. It goes live, verifies again, and rolls back.** Only the approved actions are executed. The results are verified the same way, and if a step fails, the run rolls back rather than leaving half-finished state behind.

**8. It learns.** The finished DAG is persisted (`src/agentic/dag_store.py`, a file-based DAG library that also backs the WebUI DAG editor), along with any new skills the run produced. On a later, similar goal, Aidon recalls the saved workflow and *adapts* it rather than replaying it blindly: `src/agentic/adapt.py` generalizes the old nodes, instantiates them against the new goal, and re-maps tools and skills; `DAG.adapt_dag` and `DAG.compose_dags` handle adapting and combining saved graphs. An idle learn cycle (`src/agentic/learn_cycle.py`) consolidates the skill library between runs.

Throughout the run, a **governor** (`src/agentic/governor.py`) enforces file-based caps on model calls, tokens, and learns, failing closed when a cap is hit, and a **trace** (`src/agentic/trace.py`) records what happened. The DAG executor (`src/agentic/dag_executor.py`) writes checkpoints per node, so an interrupted run can resume instead of restarting.

---

## Installation and setup

### What you need

- **Python 3.12+** (the project targets Ubuntu 22.04 and lists NVIDIA acceleration among its supported environments)
- **A model endpoint and API key.** The main agentic model is Muse Spark Open, served from the Baseten API. Optional Meta capabilities use the Meta Model API: Muse Voice Transcribe for speech-to-text, Muse Image 1.0 for image work, and SAM for segmentation in video editing.
- **A local chat model (optional but recommended).** Local Ollama serving Llama 3.2 handles lightweight conversational turns, keeping the more expensive agentic calls focused on planning and tool work. Aidon speaks Ollama's native chat API and the model is configurable.
- **A sandbox backend.** Modal for the remote sandbox, or Docker / Bubblewrap / a local subprocess / an SSH-reachable VM for local execution.
- **Optional integrations, each needing its own credentials:** Tavily or SearXNG for web search, YouTube Data API, Gmail API, Slack API, Playwright MCP for browser automation, Fish Audio for text-to-speech.

### Setup

```sh
# 1. Install Aidon
./setup.sh

# 2. Fill in your own endpoint, key, and model name in $AIDON_HOME/.env

# 3. Start the WebUI — it serves http://127.0.0.1:8765/
./launch.sh

# 3b. Or start a conversational command-line chat
./launch.sh --cli

# 3c. Or hand it a single goal directly
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from `.env` in the Aidon home (`src/system/config.py`), which also creates the home directory and exposes the workdir and library directory. Memory backend selection is controlled by `AIDON_MEMORY_BACKEND`: with `qdrant` it uses Qdrant, with `sqlite-faiss` or `sqlite` it uses SQLite (optionally with FAISS CPU indexes for dense vectors); automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite.

A `docker/` directory holds the Dockerfile and build ignore rules, and `compose.yaml` is the single Docker Compose file, with standard, development, desktop, and clean-home profiles.

---

## Usage

### Giving Aidon a goal

You can talk to Aidon four ways, and the conversation is the same in all of them:

- **WebUI** — run `./launch.sh` and open `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for a conversational chat, or a one-shot goal:

```sh
./launch.sh goal "Plan a dinner for two"
# equivalent to:
python -m src.system.main goal "Plan a dinner for two"
```

- **WhatsApp or Slack** — send your goal as a message. Approvals come back as cards, and you reply `approve` or `reject` to decide.
- **API and MCP** — a v1 HTTP API and MCP interfaces are available for programmatic use.

### What happens next

1. Aidon picks a mode. Plan mode runs your goal as stated. Ask mode interviews you first and produces a verified spec sheet for you to confirm. An attached spec sheet is used as the requirements directly.
2. It researches and recalls, then writes a DAG plan with steps, deliverables, and acceptance criteria.
3. It executes the plan in the sandbox and verifies each deliverable with code, repairing only the steps that failed, up to three attempts.
4. It shows you one approval card before anything live happens. If you don't answer before the timeout, nothing goes live.
5. It runs the approved actions, verifies the results, and rolls back on failure.
6. It saves the DAG and any new skills, so a similar goal later reuses and adapts them instead of planning from scratch.

You can also inspect and manage saved workflows in the WebUI, which reads and writes the file-based DAG library.

---

## Key features

**Natural language and interview as input.** You describe a goal in plain language; Aidon can interview you to fill in the gaps, so you don't need to write prompts or sequence steps yourself. The interview ends in a verified spec, not a guess.

**It grows its own capabilities.** Aidon can draft new tools and skills, test them in the sandbox, and adopt them. A tool plugin is a directory containing a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only after a human approves it. Once adopted, its tools are usable immediately in the current run and in every later goal. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills are offered to plan prompts.

**A human stays in the loop.** Every consequential action passes through an approval card before it goes live, with verification and rollback on failure. The approval gate fails closed on timeout, and approvals can be given by replying `approve` or `reject` in WhatsApp or Slack.

**Workflows as DAGs, saved and reused.** Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so Aidon knows what depends on what and what "done" means for each step. Successful workflows are saved and can be recalled and adapted to similar goals, which reduces repeated planning work over time.

**Sandbox-first execution with code verification.** Work runs in an isolated workdir with resource limits before anything is considered done, and deliverables are checked by reading and parsing them rather than by the model asserting success.

**Grounded research.** Web and YouTube research produces facts tied to source excerpts, with a research report you can inspect; a deep-research path is available for longer investigations.

**Memory and recall.** Conversations, episodes, and knowledge are stored with EmbeddingGemma 2 embeddings and retrieved with hybrid dense/sparse ranking, backed by SQLite (optionally with FAISS) or Qdrant, with retention pruning and promotion of useful episodes into long-term memory.

**Budgets and governance.** A governor caps model calls, tokens, and learns per conversation and fails closed when a cap is reached, so a run cannot quietly spend without limit.

**Voice and images.** Speech-to-text via Muse Voice Transcribe lets you speak instead of type; text-to-speech is provided by Fish Audio. Image generation and editing via Muse Image 1.0 is a tool, not the agent, and is approval-gated and credit-aware. SAM provides segmentation for video editing.

**Integrations.** GitHub, Gmail (read and send), YouTube search, metadata and transcripts, RSS, one-way social publishing to Threads and Instagram, Playwright MCP for browser automation, charts, documents and office output, Unity, and an optional 3D avatar viewer built on Three.js and three-vrm. FFmpeg and Pillow support video and image processing. Each of these requires its own local configuration or credentials when used.

---

## Project layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant stores, EmbeddingGemma embeddings, application records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing (Threads, Instagram) plus YouTube search, metadata, and transcripts
- `docker/` and `compose.yaml` — container build and Compose profiles

---

## Where to read more

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, the v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon

Aidon is still under active development: it was built during a ten-day hackathon, and not all planned agentic capabilities are implemented yet.