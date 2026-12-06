# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a self-hosted agent you talk to in plain language. You give it one goal — "plan a dinner for two", "make a short video", "build me a chart" — and Aidon works out the rest: it asks you whatever it is missing, researches what it needs, writes a plan as a dependency graph, runs that plan in a sandbox, checks its own work against real evidence, asks *you* to approve before anything goes live, and remembers the workflow so the next similar goal is cheaper and faster.

It exists to close a gap. A lot of people want AI to do complex things for them but don't know how to write effective prompts or how to walk a model through a multi-step workflow. Aidon's answer is to let the agent figure out its own workflow from a natural-language goal, while spending as little time and as few tokens as it can get away with — and to keep a human in the loop for the decisions that matter.

Aidon has **no central Aidon-hosted service**. You run the app and its WebUI on your own computer or server. Local model, memory, and sandbox options keep their data on that machine. If you choose Modal for the sandbox, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data those features need to their providers. Keys live in your local Aidon configuration, outside the repository.

> Aidon was built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development. Not every planned agentic capability is implemented yet.

---

## How it works

The goal loop lives in `src/agentic/loop.py` as `GoalRunner`. It is assembled from mixins (`planning.py`, `plan_execution.py`, `plan_run.py`, `tool_dispatch.py`, `run_support.py`, `run_finalization.py`, `capability_interview.py`) so that one class owns the run from intake to learning. Below is the flow a single goal travels, start to finish.

### 1. Intake and mode selection

A goal arrives from one of Aidon's surfaces — the WebUI, WhatsApp, Slack, or the command line. `GoalRunner` first picks a mode:

- **Plan mode** (the default) — the goal goes straight to planning.
- **Ask mode** — a guided interview runs first and turns your chat answers into a verified spec.
- **Execute mode** — an attached spec sheet already carries the requirements, so the run goes straight through.

Mode selection uses a router; Aidon also carries a semantic router and a Clef-based decision client for compact routing and ranking decisions such as intent routing and workflow selection. If a spec sheet is attached, `InterviewRunner.load_attached_spec()` parses it with `spec.parse_spec_sheet()`.

### 2. Interview and spec (Ask mode / attached spec)

`InterviewRunner` (`src/agentic/interview.py`) conducts the interview **in chat, not in cards**: it asks about missing details, records each exchange, prefills from a previous spec when the new goal is related (`_goals_related`), and writes a `Spec` object to the Aidon home. The spec is then *verified*, not just stored — `Spec.verify()` checks it, and `spec_sheet()` / `spec_sheet_md()` render the human-readable sheet you can read back. Placeholders in the template (`PLACEHOLDERS`, `SPEC_SHEET_TEMPLATE`) mark what is still unknown, and a budget line is parsed out of the sheet text.

### 3. Research and recall

Before planning, Aidon gathers context rather than trusting the model's memory:

- **Research** — `Researcher` (`src/agentic/research.py`) fetches URLs (with redirect handling via `_NoRedirect`), an allowlist, per-run grants, an optional cache, and a `research()` call that takes a question plus URLs and claims. The rule is *facts with sources*: a fact is only accepted if a source excerpt contains it. Web search is backed by Tavily or SearXNG, and YouTube search, metadata, and transcripts are available through `src/social/youtube.py`. `deep_research.py` and `research_agents.py` provide the deeper research path.
- **Recall** — `Memory` (`src/memory/memory.py`) does hybrid retrieval over past episodes and knowledge via `recall()` and `recall_both()`. Embeddings come from Google EmbeddingGemma 2 (`memory/embedder.py`), loaded locally through Sentence Transformers and PyTorch, and images can be embedded too (`record_image`). Retrieval combines dense and sparse (keyword or optional FastEmbed/SPLADE) ranking with reciprocal rank fusion in `stores.py`, then a retention ranking applies decay and grace-period pruning rules from `retention.py`. Facts recalled from memory are only used where a source supports them, and `PlanningMixin._memory_context()` supplies the recalled context to the planner along with query variants and failure lessons.

### 4. Planning — a DAG, not a loose list

`PlanningMixin._plan()` builds the plan from the goal, the spec, research context, recalled memory, trusted skill text, and any triage note. The result is a **directed acyclic graph** (`src/agentic/dag.py`): nodes with dependencies, deliverables, and acceptance criteria, so Aidon knows what depends on what and what "done" means for each step.

The `DAG` class supports `add`, `remove`, `modify`, `reorder`, `validate` / `validate_strict`, `topological_order`, conversion to plan steps, and level computation. A `Plan` and `Step` model lives in `run_types.py`, with `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` bounds. `_research_and_replan()` can replan when research changes the picture, and image-edit goals get a fallback plan (`_fallback_image_edit_plan`). Lightweight phases can use a fast model tier to keep costs down.

### 5. Sandbox execution and verification

Nothing unproven goes live. `PlanRunMixin._execute_plan()` runs the plan in a sandbox — **Modal Sandbox, Docker, a subprocess, or a VM over SSH** — through `Sandbox` (`src/capabilities/sandbox.py`). The sandbox takes a workdir, a timeout, and resource ceilings (memory MB, process count, file size, CPU seconds), and applies them per backend, including bubblewrap argv construction for the isolated local backend. `isolated()` reports whether it can honestly claim isolation, and `require_isolation` lets a run refuse a non-isolated backend instead of pretending.

Inside the sandbox, `ToolRegistry` (`src/capabilities/tools.py`) is the only tool surface the loop executes directly: `call(name, args)` dispatches, `names()` lists, paths are confined to the workdir (`_confined`), and accepted plugin tools are dispatched with argument normalization. Adopted plugins are reached through `PluginRegistry.call()`.

Verification is **evidence, not assertion**. `verify_plan(workdir, deliverables, criteria)` in `src/agentic/verify.py` checks each criterion by code: it resolves names inside the workdir, reads deliverables (including PDF text extraction, Office text, and generic binary text), and can derive extra criteria from the goal itself — budget/currency checks that read a ledger, requested shopping items, requested exact content. A model verifier can give a second opinion, but it is **off by default** and only used when requested.

When a step fails, only the failed step is repaired, with at most 3 attempts. `DAGExecutor` (`src/agentic/dag_executor.py`) can run nodes sequentially or in parallel (`execute_parallel`), writes per-node checkpoints keyed by node id and a DAG fingerprint, and can `resume()` after a crash using `partial_results()`; transient exceptions are distinguished from real failures.

### 6. Approval — you decide

Before anything live, one decision card reaches you. `ApprovalGate` (`src/interface/approval.py`) takes a `kind`, a `title`, and a `body`, calls your `decide` callback, and waits with a **timeout that fails closed**: no answer means no permission. A `Decision` comes back, and pre-approval gates (`preapproval.py`, `preapproval_gate.py`) and mode stops handle the cases where a decision is needed earlier. On WhatsApp or Slack you can simply reply `approve` or `reject`.

### 7. Live execution

Only the approved actions run for real. Aidon executes what was approved, verifies the result again, and **rolls back on failure** using the file versions it kept (`file_versions.py`, `versioned_writes`). `plan_is_reversible()` decides whether a plan can be undone. Side-effecting tools are recognized by `SIDE_EFFECT_TOOL_WORDS` and can be restricted per run via `allowed_side_effect_tools`.

### 8. Learn and persist

At the end of a run, `run_finalization.py` and `delivery_summary.py` close it out, and the run's DAG is persisted through `DagStore` (`src/agentic/dag_store.py`) — `save`, `learn`, `list_dags`, `get`, `delete` — so eligible successful workflows are saved under a goal slug. New skills land in the skill library, and memory picks up the episode, knowledge points, and a conversation summary.

Next time a similar goal arrives, `dag_from_experience()` and `adapt_dag()` recall the saved DAG, and `adapt.py` **adapts it instead of replaying it blindly**: it builds a word map between the old and new goal, replaces words and arguments, generalizes and re-instantiates nodes, adapts tools and skills, and checks whether each recorded assumption still holds. `compose_dags()` and `combine_dags()` can join several recalled DAGs. The result is less repeated planning work and fewer model calls over time.

An idle `run_learn_cycle()` (`src/agentic/learn_cycle.py`) can additionally consolidate and retire skills in the background, bounded by a per-day governor check.

Throughout all of this, a **Governor** (`src/agentic/governor.py`) enforces file-based caps on model calls, tokens, and learns per conversation, failing closed, with `budgets.py`, `recall_budget.py`, and `trace.py` tracking spend and recording the run.

---

## Installation and setup

### Requirements

- **Python 3.12+**
- **Ubuntu 22.04** (the development target; NVIDIA acceleration is supported)
- **Docker**, for the container backends and the Compose setup
- **Modal**, if you want the remote sandbox and the Clef inference endpoint
- API access for the model you use as Aidon's reasoning engine (see below)
- Optional, per feature: **FFmpeg** and **Pillow** for video and image processing, **Tavily or SearXNG** for web search, **YouTube Data API / Gmail API / Slack API** credentials, **Playwright MCP** for browser automation, and a Qdrant server if you use the Qdrant memory backend

### Quickstart

```sh
# 1. Set up the Aidon home and dependencies
./setup.sh

# 2. Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
$EDITOR "$AIDON_HOME/.env"

# 3. Start the WebUI — http://127.0.0.1:8765/
./launch.sh

# 3'. Or a conversational command-line chat
./launch.sh --cli

# 3''. Or run a single goal directly
./launch.sh goal "Plan a dinner for two"
```

The same goal works without the launcher:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

### Configuration

Configuration is loaded from the environment and a `.env` file. `src/system/config.py` provides `default_home()` for the Aidon home, `load_dotenv()`, and `Config.load(home)`, which resolves the workdir, library directory, and ingest path, and `ensure_home()` to create it. Runtime wiring shared by the CLI and service startup lives in `src/system/runtime.py`: `_make_memory`, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_run_workspace`, `_run_sandbox`, `_network_available`, `_cli_gate`, and `_scheduled_gate`.

### Models and services

| Role | Model / provider |
|---|---|
| Main agentic model (reasoning, planning, DAGs, repair, verification) | Muse Spark Open, via the Baseten API |
| Front-end chat | Llama 3.2, served locally by Ollama (model choice configurable) |
| Decision model (routing and ranking) | Clef 9B, served by Modal (model id configurable) |
| Embeddings (RAG) | `google/embeddinggemma-2`, local via Sentence Transformers + PyTorch |
| Speech-to-text (when voice is on) | Muse Voice Transcribe, via the Meta Model API |
| Images (optional, only if a workflow needs one) | Muse Image 1.0, as a tool, via the Meta Model API |
| Segmentation (video editing) | SAM, via the Meta Model API Responses API |
| Text-to-speech | Fish Audio |
| Sandbox and inference hosting | Modal (remote sandbox + Clef); local Bubblewrap, Docker, or SSH to your own VM |

`src/system/model_client.py` puts all of these behind one interface. `ModelClient` exposes `chat`, `chat_stream`, and `chat_response(messages, sampling, tools)`. `HttpModelClient` talks to an OpenAI-style endpoint (`api_base`, `api_key`, `model`, `timeout`) and parses both native and OpenAI tool-call shapes; `NativeModelClient` talks to Ollama's native chat API (`endpoint`, `model`, `think`, `num_ctx`); `MetaModelAPIClient` handles the Meta Model API; and `FakeClient` returns a canned reply for tests and diagnostics. `client_for_config(config)` picks the right one.

### Memory backend

With `sqlite-faiss` or `sqlite`, SQLite stores memory points and metadata and optional FAISS CPU indexes hold the dense vectors. With `qdrant`, Qdrant stores points under the Aidon home or at a configured server. Automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS, then falls back to Qdrant, then plain SQLite. Force one with:

```sh
export AIDON_MEMORY_BACKEND=sqlite-faiss   # or: sqlite | qdrant
```

### Docker

`docker/` holds the Dockerfile, build ignore rules, and the opt-in desktop demo launcher. `compose.yaml` is the single Compose file, with **standard**, **development**, **desktop**, and **clean-home** profiles.

---

## Usage

### Ways to talk to Aidon

- **WebUI** at `http://127.0.0.1:8765/` after `./launch.sh` — chat, runs, workflows, DAG editing, messaging, settings, capabilities, and labs pages (`src/interface/webui*.py`).
- **WhatsApp or Slack** — the same conversation from your phone or team chat (`whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`, `reply_delivery.py`).
- **Command line** — `./launch.sh --cli` for a conversational REPL (`repl.py`), or `./launch.sh goal "…"` / `python -m src.system.main goal "…"` for a single goal.

### Giving it a goal

Type the goal the way you would say it out loud. Then pick how much help you want to give:

- Say nothing more and let **Plan mode** plan from what you wrote.
- Switch to **Ask mode** and answer Aidon's interview until the spec is verified.
- Attach a **spec sheet** and let it supply the requirements, running straight through in Execute mode.

### What happens after

Aidon researches and recalls, builds a DAG plan, executes it in the sandbox, verifies each deliverable by code, repairs failed steps (up to 3 attempts), and then presents you with a decision card. Approve it and the approved actions run live, are verified, and roll back on failure. You get a delivery summary, a trace of the run, and a saved DAG plus any new skills for next time.

### Approvals

Approvals arrive as one decision card before any live action. You can approve from the WebUI, from the CLI gate, or by replying `approve` or `reject` on WhatsApp or Slack. The card **fails closed on timeout**: silence is not consent.

### Other surfaces

- **v1 API** (`src/interface/v1.py`) and **MCP** — an MCP client and server (`mcp_client.py`, `mcp_server.py`, `mcp_http.py`, `mcp_oauth.py`), plus Playwright MCP for browser automation.
- **Triggers and scheduled runs** (`triggers.py`, `scheduler_loop.py`, `run_control.py`) for goals that start without you.
- **API keys** (`apikeys.py`) and WebUI auth (`webui_auth.py`).

---

## Key features

**Natural language and interview as the source input.** Goals arrive as plain language, and Ask mode interviews you to fill in the gaps, so someone with no programming or AI experience can drive an autonomous agent just by talking to it. Plan mode is the default; Ask mode produces a verified spec; an attached spec sheet can carry the requirements instead. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

**It grows its own capabilities.** Aidon drafts tools, tests them in the sandbox, and adopts them. A tool plugin is a directory with a manifest and module files: it is preflighted (`plugin_generation.py`, `preflight_plugin`), tested in the sandbox first, scanned for unsafe patterns by `plugin_scan.py` (blocking types, secret patterns, name rules, size limits), and adopted only on human approval via the adoption gate — after which its tools are usable immediately in the current run and in every later goal. Skills move through a **candidate → validated → trusted** lifecycle (`skill_lifecycle.py`), and only trusted skills enter plan prompts.

**A human stays in the loop for decisions.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent's autonomy never outruns its owner's consent. Work runs in a sandbox first, verification is by code, only failed steps are repaired (at most 3 attempts), and the approval card fails closed on timeout.

**DAG generation of workflows after successful runs.** Plans are DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved to a file-based DAG library, recalled by goal similarity, and adapted to similar goals rather than replayed — reducing repeated planning work and token spend over time.

**Memory and knowledge.** Short-term conversation state, episodic memory, knowledge base points, an entity graph, experience records, failure lessons, extraction, redaction, and retention pruning. Hybrid dense + sparse retrieval with retention ranking, promotion of episodic points into long-term memory, conversation context windows, and summaries.

**Sandboxed execution with real isolation.** Modal, Docker, bubblewrap, subprocess, or SSH to your own VM, with memory, process, file-size, and CPU-seconds limits, an explicit `isolated()` answer, optional network control, and a security probe and gate (`security_probe.py`, `security_gate.py`, `security_rules/`).

**Verification by evidence.** Deliverables are read and checked by code — text extraction from PDFs, Office files, and binaries, ledger and currency totals for budget criteria, requested-item and exact-content criteria derived from the goal — with an optional model second opinion that is off by default.

**Crash-resume and repair.** DAG-level checkpoints let a run resume after a crash, transient failures are separated from real ones, parallel execution is available, and failed steps are repaired in place.

**Budgets and governance.** A file-based governor caps model calls, tokens, and learns per conversation and fails closed; recall budgets, autonomy metrics, elapsed timers, and a full trace record what a run cost and did.

**Research with sources.** Web search, YouTube search and transcripts, a deep-research path, research caching, and allowlists/grants — with the rule that a claim only counts if a source excerpt contains it.

**Voice, images, and media.** Speech-to-text via Muse Voice Transcribe so you can speak instead of type, text-to-speech via Fish Audio, image generation and editing via Muse Image 1.0 as an approval-gated, credit-aware tool, SAM segmentation for video editing, charts, documents/office/ebook generation, FFmpeg- and Pillow-backed video and image processing, webcam, and a Unity toolset.

**Connectivity.** GitHub tools, Gmail read and mail rules, Slack, RSS, outbox and result delivery, Playwright MCP browser automation, and one-way social publishing to Threads and Instagram plus YouTube upload.

**Idle self-improvement.** `run_learn_cycle()` consolidates the skill library in the background, retiring skills and recording learns under a per-day governor check.

---

## Code layout

Code lives in `src/`, grouped rather than flat — `src/` itself has no top-level modules, only `__init__.py` and the groups below.

- **`src/system/`** — configuration, the model client, runtime construction helpers, CLI parsing and webui/inspect/media helpers, and `main.py`, the entry point.
- **`src/agentic/`** — the goal loop, DAG and DAG executor, adapt, interview and spec, planning, plan execution and run, verification, research and deep research, routers, budgets, governor, trace, learn cycle, and evaluation.
- **`src/memory/`** — SQLite + FAISS and Qdrant stores, EmbeddingGemma embeddings, conversations, KB, library, experience, extraction, entity graph, scoring, retention, redaction.
- **`src/interface/`** — WebUI and its pages, messaging (WhatsApp, Slack), the v1 API, MCP, triggers and scheduler, approval and pre-approval gates, run control, and the REPL.
- **`src/capabilities/`** — sandbox and execution, tools, plugins and skill lifecycle, capability registry and hub, search, voice and audio, GitHub, email, image and charts, documents and office, Unity, Playwright MCP, SAM, video, webcam, uploads, install, and the security rules.
- **`src/social/`** — one-way social publishing to Threads and Instagram, plus YouTube search, metadata, transcripts, and upload.
- **`docker/`** and **`compose.yaml`** — the container image, build ignore rules, the opt-in desktop demo launcher, and the Compose profiles.

---

## Current status

Aidon is **experimental** and was written from scratch during a 10-day hackathon; components are still being tested as features are added and deployed. Not every planned agentic capability is implemented, and the roadmap distinguishes what is built from what is post-hackathon.

Known edges, as stated in the project: procedural 3D game-asset generation currently produces only cube, sphere, and cylinder primitives; individual live tools exist but there is no dedicated live toolset subsystem; the sandbox backend is a spike with bubblewrap as the default behind the isolation seam; deterministic plan validation (a canonical plan format plus a cross-file validator) is not built yet; and a biological simulation layer is an open research direction only.

---

## Guides

- [Features](docs/FEATURES.md) — the four hackathon capabilities and Mermaid workflow diagrams.
- [Installation](docs/INSTALLATION.md) — prerequisites, setup, and launch.
- [Configuration](docs/CONFIGURATION.md) — models, `.env`, and the Aidon home.
- [Usage](docs/USAGE.md) — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- [Security notes](docs/SECURITY.md) — trust boundaries and safe operation.
- [Architecture](docs/ARCHITECTURE.md) — run order, components, storage, and security boundaries.
- [Roadmap](docs/ROADMAP.md) — what is built, what is not built yet, and what is post-hackathon.
- [DeepWiki](https://deepwiki.com/OppaAI/Aidon) — generated documentation, browsable and askable.

Licensed under Apache-2.0.