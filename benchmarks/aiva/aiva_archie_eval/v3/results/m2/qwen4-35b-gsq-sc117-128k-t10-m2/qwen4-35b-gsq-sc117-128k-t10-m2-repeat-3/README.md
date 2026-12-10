# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a single-agent system you talk to in plain language. You give it one goal — "plan a dinner for two", "research X and write it up" — and Aidon works out the steps itself, runs them in a sandbox, checks its own work with code, asks you to approve anything that goes live, and remembers the workflow so the next similar goal is cheaper and faster.

It exists because most people who want to use AI for complex tasks don't know how to write effective prompts or how to steer an AI through the necessary steps. Aidon's answer is to let the AI figure out the workflow for its user's goal, while spending as little time and as few tokens as possible. The user supplies intent; the agent supplies the plan, the tooling, and the verification.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It is licensed Apache-2.0 and is still **experimental**: components are being tested as features are added, and not all planned agentic capabilities are implemented yet.

There is no central Aidon-hosted service. You run the app and its WebUI on your own computer or server; local model, memory, and sandbox options keep their data on that machine.

---

## How it works: from goal to completion

A goal always travels the same pipeline. Each stage is a real module in `src/`, and the whole run is driven by the goal loop in `src/agentic/loop.py` (`GoalRunner`), started from `src/system/main.py`.

### 1. Choose a mode

Aidon accepts a goal in natural language and picks a mode for handling it.

- **Plan mode** is the default. The goal goes straight into planning.
- **Ask mode** runs a guided interview (`src/agentic/interview.py`) that turns your chat answers into a **verified spec** (`src/agentic/spec.py`) before any planning happens. The interview fills in missing details in conversation, not in forms.
- An **attached spec sheet** can supply the requirements directly, and **Execute mode** runs straight through without an interview.

The interview and the spec are the same conversation whether you reach it from the WebUI, WhatsApp, Slack, or the command line.

### 2. Research and recall

Before planning, Aidon gathers context from two directions:

- **Live research** — web search and YouTube. Facts are only accepted when a source excerpt actually contains them; the researcher (`src/agentic/research.py`) fetches pages and returns a `ResearchReport` built from `Source` objects rather than model assertions.
- **Hybrid recall** — a search over past episodes and stored knowledge in Aidon's memory (`src/memory/memory.py`), which mixes dense vector search with sparse/keyword ranking and applies retention ranking to what it surfaces.

Planning can then be re-run with the research findings folded in (`_research_and_replan`), and past failure lessons are attached as context.

### 3. Plan as a DAG

The plan is not a loose list of steps. It is a **directed acyclic graph** (`src/agentic/dag.py`) whose nodes carry dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. The graph can be validated, topologically ordered, converted to plan steps, edited node-by-node, reordered, composed from several DAGs, or adapted from a saved workflow for a new goal (`src/agentic/adapt.py`).

### 4. Run in the sandbox and verify

Execution happens in a sandbox (`src/capabilities/sandbox.py`) with an isolated working directory, resource limits, and an explicit network setting. Supported backends are **Modal Sandbox, Docker, subprocess, or a VM over SSH**; Bubblewrap and Docker are the local options. The sandbox reports whether it is actually isolated, and says so loudly when it is not.

Inside the sandbox, the loop only executes tools from the sandbox tool registry (`src/capabilities/tools.py`) plus any adopted plugin tools.

Results are then **verified by code** (`src/agentic/verify.py`): deliverables are read back from disk, criteria are checked against real file contents, and budget or item-count criteria are computed from the artifacts themselves. A model verifier can be enabled as a second opinion, but it is **off by default**.

Only **failed steps are repaired**, and only up to **3 attempts** per step.

### 5. Approve (you)

Before anything consequential goes live, Aidon presents **one decision card** through the approval gate (`src/interface/approval.py`). The gate **fails closed on timeout** — no answer means no live action. On WhatsApp or Slack you can approve or reject by simply replying `approve` or `reject`.

### 6. Go live

Only the approved actions are executed. The live run is verified again afterwards, and **failed work is rolled back**.

### 7. Learn

After a successful run, the DAG and any new skills are persisted (`src/agentic/dag_store.py`, the skill library, and the memory stores). The next similar goal can recall and adapt that workflow instead of re-planning from scratch, which saves tokens and model calls. An idle learn cycle (`src/agentic/learn_cycle.py`) can consolidate and improve the skill library between runs.

Throughout the run, a **governor** (`src/agentic/governor.py`) enforces file-based caps on model calls, tokens, and learns, and fails closed; budgets, traces, and run statistics are tracked alongside it.

---

## Installation and setup

### Requirements

- **Python 3.12+**
- **Ubuntu 22.04** (the documented target environment)
- **Docker** (supported) — or Modal for remote sandbox execution
- An NVIDIA-accelerated machine is the documented accelerated setup
- API credentials for the model endpoints you choose (see Configuration below)

### Quickstart

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

### Configuration

Configuration is loaded from the environment and from a `.env` file in the Aidon home directory (`$AIDON_HOME/.env`), by `src/system/config.py`. At minimum you supply your own **endpoint, API key, and model name**. Keys stay in your local Aidon configuration, outside this repository.

Memory backend selection is automatic: an existing or configured Qdrant store is preserved, otherwise SQLite + FAISS is preferred, falling back to Qdrant and then plain SQLite. Set `AIDON_MEMORY_BACKEND` to force a specific backend. Optional FastEmbed/SPLADE adds learned sparse retrieval; when it is not enabled, keyword vectors are used.

### Docker

The repository ships a `docker/` directory (Dockerfile, build ignore rules, and an opt-in desktop demo launcher) and a single `compose.yaml` with **standard, development, desktop, and clean-home** profiles.

---

## Usage

### WebUI

```sh
./launch.sh
# then open http://127.0.0.1:8765/
```

The WebUI (`src/interface/webui*.py`) is the main surface: start a conversation, give a goal, watch the run, review approval cards, and browse stored workflows and settings.

### Command line

```sh
./launch.sh --cli                          # conversational chat in the terminal
./launch.sh goal "Plan a dinner for two"   # one-shot goal
python -m src.system.main goal "..."       # same entry point, run directly
```

### Messaging

The same conversation works over **WhatsApp** and **Slack** (`src/interface/whatsapp.py`, `src/interface/slack_*.py`). Approvals can be answered in-channel by replying `approve` or `reject`.

### What happens after you give a goal

Aidon selects a mode, may interview you to produce a verified spec, researches and recalls, builds a DAG plan, executes it in the sandbox, verifies the results by code, repairs only failed steps (max 3 attempts), then shows you a single approval card before any live action. After approval it executes only what you approved, verifies again, and rolls back on failure. The finished DAG and any new skills are stored for reuse.

### Other interfaces

Aidon also exposes a **v1 API** (`src/interface/v1.py`) and **MCP** server/client interfaces (`src/interface/mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`), plus **triggers and a scheduler** (`src/interface/triggers.py`, `scheduler_loop.py`) for runs that are not started by hand.

---

## Key features

- **Natural language and interview as input.** You state a goal in plain language; Aidon can interview you to fill in missing details and produce a verified spec before planning. No programming or AI experience is required.
- **Self-built tools and skills.** Aidon can draft a tool, test it in the sandbox, scan it for unsafe patterns, and adopt it — but only after human approval. A plugin is a directory with a manifest and module files; once adopted, its tools are usable immediately in the current run and in every later goal. Skills move through a **candidate → validated → trusted** lifecycle, and only trusted skills enter plan prompts.
- **Human in the loop.** Every consequential action passes through human review before it goes live. The approval card fails closed on timeout, work is sandboxed and verified by code first, failed steps are repaired at most 3 times, and failures are rolled back.
- **DAG workflows that get reused.** Plans are DAGs with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.
- **Verification by evidence.** Deliverables are read back and checked against criteria in code; a model verifier is available as an optional second opinion and is off by default.
- **Memory.** Hybrid recall over past episodes and knowledge, with SQLite + FAISS or Qdrant backends, retention pruning, redaction, and conversation summaries.
- **Budgets and governance.** File-based caps on calls, tokens, and learns, failing closed, plus budgets, traces, and run statistics.
- **Voice and media.** Speech-to-text via Muse Voice Transcribe, text-to-speech via Fish Audio, image generation/editing via Muse Image 1.0, and segmentation via SAM for video editing.

---

## Models and services

**Meta models**

- **Muse Spark Open** (Baseten API) — the reasoning engine: goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Muse Image 1.0** — generates and edits images and diagrams when a workflow needs one; approval-gated and credit-aware.
- **Muse Voice Transcribe** — speech-to-text so you can speak instead of type.
- **SAM** — segmentation for video editing.

**Supporting stack (non-Meta)**

- **Llama 3.2 via local Ollama** — handles lightweight conversational turns, keeping expensive agentic calls focused on planning and tool work. The model choice is configurable.
- **Clef 9B** — compact routing and ranking decisions, including intent routing and workflow selection; served by Modal in the deployed setup. The model ID is configurable.
- **EmbeddingGemma 2** (`google/embeddinggemma-2`) — loaded locally through Sentence Transformers and PyTorch to embed text and images for retrieval.
- **Fish Audio** — text-to-speech.
- **Modal** — remote sandbox and Clef inference hosting.
- **Optional integrations** — Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API; Playwright MCP for browser automation; Three.js and three-vrm for the optional 3D avatar viewer; FFmpeg and Pillow for video and image processing. Each requires its own local configuration or credentials when used.

---

## Project layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant stores, embeddings, records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing (Threads, Instagram) plus YouTube search, metadata, and transcripts
- `docker/` and `compose.yaml` — container build and Compose profiles

---

## Status and roadmap

Aidon was built in a 10-day hackathon and is under active development. Items that are **direction only** and not implemented include procedural 3D game-asset generation (only cube, sphere, and cylinder primitives exist today), a dedicated live toolset subsystem, a stronger sandbox backend spike, deterministic cross-file plan validation, and a biological simulation layer. See `docs/ROADMAP.md` for what is built, what is not built yet, and what is post-hackathon.

---

## Further reading

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — built, not built, and post-hackathon