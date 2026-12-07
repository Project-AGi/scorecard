# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is a self-hosted AI agent you talk to in plain language. You give it one goal — "plan a dinner for two", "build me a chart of these numbers", "edit this video" — and Aidon works out the steps itself, runs them in a sandbox, checks its own work with code, asks you before anything goes live, and remembers what it did so the next similar goal is cheaper and faster.

It exists because most people who want AI to do complex things don't know how to write effective prompts or how to guide a model through the necessary steps. Aidon's answer is to let the AI figure out the workflow for completing its user's goal, while spending as little time and as few tokens as it can. You describe the outcome; Aidon handles the planning, the tooling, and the verification.

Aidon has **no central Aidon-hosted service**. You run the app and its WebUI on your own computer or server, and the local model, memory, and sandbox options keep their data on that machine. If you choose Modal for the sandbox, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to those providers. API keys stay in your local Aidon configuration, outside this repository.

> **Status:** experimental. Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development — not all planned agentic capabilities are implemented yet. Licensed Apache-2.0.

---

## How it works: the goal-execution pipeline

Every goal Aidon takes goes through the same loop, implemented by the goal runner in `src/agentic/loop.py`. Here is the flow from your goal to completion.

**1. Mode selection.** When a goal arrives, Aidon picks how to handle it. **Plan mode is the default**: the agent goes straight to research and planning. **Ask mode** runs a guided interview instead — Aidon asks you questions in chat and turns your answers into a verified specification before it plans anything. You can also attach a spec sheet, which supplies the requirements directly, or run straight through in **Execute mode**. The interview and the spec sheet both end in the same thing: a `Spec` object that is verified before it is used (`src/agentic/interview.py`, `src/agentic/spec.py`).

**2. Research and recall.** Before planning, Aidon gathers context from two directions. It does real research — web search and YouTube — through a researcher that fetches sources and builds a research report (`src/agentic/research.py`). The rule it works under is *facts with sources, not model assertions*: a fact only counts if a source excerpt actually contains it. In parallel it recalls from its own memory — past episodes and stored knowledge — using hybrid retrieval over dense and sparse vectors (`src/memory/memory.py`, `src/memory/stores.py`). Whatever it recalls is folded into the planning context.

**3. Planning.** Aidon turns the goal into a plan: steps, each with a deliverable and acceptance criteria. The plan is not a loose list — it is a **directed acyclic graph (DAG)** of nodes with dependencies, so the agent knows what depends on what and what "done" means for each step (`src/agentic/dag.py`, `src/agentic/planning.py`). If research turns up something that changes the plan, the agent replans. If a previous run failed, failure lessons are folded in.

**4. Sandbox execution and verification.** The plan runs in an isolated workdir through the sandbox layer (`src/capabilities/sandbox.py`), on one of the supported backends: **Modal Sandbox, Docker, a local subprocess, or a VM over SSH** (Bubblewrap and Docker are the local isolation options). The DAG executor walks the graph in topological order, can run independent nodes in parallel, and writes checkpoints so a crashed run can resume (`src/agentic/dag_executor.py`). Only the tools registered for the loop are executed directly (`src/capabilities/tools.py`).

When a step produces a deliverable, Aidon verifies it **by code, not by assertion** (`src/agentic/verify.py`): it reads the deliverable back out of the workdir — including text extracted from PDFs, office documents, and binary files — and checks each acceptance criterion against what is actually on disk. There is an optional model second opinion available, but it is off by default. If a step fails, only the failed steps are repaired, and repair is attempted at most 3 times.

**5. Human approval.** Before anything consequential goes live, Aidon presents you with a single decision card and waits (`src/interface/approval.py`). The gate **fails closed on timeout** — if you don't answer, nothing happens. On WhatsApp or Slack you can approve or reject by simply replying `approve` or `reject`.

**6. Live execution.** Only the actions you approved are executed live. Aidon verifies the result and rolls back on failure, so the agent's autonomy never outruns its owner's consent.

**7. Learning.** After a successful run, Aidon persists what it learned: the DAG of the workflow and any new skills it created (`src/agentic/dag_store.py`, `src/capabilities/skill_lifecycle.py`). The next time you ask for something similar, Aidon recalls the saved workflow and **adapts** it to the new goal instead of replaying it blindly or planning from scratch (`src/agentic/adapt.py`) — which saves tokens and model calls. There is also an idle self-improvement cycle that consolidates and retires entries in the skill library (`src/agentic/learn_cycle.py`).

Throughout the run, a **governor** enforces file-based caps on model calls, tokens, and learns, and fails closed (`src/agentic/governor.py`); budgets, traces, and run control are tracked alongside it.

---

## Installation and setup

### What you need

- **Python 3.12+** (the project targets Ubuntu 22.04)
- An **endpoint, API key, and model name** for the model you want Aidon to reason with
- Optional, depending on what you want to use:
  - **Docker** or **Modal** for sandboxed execution
  - **Ollama** running locally if you want the front-end chat model served locally
  - **Qdrant** if you want to use it as the memory backend (otherwise SQLite + FAISS is used)
  - Credentials for any optional integrations you enable (web search, YouTube, Gmail, Slack, Playwright MCP, Fish Audio)

### Setup

Run the setup script, then fill in your own endpoint, key, and model name in the generated `.env` file:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
```

Configuration is loaded from the environment and from `.env` under the Aidon home directory (`src/system/config.py`). The home directory is created on first run. If you want to force a particular memory backend instead of letting Aidon choose, set `AIDON_MEMORY_BACKEND`.

### Launch

```sh
./launch.sh                              # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                        # conversational command-line chat
./launch.sh goal "Plan a dinner for two" # run a single goal
```

The same entry point can be invoked directly with Python:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

A Dockerfile, build ignore rules, and an opt-in desktop demo launcher live in `docker/`, and `compose.yaml` provides standard, development, desktop, and clean-home profiles.

---

## Usage

### Giving Aidon a goal

You can talk to Aidon in four ways, and the same conversation works in all of them:

- **WebUI** — start it with `./launch.sh` and open `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for a conversational chat, or `./launch.sh goal "..."` / `python -m src.system.main goal "..."` to run a single goal.
- **WhatsApp** and **Slack** — send your goal as a message. Approvals also work here: reply `approve` or `reject` to a decision card.

### What happens next

Type your goal in plain language. If Aidon has enough to go on, it plans and starts working in the sandbox. If it doesn't, it will interview you — asking questions in the conversation until it has what it needs — and produce a verified spec before it plans. You can also attach a spec sheet up front to supply the requirements yourself.

As the run proceeds you will see it research, plan, and execute. When it reaches something consequential, you get **one decision card** to approve or reject; if you don't answer in time, the gate fails closed and the action does not happen. After the run finishes, Aidon reports what it did and saves the workflow for reuse.

### Tools, skills, and plugins

Aidon can grow its own capabilities. A **tool plugin** is a directory containing a manifest and module files. Aidon drafts it, tests it in the sandbox first, scans it for unsafe patterns, and adopts it **only on human approval**. Once adopted, its tools are usable immediately in the current run and in every later goal. **Skills** move through a `candidate → validated → trusted` lifecycle, and only trusted skills are allowed into plan prompts.

---

## Key features

- **Natural language and interview as the source input.** Aidon understands goals in plain natural language and can interview you to fill in missing details, so people without programming or AI experience can drive an autonomous agent just by talking to it. Plan mode is the default; Ask mode gives you a guided interview that produces a verified spec before planning. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

- **It grows its own capabilities.** Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows — including niche ones tailored to your own task. Nothing is adopted without human approval, and skills must earn trust before they influence planning.

- **A human stays in the loop for decisions.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts). The approval card fails closed on timeout.

- **DAG generation of workflows after successful runs.** Plans are represented as DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

- **Evidence-based verification.** Deliverables are checked by reading them back and testing the acceptance criteria against real files, rather than trusting the model's claim that it succeeded.

- **Local-first memory.** Memory runs on SQLite with optional FAISS indexes, or Qdrant, with embeddings from Google EmbeddingGemma 2 loaded locally. Automatic backend selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite. Set `AIDON_MEMORY_BACKEND` to force a choice.

- **Cost control.** A governor enforces file-based caps on calls, tokens, and learns and fails closed; lightweight phases can use a fast model tier to keep costs down; and saved workflows let similar goals skip repeated planning.

---

## Models and supporting services

Meta models power Aidon's main agentic reasoning and its optional image and speech-to-text features:

- **Muse Spark Open** (via Baseten API) — the reasoning engine: goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results.
- **Muse Image 1.0** — generates and edits images and diagrams for workflows that need them, through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware.
- **Muse Voice Transcribe** — speech-to-text, so you can speak to the agent instead of typing.
- **SAM** — segmentation, used for video editing.

The rest of the stack is non-Meta:

- **Front-end chat:** local Ollama serving Llama 3.2 handles lightweight conversational turns, keeping the more expensive Muse Spark calls focused on agentic planning and tool work. Aidon supports Ollama's native chat API and the model choice is configurable.
- **Decision model:** Clef 9B in the deployed setup handles compact routing and ranking decisions, including intent routing and workflow selection. The model ID is configurable; Modal serves the Clef inference endpoint.
- **Speech output:** Fish Audio provides text-to-speech.
- **Sandbox and inference hosting:** Modal runs the configured remote sandbox and the Clef inference service. For local execution, Aidon also supports Bubblewrap and Docker; an SSH connection can target a VM you already operate.
- **Optional integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation; Three.js and three-vrm for the optional 3D avatar viewer; FFmpeg and Pillow for video and image processing. Each requires its own local configuration or credentials when used.

---

## Project layout

Code lives in `src/`, grouped rather than flat. `src/` itself has no modules at the top level, only `__init__.py` and the groups.

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing (Threads and Instagram), plus YouTube search, metadata, and transcripts
- `docker/` — Dockerfile, build ignore rules, and the opt-in desktop demo launcher
- `compose.yaml` — the single Docker Compose file, with standard, development, desktop, and clean-home profiles

---

## Guides

- [Features](docs/FEATURES.md) — the four hackathon capabilities and Mermaid workflow diagrams.
- [Installation](docs/INSTALLATION.md) — prerequisites, setup, and launch.
- [Configuration](docs/CONFIGURATION.md) — models, `.env`, and the Aidon home.
- [Usage](docs/USAGE.md) — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- [Security notes](docs/SECURITY.md) — trust boundaries and safe operation.
- [Architecture](docs/ARCHITECTURE.md) — run order, components, storage, and security boundaries.
- [Roadmap](docs/ROADMAP.md) — what is built, what is not built yet, and what is post-hackathon.

You can also read Aidon's documentation on DeepWiki.

---

## Post-hackathon direction

These are ideas only, for direction — the full items are not in this repository, though small parts of the first two exist:

1. **Procedural 3D game-asset generation.** Cube, sphere, and cylinder primitives exist; a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet.
2. **Dedicated live toolset.** Individual live tools exist (YouTube, webcam); a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet.
3. **Stronger sandbox backend (spike).** A Tier-2 backend behind the isolation seam, with bubblewrap staying default until the probes say otherwise.
4. **Deterministic plan validation.** A canonical plan format plus a cross-file validator, so plan, ledger, and deliverables must agree by code before approval.
5. **Biological simulation layer with fruit fly connectome.** Exploring bio-inspired neural circuits, reinforcement learning with reward signals, adaptive neural processes, and emergent decision-making.

---

## License

Apache-2.0.