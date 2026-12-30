# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an experimental agent that takes a goal in plain language and carries it through to a verified result. You tell it what you want — in the browser UI, on WhatsApp or Slack, or on the command line — and Aidon works out the steps itself, runs them in a sandbox, checks its own work with code, asks you before anything goes live, and remembers what it learned so the next similar goal is cheaper and faster.

It exists because most people who want to use AI for complex tasks don't know how to write effective prompts or how to walk an AI through the necessary steps. Aidon's answer is to let the AI figure out the workflow for its user's goal, while using as little time and tokens as possible. The user supplies intent; the agent supplies the plan, the tooling, and the verification.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development: not every planned agentic capability is implemented yet.

---

## How it works: the goal-execution pipeline

A goal moves through a fixed sequence of phases. Each phase is a real component in the codebase, and the whole run is coordinated by `GoalRunner` in `src/agentic/loop.py`, which composes several mixins (planning, plan execution, plan running, tool dispatch, capability interview, run support, run finalization).

### 1. Mode selection

When a goal arrives, Aidon chooses how to handle it.

- **Plan mode** is the default: the goal goes straight to planning.
- **Ask mode** runs a guided interview that turns your chat answers into a verified spec before any planning happens.
- An **attached spec sheet** can supply the requirements directly.
- **Execute mode** runs straight through without an interview.

The mode is a parameter of the run (`mode`, `question_ask` on `GoalRunner`), and the interview path is driven by `InterviewRunner` in `src/agentic/interview.py`.

### 2. Interview and spec (Ask mode, or an attached sheet)

In Ask mode, `InterviewRunner` asks questions in ordinary chat — not in forms or cards — and fills in what is missing. Answers are recorded as exchanges, and a previous spec can be prefilled so you are not asked the same things twice. Related goals are detected so a follow-up does not restart from zero.

The result is a `Spec` (`src/agentic/spec.py`): a structured goal specification with placeholders, a budget, and a `verify()` method that checks it is complete. The spec can be rendered as a Markdown sheet (`spec_sheet`, `spec_sheet_md`) using a template, and a sheet you attach is parsed back into a spec with `parse_spec_sheet`. The spec is saved to disk and handed to the goal loop as the `spec` argument of `GoalRunner.run`.

### 3. Research and recall

Before planning, Aidon gathers context from two directions.

- **Research** (`src/agentic/research.py`): a `Researcher` fetches URLs and runs research over questions, URLs, and claims, producing a `ResearchReport` made of `Source` objects. The rule is evidence, not assertion — a fact is only accepted if a source excerpt actually contains it. The researcher is configured with an allowlist, grants, parallel tools, local access, and a cache. Web search can be backed by Tavily or SearXNG, and YouTube search, metadata, and transcripts are available through the YouTube Data API.
- **Recall** (`src/memory/memory.py`): hybrid retrieval over past episodes and knowledge. `recall_both` queries episodes and knowledge together, and the retrieved memory context is folded into planning. Retrieval is hybrid — dense vectors plus sparse/keyword signals combined with reciprocal rank fusion — and results are ranked with a retention score so older, less-used points decay.

Planning receives this as `research_context` and `_memory_context`, and can replan after research (`_research_and_replan`).

### 4. Planning as a DAG

`PlanningMixin._plan` builds a plan from the goal, the spec, the research context, recalled memory, trusted skill text, and any failure context from a previous attempt. The plan is not a loose list of steps: it is a **directed acyclic graph** (`src/agentic/dag.py`) whose nodes carry dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step.

The `DAG` object supports `add`, `remove`, `modify`, `reorder`, `validate`, `validate_strict`, `topological_order`, and conversion to plan steps (`to_plan_steps`). Paths are relativized to the run directory so a workflow stays portable. Saved workflows can be composed (`compose_dags`, `combine_dags`) and adapted to a new goal (`adapt_dag`, and the adaptation helpers in `src/agentic/adapt.py`: `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, `adapt_experience`).

### 5. Sandbox execution and verification

`PlanRunMixin._execute_plan` runs the plan. Steps execute in a sandbox (`src/capabilities/sandbox.py`) — a Modal Sandbox, Docker, a local subprocess, or a VM over SSH — inside an isolated workdir with resource limits (memory, processes, file size, CPU seconds) and an explicit network flag. The `Sandbox.isolated()` method reports whether real isolation was achieved, so a run can say so loudly instead of pretending.

Inside the sandbox, `ToolRegistry` (`src/capabilities/tools.py`) is the only set of tools the loop executes directly; adopted plugins add their own tools through `PluginRegistry.call`.

Every step is then **verified by code**, not by the model's opinion (`src/agentic/verify.py`). `verify_plan` checks deliverables against acceptance criteria: files are read back (`read_deliverable`), text is extracted from PDFs, office documents, and binaries, and criteria are checked individually (`check_criterion`). There are purpose-built checks for budgets and currency totals, requested shopping items, and requested exact content. An optional model second opinion exists but is off by default.

Only failed steps are repaired, and repair is capped at a small number of attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `MAX_REPLANS`). `DAGExecutor` (`src/agentic/dag_executor.py`) runs the graph sequentially or in parallel, writes checkpoints per node, distinguishes transient failures, and can `resume` a run from where it stopped.

### 6. Approval — you decide

Before anything consequential goes live, one decision card is presented (`src/interface/approval.py`). `ApprovalGate.ask(kind, title, body)` blocks until a `Decision` comes back. The gate **fails closed on timeout**: if nobody answers, the action does not happen. The same gate is used from the CLI (`_cli_gate`) and for scheduled runs (`_scheduled_gate`), and approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

### 7. Live execution

Only the approved actions run. The live phase executes what was approved, verifies the result, and rolls back on failure. Whether a plan is reversible is computed (`plan_is_reversible`), and file writes can be versioned (`versioned_writes`, `src/agentic/file_versions.py`) so a change can be undone.

### 8. Learning

The run is then persisted. The DAG is saved to a file-based DAG library (`DagStore` in `src/agentic/dag_store.py`, with `save`, `learn`, `list`, `get`, `delete`), and new skills are recorded. The next similar goal recalls and adapts that workflow instead of planning from scratch, which saves tokens and model calls.

An idle self-improvement pass (`run_learn_cycle` in `src/agentic/learn_cycle.py`) consolidates the skill library, and `LifecycleStore` (`src/capabilities/skill_lifecycle.py`) tracks each skill's state by recording successes, failures, and learns.

### Across every step: budgets, trace, and run control

- **Budgets** — `Governor` (`src/agentic/governor.py`) enforces file-based caps on model calls, tokens, and learns per conversation, and fails closed when a cap is reached.
- **Trace** — the run records what happened (`src/agentic/trace.py`), and run statistics are formatted for display (`format_run_stats`).
- **Run control** — runs can be inspected and controlled (`src/interface/run_control.py`), and results are delivered back to the surface the goal came from (`result_delivery.py`, `reply_delivery.py`, `report.py`).

---

## Installation and setup

### What you need

- **Python 3.12+**
- **Ubuntu 22.04** (the documented target environment)
- **Docker** — optional, for the Docker sandbox backend and the container setup
- **A model endpoint and API key** — Aidon talks to a chat/agentic model over HTTP; the endpoint, key, and model name are configured by you
- Optional: **Modal** for the remote sandbox and the decision-model inference endpoint; **Ollama** for local front-end chat; **NVIDIA** acceleration

### Setup

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

### Configuration

Configuration lives in `src/system/config.py`. `Config.load(home)` reads the environment and a `.env` file (`load_dotenv`), `default_home()` resolves the Aidon home directory, and `ensure_home()` creates the directories the app needs — including the workdir, the library directory, and the ingest path. Keys stay in your local Aidon configuration, outside this repository.

Runtime wiring is shared between the CLI and service startup in `src/system/runtime.py`: `_make_memory`, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_run_workspace`, `_run_sandbox`, `_network_available`, and the approval gates. Memory is created lazily (`_LazyMemory`) so it is only initialized when a run actually needs it.

### Docker

`docker/` contains a Dockerfile, build ignore rules, and an opt-in desktop demo launcher. `compose.yaml` is the single Docker Compose file, with standard, development, desktop, and clean-home profiles.

### Where your data goes

There is no central Aidon-hosted service: you run the app and the WebUI on your own computer or server, and the local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution. Integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to their providers.

---

## Usage

### Ways to talk to Aidon

- **WebUI** — `./launch.sh` serves the interface at `http://127.0.0.1:8765/`. The WebUI package (`src/interface/webui*.py`) covers pages, runs, settings, messaging, workflows, and labs.
- **Command line** — `./launch.sh --cli` starts a conversational command-line chat; `src/system/main.py` is the entry point and `src/interface/repl.py` provides the interactive loop.
- **WhatsApp and Slack** — inbound messages are handled by `src/interface/whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, and `slack_polling.py`. You can also approve or reject by replying `approve` or `reject`.
- **v1 API and MCP** — `src/interface/v1.py` exposes an HTTP API, and `src/interface/mcp_server.py` / `mcp_client.py` / `mcp_http.py` / `mcp_oauth.py` provide MCP integration. Playwright MCP is available for browser automation.

### Giving a goal directly

```sh
./launch.sh goal "Plan a dinner for two"
# or, equivalently:
python -m src.system.main goal "Plan a dinner for two"
```

### What happens after you submit a goal

Aidon picks a mode, and if the goal is underspecified it interviews you in chat until it can produce a verified spec. It then researches and recalls relevant context, builds a DAG of steps with deliverables and acceptance criteria, executes those steps in a sandbox, and verifies the results by code — repairing only the failed steps, up to the attempt limit. When a consequential action is about to go live, you get one approval card; if you do not answer in time, the action fails closed. Approved actions run, are verified, and roll back on failure. Finally the DAG and any new skills are persisted, so a similar goal later reuses and adapts them.

You can also attach a spec sheet to supply requirements up front, or run straight through in Execute mode.

---

## Key features

**Natural language and interview as input.** Goals are expressed in plain language, and Ask mode interviews you to fill in missing details, producing a verified spec before planning. This is what lets someone with no programming or AI experience drive an autonomous agent by talking to it. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

**Self-built tools and skills.** Aidon can draft a tool, test it in the sandbox, and adopt it. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns (`scan_plugin`, with blocking types, size limits, name and secret patterns), and adopted only on human approval (`preflight_plugin`, `ask_plugin_approval`, `commit_plugin`). Once adopted, its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

**Human in the loop for decisions.** Every consequential action passes through human review before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired, at most 3 attempts. The approval card fails closed on timeout.

**DAG workflows, saved and reused.** Plans are DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved to a file-based DAG library and can be recalled and adapted to similar goals, reducing repeated planning work over time.

**Evidence-based verification.** Deliverables are checked by reading them back and extracting text from PDFs, office documents, and binaries, then evaluating each acceptance criterion in code. An optional model second opinion is available but off by default.

**Multiple sandbox backends.** Modal Sandbox, Docker, local subprocess, or a VM over SSH, with Bubblewrap used for local isolation. Resource limits and network access are configured per sandbox, and the sandbox reports whether isolation was actually achieved.

**Memory and retrieval.** SQLite with optional FAISS indexes, or Qdrant, with automatic selection that preserves an existing or configured Qdrant store, otherwise preferring SQLite+FAISS and falling back to Qdrant, then plain SQLite. Set `AIDON_MEMORY_BACKEND` to force a backend. Embeddings come from Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled. Memory supports short-term and episodic recording, promotion to long-term, pruning with retention decay, an entity graph, a knowledge base, experience records, and redaction.

**Budgets and governance.** File-based caps on model calls, tokens, and learns per conversation, enforced by a governor that fails closed.

**Optional integrations.** Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation; Three.js and three-vrm for an optional 3D avatar viewer; FFmpeg and Pillow for video and image processing. Each requires its own local configuration or credentials when used.

---

## Models and supporting services

Meta models power the main agentic reasoning and the optional image and speech-to-text features:

- **Muse Spark Open** (Baseten API) — the reasoning engine: goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down.
- **Muse Image 1.0** — generates and edits images and diagrams for workflows that need them, through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware.
- **Muse Voice Transcribe** — speech-to-text, so you can speak to the agent instead of typing.
- **SAM** — segmentation, used for video editing, via the Meta Model API Responses API.

Non-Meta components handle local conversation, decision routing, memory, voice output, and execution:

- **Llama 3.2 via local Ollama** — handles lightweight conversational turns in the configured setup, keeping the more expensive Muse Spark calls focused on agentic planning and tool work. Aidon supports Ollama's native chat API, and the model choice is configurable.
- **Clef 9B** — handles compact routing and ranking decisions, including intent routing and workflow selection. The model ID is configurable; Modal serves the inference endpoint.
- **EmbeddingGemma 2** — local embeddings for retrieval, as described above.
- **Fish Audio** — text-to-speech for spoken output.
- **Modal** — runs the configured remote sandbox and the Clef inference service. Bubblewrap and Docker are supported for local execution, and an SSH connection can target a VM you already operate.

All of these sit behind a single model interface (`src/system/model_client.py`): `ModelClient` defines `chat`, `chat_stream`, and `chat_response`, with `HttpModelClient` for HTTP endpoints, `NativeModelClient` for Ollama's native chat API, `MetaModelAPIClient` for the Meta Model API, and `FakeClient` as a stub that returns a fixed reply for testing without a live endpoint.

---

## Repository layout

Code lives in `src/`, grouped rather than flat. There are no modules at the top level of `src/` — only `__init__.py` and the groups.

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant stores, EmbeddingGemma embeddings, application records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing (Threads and Instagram), plus YouTube search, metadata, and transcripts
- `docker/` — Dockerfile, build ignore rules, and the opt-in desktop demo launcher
- `compose.yaml` — the single Docker Compose file, with standard, development, desktop, and clean-home profiles

---

## Status and roadmap

Aidon was built during a 10-day hackathon and is still under development; components continue to be tested as features are added and deployed. The following are direction only, not implemented in this repository (small parts of the first two exist):

1. **Procedural 3D game-asset generation** — cube, sphere, and cylinder primitives exist; an arbitrary crate, chair, or sword does not yet produce a usable mesh.
2. **A dedicated live toolset** — individual live tools exist (YouTube, webcam); a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet.
3. **A stronger sandbox backend (spike)** — a Tier-2 backend behind the isolation seam, with Bubblewrap staying the default until probes say otherwise.
4. **Deterministic plan validation** — a canonical plan format plus a cross-file validator, so plan, ledger, and deliverables must agree by code before approval.
5. **A biological simulation layer with a fruit fly connectome** — bio-inspired neural circuits, reinforcement learning with reward signals, adaptive neural processes, and emergent decision-making, as a long-term open research question.

---

## Further reading

- [Features](docs/FEATURES.md) — the four hackathon capabilities and Mermaid workflow diagrams
- [Installation](docs/INSTALLATION.md) — prerequisites, setup, and launch
- [Configuration](docs/CONFIGURATION.md) — models, `.env`, and the Aidon home
- [Usage](docs/USAGE.md) — WebUI and messaging, the core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- [Security notes](docs/SECURITY.md) — trust boundaries and safe operation
- [Architecture](docs/ARCHITECTURE.md) — run order, components, storage, and security boundaries
- [Roadmap](docs/ROADMAP.md) — what is built, what is not built yet, and what is post-hackathon

A standalone intro deck is available at `demo/assets/index.html`.