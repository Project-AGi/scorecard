# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an agent you talk to. You give it one goal in plain language — "plan a dinner for two", "build me a chart of these numbers", "make a short video from these clips" — and Aidon works out the rest: how to research it, what steps are needed, what each step must produce, how to check that it worked, and what needs your permission before anything goes live.

It exists because many people want AI to carry out complex tasks but don't know how to write effective prompts or to sequence the steps themselves. Aidon takes that burden off the user: you state the outcome you want, and the agent plans the workflow, builds any capabilities it is missing, runs its work in a sandbox, verifies the result with code, asks you before acting for real, and remembers the workflow so a similar goal later costs less time and fewer tokens.

Everything runs on your own machine or server — there is no central Aidon-hosted service. Keys stay in your local Aidon configuration, outside the repository.

---

## How it works: the goal-execution pipeline

The whole flow lives in the goal loop (`src/agentic/loop.py`, class `GoalRunner`) and is assembled at start-up by `src/system/main.py` with helpers from `src/system/runtime.py`. In order:

### 1. Start-up and wiring

`Config` (`src/system/config.py`) loads settings from the environment and from `$AIDON_HOME/.env` and creates the home directory. `main.py` parses the command line, then `runtime.py` builds the pieces the loop needs:

- a **model client** (`src/system/model_client.py`) — one interface (`chat`, `chat_stream`, `chat_response`) with several implementations behind it, including an HTTP client and a native-endpoint client, plus a `FakeClient` for tests;
- a **sandbox** (`src/capabilities/sandbox.py`) and an **execution backend**;
- a **tool registry** (`src/capabilities/tools.py`) — the only tools the loop executes directly;
- **memory** (`src/memory/memory.py`), created lazily so it is only paid for when used;
- a **governor** (`src/agentic/governor.py`) enforcing file-based caps on calls, tokens, and learns, failing closed;
- an **approval gate** (`src/interface/approval.py`), which is how the human gets a say.

All of these are handed to `GoalRunner`, along with the conversation id, mode, budgets, trace, plugins, and optional research/deep-research helpers.

### 2. Understanding the goal and choosing a mode

The goal is interpreted before any planning. **Plan mode is the default.** The alternatives:

- **Ask mode** runs a guided interview (`src/agentic/interview.py`, `InterviewRunner`). The agent asks questions in chat — not in cards — records each exchange, prefills what it can from previous answers, and produces a **spec**.
- A **spec sheet** can be supplied directly: `Spec` (`src/agentic/spec.py`) is the goal specification model, with `verify()`, Markdown rendering (`spec_sheet`, `spec_sheet_md`), budget parsing, and `parse_spec_sheet()` for reading an attached sheet.
- **Execute mode** runs straight through.

The result of this stage is a verified spec (or a goal plus recalled context) that the planner consumes.

### 3. Research and recall

Two things happen before planning, and Aidon prefers evidence over assertion:

- **Research.** `Researcher` (`src/agentic/research.py`) fetches pages and produces a `ResearchReport` of `Source`-backed claims. Facts are only kept when a source excerpt actually contains them. Web search can be backed by Tavily or SearXNG, and YouTube search/metadata/transcripts live in `src/social/youtube*.py`. A deeper research mode is available via `make_deep_researcher` in `runtime.py`.
- **Recall.** `Memory` (`src/memory/memory.py`) does hybrid recall over past episodes and knowledge (`recall`, `recall_both`), backed by EmbeddingGemma 2 embeddings loaded through Sentence Transformers/PyTorch (`src/memory/embedder.py`) and a vector store chosen automatically: SQLite (+ optional FAISS CPU indexes) preferred, Qdrant as an alternative or fallback, plain SQLite as the last resort; `AIDON_MEMORY_BACKEND` forces a choice. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is off.

### 4. Planning as a DAG

`PlanningMixin._plan()` in `src/agentic/planning.py` turns the goal, spec, research context, recalled experience, failure lessons, and any trusted skill text into a plan of **steps with deliverables and acceptance criteria** — not a loose list. The same module can **replan** after research (`_research_and_replan`) and can supply a fallback plan for image-edit goals.

The plan is represented as a **directed acyclic graph** (`src/agentic/dag.py`): `DAGNode` and `DAG` support add, remove, modify, reorder, `validate()`/`validate_strict()`, `topological_order()`, `to_plan_steps()`, level computation, path relativisation, and `dag_from_experience()`. If a similar past workflow is recalled, `adapt.py` and `DAG.adapt_dag()` generalize the old nodes and instantiate them for the new goal instead of replaying them blindly. Saved DAGs are stored file-based in `DagStore` (`src/agentic/dag_store.py`) for listing, saving, learning, and deleting — this is also what the WebUI DAG editor uses.

### 5. Execution in a sandbox

`PlanRunMixin._execute_plan()` (`src/agentic/plan_run.py`) coordinates plan-wide validation, repair, and execution. `DAGExecutor` (`src/agentic/dag_executor.py`) runs the graph in dependency order, sequentially or in parallel (`execute_parallel`, `resolve_parallel_workers`), writing checkpoints per node so a run can be **resumed** after a crash.

Work runs isolated in a `Sandbox` (`src/capabilities/sandbox.py`) inside a workdir, with timeout, memory, process-count, file-size, and CPU-second limits, and with resource limits applied at run time. Backends available to Aidon: **Modal Sandbox**, **Docker**, **subprocess/Bubblewrap**, or a **VM over SSH** that you already operate. `ToolRegistry.call()` dispatches the tools the loop may use, with writes confined to the workdir and optional versioned writes.

Only **failed** steps are repaired, and at most **3 attempts** (`MAX_ATTEMPTS`, with a cap on plan repairs).

### 6. Verification by code

`verify_plan()` in `src/agentic/verify.py` checks the workdir against the deliverables and criteria using evidence, not the model's own claims: it resolves names inside the workdir, reads deliverables, extracts text from PDF, Office, and binary files, and evaluates criteria such as budget/currency totals, requested shopping items, and requested exact content. A **model second opinion** is optional and off by default, and a critic mode can be requested.

### 7. Human approval

`ApprovalGate.ask(kind, title, body)` (`src/interface/approval.py`) presents **one decision card before any live action** and returns a `Decision`. The card **fails closed on timeout** — no approval means no live action. Approvals can also be given by replying `approve` or `reject` over WhatsApp or Slack.

### 8. Live execution and rollback

After approval, Aidon executes only what was approved, verifies the outcome, and **rolls back on failure** (the loop tracks whether a plan is reversible via `plan_is_reversible`). Results are summarised and delivered (`delivery_summary`, `result_delivery`, `report` in the interface group).

### 9. Learning and reuse

The completed run is persisted so the next similar goal reuses and adapts it, saving tokens and calls:

- the **DAG** is saved (`DagStore.learn`, and `dag_from_experience` for later adaptation);
- **experience** and **failure lessons** are recorded in memory;
- **new tools and skills** are adopted into the library, and only **trusted** skills enter plan prompts;
- an idle **learn cycle** (`src/agentic/learn_cycle.py`) consolidates the skill library under a governor cap;
- a `RunReport` and run stats (`format_run_stats`) summarise what was spent.

---

## Installation and setup

### What you need

- **Python 3.12+** (the project targets Ubuntu 22.04).
- An **API endpoint, key, and model name** for your agentic model — in the deployed setup this is **Muse Spark Open** served from Baseten.
- **Local Ollama** serving **Llama 3.2** for the front-end chat experience (lightweight conversational turns), which keeps the more expensive agentic calls focused on planning and tool work. Aidon uses Ollama's native chat API; the model is configurable.
- Optional, depending on what you want to enable:
  - **Modal** for the remote sandbox and for the **Clef 9B** decision model (intent routing and workflow selection);
  - **Docker** (the repo ships `docker/Dockerfile` and `compose.yaml` with standard, development, desktop, and clean-home profiles);
  - **Meta Model API** for **Muse Image 1.0** (images/diagrams), **Muse Voice Transcribe** (speech-to-text), and **SAM** segmentation for video editing;
  - **Fish Audio** for text-to-speech output;
  - **Tavily or SearXNG** for web search, and the **YouTube Data API**, **Gmail API**, and **Slack API** for their respective features;
  - **Playwright MCP** for browser automation; **FFmpeg** and **Pillow** for video and image processing; **Three.js** and **three-vrm** for the optional 3D avatar viewer.
  These integrations need their own local configuration or credentials when used.

### Setup and launch

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

The entry point can also be invoked directly:

```sh
python -m src.system.main goal "..."
```

Configuration lives in `$AIDON_HOME/.env` and is loaded by `Config.load()`. Keys stay outside the repository. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to their providers.

---

## Usage

### Ways to talk to Aidon

The same conversation works over several surfaces, all in `src/interface/`:

- **WebUI** — the default interface, at `http://127.0.0.1:8765/`, with pages, runs, workflows/DAG editing, settings, and messaging.
- **Command line** — `./launch.sh --cli` for conversational chat, or `./launch.sh goal "..."` for a single goal.
- **WhatsApp** and **Slack** — including approvals by replying `approve` or `reject`.

There is also a **v1 API** and an **MCP** server/client in the interface group, plus **triggers** and a **scheduler** for starting work without a live conversation.

### Giving a goal

Type or speak the goal. Voice input is available when voice is on: **Muse Voice Transcribe** does speech-to-text through a transcribe tool, and **Fish Audio** provides speech output. If a workflow needs an image or diagram, **Muse Image 1.0** is called as a tool — not as the agent — with generation approval-gated and credit-aware.

You can also attach a **spec sheet** to supply requirements directly, or choose **Ask mode** to be interviewed until a verified spec exists.

### What happens after

Aidon chooses a mode, recalls and researches, plans a DAG, runs it in a sandbox, verifies by code, and then shows you **one approval card** before anything live. You approve or reject. Approved work runs, is verified, and rolls back on failure. The DAG and any new skills are persisted, so the next similar goal reuses and adapts them.

---

## Key features

- **Natural language and interview as input.** Goals are understood in plain language, and Ask mode interviews you to fill in missing details, producing a verified spec before planning. People without programming or AI experience can drive an autonomous agent simply by talking to it.
- **Plans as DAGs, not lists.** Steps carry dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step.
- **Workflow reuse and adaptation.** Eligible successful workflows are saved and can be recalled and adapted to similar goals, cutting repeated planning work.
- **Sandbox-first execution.** Work runs in Modal Sandbox, Docker, subprocess/Bubblewrap, or over SSH on your own VM, with resource limits and crash-resume checkpoints.
- **Verification by code, with repair.** Deliverables and criteria are checked against real artifacts; only failed steps are repaired, at most 3 attempts.
- **Human in the loop.** Every consequential action passes one approval card, which fails closed on timeout; approvals can come from the WebUI, CLI, WhatsApp, or Slack.
- **Grows its own capabilities.** A tool plugin is a directory with a manifest and module files: it is preflighted and sandbox-tested, scanned for unsafe patterns, and adopted only on human approval — after which its tools are usable immediately in the current run and in every later goal. Skills follow a **candidate → validated → trusted** lifecycle, and only trusted skills enter plan prompts.
- **Budgets and governance.** A governor enforces per-conversation caps on calls, tokens, and learns, and fails closed.
- **Memory and RAG.** Hybrid dense/sparse retrieval over episodes and knowledge, with SQLite+FAISS or Qdrant stores, an entity graph, knowledge base, experience records, and redaction.
- **Research with sources.** Facts come with sources; claims without a supporting excerpt are not kept.
- **Capability modules.** Beyond the core loop, `src/capabilities/` provides search, voice, GitHub, email/Gmail, image generation, charts, documents and ebook generation, Unity, video processing with SAM segmentation, Playwright MCP, webcam and live tools, and the sandbox/plugin machinery. `src/social/` handles one-way publishing to Threads and Instagram plus YouTube search, metadata, and transcripts.
- **Runs on your own hardware.** No central Aidon-hosted service; local model, memory, and sandbox options keep their data on your machine.

---

## Code layout (for developers)

Code lives in `src/`, grouped rather than flat — `src/` has no top-level modules, only `__init__.py` and the groups:

- `src/system/` — configuration, model client, CLI parsing and WebUI launch, runtime construction, and `main.py`, the entry point.
- `src/agentic/` — the goal loop, DAG, adaptation, planner, verification, validator, interview, research, budgets, trace, and run types.
- `src/memory/` — memory stores (SQLite/FAISS and Qdrant), embeddings, conversations, entity graph, knowledge base, experience, and redaction.
- `src/capabilities/` — sandbox and execution, tools/plugins/skills, search, voice, and the capability modules listed above.
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control.
- `src/social/` — one-way social publishing and YouTube helpers.
- `docker/` and `compose.yaml` — container build and Compose profiles.

Further documentation lives in `docs/`: `FEATURES.md`, `INSTALLATION.md`, `CONFIGURATION.md`, `USAGE.md`, `SECURITY.md`, `ARCHITECTURE.md`, and `ROADMAP.md`.

---

## Status

Aidon is **experimental** and under active development. The entire codebase was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), and not all planned agentic capabilities are implemented yet — components continue to be tested as features are added. The roadmap documents what is built, what is not built, and what is post-hackathon direction rather than shipped code.

Licensed under Apache-2.0.