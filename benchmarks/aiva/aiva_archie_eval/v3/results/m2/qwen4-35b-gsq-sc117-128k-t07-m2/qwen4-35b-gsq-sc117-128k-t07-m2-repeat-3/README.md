# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a single-agent system you talk to in plain language. You give it one goal — "plan a dinner for two", "produce a report on X" — and it works out the steps itself, runs them in a sandbox, checks its own work with code, asks you to approve anything that goes live, and remembers what it did so the next similar goal is cheaper and faster.

It exists because most people who want AI to do complex things don't know how to write the prompts or sequence the steps. Aidon moves that work from the human to the agent: you state the outcome you want, and the agent plans, builds the capabilities it needs, validates the result, and keeps a human in the loop for the decisions that matter.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is explicitly **experimental**: it is under active development, and not all planned agentic capabilities are implemented yet.

---

## How it works: the goal-execution pipeline

A goal moves through a fixed sequence of stages. Each stage is a module group under `src/`, and the whole run is driven by `GoalRunner` in `src/agentic/loop.py`, which is assembled from mixins (planning, plan execution, plan running, tool dispatch, capability interview, run support, run finalization).

**1. Intake and mode selection.**
Your goal arrives from a chat surface (WebUI, WhatsApp, Slack) or the command line. Aidon then works in one of the modes:

- **Plan mode** is the default: the goal goes straight to planning.
- **Ask mode** runs a guided interview (`src/agentic/interview.py`) that asks follow-up questions in chat until the missing details are filled in, and turns the answers into a verified specification.
- An **attached spec sheet** can supply the requirements directly instead of an interview.
- **Execute mode** runs straight through.

The specification is a `Spec` object (`src/agentic/spec.py`) that can be verified (`Spec.verify()`), rendered as a Markdown spec sheet, saved under the Aidon home, and pre-filled from a previous related goal. The interview records its exchanges so the conversation stays coherent.

**2. Research and recall.**
Before planning, Aidon gathers context from two directions:

- **Research** — `src/agentic/research.py` fetches sources and produces a `ResearchReport` built from `Source` objects. Facts are only accepted when a source excerpt actually contains them, rather than being asserted by the model. Web search is backed by Tavily or SearXNG, and YouTube search, metadata, and transcripts are available through the YouTube Data API. The researcher has an allowlist, grants, and a cache, and there is a separate deep-research path.
- **Recall** — the memory layer (`src/memory/`) retrieves from past episodes and stored knowledge. Embeddings come from Google EmbeddingGemma 2 loaded locally through Sentence Transformers and PyTorch; points live in SQLite (optionally with FAISS CPU indexes for dense vectors) or in Qdrant, with hybrid dense/sparse ranking and retention-based pruning. `Memory.recall_both()` queries episodes and knowledge together. Recalled workflows can be adapted rather than replayed blindly.

**3. Planning.**
`src/agentic/planning.py` builds a `Plan` made of `Step` objects, each with a deliverable and acceptance criteria. The plan is represented as a **directed acyclic graph** (`src/agentic/dag.py`): nodes carry dependencies, deliverables, and criteria, and the DAG can be validated (`validate`, `validate_strict`), topologically ordered, and converted to plan steps. Because the graph encodes what depends on what, Aidon knows what "done" means for each step.

Recalled experience can be folded into the new plan: `adapt.py` generalizes saved nodes and instantiates them for the new goal (including word-level substitution and tool/skill adaptation), and `DAG.adapt_dag`, `compose_dags`, and `combine_dags` merge or join existing workflows. Research can also trigger replanning (`_research_and_replan`, bounded by `MAX_REPLANS`).

**4. Sandbox execution and verification.**
Steps run in a sandbox (`src/capabilities/sandbox.py`) inside an isolated workdir, with resource limits for timeout, memory, process count, file size, and CPU seconds. Supported execution backends are Modal Sandbox, Docker, Bubblewrap, a local subprocess, or a VM over SSH. The sandbox reports whether it is genuinely isolated (`Sandbox.isolated()`), and the runtime can detect whether network access is available.

The only tools the loop executes directly are the sandbox tools in `src/capabilities/tools.py` (`ToolRegistry`), which confine file access to the workdir. Plugin tools are dispatched through the plugin registry.

Results are verified **by code**, not by assertion (`src/agentic/verify.py`): `verify_plan` checks deliverables and criteria against the workdir, reading files, extracting text from PDF, office, and binary formats, checking ledger totals, and evaluating currency and requested-item criteria. An optional model verifier can give a second opinion, and it is **off by default**. Only failed steps are repaired, and repair is capped at 3 attempts (`MAX_ATTEMPTS`), with a separate cap on plan repairs. `DAGExecutor` (`src/agentic/dag_executor.py`) runs the graph sequentially or in parallel and writes checkpoints so a run can resume after a crash.

**5. Human approval.**
Before anything consequential goes live, a single decision card is presented through `ApprovalGate.ask(kind, title, body)` (`src/interface/approval.py`). The gate **fails closed on timeout** — no approval means no live action. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

**6. Live execution.**
Only the approved actions are executed. The result is verified again, and on failure the run rolls back where the plan is reversible (`plan_is_reversible`, with file versioning under `src/agentic/file_versions.py`).

**7. Learning.**
The completed run is persisted: the DAG is saved to the file-based DAG library (`src/agentic/dag_store.py`), experiences and failure lessons go into memory, and any newly created tools or skills are recorded. The next similar goal can recall and adapt that workflow instead of re-planning from scratch, which saves tokens and model calls. An idle learn cycle (`src/agentic/learn_cycle.py`) can consolidate and retire entries in the skill library.

Throughout the run, a **governor** (`src/agentic/governor.py`) enforces file-based caps on model calls, tokens, and learns per conversation, and fails closed when a cap is reached. Budgets, elapsed-time tracking, metrics, and a trace of the run are maintained alongside it, and the run is finalized and its results delivered through the interface layer.

---

## Installation and setup

**What you need**

- **Python 3.12+** (the project targets Ubuntu 22.04).
- **A model endpoint and API key.** The main agentic model is Muse Spark Open, served through the Baseten API. Optional Meta models — Muse Image 1.0 (image generation/editing) and Muse Voice Transcribe (speech-to-text) — use the same API key and endpoint.
- **A local chat model.** Llama 3.2 served through local Ollama handles lightweight conversational turns; Aidon supports Ollama's native chat API and the model choice is configurable.
- **An execution backend.** Docker for local execution, Bubblewrap, a plain subprocess, or Modal for the remote sandbox. An SSH connection can target a VM you already operate.
- **Optional integrations**, each needing its own credentials when used: Tavily or SearXNG (web search), YouTube Data API, Gmail API, Slack API, Fish Audio (text-to-speech), Playwright MCP (browser automation), and FFmpeg/Pillow for video and image processing.

**Getting started**

```sh
# 1. Install dependencies and create the Aidon home
./setup.sh

# 2. Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
$EDITOR "$AIDON_HOME/.env"

# 3. Start the WebUI (http://127.0.0.1:8765/)
./launch.sh

# ...or start a conversational command-line chat
./launch.sh --cli

# ...or run a single goal directly
./launch.sh goal "Plan a dinner for two"
```

The same entry point is available without the launcher script:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

**Configuration.** `src/system/config.py` loads settings from the environment and from `.env` in the Aidon home (`Config.load`, `load_dotenv`, `default_home`, `ensure_home`), and exposes the workdir, library directory, and ingest path. `AIDON_MEMORY_BACKEND` forces a memory backend; otherwise selection preserves an existing or configured Qdrant store, then prefers SQLite+FAISS, falling back to Qdrant and then plain SQLite. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled.

**Deployment shape.** There is no central Aidon-hosted service — you run the app and WebUI on your own computer or server, and local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution, and integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to their providers. Keys stay in your local Aidon configuration, outside this repository. A `docker/` directory holds the Dockerfile and an opt-in desktop demo launcher, and `compose.yaml` provides standard, development, desktop, and clean-home profiles.

---

## Usage

**Ways to talk to Aidon**

- **WebUI** — start it with `./launch.sh` and open `http://127.0.0.1:8765/`. The interface package includes pages for runs, workflows, messaging, settings, and capabilities.
- **Command line** — `./launch.sh --cli` for a conversational chat, or `./launch.sh goal "..."` / `python -m src.system.main goal "..."` for a single goal.
- **WhatsApp and Slack** — the same conversation works over messaging. Approvals can be answered by replying `approve` or `reject` in those channels.
- **API and MCP** — the interface layer also exposes a v1 API and an MCP server (with HTTP and OAuth support), so other clients can drive Aidon.

**What happens after you send a goal**

Aidon selects a mode (Plan by default, Ask for a guided interview, or Execute to run straight through), researches and recalls relevant context, builds a DAG plan with deliverables and acceptance criteria, executes it in the sandbox while verifying results by code and repairing only failed steps, and then presents a single approval card before any live action. Once you approve, it executes what you approved, verifies it, and rolls back on failure. Finally it persists the DAG and any new skills so a similar goal later reuses and adapts them.

You can also attach a spec sheet to supply requirements up front, and runs can be started from triggers and the scheduler rather than only from a live conversation.

---

## Key features

**Natural language and interview as input.** Goals are expressed in plain language, and Ask mode runs a guided interview that fills in missing details and produces a verified spec before planning. This is what lets someone with no programming or AI experience drive an autonomous agent by talking to it. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

**Self-built tools and skills.** Aidon can draft a tool, test it in the sandbox, and adopt it into its own workflows, including niche tools tailored to a specific user task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns (`plugin_scan`, with blocking types and secret detection), and adopted only on human approval. Once adopted, its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle (`src/capabilities/skill_lifecycle.py`), and only trusted skills enter plan prompts.

**Human in the loop for decisions.** Every consequential action passes through human review and approval before it goes live. The approval card fails closed on timeout, verification runs by code, failed steps are repaired (at most 3 attempts), and rollback is available on failure. Autonomy never outruns the owner's consent.

**DAG workflows and reuse.** Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved to a file-based DAG library and can be recalled and adapted to similar goals, reducing repeated planning work over time.

**Sandboxed, isolated execution.** Commands run in an isolated workdir with resource limits, on Modal, Docker, Bubblewrap, a local subprocess, or a VM over SSH, with the sandbox reporting whether isolation is actually in force.

**Evidence-based verification.** Deliverables and acceptance criteria are checked against real files in the workdir — including text extracted from PDF, office, and binary formats, ledger totals, and currency criteria — rather than trusting the model's own account. An optional model verifier can add a second opinion and is off by default.

**Memory and recall.** SQLite (optionally with FAISS) or Qdrant stores memory points and metadata; EmbeddingGemma 2 produces dense vectors locally; hybrid dense/sparse ranking, retention-based pruning, redaction, an entity graph, a knowledge base, and experience records support recall across episodes and knowledge.

**Budgets and governance.** A file-based governor caps model calls, tokens, and learns per conversation and fails closed; budgets, elapsed-time tracking, metrics, and a run trace are maintained alongside execution.

**Capability modules.** The `src/capabilities/` package contains the sandbox and execution layer, the tool/plugin system, search, voice and audio, GitHub and Gmail tools, image generation, charts, Unity, Playwright MCP, SAM segmentation, video processing, webcam and live capture, computer use, document and office generation, uploads, RSS, and mail rules. `src/social/` handles one-way publishing to Threads and Instagram plus YouTube search, metadata, and transcripts.

**Model routing.** Muse Spark Open (Baseten) is the reasoning engine for goal understanding, interviewing, plan and DAG construction, recall and adaptation, repair, and verification. Llama 3.2 on local Ollama handles lightweight conversational turns. Clef 9B, served by Modal, handles compact routing and ranking decisions such as intent routing and workflow selection. Muse Image 1.0 is used as a tool for image and diagram work, gated by approval and aware of credits, and Muse Voice Transcribe provides speech-to-text so you can speak instead of type. Fish Audio provides text-to-speech.

---

## Project layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant stores, embeddings, application records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing and YouTube support
- `docker/` and `compose.yaml` — container build and Compose profiles

There are no modules at the top level of `src/`; only `__init__.py` and the groups above.

---

## Further reading

The repository ships its own guides:

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, the v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon