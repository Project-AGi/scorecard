# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a self-hosted agent that you talk to in plain language. You give it **one goal** — “Plan a dinner for two”, “Research this topic and write me a report” — and Aidon works out the rest: it figures out what needs to happen, asks you only when something is genuinely missing, plans the work as a dependency graph, runs it in a sandbox, checks the result with code, asks for your approval before anything goes live, and remembers the workflow so the next similar goal starts from what it already learned.

It exists because many people want AI to finish complex tasks but do not want to learn prompt engineering or hand-hold an agent through every step. Aidon moves that work onto the agent: you state the outcome you want, and the agent proposes and validates the path to it, while keeping a human in the loop for the decisions that actually matter.

> **Status:** experimental. Aidon was written from scratch between October 26 and November 4, 2026 for the Meta Global AI Developer Hackathon, and components are still being tested as features land. Not every planned capability is implemented.
>
> Aidon has **no Aidon-hosted service**. You run the app and its Web UI on your own computer or server; keys stay in your local Aidon configuration, outside the repository.

---

## How it works

The flow below is the goal loop: `src/system/main.py` starts a run, `src/agentic/loop.py` (`GoalRunner`) drives it, and the rest are the pieces it calls.

### 1. Starting up and talking to the agent

`main.py` parses command-line arguments (`cli_parser`), loads `Config` (`src/system/config.py`) from your environment and from `$AIDON_HOME/.env`, and makes sure the Aidon home exists (workdir, library dir, ingest path). It then either launches the Web UI (`interface/cli_webui`) or runs a goal directly. Before the loop starts, helpers in `src/system/runtime.py` build the pieces the run needs: the memory store (created lazily by `_LazyMemory`), the `Governor`, the `Sandbox`, the web researcher, and the approval gate.

Model access goes through one interface with several implementations (`src/system/model_client.py`): `MetaModelAPIClient` for Muse Spark Open (inference via Baseten), `HttpModelClient`, `NativeModelClient` for Ollama’s native chat API (used for the lightweight front-end chat in the deployed setup), and a `FakeClient` that returns a fixed reply. `ChatResponse` parses native and OpenAI-style tool calls and can carry images (`image_message`, `image_file_message`).

### 2. Choosing a mode

- **Plan mode** is the default: you state a goal in natural language and the agent plans and executes.
- **Ask mode** runs a guided interview (`src/agentic/interview.py`). `InterviewRunner` asks a bounded number of questions in chat, pre-fills what it can from a previous goal, records the exchanges, and writes a spec.
- An **attached spec sheet** skips the interview: the sheet is parsed (`Spec.parse_spec_sheet`) and loaded through `InterviewRunner.load_attached_spec`.
- **Execute mode** runs straight through without an interview.

Either way the requirements end up in a `Spec` (`src/agentic/spec.py`), which has a `verify()` step, a rendered Markdown sheet (`spec_sheet`, `spec_sheet_md`), and a parsed budget (`_parse_budget`) so the run can respect what you asked for.

### 3. Recall and research

Before planning, the agent looks at what it already knows and, when the goal needs outside facts, at the outside world.

`Memory.recall_both` (`src/memory/memory.py`) does hybrid recall over past episodes and knowledge for the planning prompt; `PlanningMixin` builds query variants and pulls the relevant context. Research is source-bound: `src/agentic/research.py` (`Researcher.fetch` / `Researcher.research`) retrieves pages (with an allowlist, per-request grants, caching, and parallel fetches) and returns `Source` objects plus a `ResearchReport`. Facts enter the plan only when a source excerpt actually contains them — the agent does not plan on model assertions. YouTube search, metadata, and transcripts live in `src/social/`.

### 4. Planning as a DAG

`PlanningMixin._plan()` turns the goal, the spec, the research report, memory context, failure lessons, and trusted skills into a `Plan` made of `Step`s — each with deliverables and acceptance criteria. Plans are structured, not a loose list: `src/agentic/dag.py` represents the workflow as a directed acyclic graph (`DAG`, `DAGNode`) that can be validated (`validate`, `validate_strict`), topologically ordered (`topological_order`), grouped into levels, and converted to plan steps (`to_plan_steps`). If research changes the picture mid-run, `_research_and_replan` revises the plan (bounded by `MAX_REPLANS`).

### 5. Sandbox execution

`GoalRunner.run()` hands the plan to `PlanRunMixin._execute_plan`, and `DAGExecutor` (`src/agentic/dag_executor.py`) walks the graph node by node — sequentially (`execute`) or in parallel (`execute_parallel`) — using `route_executor` to pick how each node runs. Every node result is checkpointed, so `resume()` can pick an interrupted or crashed run back up from `partial_results()` instead of starting over.

Each step actually executes through the tool registry (`src/capabilities/tools.py`) inside the run’s confined workdir, with the sandbox (`src/capabilities/sandbox.py`) enforcing a timeout and resource limits (memory, process count, file size, CPU seconds), a configurable network flag, and an isolation requirement. Supported backends are **Modal Sandbox**, **Docker**, a local **subprocess** (bubblewrap-isolated where available), or a VM you reach over **SSH**.

### 6. Verification by code, repair only what failed

Results are checked by code, not by the model’s opinion: `verify_plan(workdir, deliverables, criteria)` with `check_criterion` and `read_deliverable`, which extracts text from PDF, Office, and binary artifacts to confirm deliverables really exist and really satisfy the acceptance criteria. There are purpose-built checks for things like budget totals and requested items. An optional model second opinion exists but is **off by default**. When a step fails, only that step is repaired, with hard caps (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS` — at most 3 attempts on failed steps).

### 7. Your approval

Nothing consequential runs live without you. `src/interface/approval.py` builds one decision card via `ApprovalGate.ask(kind, title, body)` and waits for a `Decision`. The gate **fails closed on timeout** — no answer means no live action. On WhatsApp or Slack you can approve or reject by replying `approve` or `reject`.

### 8. Live execution

Only the actions you approved are executed. The agent verifies the outcome and rolls back if a step fails, so autonomy never outruns your consent.

### 9. Learning

After a successful run the workflow is kept. `DagStore.learn(goal, nodes)` (`src/agentic/dag_store.py`) saves DAGs to a file-based library you can list, edit, and delete; `DAG.dag_from_experience`, `adapt_dag`, and `src/agentic/adapt.py` (`generalize_nodes`, `instantiate_template`, `adapt_experience`, gated by a similarity threshold) let the next similar goal reuse and adapt the saved workflow instead of re-planning from scratch. New tools and skills enter a lifecycle (`skills candidate → validated → trusted`, tracked by `LifecycleStore` in `src/capabilities/skill_lifecycle.py`) and an idle `run_learn_cycle` can consolidate and retire entries within a daily cap. Usage accounting is enforced by `Governor` (`src/agentic/governor.py`), file-based caps on model calls, tokens, and learnings that fail closed.

---

## Installation and setup

**What you need**

- Python **3.12+** (the project is developed against Ubuntu 22.04).
- An endpoint, API key, and model name for the models you want to use — Muse Spark Open (agentic reasoning) via Baseten, and, if you want them, Muse Image 1.0 and Muse Voice Transcribe through the Meta Model API, plus SAM for segmentation during video editing.
- Docker, or a Modal account for the remote sandbox and Clef inference endpoint (optional; local subprocess execution also works).
- A local Ollama serving Llama 3.2 if you want the lightweight front-end chat model.
- EmbeddingGemma 2 (`google/embeddinggemma-2`) via Sentence Transformers/PyTorch for embeddings; SQLite (+ optional FAISS) or Qdrant for the vector store.
- Optional integrations each need their own local configuration or credentials: Tavily or SearXNG, YouTube Data API, Gmail API, Slack API, Fish Audio (text-to-speech), Playwright MCP. FFmpeg and Pillow support video and image processing.

**Commands**

```sh
# 1. install
./setup.sh

# 2. configure — put your endpoint, API key, and model name in:
#    $AIDON_HOME/.env
#    (AIDON_MEMORY_BACKEND can force sqlite-faiss | sqlite | qdrant)

# 3. run
./launch.sh                            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                      # conversational chat on the command line
./launch.sh goal "Plan a dinner for two"

# …or bypass the launcher
python -m src.system.main goal "Plan a dinner for two"
```

Docker users: `docker/` holds the Dockerfile (plus build-ignore rules and an opt-in desktop demo launcher) and `compose.yaml` is the single Compose file, with `standard`, `development`, `desktop`, and `clean-home` profiles.

---

## Usage

**Ways to talk to Aidon**

- **Web UI** — `./launch.sh` serves the interface at `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for conversational chat, or `./launch.sh goal "..."` / `python -m src.system.main goal "..."` for a single goal.
- **WhatsApp or Slack** — the same conversation from your phone; approvals can be answered by replying `approve` or `reject`.

**What happens after you send a goal**

Aidon picks a mode (Plan by default, Ask for a guided interview, or a run driven by an attached spec sheet), recalls or researches what it needs, writes the plan as a DAG with deliverables and acceptance criteria, and executes it in the sandbox while verifying each step by code. Failed steps are repaired (at most 3 attempts). When the plan is ready to have real-world effects, you get **one approval card**; nothing goes live unless you approve, and the gate fails closed if you do not answer. Approved work runs live and is verified again, with rollback on failure. The run then reports back and the workflow, plus any new skills, are persisted for the next similar goal.

---

## Key features

- **Natural language in, goals out.** Goals are understood from plain conversation across chat, WhatsApp, Slack, and the CLI — plus Ask mode, which interviews you and produces a verified spec.
- **DAG planning, not a to-do list.** Steps carry dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what “done” means for each step.
- **Saved, adaptable workflows.** Successful runs are stored as DAGs and recalled/adapted for similar goals, which saves planning work, tokens, and calls.
- **Sandboxed by default.** Execution happens in Modal Sandbox, Docker, or a local subprocess with resource caps, with an optional SSH VM target; the run workdir is confined and only leaves your machine if you pick a remote backend.
- **Verification by code.** Deliverables are read and checked programmatically, with an optional model second opinion that is off by default.
- **Human-in-the-loop approval.** One fail-closed decision card before live action, rollback on failure, and reply-based approve/reject from messaging surfaces.
- **Tool and skill growth.** Plugins (a directory with a manifest and module files) are drafted, sandbox-tested, scanned for unsafe patterns, and adopted only with human approval — after which their tools are usable in the current run and every later one. Skills advance candidate → validated → trusted, and only trusted skills enter plan prompts.
- **Grounded research.** Web search and YouTube recall return sourced facts, and the agent only asserts what a source excerpt contains.
- **Layered memory.** SQLite (+ FAISS) or Qdrant backends, EmbeddingGemma 2 embeddings, hybrid dense/sparse retrieval with an entity graph, knowledge base, experience store, and redaction.
- **Budgets and governance.** Runs respect spec budgets, and file-based governor caps on model calls, tokens, and learnings fail closed.
- **Media and tool breadth.** Image generation and editing as an approval-gated tool, speech-to-text via Muse Voice Transcribe with Fish Audio text-to-speech, SAM segmentation for video, charts and documents, GitHub and Gmail integrations, and Playwright MCP for browser automation.

---

## Where the code lives

Code is grouped under `src/` (no modules at the top level, only `__init__.py` and the groups):

- `src/system/` — `config.py`, `model_client.py`, `main.py` (entry point), CLI helpers, and `runtime.py` construction helpers
- `src/agentic/` — the goal loop, DAG, adaptation, interview and spec, planning, verification, research, budgets, critic/validator, trace, and the learn cycle
- `src/capabilities/` — sandbox and execution, tools, plugins and skill lifecycle, search, voice, and the media/tool integrations
- `src/interface/` — Web UI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control
- `src/memory/` — stores, embeddings, entity graph, knowledge base, experience, and redaction
- `src/social/` — one-way social publishing (Threads, Instagram) plus YouTube search, metadata, and transcripts
- `docker/` and `compose.yaml` — container build and profiles

## Further reading

- `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`
- `docs/SECURITY.md` (trust boundaries and safe operation) and `docs/ARCHITECTURE.md` (run order, components, storage)
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is deliberately out of scope