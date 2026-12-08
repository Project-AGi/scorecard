# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

## Overview

Aidon is an autonomous AI agent that takes **one goal in plain language** and carries it through to a finished, checked result. You tell it what you want — "plan a dinner for two", "make a chart of these numbers", "edit this video" — and Aidon works out the steps, builds the tools it needs, runs the work in a sandbox, checks the output by code, and asks you to approve anything that goes live.

It exists to close a simple gap: many people want AI to handle complex tasks but don't know how to write effective prompts or guide an AI through the necessary steps. Aidon lets the agent figure out the workflow itself, while trying to spend as little time and as few tokens as possible. You stay in control: nothing unproven goes live, and every consequential action passes a human approval gate before it happens.

Aidon has **no central Aidon-hosted service** — you run the app and its WebUI on your own computer or server, and local model, memory, and sandbox options keep their data on that machine.

> **Status:** experimental. Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development; not all planned agentic capabilities are implemented yet.

## How it works

The goal-execution pipeline runs from your message to a completed, verified result. Every stage below is part of the normal flow.

1. **You give a goal.** The goal arrives through one of Aidon's surfaces — the WebUI, the command line, WhatsApp, or Slack — and is handed to the goal runner (`src/agentic/loop.py`, `GoalRunner`).

2. **A mode is chosen.** *Plan mode* is the default. *Ask mode* runs a guided interview instead: `InterviewRunner` (`src/agentic/interview.py`) asks questions in chat, fills the placeholders in the spec-sheet template, and produces a **verified spec** (`Spec.verify()` in `src/agentic/spec.py`) that is saved before planning begins. An attached spec sheet can supply the requirements directly, and *Execute mode* runs straight through without an interview.

3. **Research and recall.** Before planning, Aidon gathers context. The `Researcher` (`src/agentic/research.py`) fetches pages and answers a question against URLs and claims, with an allowlist, grants, and a cache; web search (Tavily or SearXNG) and YouTube are available as sources. In parallel, memory recall (`Memory.recall_both`) searches past episodes and knowledge with hybrid dense + sparse ranking. Facts are only accepted when a source excerpt actually contains them — not from model assertion.

4. **Planning as a DAG.** `PlanningMixin._plan` turns the goal and spec into steps with **deliverables and acceptance criteria**, structured as a **directed acyclic graph** (`src/agentic/dag.py`) rather than a loose list, so dependencies and the meaning of "done" are explicit. Saved workflows are recalled and adapted to the new goal (`adapt_dag`, `adapt_experience`, `DagStore`) instead of being replayed blindly, and failure lessons and triage notes are folded into the prompt. If research changes the picture, `_research_and_replan` revises the plan.

5. **Sandbox execution.** The plan runs in an isolated workdir through the `Sandbox` (`src/capabilities/sandbox.py`), using Modal Sandbox, Docker, a local subprocess, or a VM over SSH. The sandbox applies timeouts and resource limits (memory, processes, file size, CPU seconds) and can be told to require isolation and to allow or block network access. `DAGExecutor` (`src/agentic/dag_executor.py`) walks the graph in topological order, can run independent nodes in parallel, and writes checkpoints so a crashed run can resume. Only the tools in the `ToolRegistry` (`src/capabilities/tools.py`) are executed directly by the loop.

6. **Verification by code.** `verify_plan` (`src/agentic/verify.py`) checks each deliverable against its acceptance criteria by reading the actual artifacts — including text extracted from PDFs, office documents, and binaries, ledger totals, and currency amounts. An optional model second opinion exists but is **off by default**.

7. **Bounded repair.** Only the steps that failed are repaired, and only up to a small number of attempts (at most 3), with a cap on plan repairs and replans. A `Governor` (`src/agentic/governor.py`) enforces file-based caps on model calls, tokens, and learns, and fails closed.

8. **Human approval.** Before anything live happens, the `ApprovalGate` (`src/interface/approval.py`) presents a single decision card. It **fails closed on timeout** — no approval, no action. On WhatsApp or Slack you can approve or reject by replying `approve` or `reject`.

9. **Live execution.** Only the approved actions run. The result is verified again, and on failure the run rolls back where the plan is reversible.

10. **Learning.** The finished DAG is persisted (`DagStore.learn`) and new tools and skills are recorded, so the next similar goal reuses and adapts the workflow instead of planning from scratch — saving tokens and calls. An idle learn cycle (`run_learn_cycle`) can consolidate the skill library under a governor cap.

11. **Reporting.** A run report and delivery summary are produced, and the trace records what happened along the way.

## Installation and setup

**What you need**

- Python 3.12+ (Ubuntu 22.04 is the reference environment).
- A model endpoint and API key. Aidon's main agentic model is Muse Spark Open via the Baseten API; the front-end chat model is Llama 3.2 served by a local Ollama.
- Optional: Docker or Modal for sandboxed execution, a Qdrant server for memory, and credentials for integrations you want to use (Tavily or SearXNG, YouTube Data API, Gmail, Slack, Fish Audio, Playwright MCP).

**Get started**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from `$AIDON_HOME/.env` (`Config.load` in `src/system/config.py`); the Aidon home is created on first run and holds your workdir, library, and memory. Set `AIDON_MEMORY_BACKEND` to force a memory backend (`sqlite-faiss`, `sqlite`, or `qdrant`) instead of letting Aidon choose. A `docker/` directory and a single `compose.yaml` (with standard, development, desktop, and clean-home profiles) are also provided for containerised runs.

## Usage

**Ways to talk to Aidon**

- **WebUI** — start it with `./launch.sh` and open `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for a conversational chat, or pass a goal directly:

```sh
./launch.sh goal "Plan a dinner for two"
# equivalent to:
python -m src.system.main goal "Plan a dinner for two"
```

- **WhatsApp or Slack** — the same conversation works over messaging, including approvals: reply `approve` or `reject` to a decision card.

**What happens after you send a goal**

Aidon picks a mode (Plan by default; Ask for a guided interview that produces a verified spec, or Execute to run straight through), researches and recalls relevant context, builds a DAG plan with deliverables and acceptance criteria, runs it in the sandbox, verifies the output by code, repairs only failed steps, and then shows you one approval card before any live action. After the run it reports the result and saves the workflow for reuse.

The repository also ships a v1 HTTP API and MCP server/client under `src/interface/`, plus triggers and a scheduler loop for running work without a live conversation.

## Key features

- **Natural language and interview as input.** Goals are expressed in plain language; Ask mode interviews you to fill in missing details and produces a verified spec sheet before planning, so no programming or AI experience is required.
- **DAG workflow planning.** Plans are graphs of steps with dependencies, deliverables, and acceptance criteria, validated before execution and executable in parallel with crash-resume checkpoints.
- **Sandbox-first execution.** Work runs in Modal Sandbox, Docker, a local subprocess, or a VM over SSH, with resource limits and an isolation requirement, before anything touches the outside world.
- **Verification by code, bounded repair.** Deliverables are checked against criteria by reading the real artifacts; an optional model verifier is off by default; only failed steps are repaired, at most 3 attempts.
- **Human-in-the-loop approval.** One decision card before any live action, fail-closed on timeout, with rollback on failure. Autonomy never outruns your consent.
- **Tool and skill creation.** Aidon can draft a tool plugin — a directory with a manifest and module files — test it in the sandbox, scan it for unsafe patterns, and adopt it only on human approval; adopted tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Memory and recall.** SQLite + FAISS (preferred) or Qdrant stores, with EmbeddingGemma 2 embeddings loaded locally, hybrid dense/sparse retrieval, retention and pruning, and an entity graph.
- **Workflow learning.** Successful DAGs are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.
- **Budgets and trace.** A governor caps model calls, tokens, and learns per conversation and fails closed; runs are traced and summarised.
- **Optional media and integrations.** Image generation and editing (Muse Image 1.0), speech-to-text (Muse Voice Transcribe), text-to-speech (Fish Audio), segmentation for video editing (SAM), charts, GitHub, Gmail, YouTube search and transcripts, one-way social publishing to Threads and Instagram, Playwright MCP for browser automation, and an optional 3D avatar viewer.

## Models and services

- **Main agentic model:** Muse Spark Open (Baseten API) — goal understanding, interviewing, plan and DAG construction, recall and adaptation, repair, and verification.
- **Front-end chat:** Llama 3.2 served by local Ollama, for lightweight conversational turns.
- **Decision model:** Clef 9B (served by Modal) for compact routing and ranking, including intent routing and workflow selection.
- **Speech:** Muse Voice Transcribe (speech-to-text) and Fish Audio (text-to-speech).
- **Images and segmentation:** Muse Image 1.0 as an approval-gated tool; SAM for video-editing segmentation.
- **Embeddings and memory:** EmbeddingGemma 2 via Sentence Transformers and PyTorch, stored in SQLite + FAISS or Qdrant.
- **Execution and hosting:** Modal for the remote sandbox and Clef inference; Bubblewrap and Docker for local execution; SSH for a VM you already operate.

## Project layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — memory stores, embeddings, records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing plus YouTube search, metadata, and transcripts
- `docker/` and `compose.yaml` — container build and Compose profiles

## Where to learn more

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon