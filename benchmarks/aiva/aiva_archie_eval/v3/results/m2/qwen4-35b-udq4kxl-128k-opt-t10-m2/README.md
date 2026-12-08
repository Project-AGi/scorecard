# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is a single-agent assistant you talk to in plain language. You tell it one goal — *"Plan a dinner for two"*, *"Build a chart of my Q3 numbers"*, *"Make me a short explainer video"* — and it does the rest: it works out the workflow, researches what it needs, writes code and runs it in an isolated sandbox, checks its own output against acceptance criteria, asks you to approve anything that goes live, and remembers what it learned so the next similar goal is cheaper and faster.

It exists because most people who want AI to do complex work for them don't want to write long prompts or choreograph the steps themselves. Aidon's premise is that the agent should figure out the workflow itself, using as little time and as few tokens as it can, and that its autonomy should never outrun its owner's consent.

Aidon was written from scratch in ten days (October 26 – November 4, 2026) for the Meta Global AI Developer Hackathon. It is **experimental**: the core loop is real and used in the demo, but not every planned agentic capability is implemented yet, and parts are still being tested as features are added.

Aidon has no centrally hosted backend. You run the app and WebUI on your own computer or server, and its model, memory, and sandbox choices keep their data there. Only the integrations you opt into (hosted inference, Fish Audio TTS, Gmail, Slack, etc.) send data to their providers. Your keys stay in your local Aidon configuration, outside this repository.

---

## How it works: from goal to completion

The end-to-end path below is the core loop of Aidon. It is implemented around `GoalRunner` (in `src/agentic/loop.py`), which is assembled from focused mixins — planning, plan execution, tool dispatch, capability interview, run support, run finalization — and driven from the CLI/service entry point in `src/system/main.py`.

### Step 0 — Start-up and wiring

When you launch Aidon, configuration is loaded from the environment and from `.env` in your Aidon home (`src/system/config.py`). The runtime helpers in `src/system/runtime.py` then build the pieces the run needs:

- a **model client** — one interface, any model behind it (`src/system/model_client.py` offers an HTTP/OpenAI-style client, a client for Ollama's native chat API, a Meta Model API client, and a fake client used for tests and demos),
- a **memory** object (`src/memory/`), created lazily so short runs don't pay for it,
- a **sandbox** (`src/capabilities/sandbox.py`),
- an **approval gate** (`src/interface/approval.py`) — for the CLI it is wired to you on the terminal, for scheduled or unattended runs it is wired differently,
- a **governor** with file-based caps on model calls, tokens, and learning events, which **fails closed**,
- a researcher for web work, if web research is enabled.

Nothing is executed at this point; the agent is only assembled and ready.

### Step 1 — Choose a mode

Aidon picks a mode for the conversation:

- **Plan mode** is the default. You state a goal, Aidon plans and runs, then stops for your approval at the consequential points.
- **Ask mode** is a guided interview. Aidon asks short questions in chat and turns your answers into a *verified spec* — a structured goal specification with placeholders resolved (`src/agentic/interview.py`, `src/agentic/spec.py`). A spec is checked by code (`Spec.verify()`) and rendered as a Markdown spec sheet you can read, edit, and re-attach.
- An **attached spec sheet** can also supply the requirements directly instead of an interview.
- **Execute mode** runs straight through with what was given.

The same conversation works from the WebUI, from WhatsApp or Slack, or from the command line — the mode and interview logic sit above the surface, not inside it.

### Step 2 — Research and recall

Before planning, Aidon tries to gather what it needs from memory and from the web, rather than from model assertion:

- **Recall** runs hybrid retrieval over past episodes and knowledge: lexical and dense vector scoring combined, with an knowledge-base and entity-graph layer behind it. Text and images are embedded locally with Google EmbeddingGemma 2 through Sentence Transformers/PyTorch. Depending on configuration and what already exists, memory points are stored in SQLite (optionally with FAISS CPU indexes for dense vectors) or in Qdrant; `AIDON_MEMORY_BACKEND` forces a choice. Retention and decay rules prune what is no longer worth keeping, and a recall budget keeps the amount of retrieved text that reaches a prompt bounded.
- **Research** fetches and reads real sources — web pages (via Tavily or SearXNG if configured) and YouTube (search, metadata, transcripts) — producing a `ResearchReport` of `Source` items. The rule Aidon holds itself to: a fact counts only if the source excerpt actually contains it. Longer or deeper research uses the research agents / deep-research path, with caching and an allow-list governing what may be fetched.

### Step 3 — Plan

Aidon writes the plan as a **directed acyclic graph**, not a loose list of bullets. Each node carries its arguments, its deliverable, the acceptance criteria that make it "done", and its dependencies (`src/agentic/dag.py`). Planners and validators (`planning.py`, `plan_guard.py`, `dag.validate()` / `validate_strict()`) check that the graph is well formed and can be topologically ordered before any of it runs.

Two things feed the plan:

- **Similar past work.** If a stored DAG resembles the new goal above a similarity threshold, Aidon adapts it instead of re-planning from scratch — generalizing the old nodes, instantiating them for the new goal, and swapping in the right tools and skills (`src/agentic/adapt.py`). Saved DAGs live in a file-based library (`src/agentic/dag_store.py`), and multiple stored DAGs can be composed or combined when a goal needs more than one workflow.
- **Experience with failure.** Failure lessons recorded from previous runs, plus triage notes about which capabilities are available, are summarized into the plan context so known traps are avoided.

Where research changes the picture, Aidon replans (bounded by a replan limit) instead of executing a stale plan.

### Step 4 — Sandbox

Nothing is trusted until it has run somewhere isolated. Steps execute in a sandbox from `src/capabilities/sandbox.py`, whose backend you configure:

- **Modal Sandbox** (remote),
- **Docker**,
- **Bubblewrap**,
- a plain **subprocess** inside a workdir,
- or a **VM over SSH** that you already operate.

The sandbox enforces resource limits (time, memory, process count, file size, CPU seconds) and network policy, and it tells you loudly when isolation is not available if you require it. Tools — the only tools the loop executes directly (`src/capabilities/tools.py`) — run inside that workdir through a `ToolRegistry`, with paths confined to it and with network access only if the run allows it. `DAGExecutor` (`src/agentic/dag_executor.py`) walks the graph, can run independent nodes in parallel, and writes checkpoints per node so an interrupted run can be resumed rather than repeated.

If a step fails, Aidon repairs **only the failed step**, and only a bounded number of times per run (`MAX_ATTEMPTS`, with a separate cap on plan repairs). Successful steps are not silently redone.

Verification is by code, not by opinion: `src/agentic/verify.py` inspects the actual deliverables — including text extracted from PDFs and Office documents — and checks each criterion, with extra checks for things like currency totals in a ledger and requested items in a list. An optional model "second opinion" verifier exists but is **off by default**.

### Step 5 — Approve (you)

Before anything consequential goes live, Aidon presents **one decision card** and waits for a human (`src/interface/approval.py`). You can approve or reject from the WebUI, from the CLI, or by replying `approve` / `reject` on WhatsApp or Slack. The gate **fails closed on timeout**: if nobody answers, the action does not happen. Optional pre-approval gates can decide what is worth asking about in the first place, and run controls let you steer or stop a running goal.

### Step 6 — Live

Execution proceeds **only with what you approved**. Aidon performs the approved live actions, verifies the result the same way it verified in the sandbox, and rolls back on failure — versioned file writes keep the previous state so a bad change can be backed out. The outcome is summarized for you as a delivery summary and run report; run stats (calls, tokens, elapsed time, repair counts) are reported at the end of a goal, and a trace of the run is written for inspection.

### Step 7 — Learn

After a successful run, Aidon keeps what worked:

- the **DAG** is saved to the DAG library and remembered, so a similar future goal is recalled and adapted rather than re-planned — saving tokens and model calls;
- **new skills and tools** the run produced are persisted through the tool/skill system;
- episodes and facts are recorded in memory (short-term conversation state, episodic memory, prompts to long-term memory, and periodic conversation summaries), with redaction applied to what is stored.

An idle learn cycle can then work through the skill library on its own — consolidating and retiring skills — within daily caps.

---

## Installation and setup

**What you need**

- Python **3.12+**. Aidon is developed for Ubuntu 22.04 and runs on your own machine or server.
- An Aidon home directory — created by `setup.sh` — that holds your `.env`, memory stores, the tool/skill library, saved DAGs, traces, and run state. `AIDON_HOME` points at it.
- **Model access** you configure yourself:
  - a chat model for the front-end conversation — Aidon speaks Ollama's native chat API and is set up with Llama 3.2 served locally by Ollama; the model is configurable;
  - the **agentic model**, Muse Spark Open, via the Baseten API, which does goal understanding, interviewing, plan and DAG construction, recall/adaptation, repair, and verification;
  - optionally the Meta Model API for **Muse Voice Transcribe** (speech-to-text), **Muse Image 1.0** (image generation/editing as a tool), and **SAM** segmentation for video editing;
  - optionally a **decision model** for compact routing and ranking (intent routing, workflow selection) — the deployed setup uses Clef 9B served by Modal, with a configurable model ID.
- Embeddings run locally via Sentence Transformers/PyTorch (`google/embeddinggemma-2`), so a working local Python environment with those libraries is expected.
- **Optional, each needing its own configuration or credentials:** Modal (remote sandbox and decision-model hosting), Docker, an SSH-accessible VM for execution, Tavily or SearXNG for web search, the YouTube Data API, Gmail API, Slack API, Fish Audio for text-to-speech, Playwright MCP for browser automation, FFmpeg and Pillow for video/image processing, and Three.js / three-vrm for the optional 3D avatar viewer.

**Getting started**

```sh
# 1. Set up the Aidon home (creates it, plus the default configuration)
./setup.sh

# 2. Put in your own endpoint, key, and model name in $AIDON_HOME/.env
$EDITOR "$AIDON_HOME/.env"

# 3. Launch the WebUI, then open http://127.0.0.1:8765/
./launch.sh

#    ...or a conversational chat in the terminal
./launch.sh --cli
```

**Running a goal directly**

```sh
./launch.sh goal "Plan a dinner for two"

# equivalent, straight through the Python entry point
python -m src.system.main goal "Plan a dinner for two"
```

There is no separate install step for services: Aidon has no Aidon-hosted backend, and memory, models, and sandboxing are all local choices you make in configuration. Docker users can build from the `Dockerfile` in `docker/` and use the single `compose.yaml`, which carries standard, development, desktop, and clean-home profiles.

For deeper detail, the repository's own guides are the authoritative source: `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/ARCHITECTURE.md`, and `docs/SECURITY.md`.

---

## Usage

**Ways to talk to Aidon**

| Surface | What it is |
|---|---|
| **WebUI** | The local web interface at `http://127.0.0.1:8765/` after `./launch.sh`, with chat, run views, settings, workflows, capabilities, and labs pages. |
| **WhatsApp / Slack** | The same conversation from a messenger; approvals are given by replying `approve` or `reject`. |
| **CLI** | `./launch.sh --cli` for a conversational terminal chat, or a one-shot goal with `./launch.sh goal "..."`. |
| **v1 API and MCP** | An HTTP v1 interface (`src/interface/v1.py`) and an MCP server/client pair, so other tools can drive Aidon. |

**Giving it a goal**

Type the goal the way you would say it out loud. Plain language is the whole requirement — there is no prompt format to learn. Two things make a goal land better, though they are optional:

- If your requirements are already written down, attach a **spec sheet** and Aidon will read it instead of interviewing you.
- If you'd rather be asked, choose **Ask mode**; Aidon will run a short interview and produce a verified spec you can inspect before anything runs.

Voice is supported when it is switched on: speech-to-text goes through Muse Voice Transcribe so you can dictate rather than type, and Fish Audio provides text-to-speech output.

**What happens after you send a goal**

Aidon routes and interprets the goal, recalls anything relevant from memory and prior workflows, researches if the goal needs outside facts, and builds a DAG plan. It executes the steps in the sandbox, verifies the deliverables by code, and retries only the steps that failed. When it reaches something consequential, it stops and shows you a decision card; approve it and it does the live work, verify and rollback on failure, or reject and it holds. When the run finishes you get a delivery summary and run statistics, and the workflow and any new skills are stored for next time.

You can inspect a goal in progress — traces, run state, deliverables, and budgets (call, token, and learning caps per conversation) are all part of normal operation, and a run can be stopped through run control.

**Growing its own tools**

Aidon can write tools for itself. A tool plugin is a directory containing a manifest and module files. Aidon drafts it, tests it in the sandbox, scans it for unsafe patterns, and then asks for your approval; once adopted, its tools are usable in the current run and in every later goal. Skills move through a **candidate → validated → trusted** lifecycle, and only trusted skills are put into plan prompts.

---

## Key features

- **Natural language and interview as the input.** You state a goal in everyday language; Aidon can interview you to fill in the gaps and turn the conversation into a verified spec, so no programming or prompt-engineering skill is needed. Plan mode is the default, Ask mode offers the guided interview, and an attached spec sheet or Execute mode covers the rest.
- **Plans as DAGs, not checklists.** Work is represented as a graph of steps with dependencies, deliverables, and acceptance criteria, so Aidon knows what depends on what and what "done" means for each step. Independent nodes can run in parallel and interrupted runs resume from checkpoints.
- **Secure hybrid memory.** Local embeddings (EmbeddingGemma 2) feed a hybrid lexical-plus-vector retrieval layer over SQLite (with optional FAISS) or Qdrant, with knowledge-base, entity-graph, experience, and retention layers. Research is source-grounded: facts are accepted only when a source excerpt contains them.
- **Sandbox-first execution.** Modal, Docker, Bubblewrap, subprocess, or an SSH-targeted VM, with resource limits, confined paths, and explicit network policy. Nothing goes live before it has been proven in the sandbox.
- **Verification by code, with bounded repair.** Deliverables are inspected and checked against criteria programmatically; only failing steps are repaired, and only up to a fixed number of attempts. An optional model verifier is available but off by default.
- **Human-in-the-loop approval, fail-closed.** One decision card before consequential live action, approvable from the WebUI, the CLI, or by replying in WhatsApp/Slack, silently treated as "no" if it times out. Live execution covers exactly what was approved, with rollback on failure.
- **Self-written tools and skills.** Drafting, sandbox testing, security scanning, human-approved adoption, and a candidate → validated → trusted skill lifecycle that gates what enters plan prompts.
- **Learns from each successful run.** Eligible successful workflows are saved and can be recalled and adapted to similar goals; failure lessons, episodes, and consolidated skills accumulate, reducing repeated planning work, tokens, and calls. The internal governor caps calls, tokens, and learning events per conversation and fails closed.
- **Optional multimodal capabilities.** Image generation and editing (Muse Image 1.0, approval-gated and credit-aware, used as a tool rather than as the agent), speech-to-text via Muse Voice Transcribe, text-to-speech via Fish Audio, chart generation, document/office/ebook output, video processing including SAM segmentation, GitHub, Gmail, browser automation via Playwright MCP, one-way social publishing to Threads and Instagram, YouTube search and transcripts, and an optional 3D avatar viewer.
- **Interfaces beyond chat.** A v1 HTTP API, an MCP server/client, triggers and a scheduler loop for goal entries that open on conditions or a schedule, and MCP discovery/acquisition for extending what it can do.

---

## Where things live in the code

`src/` is grouped by concern, with no modules at the top level — only `__init__.py` and the groups:

- `src/system/` — configuration, the model client(s), runtime construction, and `main.py`, the entry point and CLI parser.
- `src/agentic/` — the goal loop, DAG construction and storage, workflow adaptation, interview and spec, planning and research, verification, budgets, traces, and the learn cycle.
- `src/memory/` — memory and vector stores, embeddings, knowledge base, entity graph, experience, redaction, retention.
- `src/interface/` — WebUI, messaging (WhatsApp, Slack), the v1 API, MCP, triggers, scheduler, approval gate, run control, reports.
- `src/capabilities/` — sandbox and execution, tools and plugins/skills, search, voice, GitHub, email, images, charts, Unity, Playwright MCP, SAM, video, security gates and probes.
- `src/social/` — one-way social publishing (Threads, Instagram) and YouTube search, metadata, and transcripts.
- `docker/`, `compose.yaml` — the Dockerfile, build ignore rules, the opt-in desktop demo launcher, and the single Compose file with its profiles.

If you want to poke at the project without spending model calls, note that a fake model client exists alongside the real ones for exactly that sort of work.

---

## Notes on status

Aidon was built in ten days and is still under active development. It is honest about what that means: the roadmap document separates what is built, what is demoed, and what is neither. Known open directions include arbitrary game-asset mesh generation (only cube, sphere, and cylinder primitives exist today), a dedicated live-toolset subsystem, a stronger sandbox backend behind the isolation seam, deterministic cross-file plan validation, and a longer-term, exploratory biological-simulation layer. Treat behavior as subject to change.

**Documentation and demo:** the guides in `docs/` (Features, Installation, Configuration, Usage, Security, Architecture, Roadmap) are the reference; an intro deck is at `demo/assets/index.html`, and a three-minute demo video is listed as coming soon. The project is also indexed on DeepWiki.

Licensed under Apache-2.0.