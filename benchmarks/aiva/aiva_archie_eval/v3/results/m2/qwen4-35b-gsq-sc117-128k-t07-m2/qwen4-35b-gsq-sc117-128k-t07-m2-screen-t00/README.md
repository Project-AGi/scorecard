# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a single-agent system you talk to in plain language. You give it one goal — "plan a dinner for two", "research X and write it up" — and Aidon works out the steps itself, runs them in a sandbox, checks its own work with code, asks you to approve anything that goes live, and remembers what it did so the next similar goal is cheaper and faster.

It exists because most people who want to use AI for a complex task don't know how to write the prompts or sequence the steps. Aidon's answer is to let the agent figure out the workflow, use as little time and tokens as it can, and keep a human in the loop for every consequential decision.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still experimental: not every planned agentic capability is implemented yet.

---

## How it works

A goal goes through a fixed pipeline. Each stage is a real module in the codebase, and the whole run is driven by `GoalRunner` in `src/agentic/loop.py`.

**1. Mode selection.** Aidon picks how to handle your input. *Plan mode* is the default. *Ask mode* runs a guided interview that turns your chat answers into a verified spec before any planning happens. You can also attach a spec sheet, which supplies the requirements directly, or run straight through in *Execute mode*.

**2. Intake and spec.** In Ask mode, `InterviewRunner` (`src/agentic/interview.py`) asks questions in chat, prefills from what it already knows, and produces a `Spec` (`src/agentic/spec.py`). The spec is verified by code (`Spec.verify()`) and can be rendered as a Markdown sheet. An attached sheet can be parsed back in with `parse_spec_sheet()`.

**3. Research and recall.** Before planning, Aidon gathers context. `Researcher` (`src/agentic/research.py`) fetches real sources — web search and YouTube — and returns a `ResearchReport` made of `Source` objects. The rule is grounding: a fact counts only if a source excerpt actually contains it, not because the model asserted it. In parallel, `Memory` (`src/memory/memory.py`) does hybrid recall over past episodes and stored knowledge, and planning pulls in failure lessons from previous runs.

**4. Planning as a DAG.** `PlanningMixin` (`src/agentic/planning.py`) builds a plan of steps, each with a deliverable and acceptance criteria. The plan is a directed acyclic graph (`src/agentic/dag.py`), not a loose list, so dependencies are explicit and "done" is defined per step. If research changes the picture, `_research_and_replan()` revises the plan (bounded by `MAX_REPLANS`).

**5. Sandbox execution.** Steps run in an isolated workdir through `Sandbox` (`src/capabilities/sandbox.py`), which supports Modal Sandbox, Docker, Bubblewrap, a plain subprocess, or a VM over SSH, with resource limits (memory, processes, file size, CPU seconds) and an explicit `isolated()` check. `DAGExecutor` (`src/agentic/dag_executor.py`) walks the graph in topological order, can run independent nodes in parallel, and writes checkpoints so a crashed run can resume. Only the tools registered in `ToolRegistry` (`src/capabilities/tools.py`) are executed directly by the loop.

**6. Verification by code.** `verify_plan()` (`src/agentic/verify.py`) checks deliverables against criteria by reading the actual files — text extraction from PDFs and office documents, ledger totals, currency checks, requested-item checks. An optional model second opinion exists but is off by default.

**7. Repair, at most 3 attempts.** Only failed steps are repaired (`src/capabilities/repair.py`, `src/agentic/clef_recovery.py`), bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`. Nothing unproven is promoted.

**8. Human approval.** Before anything goes live, `ApprovalGate` (`src/interface/approval.py`) presents one decision card and waits for a `Decision`. The gate fails closed on timeout — no approval means no live action. You can also approve or reject by replying `approve` or `reject` on WhatsApp or Slack.

**9. Live execution.** Only the approved actions run. The result is verified again, and if it fails, the run rolls back (`plan_is_reversible()` in `src/agentic/run_types.py` decides whether reversal is possible).

**10. Learning.** The finished DAG and any new skills are persisted (`DagStore` in `src/agentic/dag_store.py`, `Memory`, and the skill library). On the next similar goal, `adapt_experience()` (`src/agentic/adapt.py`) and `DAG.adapt_dag()` generalize and reinstantiate the saved workflow instead of replanning from scratch, which saves tokens and model calls. An idle `run_learn_cycle()` (`src/agentic/learn_cycle.py`) consolidates the skill library between runs, capped by a `Governor` (`src/agentic/governor.py`) that tracks calls, tokens, and learns per conversation and fails closed.

---

## Installation and setup

Aidon runs on your own machine or server. There is no central Aidon-hosted service.

**What you need**

- Python 3.12+ (the project targets Ubuntu 22.04 and NVIDIA-accelerated hosts).
- A model endpoint and API key. The main agentic model is Muse Spark Open, served through the Baseten API.
- Optional: local Ollama serving Llama 3.2 for front-end chat turns; a Modal account for the remote sandbox and Clef inference; Docker or Bubblewrap for local execution; SSH access to a VM you operate.
- Optional integrations, each needing its own credentials: Tavily or SearXNG (web search), YouTube Data API, Gmail API, Slack API, Fish Audio (text-to-speech), Playwright MCP (browser automation).

**Setup**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and `.env` by `Config.load()` in `src/system/config.py`; `default_home()` resolves the Aidon home directory and `ensure_home()` creates it. Keys stay in your local Aidon configuration, outside this repository.

Memory backend selection is automatic: an existing or configured Qdrant store is preserved, otherwise SQLite + FAISS is preferred, then Qdrant, then plain SQLite. Set `AIDON_MEMORY_BACKEND` to force a specific backend.

The repo also ships a `Dockerfile` under `docker/` and a single `compose.yaml` with standard, development, desktop, and clean-home profiles.

---

## Usage

**Give Aidon a goal in any of these ways:**

- **WebUI** — run `./launch.sh` and open `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for a conversational chat, or `./launch.sh goal "..."` for a one-shot goal. The equivalent Python entry point is:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

- **WhatsApp or Slack** — the same conversation works there, including approvals by replying `approve` or `reject`.
- **Voice** — with voice on, Muse Voice Transcribe converts speech to text through a transcribe tool, so you can speak instead of type. Fish Audio provides text-to-speech output.

**What happens after you send a goal:** Aidon selects a mode (Plan by default), may interview you or read an attached spec sheet, researches and recalls relevant context, builds a DAG plan, executes it in the sandbox, verifies the deliverables by code, repairs only the failed steps up to three attempts, then shows you one approval card before any live action. If you approve, the approved actions run and are verified, with rollback on failure. The DAG and any new skills are then saved for reuse.

**Budgets and limits.** A `Governor` caps model calls, tokens, and learns per conversation and fails closed when a cap is reached. Research is bounded by an allowlist and a cache.

---

## Key features

**Natural language and interview as input.** You describe the goal in plain language. Ask mode runs a guided interview that fills in missing details and produces a verified spec, so people without programming or AI experience can drive an autonomous agent by talking to it.

**Plans as DAGs.** Work is represented as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step.

**Sandbox-first execution.** Everything runs in an isolated workdir first — Modal Sandbox, Docker, Bubblewrap, subprocess, or a VM over SSH — with resource limits and an explicit isolation check.

**Verification by code, not assertion.** Deliverables are checked by reading the actual files. An optional model second opinion is available but off by default.

**Human approval, fail-closed.** Every consequential action passes through one decision card before it goes live. The card fails closed on timeout, and approvals can be given from WhatsApp or Slack.

**Self-built tools and skills.** Aidon can draft a tool, test it in the sandbox, scan it for unsafe patterns, and adopt it only on human approval. A plugin is a directory with a manifest and module files; once adopted, its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

**Memory and recall.** SQLite + FAISS or Qdrant stores memory points and metadata; EmbeddingGemma 2 embeddings are computed locally through Sentence Transformers and PyTorch. Retrieval is hybrid (dense plus optional learned sparse via FastEmbed/SPLADE, with keyword vectors as the fallback), and memory supports episodic and knowledge collections, retention pruning, redaction, and promotion of episodic points to long-term memory.

**Workflow reuse and adaptation.** Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

**Multi-surface access.** Beyond chat, WhatsApp, and Slack, the interface layer includes a v1 API and MCP server/client modules, plus triggers and a scheduler loop for scheduled and event-driven runs.

**Optional media capabilities.** Muse Image 1.0 generates and edits images and diagrams through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware. SAM handles segmentation for video editing. FFmpeg and Pillow support video and image processing.

---

## Models and services

| Role | Model / service |
|---|---|
| Main agentic reasoning | Muse Spark Open (Baseten API) — goal understanding, interviewing, plan and DAG construction, recall and adaptation, repair, verification |
| Front-end chat | Llama 3.2 via local Ollama |
| Decision routing | Clef 9B (Modal-hosted endpoint) — intent routing and workflow selection |
| Speech-to-text | Muse Voice Transcribe (Meta transcription API) |
| Text-to-speech | Fish Audio |
| Images | Muse Image 1.0 |
| Segmentation | SAM (Meta Model API Responses API) |
| Embeddings | EmbeddingGemma 2, local via Sentence Transformers and PyTorch |
| Vector store | SQLite + FAISS, or Qdrant |
| Sandbox and inference hosting | Modal; local Bubblewrap/Docker; SSH to your own VM |

Lightweight phases can use a fast model tier to keep costs down. `ModelClient` (`src/system/model_client.py`) is a single interface with `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, and a `FakeClient` stub used by the CLI entry point.

**Data location.** Run the app and WebUI on your own computer or server, and local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to their providers.

---

## Where the code lives

Code is grouped under `src/`, not flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant stores, embeddings, application records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — goal loop, DAG, adaptation, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing (Threads, Instagram) plus YouTube search, metadata, and transcripts
- `docker/` — Dockerfile, build ignore rules, and the opt-in desktop demo launcher
- `compose.yaml` — the single Docker Compose file, with standard, development, desktop, and clean-home profiles

`src/` has no top-level modules, only `__init__.py` and the groups above.

---

## Further reading

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon

Aidon is licensed under Apache-2.0.