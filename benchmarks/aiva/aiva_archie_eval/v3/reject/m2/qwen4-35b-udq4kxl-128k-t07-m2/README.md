# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is a self-hosted agent you talk to in plain language. You give it one goal — "Plan a dinner for two", "Build a chart of these numbers", "Edit this video" — and Aidon works out the steps itself, executes them in a sandbox, verifies the results by code, asks you before anything goes live, and saves what it learned so the next similar goal is cheaper and faster.

It exists because many people want to use AI for complex tasks but don't know how to write effective prompts or how to guide an AI through the necessary steps. Instead of asking the user to become a prompt engineer, Aidon lets the agent figure out the workflow itself, while trying to spend as little time and as few tokens as possible. The user's job is to state the goal and approve the consequential decisions.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is experimental: it is still under active development, and not every planned agentic capability is implemented yet. Aidon has no central Aidon-hosted service — you run the app and its WebUI on your own computer or server.

---

## How it works

The whole system is one goal-execution loop, implemented in `src/agentic/loop.py` (`GoalRunner`) and wired together by the entry point `src/system/main.py` with helpers in `src/system/runtime.py`. In prose, a goal travels through these stages.

### 1. Starting a run

You start a run from a surface: the WebUI, a messaging channel (WhatsApp or Slack), or the command line. The CLI entry point parses arguments (`src/system/cli_parser.py`), and `src/system/cli_webui.py` starts the WebUI. At startup, runtime helpers build the pieces the run needs: configuration (`src/system/config.py`), a lazily-constructed memory object, a sandbox, a governor for usage caps, an approval gate, a web researcher, and a deep researcher. Configuration comes from the environment and from a `.env` file under the Aidon home directory.

### 2. Choosing a mode

Aidon always works in one of three modes:

- **Plan mode** — the default. The agent plans and executes without a formal interview.
- **Ask mode** — a guided interview. `src/agentic/interview.py` (`InterviewRunner`) asks questions in chat, fills in missing details, and turns the answers into a **verified spec** (`src/agentic/spec.py`, class `Spec`) that can be rendered as a Markdown spec sheet. This is the path for users who want to be interviewed rather than type a full prompt.
- **Execute mode** — runs straight through on requirements you already have. An attached spec sheet can supply those requirements instead of an interview (`load_attached_spec`, `parse_spec_sheet`).

The same conversation works from chat, WhatsApp, Slack, or the command line.

### 3. Research and recall

Before planning, Aidon gathers context two ways:

- **Research** — web search and YouTube lookups. `src/agentic/research.py` (`Researcher`) fetches URLs and returns facts *with sources*: a claim only counts if a source excerpt actually contains it. The researcher is configured with timeouts, an allowlist, grants, and a cache; a deep-researcher can be built at startup for heavier research.
- **Recall** — hybrid retrieval over past episodes and knowledge stored in Aidon's memory (`src/memory/memory.py`). Memory records conversation history, episodic notes, and knowledge, embeds text and images with a local embedding model, and searches a vector store — SQLite plus optional FAISS, or Qdrant — using hybrid dense/sparse ranking (`src/memory/stores.py`). `recall_both` pulls episodes and knowledge together so planning can reuse what Aidon already knows.

### 4. Planning as a DAG

The plan is not a loose to-do list. `src/agentic/planning.py` (`PlanningMixin._plan`) builds a plan from the goal, the spec, research context, recalled experience, failure lessons, and any trusted skill text. Work is represented as a **directed acyclic graph** (`src/agentic/dag.py`, `DAG` / `DAGNode`): nodes are steps with dependencies, deliverables, and acceptance criteria. The DAG can be validated (`validate`, `validate_strict`), topologically ordered, converted into plan steps, edited (add, remove, modify, reorder), and relativized to a run directory.

Saved workflows are stored in a file-based DAG library (`src/agentic/dag_store.py`). When a new goal resembles a stored one, Aidon recalls it and **adapts** it rather than replaying it blindly (`src/agentic/adapt.py`, `DAG.adapt_dag`, `compose_dags`, `combine_dags`), replacing old goal-specific arguments with new ones. This is what saves repeated planning work, tokens, and model calls over time.

### 5. Sandbox execution and verification

Execution happens away from your main environment. `src/capabilities/sandbox.py` (`Sandbox`) runs a command in an isolated workdir with resource limits (memory, processes, file size, CPU seconds), with configurable network access and an isolation requirement. Supported execution targets are a Modal Sandbox, Docker, a local subprocess, bubblewrap-based isolation, or a VM you reach over SSH.

Inside the sandbox, the loop only executes tools registered in the sandbox tool registry (`src/capabilities/tools.py`, `ToolRegistry`), which confines file operations to the workdir, plus plugin tools that have been adopted (see Key features). A generic tool-calling loop (`run_react`) is available for model-driven tool use.

`src/agentic/dag_executor.py` (`DAGExecutor`) runs the graph node by node, or in parallel, writing checkpoints so a run can **resume after a crash** instead of starting over. `src/agentic/plan_run.py` (`PlanRunMixin._execute_plan`) coordinates plan-wide validation, repair, and execution.

Verification is by code, not by assertion: `src/agentic/verify.py` reads the produced deliverables from the workdir (including text extracted from PDFs and office documents) and checks each acceptance criterion, with helpers for budget/currency criteria and requested-item criteria. A model can be asked for a second opinion, but that is optional and off by default. Only **failed steps** are repaired, and repairs are capped (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `MAX_REPLANS`).

### 6. Human approval

Before anything consequential goes live, you decide. `src/interface/approval.py` (`ApprovalGate.ask`) presents a single decision card — kind, title, body — and waits. The gate **fails closed on timeout**: no answer means no permission. Approvals can also be given by replying `approve` or `reject` in WhatsApp or Slack.

### 7. Live execution and rollback

Once approved, Aidon executes only what you approved, verifies the result again, and rolls back if a step fails. Reversibility is considered up front (`plan_is_reversible`), and file versions are tracked so changes can be undone.

### 8. Learning

The finished run is persisted: the DAG and any new skills are stored (`DagStore.learn`, the memory framework, experience and failure-lesson records). The next similar goal can then recall and adapt the workflow instead of planning from scratch. There is also an idle self-improvement pass over the skill library (`src/agentic/learn_cycle.py`) that consolidates skills and retires weak ones under a governor's daily cap.

### Throughout the run

Cross-cutting controls apply at every stage: a **governor** enforces file-based caps on model calls, tokens, and learns, and fails closed (`src/agentic/governor.py`); budgets and usage are tracked; a trace records the run; and run control lets you inspect and stop it. Results and delivery summaries are produced at the end.

---

## Installation and setup

### Prerequisites

- **Python 3.12+** (the project is developed against Ubuntu 22.04).
- An OpenAI-compatible or Ollama-native chat endpoint for the front-end conversation model, and a Meta Model API key for the main agentic model (and, optionally, image and transcription).
- Optional, depending on what you want to use: Docker, Modal, an SSH-reachable VM, a Qdrant server, Tavily or SearXNG for web search, the YouTube Data API, Gmail API, Slack API, Fish Audio for speech output, FFmpeg and Pillow for media processing.

### Setup and launch

```sh
./setup.sh

# Edit your Aidon configuration: set your own endpoint, key, and model name
# in $AIDON_HOME/.env

./launch.sh                          # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                    # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

The equivalent direct invocation is:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

`src/` has no modules at its top level — only `__init__.py` and the packages `system`, `agentic`, `memory`, `interface`, `capabilities`, and `social` — so run it as a module or through `launch.sh`, not by pointing at a file inside `src/`.

### Configuration

Configuration is loaded from the environment and from a `.env` file inside the Aidon home directory (`src/system/config.py`: `default_home`, `load_dotenv`, `Config.load`, `Config.ensure_home`). The home holds your workdir, library, and memory. Model clients are selected by configuration: an HTTP client for OpenAI-compatible endpoints, a native client for Ollama-style endpoints, and a Meta Model API client. The memory backend (SQLite+FAISS, Qdrant, or plain SQLite) is chosen automatically — preferring an existing or configured Qdrant store, otherwise SQLite+FAISS, then Qdrant, then plain SQLite — and can be forced with `AIDON_MEMORY_BACKEND`.

Keys stay in your local Aidon configuration, outside this repository. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; other integrations send only the data their feature needs.

### Docker

A `Dockerfile` lives in `docker/`, and `compose.yaml` is the single Compose file, with standard, development, desktop, and clean-home profiles.

---

## Usage

### Giving Aidon a goal

There are several ways to talk to Aidon, and they share the same conversation machinery:

- **WebUI** — start it with `./launch.sh` and open `http://127.0.0.1:8765/`. The WebUI also exposes pages for runs, workflows, capabilities, messaging, and settings.
- **WhatsApp or Slack** — send your goal as a message; approvals come back as replies you can answer with `approve` or `reject`.
- **Command line** — `./launch.sh --cli` for conversational chat, or `./launch.sh goal "…"` / `python -m src.system.main goal "…"` for a single goal.
- **v1 API and MCP** — `src/interface/v1.py`, `mcp_server.py`, `mcp_client.py`, and `mcp_http.py` expose Aidon programmatically.

You can also attach a spec sheet to state requirements directly, or choose Ask mode and let Aidon interview you until it can produce a verified spec.

### What happens after you send a goal

Aidon selects or accepts your mode, researches and recalls relevant context, builds a DAG plan with steps, deliverables, and acceptance criteria, and runs it in the sandbox — verifying each step by code and repairing only the ones that fail, up to three attempts. When the work needs to go live, you get one approval card; if you do not answer before the timeout, nothing goes live. After approval it executes only the approved actions, verifies them, and rolls back on failure. Finally it stores the DAG and any new skills, so the next similar goal reuses and adapts them.

Triggers and a scheduler (`src/interface/triggers.py`, `scheduler_loop.py`) can start runs on their own, going through a scheduled approval gate rather than an interactive one.

---

## Key features

- **Natural language and interview input.** Aidon understands plain-language goals and can interview you to fill in missing details, so you do not need programming or prompting experience. Plan mode is the default; Ask mode produces a verified spec first; an attached spec sheet or Execute mode skips the interview.
- **It grows its own capabilities.** Tools and skills can be drafted, tested in the sandbox, scanned for unsafe patterns, and adopted only on human approval — after which their tools are usable in the current run and every later goal. A tool plugin is a directory with a manifest and module files (`src/capabilities/plugins.py`, `plugin_scan.py`, `plugin_generation.py`, `plugin_acceptance.py`). Skills follow a candidate → validated → trusted lifecycle (`src/capabilities/skill_lifecycle.py`), and only trusted skills enter plan prompts.
- **Human in the loop.** Every consequential action passes one approval card before it goes live, failing closed on timeout, with approve/reject replies over WhatsApp or Slack.
- **DAG workflows.** Plans are graphs with dependencies, deliverables, and acceptance criteria, so Aidon knows what depends on what and what "done" means per step. Successful workflows are saved, recalled, and adapted to similar goals.
- **Sandboxed execution.** Modal, Docker, local subprocess, bubblewrap isolation, or an SSH VM, with resource limits and an explicit isolation status.
- **Verification by evidence.** Deliverables are read back from the workdir and checked against criteria by code, with an optional model second opinion that is off by default.
- **Durable runs.** The DAG executor checkpoints each node, so interrupted runs can resume, and file versions support rollback.
- **Memory and knowledge.** Local embeddings over conversations, episodes, and knowledge, stored in SQLite (+FAISS) or Qdrant, with hybrid dense/sparse search, retention and pruning, an entity graph, and redaction.
- **Governed budgets.** File-based caps on model calls, tokens, and learns, enforced fail-closed by the governor.
- **Models.** Muse Spark Open is the main agentic model (reasoning, interviewing, planning, adaptation, repair, verification); Muse Image 1.0 generates and edits images as an approval-gated, credit-aware tool; Muse Voice Transcribe does speech-to-text so you can speak instead of type; SAM handles segmentation for video editing; Llama 3.2 via local Ollama handles lightweight conversational turns; Clef 9B (served on Modal) handles compact routing and ranking decisions such as intent routing and workflow selection. Model IDs and endpoints are configurable.
- **Integrations.** Web search via Tavily or SearXNG, YouTube search, metadata and transcripts, Gmail, Slack, Threads and Instagram publishing, Playwright MCP for browser automation, an optional Three.js/three-vrm 3D avatar viewer, and FFmpeg/Pillow for video and image work. Each of these needs its own local configuration or credentials.

---

## Where to read more

The repository ships guides under `docs/`: `FEATURES.md` (the four hackathon capabilities and workflow diagrams), `INSTALLATION.md`, `CONFIGURATION.md`, `USAGE.md`, `SECURITY.md`, `ARCHITECTURE.md`, and `ROADMAP.md` — the last one distinguishes what is built from what is not built yet. A demo deck is available at `demo/assets/index.html`.

## Status

Aidon is experimental software built in a ten-day hackathon. Components are still being tested as features are added and deployed, and several planned capabilities — such as arbitrary procedural 3D mesh generation and a dedicated live toolset — are not implemented yet.