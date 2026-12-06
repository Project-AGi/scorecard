# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a self-hosted agent you drive with plain language. You tell it one goal — "Plan a dinner for two", "Build me a chart from this data", whatever you actually have in mind — and Aidon works out the workflow itself: it asks what it needs to know, researches, plans the work as a graph of steps, runs that work in a sandbox, verifies the result with code, and then asks *you* for approval before anything goes live. It remembers what it did, so the next similar goal starts from something already proven rather than from scratch.

Aidon exists for a simple problem: a lot of people want to use AI to get complex tasks done, but don't know how to write effective prompts or how to guide an AI through the necessary steps. Aidon's answer is to let the AI figure out the workflow on its own while spending as little time and as few tokens as possible, and to keep a human in the loop for every consequential decision.

Aidon was built from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and showcases four capabilities: natural-language and interview-driven input, self-created tools and skills, human approval over consequential actions, and workflow DAGs that are saved and reused. It is **experimental** and under active development — not every planned capability is implemented yet.

There is no central Aidon-hosted service. You run the app and its WebUI on your own computer or server; keys live in your local Aidon configuration, outside the repository.

---

## How it works: the goal-execution pipeline

Every goal Aidon takes goes through the same flow. The entry point is `src/system/main.py`, which parses the command line and hands the goal to `GoalRunner` (in `src/agentic/loop.py`).

**1. Mode selection.** Aidon chooses how to interpret the goal. *Plan mode* is the default: the goal goes straight to planning. *Ask mode* runs a guided interview that turns your chat answers into a verified specification. You can also attach a spec sheet, which supplies the requirements directly, or run straight through in *Execute mode*.

**2. Interview and spec.** In Ask mode, `InterviewRunner` (`src/agentic/interview.py`) conducts the interview in conversation rather than in forms, and can prefill from previous context. The result is a `Spec` (`src/agentic/spec.py`) that is *verified* — placeholders are resolved and a budget is parsed — then saved to disk. An attached spec sheet is parsed by the same machinery, so a written spec and an interview converge on the same object.

**3. Research and recall.** Before planning, Aidon grounds the goal in evidence. The `Researcher` (`src/agentic/research.py`) fetches sources and produces a `ResearchReport` made of `Source` objects; facts are reported only when a source excerpt actually contains them, not as model assertions. In parallel, Aidon recalls from its own memory — hybrid retrieval over past episodes and stored knowledge — and folds in notes from earlier failure lessons.

**4. Planning.** `PlanningMixin` builds a plan: steps, each with a deliverable and acceptance criteria. The plan is not a loose list but a **directed acyclic graph** (`src/agentic/dag.py`), so Aidon knows what depends on what and what "done" means for each step. The DAG is validated (`validate`, `validate_strict`), topologically ordered, and converted to plan steps for execution. If research contradicts the plan, Aidon replans (`_research_and_replan`, bounded by `MAX_REPLANS`).

**5. Sandbox execution.** Plan steps run inside a `Sandbox` (`src/capabilities/sandbox.py`) — an isolated working directory with resource limits (memory, process count, file size, CPU seconds, timeout), on one of the configured backends: Modal Sandbox, Docker, local subprocess, bubblewrap, or a VM you reach over SSH. The only tools the loop executes directly are the sandbox tools in `src/capabilities/tools.py`, whose paths are confined to the run's working directory.

**6. Verification and repair.** Completion is decided by evidence, not by the model's opinion. `verify_plan` (`src/agentic/verify.py`) inspects the actual deliverables in the working directory — reading them back, extracting text from PDF, office, and binary files, checking currency totals and requested content — against the plan's criteria. An optional model second opinion exists but is off by default. When a step fails, Aidon repairs *only the failed step*, and only up to a bounded number of attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`). The DAG executor (`src/agentic/dag_executor.py`) checkpoints each node, so a run can resume rather than restart.

**7. Human approval.** Before any live action, an `ApprovalGate` (`src/interface/approval.py`) presents a single decision card — kind, title, body — and blocks on your answer. If you don't answer, the gate **fails closed**: nothing happens. On WhatsApp or Slack you can approve or reject by replying `approve` or `reject`.

**8. Live execution.** Only what you approved is executed live. The result is verified again, and the run rolls back on failure.

**9. Learning.** After a successful run, the DAG and any new skills are persisted. `DagStore` (`src/agentic/dag_store.py`) keeps a file-based DAG library; `DAG.adapt_dag` and `adapt.py` generalize a saved workflow and reinstantiate it for a similar new goal instead of replaying it blindly. New tools and skills are recorded in memory and the skill lifecycle store, so later planning prompts can draw on them. Across all of this, a `Governor` (`src/agentic/governor.py`) enforces file-based caps on calls, tokens, and learning events, and fails closed.

---

## Installation and setup

### What you need

- **Python 3.12+** (the project targets Ubuntu 22.04).
- **An API endpoint, key, and model name** for the agentic model — Muse Spark Open served from the Baseten API is the configured default.
- **Docker** if you want to run locally in containers, or a **Modal** account for the remote sandbox. Sandboxes can also run as a local subprocess or on a VM over SSH.
- Optional, depending on what you use: **Ollama** serving Llama 3.2 for the front-end chat, **Tavily** or **SearXNG** for web search, **FFmpeg** and **Pillow** for video and image work, and the YouTube, Gmail, or Slack APIs for those features. Each of these needs its own local configuration or credentials.

### Setup

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
```

Configuration is loaded from the environment and from a `.env` file under your Aidon home (`Config.load(home)` and `load_dotenv` in `src/system/config.py`; `default_home()` gives you the location). The home directory holds your workdir, library, memory stores, and DAG library, and is created on demand by `Config.ensure_home()`.

`compose.yaml` provides the Docker Compose setup, with standard, development, desktop, and clean-home profiles; `docker/` holds the Dockerfile and the opt-in desktop demo launcher.

For the full prerequisite list and platform notes, see `docs/INSTALLATION.md` and `docs/CONFIGURATION.md`.

---

## Usage

You can talk to Aidon four ways, and the same conversation works in all of them:

**WebUI** — the default surface:

```sh
./launch.sh            # http://127.0.0.1:8765/
```

**Command line** — either a conversational chat or a single goal:

```sh
./launch.sh --cli
./launch.sh goal "Plan a dinner for two"
```

The same entry point is available directly:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

**WhatsApp or Slack** — send Aidon a message and reply to its approval cards with `approve` or `reject`.

**API and MCP** — a v1 HTTP API and an MCP server are exposed for programmatic use.

After you give a goal, Aidon picks its mode (Plan by default, or Ask for an interview), and you'll see it research, draft a plan, and run it in the sandbox. Verification happens by code against the deliverables. When the plan wants to do something consequential, you get **one decision card**; nothing goes live until you approve, and an unanswered card blocks rather than proceeds. After the run you can inspect the trace, the deliverables, and the saved workflow.

Triggers and a scheduler let goals be launched on a schedule, and run control lets you inspect and manage in-flight runs — all documented in `docs/USAGE.md`.

---

## Key features

- **Natural language and interview as input.** State a goal in plain language, or let Aidon interview you to fill in the gaps. People without programming or AI experience can drive an autonomous agent just by talking to it. Attach a spec sheet to skip the interview.
- **Verified specifications.** Interview answers and spec sheets both converge on a `Spec` that is checked and saved, so the plan is built against agreed requirements rather than a vague prompt.
- **DAG-based plans.** Plans are graphs of steps with dependencies, deliverables, and acceptance criteria — validated, topologically ordered, and executable in dependency order, including in parallel.
- **Sandbox-first execution.** Nothing unproven goes live. Work happens in an isolated working directory on Modal, Docker, bubblewrap, subprocess, or your own VM over SSH, with resource limits applied.
- **Verification by code.** Deliverables are read back and checked against criteria — including text extracted from PDF, office, and binary files — rather than trusted on the model's say-so. A model second opinion is available but off by default.
- **Bounded repair.** Only failed steps are repaired, and attempts are capped, so a run can't loop forever.
- **Human approval, fail-closed.** One decision card before any live action, with verification and rollback on failure. Timeouts block; approval can also arrive by chat reply.
- **Workflow reuse and adaptation.** Successful workflows are saved to a DAG library and can be recalled, generalized, and adapted to similar goals — saving planning work, tokens, and calls.
- **Self-created tools and plugins.** Aidon can draft a tool, test it in the sandbox, scan it for unsafe patterns, and adopt it **only on human approval**; its tools are then usable immediately in the current run and in every later goal. A plugin is a directory with a manifest and module files.
- **Skill lifecycle.** Skills move through *candidate → validated → trusted*, and only trusted skills enter plan prompts.
- **Memory and recall.** SQLite with FAISS is preferred, with Qdrant and plain SQLite as fallbacks (force one with `AIDON_MEMORY_BACKEND`). EmbeddingGemma 2 produces the vectors, dense and sparse retrieval are combined, and episodic memory can be promoted into long-term knowledge with retention and pruning applied.
- **Grounded research.** Web search and YouTube research produce facts tied to source excerpts, with caching and allowlists.
- **Budgets and governance.** Call, token, and learning caps are enforced per conversation and fail closed; runs are traced.
- **Voice and images, when a workflow needs them.** Speech-to-text via Muse Voice Transcribe, text-to-speech via Fish Audio, and image generation/editing via Muse Image 1.0 as an approval-gated tool.
- **No central service.** Run it on your own machine or server; local models, memory, and sandbox options keep their data there.

---

## Where things live

Code is grouped under `src/`, not flat:

- `src/system/` — configuration, the model client (`ModelClient`, `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, and a `FakeClient` for tests), runtime construction helpers, and `main.py`, the entry point.
- `src/agentic/` — the goal loop, DAG construction and adaptation, planning, verification, interview and spec, research, budgets, trace, and the learn cycle.
- `src/memory/` — memory stores (SQLite, SQLite+FAISS, Qdrant), embeddings, entity graph, knowledge base, experience records, and redaction.
- `src/interface/` — WebUI, messaging (WhatsApp, Slack), v1 API, MCP, triggers, scheduler, approval, and run control.
- `src/capabilities/` — sandbox and execution, tools, plugins and skills, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video.
- `src/social/` — one-way social publishing (Threads, Instagram) plus YouTube search, metadata, and transcripts.

Meta models power the main agentic reasoning (Muse Spark Open via Baseten) and the optional image and transcription features, with SAM for segmentation. Supporting services handle the rest: Llama 3.2 on local Ollama for front-end chat, Clef 9B for compact routing and ranking decisions, EmbeddingGemma 2 for embeddings, and Fish Audio for speech output.

---

## More reading

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, security boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon

---

## Project status

Aidon is experimental. It was built during a ten-day hackathon, and components are still being tested as features are added and deployed. See `docs/ROADMAP.md` for a clear separation of what is implemented, what is not built, and what is only an idea. Licensed under Apache-2.0.