# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an agent you talk to in plain language. You give it one goal — "plan a dinner for two", "make a chart of these numbers", "edit this video" — and Aidon works out the rest: it asks for whatever is missing, researches, writes a plan, runs the work in a sandbox, checks the result with code, asks you to approve anything that goes live, and remembers the workflow so the next similar goal is cheaper.

It exists because many people want AI to handle complex tasks but don't know how to write effective prompts or how to guide an AI through the necessary steps. Aidon's answer is to let the AI figure out the workflow itself, while using as little time and tokens as possible, and to keep a human in the loop for every consequential decision.

Aidon was built from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still experimental: components are being tested as features are added, and not all planned agentic capabilities are implemented yet. There is no central Aidon-hosted service — you run the app and WebUI on your own computer or server, and local model, memory, and sandbox options keep their data on that machine.

---

## How it works: the goal-execution pipeline

A run goes through the same seven stages every time. The entry point is `src/system/main.py`, which builds a `Config`, a model client, a `Sandbox`, a memory store, and an approval gate, then hands the goal to `GoalRunner` in `src/agentic/loop.py`.

### 1. Choose a mode

**Plan mode is the default.** You can instead choose **Ask mode**, a guided interview that turns your chat answers into a verified spec (`InterviewRunner` in `src/agentic/interview.py`, with the `Spec` model and Markdown spec sheet in `src/agentic/spec.py`). An attached spec sheet can also supply the requirements directly, and **Execute mode** runs straight through without an interview. The same conversation works in the WebUI, on WhatsApp or Slack, or on the command line.

### 2. Research and recall

Before planning, Aidon gathers context. `Researcher` (`src/agentic/research.py`) fetches pages and produces a `ResearchReport` of `Source`-backed facts — facts are kept only if a source excerpt actually contains them, not because the model asserted them. Web search (Tavily or SearXNG) and YouTube are the research sources. In parallel, memory recall (`Memory` in `src/memory/memory.py`) does hybrid retrieval over past episodes and knowledge: dense vectors from EmbeddingGemma 2, plus sparse keyword vectors (or FastEmbed/SPLADE when enabled), fused with reciprocal rank fusion. Recall is budgeted (`recall_budget.py`) and the context policy decides what actually enters the prompt.

### 3. Plan

`PlanningMixin` (`src/agentic/planning.py`) builds the plan with the agentic model, using the spec, the research context, recalled experience, failure lessons, and any trusted skills. The plan is not a loose list of steps: it is a **directed acyclic graph** (`DAG`, `DAGNode` in `src/agentic/dag.py`) whose nodes carry dependencies, deliverables, and acceptance criteria. The DAG can be validated (`validate`, `validate_strict`), topologically ordered, and converted to plan steps. If research changes the picture, `_research_and_replan` revises the plan (bounded by `MAX_REPLANS`).

### 4. Sandbox execution and verification

`PlanRunMixin` (`src/agentic/plan_run.py`) executes the plan through `DAGExecutor` (`src/agentic/dag_executor.py`), which supports sequential and parallel execution, crash-resume checkpoints, and transient-error detection. Commands run in a `Sandbox` (`src/capabilities/sandbox.py`) with a workdir, timeout, memory, process, file-size, and CPU limits, on one of the supported backends: **Modal Sandbox, Docker, subprocess, or a VM over SSH** (Bubblewrap is the local isolation backend). Only the tools in `ToolRegistry` (`src/capabilities/tools.py`) are executed directly by the loop.

Results are verified by code, not by assertion: `verify_plan` in `src/agentic/verify.py` reads deliverables (including PDF, Office, and binary text extraction), checks ledger totals, currency criteria, requested shopping items, and exact-content criteria. An optional model second opinion exists but is off by default. Only failed steps are repaired, at most 3 attempts (`MAX_ATTEMPTS`), and plan repairs are separately capped (`MAX_PLAN_REPAIRS`).

### 5. Approve (you)

Before anything goes live, `ApprovalGate` (`src/interface/approval.py`) presents one decision card — `ask(kind, title, body)` returning a `Decision`. The card **fails closed on timeout**: no approval means no live action. You can also approve by replying `approve` or `reject` on WhatsApp or Slack.

### 6. Live

Only the approved actions run live. Aidon verifies the result and rolls back on failure, so the agent's autonomy never outruns its owner's consent.

### 7. Learn

The run's DAG and any new skills are persisted. `DagStore` (`src/agentic/dag_store.py`) keeps a file-based DAG library used by the WebUI DAG editor; `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags` let a saved workflow be recalled and adapted to a similar goal instead of replayed blindly (`adapt.py` generalizes and re-instantiates nodes and tool arguments). `learn_cycle.py` runs an idle self-improvement pass over the skill library. The next similar goal reuses and adapts, saving tokens and calls.

Throughout the run, a `Governor` (`src/agentic/governor.py`) enforces file-based caps on model calls, tokens, and learns, and fails closed; budgets, trace, metrics, and elapsed timing are tracked alongside.

---

## Installation and setup

**What you need**

- Python 3.12+ (Ubuntu 22.04 is the reference environment).
- An API endpoint, key, and model name for your agentic model — Muse Spark Open via the Baseten API in the reference setup.
- Optional, depending on what you use: Ollama (local Llama 3.2 chat), Modal (remote sandbox and Clef inference), Docker, Qdrant, Tavily or SearXNG, Fish Audio, Gmail/Slack/YouTube credentials, FFmpeg and Pillow.

**Commands**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and a `.env` file under your Aidon home (`Config.load` in `src/system/config.py`); keys stay in that local configuration, outside the repository. `AIDON_MEMORY_BACKEND` forces a memory backend (`sqlite-faiss`, `sqlite`, or `qdrant`); otherwise an existing/configured Qdrant store is preserved, SQLite+FAISS is preferred, and Qdrant then plain SQLite are fallbacks. A `docker/` directory and a single `compose.yaml` provide standard, development, desktop, and clean-home profiles if you prefer containers.

---

## Usage

**Ways to talk to Aidon**

- **WebUI** — `./launch.sh` serves the interface at `http://127.0.0.1:8765/`, including runs, settings, workflows, and the DAG editor.
- **WhatsApp or Slack** — the same conversation, including approvals by replying `approve` or `reject`.
- **Command line** — `./launch.sh --cli` for conversational chat, or a direct goal:

```sh
./launch.sh goal "Plan a dinner for two"
# equivalent to:
python -m src.system.main goal "Plan a dinner for two"
```

- **API surfaces** — the interface layer also exposes a v1 HTTP API and MCP server/client modules.

**What happens after you give a goal**

Aidon picks a mode (Plan by default, Ask for an interview that produces a verified spec, or Execute to run straight through), researches and recalls relevant context, builds a DAG plan with steps, deliverables, and acceptance criteria, executes it in the sandbox and verifies it by code, repairs only failed steps (up to 3 attempts), then shows you one approval card before any live action. After you approve, it runs the approved work live, verifies, and rolls back on failure. Finally it saves the DAG and any new skills so the next similar goal reuses and adapts them.

---

## Key features

- **Natural language and interview as input.** Goals in plain language, plus a guided interview that fills in missing details, so people without programming or AI experience can drive an autonomous agent by talking to it. A spec sheet can be attached to supply requirements.
- **Plans as DAGs.** Steps carry dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. Eligible successful workflows are saved and can be recalled and adapted to similar goals.
- **Human-in-the-loop approval.** Every consequential action passes through human review before it goes live, with verification and rollback on failure. The approval card fails closed on timeout.
- **Self-grown tools and skills.** A tool plugin is a directory with a manifest and module files: it is drafted, tested in the sandbox, scanned for unsafe patterns (`plugin_scan.py`), and adopted only on human approval — after which its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle (`skill_lifecycle.py`), and only trusted skills enter plan prompts.
- **Sandboxed execution with code verification.** Modal Sandbox, Docker, subprocess, or a VM over SSH; resource limits; deliverables read and checked by code, with an optional model second opinion that is off by default.
- **Memory and RAG.** Episodic and knowledge collections, conversation history and context, entity graph, knowledge base, experience records, redaction, retention and pruning, and promotion from episodic to long-term memory — over SQLite, SQLite+FAISS, or Qdrant, with EmbeddingGemma 2 embeddings.
- **Budgets and governance.** File-based caps on calls, tokens, and learns that fail closed, plus budgets, trace, and run metrics.
- **Capability surface.** Charts, documents and docgen, email and Gmail, GitHub tools, image generation, video processing, SAM segmentation, Unity, Playwright MCP browser automation, webcam, voice, and one-way social publishing to Threads and Instagram with YouTube search, metadata, and transcripts. Each optional integration needs its own local configuration or credentials.

---

## Models and services

- **Main agentic model:** Muse Spark Open (Baseten API) — goal understanding, interviewing, plan and DAG construction, recall and adaptation, repair, and verification. Lightweight phases can use a fast model tier to keep costs down.
- **Front-end chat:** Llama 3.2 served locally through Ollama, for conversational turns.
- **Decision model:** Clef 9B (served by Modal) for compact routing and ranking, including intent routing and workflow selection.
- **Speech:** Muse Voice Transcribe for speech-to-text; Fish Audio for text-to-speech.
- **Images:** Muse Image 1.0, as a tool rather than as the agent, approval-gated and credit-aware.
- **Segmentation:** SAM, via the Meta Model API Responses API.
- **Embeddings:** Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch.

Model access goes through one interface with several clients (`HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, and `FakeClient` for tests) in `src/system/model_client.py`.

---

## Where to read more

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams.
- `docs/INSTALLATION.md` — prerequisites, setup, and launch.
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home.
- `docs/USAGE.md` — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- `docs/SECURITY.md` — trust boundaries and safe operation.
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries.
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon.

Code lives in `src/`, grouped by role: `src/system/` (config, model client, entry point), `src/memory/` (stores, embeddings, records, entity graph, KB, experience, redaction), `src/agentic/` (goal loop, DAG, adapt, interview, validation, budgets, trace, research), `src/interface/` (WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), `src/capabilities/` (sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video), and `src/social/` (publishing and YouTube).