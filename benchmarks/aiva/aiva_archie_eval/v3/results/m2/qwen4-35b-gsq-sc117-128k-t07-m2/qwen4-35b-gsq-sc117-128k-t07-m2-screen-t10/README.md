# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a single-goal agent. You tell it, in plain language, what you want done — as you'd say it to another person — and it works out the steps, runs them, checks its own work, asks you before anything goes live, and keeps what it learned for next time.

It exists because most people who want AI to handle a complex task don't know how to write the prompts or sequence the steps that get a language model to a finished result. Aidon moves that work onto the agent: you state the outcome you want, and the agent plans, builds any tools it needs, validates its output in a sandbox, and reports back with evidence.

Aidon was built for the Meta Global AI Developer Hackathon (all of the code was written between October 26 and November 4, 2026) and is **experimental**: it is under active development, and not every planned capability is implemented yet.

There is no central Aidon-hosted service. You run Aidon and its WebUI on your own computer or server; local memory and sandbox options keep their data on that machine. If you choose Modal, your configured sandbox workdir is sent to Modal for remote execution, and integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to their providers. Your keys stay in your local Aidon configuration, outside this repository.

---

## Requirements

- **Python 3.12+**
- **Ubuntu 22.04** (the documented development target)
- **Docker** — supported for local sandbox execution (optional; also supported: local subprocess execution, Bubblewrap, a Modal remote sandbox, or a VM over SSH)
- Network access for the configured model endpoints and any integrations you enable

Aidon does not require an NVIDIA GPU. Model inference happens over API endpoints (Meta Model API, Baseten, Modal) or through a local Ollama server for the front-end chat model.

---

## Installation and setup

Setup is two scripts. `setup.sh` prepares the environment; then you fill in your own model endpoint, API key, and model name in `$AIDON_HOME/.env` before launching.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh                    # WebUI at http://127.0.0.1:8765/
./launch.sh --cli              # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

The same goal command can be run straight from Python:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

Configuration is loaded from the environment and the `.env` file under the Aidon home directory (`Config.load`, `load_dotenv`, `default_home`). The `.env` file is where you set your model endpoint, key, and model name; other settings — including the memory backend (`AIDON_MEMORY_BACKEND`) — are also controlled there or via the WebUI settings.

A single `compose.yaml` covers Docker use, with **standard**, **development**, **desktop**, and **clean-homes** profiles, and `docker/` holds the Dockerfile, build ignore rules, and the opt-in desktop demo launcher.

### Guides in this repository

- [Features](docs/FEATURES.md) — the four hackathon capabilities and workflow diagrams
- [Installation](docs/INSTALLATION.md) — prerequisites, setup, launch
- [Configuration](docs/CONFIGURATION.md) — models, `.env`, the Aidon home
- [Usage](docs/USAGE.md) — WebUI and messaging, the core loop, spec sheet, tools and plugins, triggers, research, live execution, budgets, trace, v1 API, MCP
- [Security notes](docs/SECURITY.md) — trust boundaries and safe operation
- [Architecture](docs/ARCHITECTURE.md) — run order, components, storage, security boundaries
- [Roadmap](docs/ROADMAP.md) — what is built, and what is not

---

## How Aidon works

A run goes from your goal to a finished, verified result. Each stage below is a real stage of the loop.

### 1. Entry point

You reach Aidon through the WebUI, the command line, or a messaging surface (WhatsApp or Slack). `src/system/main.py` parses your command, loads configuration, and builds the runtime objects: a model client, a sandbox, a memory instance, a web researcher, and an approval gate. From there, `GoalRunner` in `src/agentic/loop.py` owns the run.

### 2. Mode selection and intake

**Plan mode is the default.** If you choose **Ask mode**, Aidon conducts a guided interview in the conversation — not in separate form cards — asking questions until enough is known, then writes a **verified spec** (`InterviewRunner` in `src/agentic/interview.py`, backed by `Spec` and `src/agentic/spec.py`). The spec can also arrive pre-written: you can attach a spec sheet, and Aidon parses it as the source of requirements (`load_attached_spec`). **Execute mode** runs straight through without an interview.

The spec parsing step verifies what it received and can derive budgets, requested items, and exact-content requirements from the text, so downstream checks have something concrete to test against.

### 3. Research and recall

Before planning, Aidon gathers outside context and its own prior experience:

- **Web research** — a researcher fetches and reads sources and assembles a research report of `Source` objects (`src/agentic/research.py`). Facts are admitted only when a fetched source excerpt actually contains them; the model is not taken on assertion.
- **Recall** — memory recall runs over past episodes and knowledge (`Memory.recall_both`), and prior failure lessons contribute notes (`_failure_lessons_note`). Related past goals can be recognized and folded into planning (`_goals_related`, `_composed_plan`).
- Memory is hybrid: dense vectors from a local embedding model, plus keyword/sparse signals, ranked together.

### 4. Planning as a DAG

The agent produces a plan from the goal, the spec, the research context, recalled experience, and the skills available to it (`PlanningMixin._plan`). The plan is not a loose checklist: it is a **directed acyclic graph** (`src/agentic/dag.py`) whose nodes carry dependencies, deliverables, and acceptance criteria, with topological ordering, strict and non-strict validation, and the ability to route each node to an executor.

Research can trigger **replanning** (`_research_and_replan`, capped by a maximum replan count) so that newly found facts change the plan rather than being ignored. Plan guards check the plan before it is trusted.

### 5. Execution in a sandbox

Steps run inside a `Sandbox` (`src/capabilities/sandbox.py`) with a configurable workdir, timeout, and resource limits (memory, processes, file size, CPU seconds), on one of several backends: a **Modal Sandbox**, **Docker**, **Bubblewrap**, a local subprocess, or **a VM over SSH**. The sandbox reports whether it is genuinely isolated rather than silently degrading.

The tools the loop calls directly are the sandbox tools (`src/capabilities/tools.py`) — a registry of tools scoped to the run's workdir, with network access disabled when the environment has no network (`_network_available`). Adopted plugins and skills add further tools through the plugin registry.

### 6. Verification by code

Completion is checked by code, not by the model's opinion (`src/agentic/verify.py`). Verification reads the real deliverable from disk — including text extracted from PDFs, office documents, and other binary files — and evaluates each acceptance criterion against what is actually there. It can derive concrete checks such as currency totals in a budget, requested shopping items, or requested exact content. An optional model second opinion exists but is **off by default**.

### 7. Repair and retry

If verification fails, only the **failed steps** are repaired — never the whole plan — and repair is capped at a maximum number of attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`). The `DAGExecutor` (`src/agentic/dag_executor.py`) runs the graph, writes checkpoints, distinguishes transient failures from real ones, can run independent nodes in parallel, and can **resume a run from where it stopped** rather than starting over. `run_finalization` and `run_support` close the run out and produce a report.

### 8. Human approval before anything live

Every consequential action passes through an **approval gate** (`src/interface/approval.py`, `ApprovalGate.ask`) that presents a decision card and waits for you. The gate **fails closed on timeout**: if you don't answer, nothing goes live. You can also approve or reject by replying `approve` or `reject` on WhatsApp or Slack. A pre-approval gate can settle a decision earlier in the conversation.

### 9. Live execution

Once approved, Aidon executes **only what you approved**, verifies the result, and **rolls back on failure**. Whether a plan is reversible is determined before it runs (`plan_is_reversible`), and versioned file writes are available (`file_versions`) so changes are not silently overwritten.

### 10. Learning

After the run, the DAG and any new skills are persisted. `DagStore` (`src/agentic/dag_store.py`) keeps a file-based library of workflows, and saved workflows can be **recalled and adapted** to a similar new goal (`adapt.py`) — terms and arguments are rewritten for the new goal instead of the old workflow being replayed blindly, which saves tokens and model calls on the next run. A `learn_cycle` improves the skill library during idle time, under its own daily governor limit.

### Budgets and oversight throughout

A **Governor** (`src/agentic/governor.py`) keeps file-based caps on model calls, tokens, and learns per conversation, and fails closed when a cap is reached. Budgets, an elapsed-time timer, and a trace of the run are maintained alongside the loop, and run control lets you watch and steer a run from the interface layer.

---

## Usage

Talk to Aidon the way you would talk to a person. On any surface, give it a goal in natural language.

**In the WebUI** (default, at `http://127.0.0.1:8765/`), start a conversation and state your goal. The WebUI covers chat, capabilities, settings, runs, messaging configuration, and workflows.

**On the command line:**

```sh
./launch.sh --cli                                  # conversational chat
./launch.sh goal "Plan a dinner for two"           # one-shot goal
python -m src.system.main goal "Plan a dinner for two"
```

**On WhatsApp or Slack:** send the same conversation through the message surfaces, including approval — reply `approve` or `reject`.

**Choosing a mode:** Plan mode is the default. Ask mode runs the guided interview and produces a verified spec before planning. Execute mode runs straight through. You can attach a spec sheet to supply requirements directly.

**After you give a goal:** Aidon researches and recalls, builds a DAG plan, executes and verifies it in the sandbox, repairs only what failed, then shows you a decision card before any live action. Approve it, reject it, or let it time out — in the timeout case, nothing goes live. The run finishes with a verified result and a stored workflow.

Aidon also exposes a **v1 HTTP API** and an **MCP server** in its interface layer, and supports **triggers** and a **scheduler** so goals can be run on a schedule or from a trigger rather than by hand.

---

## Key features

**Plain-language goals and interviews.** State your goal in natural language in chat, on WhatsApp or Slack, or on the CLI. In Ask mode, Aidon interviews you to fill in missing details and turns your answers into a verified spec, so non-programmers can drive the agent by talking to it.

**Grow its own capabilities.** Aidon drafts new tools and skills and tests them in the sandbox before adopting them. A tool plugin is a directory containing a manifest and module files; it is sandbox-tested, scanned for unsafe patterns, and adopted **only on human approval** — after which its tools are usable immediately, in the current run and in every later run (`preflight_plugin`, `scan_plugin`, `plugin_acceptance`, `PluginRegistry.adopt`). Skills move through a candidate → validated → trusted lifecycle, and only **trusted** skills enter plan prompts (`skill_lifecycle.py`, `skill_library.py`).

**Human in the loop, failing closed.** Every consequential action passes a human decision card before it goes live; the card fails closed on timeout; approvals work in the UI and by message reply; live work is verified and rolled back on failure.

**DAG workflows, saved and reused.** Plans are graphs of steps with dependencies, deliverables, and acceptance criteria. Successful workflows are saved to a DAG library and adapted to similar goals instead of re-planned from scratch. Saved graphs can be edited and managed through the WebUI.

**Evidence-based verification.** Deliverables are checked by reading what is actually on disk — including extracted text from PDF and office files — against each acceptance criterion, with derived checks for budgets, requested items, and exact content. The optional model verifier is off by default.

**Isolated, resource-limited execution.** Modal, Docker, Bubblewrap, local subprocess, or SSH to your own VM, with timeouts and resource ceilings, and explicit reporting when isolation is not available.

**Memory with recall and retention.** SQLite with optional FAISS CPU indexes, or Qdrant. Opening EmbeddingGemma 2 embeddings runs locally through Sentence Transformers and PyTorch; backend preference is SQLite+FAISS, falling back to Qdrant and then plain SQLite, and `AIDON_MEMORY_BACKEND` forces a choice. Optional FastEmbed/SPLADE adds learned sparse retrieval, with keyword vectors used when it is off. Memory includes conversation context, episodic records, promotion into long-term memory, retention decay and pruning, redaction, and an entity graph.

**Research with sources.** Web search (Tavily or SearXNG) and YouTube search, metadata, and transcripts feed a research report; only facts present in a fetched excerpt are used.

**Median oversight.** File-based governor caps on calls, tokens, and learns, plus budgets, timing, and trace output for each run.

**Media and integrations.** Image generation and editing (as a tool, not as the agent), charts and document generation, audio and voice, video processing, SAM segmentation for video editing, GitHub and Gmail tools, webcam and computer-use tools, Unity, Playwright MCP for browser automation, FFmpeg and Pillow for media processing, and one-way social publishing to Threads and Instagram. Each integration needs its own local configuration or credentials when you use it.

---

## Models and services

Aidon puts Meta models at the centre of its agentic work, with other services handling conversation, routing, memory, voice output, and execution.

Meta models:
- **Muse Spark Open** (via Baseten API) — the reasoning engine: goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases may use a fast model tier to keep costs down.
- **Muse Image 1.0** — generates and edits images and diagrams for workflows that need one, as a tool, approval-gated and credit-aware.
- **Muse Voice Transcribe** — speech-to-text, so you can speak to Aidon instead of typing.
- **SAM** — segmentation for video editing, via the Meta Model API Responses API.

Supporting stack:
- **Llama 3.2 served by a local Ollama** handles lightweight conversational turns, keeping expensive agentic calls focused on planning and tool work. Ollama's native chat API is supported and the model is configurable.
- **Clef 9B** handles compact routing and ranking decisions such as intent routing and workflow selection; the modal ID is configurable and Modal serves the Clef endpoint.
- **EmbeddingGemma 2** (`google/embeddinggemma-2`) loaded locally through Sentence Transformers and PyTorch for embeddings.
- **Fish Audio** for text-to-speech.
- **Modal** runs the configured remote sandbox and the Clef inference service.

Model clients in `src/system/model_client.py` present one interface over all of these (`HttpModelClient`, `NativeModelClient` for Ollama's chat API, `MetaModelAPIClient`, and a `FakeClient` for tests), with a model router behind them.

---

## Where the code lives

Code is grouped under `src/`, not laid out flat:

- `src/system/` — configuration, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant stores, embeddings, records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing (Threads, Instagram) plus YouTube search, metadata, and transcripts

Plus `docker/` for the Dockerfile and desktop demo launcher, and `compose.yaml` for Docker profiles. `src/` has no top-level modules — only `__init__.py` and the groups above.

---

## Post-hackathon direction (not built yet)

These are ideas for direction, not present features:

1. **Procedural 3D game-asset generation** — cube, sphere, and cylinder primitives exist, but asking for an arbitrary crate, chair, or sword does not yet yield a usable mesh.
2. **A dedicated live toolset** — individual live tools exist; a dedicated live toolset as a subsystem, separate from sandbox tools, does not yet.
3. **A stronger sandbox backend (spike)** — a Tier-2 backend behind the isolation seam, with Bubblewrap staying the default until the probes say otherwise.
4. **Deterministic plan validation** — a canonical plan format plus a cross-file validator so plan, ledger, and deliverables must agree by code before approval.
5. **A biological simulation layer with a fruit fly connectome** — bio-inspired circuits, reinforcement learning with reward signals, adaptive processes and emergent decision-making as a longer-term research direction.