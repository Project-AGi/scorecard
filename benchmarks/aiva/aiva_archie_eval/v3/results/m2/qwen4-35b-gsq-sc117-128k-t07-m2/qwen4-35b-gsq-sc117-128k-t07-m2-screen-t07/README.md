# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is a single, self-hosted agent that you hand **one goal** to, in plain language, and it does the rest: it works out the workflow, gathers what it needs, runs the work in a sandbox, checks its own results against concrete criteria, asks you for approval before anything goes live, and remembers what it learned so the next similar goal is cheaper and faster.

It exists because most people who want AI to do complex work don't know how to write the prompts or sequence the steps. Aidon's answer is to let the agent work out the workflow itself, using as little time and tokens as it can, while keeping a human in charge of the decisions that matter. You describe the outcome you want; Aidon plans it, builds any capabilities it lacks, and validates its own output before reporting back.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still **experimental**: components are tested as features are added, and not every planned agentic capability is implemented yet. There is no central Aidon-hosted service — you run the app and its WebUI on your own computer or server, and keys stay in your local configuration outside this repository.

---

## How it works: the goal-execution pipeline

A run is a single pipeline. It starts when a goal arrives at the entry point (`src/system/main.py`, reachable from the CLI or from the WebUI/messaging surfaces) and ends with a delivered result and a persisted record of what happened. Configuration is loaded first by `Config` (`src/system/config.py`) from the environment and `.env`, and shared runtime pieces — memory, the governor, the sandbox, the web researcher, the approval gate — are constructed by the helpers in `src/system/runtime.py`, which are used by both the CLI and service startup.

**1. Mode selection.** Aidon picks a mode for the goal. **Plan mode** is the default. **Ask mode** runs a guided interview that turns your chat answers into a verified spec before any planning happens. An attached spec sheet can supply the requirements directly, and **Execute mode** runs straight through without an interview.

**2. Interview and spec (Ask mode).** `InterviewRunner` (`src/agentic/interview.py`) asks its questions in the conversation rather than in forms, prefills from any previous spec for the same goal, and writes the result to a spec file. The `Spec` model (`src/agentic/spec.py`) holds the structured goal, can be loaded from an attached Markdown spec sheet, and is checked by `Spec.verify()` before it is used. Only verified specs drive planning.

**3. Research and recall.** Before planning, Aidon gathers real sources rather than relying on model assertions. `Researcher` (`src/agentic/research.py`) fetches pages with an allowlist, produces `Source` records, and returns a `ResearchReport`; web search (Tavily or SearXNG) and YouTube search/transcripts are available, and a deep researcher can be built for longer investigations. In parallel, `Memory` (`src/memory/memory.py`) performs hybrid recall over past episodes and stored knowledge, and facts are used only when a source excerpt actually contains them.

**4. Planning as a DAG.** `PlanningMixin` (`src/agentic/planning.py`) turns the goal, spec, research context, recalled memory, and relevant failure lessons into a plan of steps, each with a deliverable and acceptance criteria. The plan is a **directed acyclic graph** (`src/agentic/dag.py`): nodes carry dependencies, so Aidon knows what depends on what and what "done" means for each step. The graph is validated (`DAG.validate`, `validate_strict`, `topological_order`) and converted to plan steps before execution. If research contradicts the plan, `_research_and_replan` revises it, within a bounded number of replans.

**5. Sandbox execution.** Work runs isolated first. `Sandbox` (`src/capabilities/sandbox.py`) executes commands in a dedicated workdir with resource limits, and can run through a Modal remote sandbox, Docker, a local subprocess/bubblewrap backend, or a VM over SSH. The loop only executes tools directly through the `ToolRegistry` (`src/capabilities/tools.py`) — sandbox tools — while `DAGExecutor` (`src/agentic/dag_executor.py`) walks the graph, optionally in parallel, writing checkpoints so a crashed run can resume instead of restarting.

**6. Verification and repair.** `verify_plan` (`src/agentic/verify.py`) checks the work **by code**, not by assertion: it reads deliverables (including text extracted from PDFs, office files, and binaries), checks budget and currency criteria, requested items, and exact-content requirements. An optional model verifier can give a second opinion and is off by default. Only failed steps are repaired, and repair is capped at a small number of attempts (`MAX_ATTEMPTS`) and plan repairs (`MAX_PLAN_REPAIRS`).

**7. Human approval.** `ApprovalGate` (`src/interface/approval.py`) presents one decision card before any live action. It **fails closed** on timeout — no approval means no live action. Approvals can also be given by replying `approve` or `reject` in WhatsApp or Slack.

**8. Live execution.** After approval, Aidon executes only what was approved, verifies the result again, and rolls back on failure.

**9. Learning and persistence.** Finally, `RunFinalizationMixin` and the memory layer persist the run: the DAG is saved to the file-based `DagStore` (`src/agentic/dag_store.py`), experience and failure lessons are recorded, and any newly adopted skills are kept in the skill library. On a similar future goal, `adapt.py` generalizes and reinstantiates the saved workflow instead of replaying it blindly, and `DAG.adapt_dag` / `compose_dags` reuse and join stored graphs — saving tokens and calls. A `Governor` (`src/agentic/governor.py`) enforces file-based caps on calls, tokens, and learns per conversation and fails closed, and an idle `learn_cycle` consolidates the skill library between runs.

**Capability growth cuts across this pipeline.** When Aidon lacks a tool, the plugin path (`src/capabilities/plugin_generation.py`, `plugin_scan.py`, `plugins.py`) drafts it, tests it in the sandbox, scans the source for unsafe patterns and secrets, and adopts it only after human approval; adopted tools are usable immediately in the current run and in every later goal. Skills move through a **candidate → validated → trusted** lifecycle (`skill_lifecycle.py`), and only trusted skills are allowed into plan prompts.

---

## Installation and setup

**What you need**

- Python **3.12+** (the project is developed on Ubuntu 22.04; the demo environment is NVIDIA-accelerated).
- A model endpoint and API key. The main agentic model is **Muse Spark Open** served from the Baseten API; **Llama 3.2** on a local Ollama handles lightweight conversational turns, and Aidon supports Ollama's native chat API with a configurable model choice.
- Optional services, each requiring its own credentials or local configuration when used: Meta Model API (Muse Image 1.0, Muse Voice Transcribe, SAM segmentation), Fish Audio for speech output, Modal (remote sandbox and Clef inference), Docker or bubblewrap for local isolation, Tavily or SearXNG for web search, YouTube Data API, Gmail API, Slack API, Playwright MCP, and FFmpeg/Pillow for media work.

**Getting started**

```sh
# 1. Install dependencies and create the Aidon home
./setup.sh

# 2. Put your own endpoint, key, and model name into the config file
#    (edit $AIDON_HOME/.env)

# 3. Run it — pick one:
./launch.sh                                    # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                              # conversational command-line chat
./launch.sh goal "Plan a dinner for two"       # one-shot goal
```

The same one-shot goal is available directly from the Python module:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

A Dockerfile lives in `docker/`, and `compose.yaml` is the single Docker Compose file, with standard, development, desktop, and clean-home profiles. Configuration is read from the environment and `.env` under the Aidon home; the config object exposes the workdir and library directory used by runs.

---

## Usage

**Ways to talk to Aidon.** The same conversation is available in several places:

- **WebUI** at `http://127.0.0.1:8765/` after `./launch.sh`.
- **Command line** — `./launch.sh --cli` for a conversational session, or `./launch.sh goal "..."` / `python -m src.system.main goal "..."` for a single goal.
- **WhatsApp** and **Slack** — you can also approve or reject pending actions by replying `approve` or `reject` in those channels.
- **Spec sheet** — attach a spec sheet to supply the requirements directly instead of interviewing.
- **Programmatic surfaces** — a v1 API and MCP server/client are part of the interface layer.

**What happens after you send a goal.** Aidon selects or is given a mode (Plan by default, Ask for the interview, Execute to run straight through). In Ask mode it interviews you until it has a verified spec. It then researches and recalls, builds a DAG plan with deliverables and acceptance criteria, executes it in the sandbox, and verifies the output by code — repairing only failed steps, up to the attempt limit. When it is about to take a live action, a single approval card is shown to you; if you do not answer in time, the card fails closed and nothing goes live. Once approved, only the approved actions run, get verified, and roll back on failure. You receive the result, and the DAG, experience, and any new skills are saved for the next similar goal.

Runs can be started from triggers and the scheduler, monitored through the WebUI runs pages, and traced; budgets, autonomy metrics, and trace output are available for inspection.

---

## Key features

- **Natural language and interview as input.** Describe a goal in plain language; Aidon can interview you to fill in missing details, so people without programming or AI experience can drive an autonomous agent by talking to it. The same conversation works in chat, WhatsApp, Slack, or the CLI.
- **Plans as DAGs, not lists.** Plans are graphs of steps with dependencies, deliverables, and acceptance criteria, so dependencies are explicit and "done" is defined per step.
- **Sandbox-first execution.** Work runs in a Modal sandbox, Docker, a local isolated subprocess, or over SSH to your own VM, with resource limits and crash-resume checkpoints.
- **Code-based verification with bounded repair.** Deliverables are checked by code (including text extracted from PDFs and office files); an optional model verifier is off by default; only failed steps are repaired, with a hard attempt cap.
- **Human-in-the-loop approval.** One decision card before any live action, fail-closed on timeout, and approvals by reply in WhatsApp or Slack.
- **Self-grown tools and skills.** Tool plugins are drafted, sandbox-tested, pattern-scanned, and adopted only on human approval; skills follow a candidate → validated → trusted lifecycle, and only trusted skills reach plan prompts.
- **Workflow reuse and adaptation.** Successful workflows are saved to a file-based DAG library and can be recalled, adapted, composed, and joined for similar future goals.
- **Grounded research.** Web search, YouTube, and hybrid recall over episodes and knowledge, with facts admitted only when a source excerpt contains them.
- **Persistent memory.** SQLite plus FAISS or Qdrant vector stores, EmbeddingGemma embeddings loaded locally, an entity graph, a knowledge base, experience and failure lessons, redaction, and retention — with `AIDON_MEMORY_BACKEND` available to force a backend.
- **Budgets and governance.** Per-conversation caps on model calls, tokens, and learns, enforced from files and failing closed.
- **Integrations.** GitHub, Gmail, Slack, RSS, image generation, charts, documents/office export, video and image processing, SAM segmentation, webcam and computer use, Playwright MCP, and one-way social publishing to Threads and Instagram.

---

## Where things live in the code

Code is grouped under `src/`, with no modules at the top level:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/agentic/` — the goal loop, DAG, adaptation, interview, planning, validation, budgets, trace, research
- `src/memory/` — memory stores, embeddings, entity graph, knowledge base, experience, redaction
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way publishing (Threads, Instagram) and YouTube search, metadata, transcripts

Model clients in `src/system/model_client.py` provide one interface over any backend: HTTP clients for the hosted API, a native client for Ollama-style endpoints, and a fake client for testing.

---

## Status and further reading

Aidon is a ten-day hackathon build and remains under active development. The repository documents what is built, what is not built yet, and what is aspirational; the roadmap section lists post-hackathon ideas (procedural 3D game-asset generation, a dedicated live toolset, a stronger sandbox backend, deterministic plan validation, and a biological simulation layer) that are **not** implemented.

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — built, not built, and post-hackathon

Aidon is released under the Apache-2.0 license, and documentation is also browsable on DeepWiki.