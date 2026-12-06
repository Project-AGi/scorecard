# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a self-hosted agent you drive with plain language. You tell it one goal — "plan a dinner for two", "produce a report on X" — and Aidon works out the workflow itself: it asks you for whatever details are missing, researches what it needs, builds a plan as a dependency graph, runs that plan in a sandbox, checks the results by code, asks you to approve before anything goes live, executes, and then saves what it learned so the next similar goal is cheaper and faster.

It exists because most people who want AI to do complex things for them don't know how to write the prompts or sequence the steps. Aidon moves that work from the human to the agent: you supply the goal and the consent, the agent supplies the plan, the tools, and the verification.

Aidon has no central Aidon-hosted service. You run the app and its WebUI on your own computer or server; local model, memory, and sandbox options keep their data on that machine.

> **Status:** experimental. Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development — not every planned agentic capability is implemented yet.

---

## How it works

The core loop lives in `src/agentic/loop.py` (`GoalRunner`), which is assembled by `src/system/main.py` using the helpers in `src/system/runtime.py`: configuration, a model client, a memory store, a sandbox, a governor, a web researcher, and an approval gate. From the moment a goal arrives to the moment the run is finalized, the flow is:

**1. The goal arrives.** A goal comes in from the WebUI, the command line, WhatsApp, or Slack (or from the v1 API, MCP, a trigger, or the scheduler). `main.py` loads `Config` from the environment and `$AIDON_HOME/.env`, builds the runtime pieces, and hands the goal to `GoalRunner.run()`.

**2. A mode is chosen.** Plan mode is the default. Ask mode runs a guided interview that turns your chat answers into a verified spec before any planning happens. An attached spec sheet can supply the requirements directly, or a run can go straight through in Execute mode.

**3. Interview, if needed.** In Ask mode, `InterviewRunner` asks questions in ordinary chat rather than in forms, prefills what it can from a previous spec, records each exchange, and saves the result. The `Spec` model is then verified (`Spec.verify()`), and a Markdown spec sheet can be rendered or parsed back from an attachment.

**4. Recall.** Before planning, Aidon recalls from memory: past episodes and knowledge, retrieved with a hybrid dense + sparse search over the configured vector store, plus the current conversation's history and context.

**5. Research.** The `Researcher` fetches pages and runs web search (Tavily or SearXNG) and YouTube lookups, producing a `ResearchReport` made of `Source` objects. The rule is evidence, not assertion: a fact is only carried forward if a source excerpt actually contains it. There is an allowlist/grant mechanism for what may be fetched, a research cache, and a separate deep-researcher path.

**6. Plan.** `PlanningMixin._plan()` builds the plan: steps, deliverables, and acceptance criteria. Plans are represented as directed acyclic graphs (`DAG`, `DAGNode`) rather than loose lists, so the agent knows what depends on what and what "done" means for each step. Trusted skills are included in plan prompts, and failure lessons from past runs are folded in. If research turns up something that changes the shape of the work, `_research_and_replan()` revises the plan (bounded by `MAX_REPLANS`).

**7. Sandbox execution.** The plan runs in an isolated workdir through the `Sandbox` abstraction — Modal Sandbox, Docker, Bubblewrap, a plain subprocess, or a VM over SSH — with resource limits (memory, processes, file size, CPU seconds, timeout) and an explicit isolation flag. `DAGExecutor` walks the graph in topological order, can run independent nodes in parallel, and writes checkpoints so a crashed run can resume. Tool calls are dispatched through the `ToolRegistry` (sandbox tools) and the `PluginRegistry` (adopted plugin tools).

**8. Verify.** `verify_plan()` checks the work by code, not by opinion: it resolves deliverables in the workdir, reads them (including text extracted from PDFs and Office files), and evaluates each acceptance criterion, with special handling for budget/currency and requested-content criteria. An optional model verifier can give a second opinion, but it is off by default.

**9. Repair.** Only the steps that failed are repaired, at most 3 attempts (`MAX_ATTEMPTS` / `MAX_PLAN_REPAIRS`).

**10. Approve.** Before any live action, one decision card goes to you through the `ApprovalGate`. You approve or reject; the card fails closed on timeout. On WhatsApp or Slack you can simply reply `approve` or `reject`.

**11. Live.** Only the approved work executes for real, is verified again, and is rolled back on failure.

**12. Learn.** The DAG and any new skills are persisted. `DagStore` keeps a file-based library of DAGs; `dag_from_experience()`, `adapt_dag()`, `compose_dags()`, and `combine_dags()` let a saved workflow be recalled and adapted to a similar new goal instead of replayed blindly, and `adapt_experience()` generalizes and re-instantiates the saved nodes. An idle `run_learn_cycle()` can consolidate the skill library. The next similar goal reuses the work, saving tokens and model calls.

Throughout the run, a `Governor` enforces file-based caps on model calls, tokens, and learns per conversation (failing closed), and a trace records what happened so the run can be inspected afterwards.

---

## Installation and setup

### Requirements

- **Python 3.12+** (the project targets Ubuntu 22.04)
- **An API endpoint, key, and model name** for the agentic model — Muse Spark Open, served from the Baseten API
- **Docker** (optional) — for the Docker sandbox backend and the Compose setup
- **Modal** (optional) — for the remote sandbox and the Clef inference endpoint
- **Ollama** (optional) — local Llama 3.2 for lightweight conversational turns
- **FAISS** (optional) — CPU vector indexes for the SQLite+FAISS memory backend

### Get started

```sh
./setup.sh

# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env

./launch.sh                 # WebUI at http://127.0.0.1:8765/
./launch.sh --cli          # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

`Config` is loaded from the environment and from `.env` in the Aidon home (`$AIDON_HOME`), which is created on first run and holds the workdir, the library, memory, and configuration. Keys stay in your local Aidon configuration, outside the repository.

You can also bypass the launcher and call the entry point directly:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

For containers, `docker/` holds the Dockerfile and build rules, and `compose.yaml` is the single Compose file with standard, development, desktop, and clean-home profiles.

---

## Usage

### Ways to talk to Aidon

- **WebUI** — `./launch.sh` serves the interface at `http://127.0.0.1:8765/`, including pages for runs, workflows, capabilities, messaging, and settings.
- **Command line** — `./launch.sh --cli` opens a conversational chat; `./launch.sh goal "..."` (or `python -m src.system.main goal "..."`) runs a single goal.
- **WhatsApp and Slack** — the same conversation works over either; approvals can be answered by replying `approve` or `reject`.
- **v1 API and MCP** — `src/interface/` also exposes a v1 HTTP API and an MCP server/client.
- **Triggers and the scheduler** — runs can be started from a trigger or on a schedule rather than only by hand.

### Giving it a goal

Type the goal in natural language. If something important is missing, Aidon will ask:

- **Plan mode (default)** — go straight from goal to plan.
- **Ask mode** — a guided interview that produces a verified spec before planning.
- **Spec sheet** — attach a spec sheet and Aidon parses it for the requirements.
- **Execute mode** — run straight through.

### What happens next

Aidon recalls and researches, builds the DAG plan, executes it in the sandbox, verifies the deliverables by code, and repairs only the failed steps. Then you get one approval card. Approve it and the approved work runs live, is verified, and rolls back on failure. Finally the DAG and any new skills are saved for the next similar goal.

---

## Key features

**Natural language and interview as input.** Goals are expressed in plain language, and a guided interview fills in the gaps, so someone with no programming or AI experience can drive an autonomous agent by talking to it. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

**DAG plans, not loose lists.** Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. The DAG can be validated, topologically ordered, executed in parallel, and checkpointed for crash-resume.

**Saved and adapted workflows.** Eligible successful workflows are saved to a DAG library and can be recalled and adapted to similar goals — generalized, re-instantiated, and combined — which reduces repeated planning work over time.

**Human-in-the-loop approval.** Every consequential action passes through a human decision card before it goes live, with verification and rollback on failure. The card fails closed on timeout, and approvals can be given by replying on WhatsApp or Slack.

**Sandbox-first execution.** Work runs in a sandbox first — Modal, Docker, Bubblewrap, subprocess, or a VM over SSH — with resource limits and an explicit isolation requirement, and only approved work goes live.

**Verification by code.** Deliverables are read from the workdir and criteria are checked programmatically, including text extracted from PDFs and Office documents. A model verifier can be added as a second opinion, off by default.

**Bounded repair.** Only failed steps are repaired, at most 3 attempts.

**Tools, plugins, and skills that Aidon grows itself.** A tool plugin is a directory with a manifest and module files. It is preflighted, tested in the sandbox, scanned for unsafe patterns, and adopted only on human approval — after which its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

**Memory and knowledge.** SQLite + FAISS (preferred), Qdrant, or plain SQLite store memory points and metadata; EmbeddingGemma 2 embeddings are computed locally through Sentence Transformers and PyTorch. Hybrid dense + sparse retrieval is used, with optional FastEmbed/SPLADE and keyword vectors as the fallback. Memory covers short-term conversation, episodic records, promotion to long-term, knowledge-base points, an entity graph, experience records, retention and pruning, and redaction. Set `AIDON_MEMORY_BACKEND` to force a backend.

**Budgets and governance.** A file-based governor caps model calls, tokens, and learns per conversation and fails closed; budgets and trace record what a run spent and did.

**Voice and images.** Muse Voice Transcribe provides speech-to-text through a transcribe tool, and Fish Audio provides text-to-speech. Muse Image 1.0 generates and edits images and diagrams as a tool — not as the agent — with generation approval-gated and credit-aware.

**Research with sources.** Web search (Tavily or SearXNG) and YouTube search, metadata, and transcripts feed a research report in which facts must be backed by a source excerpt.

**Optional integrations.** Gmail API, Slack API, YouTube Data API, GitHub tools, Playwright MCP for browser automation, SAM segmentation for video editing, FFmpeg and Pillow for video and image processing, and Three.js / three-vrm for an optional 3D avatar viewer. Each requires its own local configuration or credentials.

**One-way social publishing.** Threads and Instagram publishing, kept separate from the rest of the stack.

---

## Where things live

Code lives in `src/`, grouped rather than flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant stores, EmbeddingGemma embeddings, application records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing (Threads, Instagram) plus YouTube search, metadata, and transcripts
- `docker/` and `compose.yaml` — the Dockerfile, build rules, and the Compose profiles

`src/` has no modules at the top level, only `__init__.py` and the groups.

---

## Models and supporting stack

**Meta models**

- **Muse Spark Open** (Baseten API) — the reasoning engine: goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Muse Image 1.0** — image and diagram generation and editing, through the same API key and endpoint as the chat model.
- **Muse Voice Transcribe** — speech-to-text.
- **SAM** — segmentation for video editing, via the Meta Model API Responses API.

**Supporting services**

- **Llama 3.2** served by local Ollama handles the front-end chat experience, keeping the more expensive Muse Spark calls focused on agentic planning and tool work. Aidon supports Ollama's native chat API and the model is configurable.
- **Clef 9B** (served by Modal) handles compact routing and ranking decisions, including intent routing and workflow selection. The model ID is configurable.
- **EmbeddingGemma 2** (`google/embeddinggemma-2`) turns text and images into dense embedding vectors locally.
- **Fish Audio** provides text-to-speech.
- **Modal** runs the configured remote sandbox and the Clef inference service.

All of these sit behind a single `ModelClient` interface (`HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, and a `FakeClient` for tests), so the model behind a given role is a configuration choice.

---

## Further reading

- [Features](docs/FEATURES.md) — the four hackathon capabilities and Mermaid workflow diagrams
- [Installation](docs/INSTALLATION.md) — prerequisites, setup, and launch
- [Configuration](docs/CONFIGURATION.md) — models, `.env`, and the Aidon home
- [Usage](docs/USAGE.md) — WebUI and messaging, the core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- [Security notes](docs/SECURITY.md) — trust boundaries and safe operation
- [Architecture](docs/ARCHITECTURE.md) — run order, components, storage, and security boundaries
- [Roadmap](docs/ROADMAP.md) — what is built, what is not built yet, and what is post-hackathon

---

## Post-hackathon direction

These are ideas for direction, not shipped features: procedural 3D game-asset generation (cube, sphere, and cylinder primitives exist today), a dedicated live toolset as a subsystem, a stronger Tier-2 sandbox backend behind the isolation seam, deterministic plan validation with a canonical plan format and cross-file validator, and a longer-term biological simulation layer exploring bio-inspired circuits and emergent agent behavior.

---

## License

Apache-2.0.