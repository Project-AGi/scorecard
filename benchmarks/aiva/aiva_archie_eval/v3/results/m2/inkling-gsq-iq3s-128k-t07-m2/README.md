# Aidon

**Autonomous AI agent for safe, verifiable goal execution.** You give Aidon one goal in plain language — in chat, on WhatsApp or Slack, or on the command line — and it plans, executes, verifies, and gets your approval before anything goes live.

Aidon was built from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It is experimental and under active development.

## What it does

Aidon takes a goal in natural language and turns it into a verified, approved result:

1. **Choose a mode** — Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec; an attached spec sheet can also provide the requirements; Execute mode runs straight through.
2. **Research and recall** — web search and YouTube, plus hybrid recall over past episodes and knowledge (facts only if a source excerpt contains them).
3. **Plan** — steps, deliverables, and acceptance criteria, as a DAG (directed acyclic graph), not a loose list.
4. **Sandbox** — execute in Modal Sandbox, Docker, subprocess, or on a VM over SSH; verify by code (with an optional model second opinion, off by default); repair only failed steps, at most 3 attempts.
5. **Approve (you)** — one decision card before any live action; the approval card fails closed on timeout.
6. **Live** — execute only what was approved, verify, and roll back on failure.
7. **Learn** — persist the DAG and new skills, so the next similar goal reuses and adapts, reducing repeated planning work.

## How it works

The core loop lives in `src/agentic/loop.py` (`GoalRunner`). From a goal to completion:

- **Intake / interview.** In Ask mode, `InterviewRunner` (`src/agentic/interview.py`) interviews the user in chat and produces a verified `Spec` (`src/agentic/spec.py`) — a structured spec sheet with budget, deliverables, and criteria. A spec sheet can also be attached directly. Plan mode skips the interview and plans directly.
- **Research.** `Researcher` (`src/agentic/research.py`) fetches real sources (web search, YouTube) and produces a `ResearchReport` with facts tied to source excerpts — not model assertions.
- **Planning.** `PlanningMixin` (`src/agentic/planning.py`) builds a plan: steps, deliverables, acceptance criteria, represented as a DAG (`src/agentic/dag.py`) with dependencies, deliverables, and criteria. Past successful workflows are recalled and adapted to the new goal (`src/agentic/adapt.py`) instead of replaying blindly.
- **Sandbox execution.** The plan is executed in an isolated workdir via `Sandbox` (`src/capabilities/sandbox.py`) — Modal Sandbox, Docker, subprocess, or SSH to a VM. Steps run through `ToolRegistry` (`src/capabilities/tools.py`), the only tools the loop executes directly. The DAG executor (`src/agentic/dag_executor.py`) supports parallel workers and crash-resume checkpoints.
- **Verification.** `verify_plan` (`src/agentic/verify.py`) checks deliverables and criteria by code — reading files, extracting text, checking budgets and exact content — not by assertion. Failed steps are repaired (at most 3 attempts); only failed steps are repaired.
- **Approval.** Before any live action, the `ApprovalGate` (`src/interface/approval.py`) presents a decision card. Approval fails closed on timeout. Approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.
- **Live execution.** Only approved actions go live; results are verified and rolled back on failure.
- **Learning.** Successful workflows are saved as DAGs (`src/agentic/dag_store.py`) and skills enter a candidate → validated → trusted lifecycle (`src/capabilities/skill_lifecycle.py`); only trusted skills enter plan prompts. The next similar goal reuses and adapts the saved workflow.

The agent also grows its own capabilities: tools and skills are drafted, sandbox-tested, scanned for unsafe patterns (`src/capabilities/plugin_scan.py`), and adopted only on human approval (`src/capabilities/plugins.py`). A tool plugin is a directory with a manifest and module files; once adopted, its tools are usable immediately in the current run and every later goal.

## Installation and setup

Requirements: Python 3.12+, Ubuntu 22.04 (per the project badges), and an NVIDIA-accelerated environment for the models. The project uses Modal for sandbox and Clef inference hosting, Ollama for local Llama 3.2 chat, and SQLite + FAISS (or Qdrant) for memory.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
```

Configuration is loaded from the environment and `.env` (`src/system/config.py`). The Aidon home holds the configuration, memory, and workdirs. Keys remain in your local Aidon configuration, outside this repository.

## Usage

```sh
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Or run the CLI directly:

```sh
python -m src.system.main goal "..."
```

You can give Aidon a goal in chat (WebUI), on WhatsApp or Slack, or on the command line. After you give a goal, Aidon chooses a mode, researches and recalls, plans, executes in the sandbox, verifies, asks for your approval, and only then goes live.

## Key features

- **Natural-language goals with interview** — Plan mode by default; Ask mode runs a guided interview that produces a verified spec before planning. The same conversation works in chat, WhatsApp, Slack, or the CLI.
- **DAG-based planning** — plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step.
- **Sandboxed execution** — Modal Sandbox, Docker, subprocess, or SSH to a VM; verification by code; repair of only failed steps (at most 3 attempts).
- **Human-in-the-loop approval** — every consequential action passes through a decision card before it goes live; fail-closed on timeout; approvals via WhatsApp/Slack replies.
- **Tool and skill creation** — drafts, sandbox-tests, scans, and adopts tools and skills on human approval; skills follow a candidate → validated → trusted lifecycle.
- **Memory and recall** — SQLite + FAISS (preferred) or Qdrant, with EmbeddingGemma 2 embeddings; hybrid recall over past episodes and knowledge; facts only if a source excerpt contains them.
- **Workflow reuse** — eligible successful workflows are saved and recalled/adapted to similar goals, reducing repeated planning work.
- **Governor and budgets** — file-based caps (calls, tokens, learns) that fail closed; the approval card itself fails closed on timeout.
- **Optional model second opinion** — off by default; verification is by code.
- **Voice and images** — Muse Voice Transcribe for speech-to-text; Muse Image 1.0 for image generation/editing (approval-gated, credit-aware); SAM for segmentation.

## Models and supporting stack

- **Main agentic model:** Muse Spark Open (Baseten API) — goal understanding, interviewing, plan and DAG construction, recall/adaptation, repair, verification. Lightweight phases can use a fast model tier.
- **Front-end chat:** Llama 3.2 via local Ollama (configurable).
- **Decision model:** Clef 9B via Modal — compact routing and ranking decisions (intent routing, workflow selection).
- **Embedding model:** Google EmbeddingGemma 2 (`google/embeddinggemma-2`), loaded locally via Sentence Transformers and PyTorch.
- **Speech output:** Fish Audio (text-to-speech).
- **Sandbox and inference hosting:** Modal; local Bubblewrap and Docker also supported; SSH to a VM the owner operates.
- **Optional integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, Slack API; Playwright MCP for browser automation; Three.js and three-vrm for the optional 3D avatar viewer; FFmpeg and Pillow for video/image processing.

Aidon has no central Aidon-hosted service: run the app and WebUI on your own computer or server. Local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers.

## Layout

```
src/
  system/      — config, model client, main.py (entry point)
  memory/      — SQLite + FAISS and Qdrant stores, EmbeddingGemma embeddings, records, entity graph, KB, experience, redaction
  agentic/     — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research
  interface/   — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
  capabilities/— sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
  social/      — one-way social publishing (Threads, Instagram), YouTube search/metadata/transcripts
docker/        — Dockerfile, build ignore rules, opt-in desktop demo launcher
compose.yaml   — single Docker Compose file (standard, development, desktop, clean-home profiles)
```

Run it with `python -m src.system.main goal "..."` or `./launch.sh goal "..."`.

## Documentation

- `docs/FEATURES.md` — the four hackathon capabilities and Mermaid workflow diagrams.
- `docs/INSTALLATION.md` — prerequisites, setup, and launch.
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home.
- `docs/USAGE.md` — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- `docs/SECURITY.md` — trust boundaries and safe operation.
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries.
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon.