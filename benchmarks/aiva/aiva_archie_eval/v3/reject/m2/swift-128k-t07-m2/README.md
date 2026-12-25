# 🤖 Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Give Aidon a goal in plain language — in chat, on WhatsApp or Slack, or on the command line — and it researches, plans, sandboxes, verifies, and executes the work, keeping you in the loop at every consequential step.

Built for the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). Status: **experimental**.

---

## Overview

Aidon is a self-contained, locally-run autonomous agent. You describe what you want in everyday language, and Aidon figures out the workflow on its own: it interviews you for missing details if needed, searches the web and YouTube for relevant facts, builds a directed acyclic graph (DAG) of steps with dependencies and acceptance criteria, tests everything in a sandbox, asks you to approve before anything goes live, executes only what you approved, verifies the results by code, and rolls back on failure. After a successful run it persists the DAG and any new skills it created, so the next similar goal reuses and adapts prior work instead of starting from scratch.

Aidon has no central hosted service. The app, its WebUI, its memory, and its sandbox all run on your own machine or server. You can optionally route remote execution through Modal and send data to specific integrations (Fish Audio, Gmail, Slack, etc.), but the core app is yours.

The project was written from scratch during a 10-day hackathon and is still under active development. Not all planned agentic capabilities are implemented yet.

---

## How It Works

The goal-execution pipeline, from the moment you hand Aidon a goal to the moment it has learned from the run, has seven stages:

1. **Mode selection.** Aidon defaults to Plan mode, where it goes straight to building a plan. You can choose Ask mode instead, which runs a guided interview in chat to fill in missing details and produce a verified spec sheet before any planning begins. You can also attach a pre-written spec sheet to supply the requirements, or run in Execute mode to skip planning and go straight to execution. The same conversation works identically in the WebUI chat, on WhatsApp, on Slack, or on the command line.

2. **Research and recall.** Aidon performs web search (via Tavily or SearXNG) and YouTube lookups to gather facts with sources. It also performs hybrid recall over its memory stores — past episodes, knowledge base entries, and experience records — so the plan is grounded in what it has already seen. Facts are only included if a source excerpt actually contains them.

3. **Planning.** Using the Muse Spark Open agentic model (served from the Baseten API), Aidon constructs a plan as a DAG: a set of nodes, each with a step description, expected deliverables, dependencies on other nodes, and explicit acceptance criteria. This is not a flat list; the graph encodes what depends on what and what "done" means for each step. If the plan references capabilities Aidon does not yet have, it can draft, sandbox-test, and adopt new tools or plugins before execution begins.

4. **Sandbox execution.** Every step runs inside an isolated sandbox before it is considered real. The sandbox backend can be Modal Sandbox (remote), Docker, a local subprocess with Bubblewrap, or a VM over SSH. After the sandbox run, Aidon verifies the output by code (checking that deliverables exist, that criteria are met, that file contents match expectations). An optional model-based second opinion is available but off by default. Only steps that failed are repaired, and repair is capped at three attempts.

5. **Human approval.** Before any live (non-sandbox) action, Aidon presents a single decision card describing what will happen. You approve or reject. The gate is fail-closed: if you do not respond within the timeout, the action does not go live. Approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.

6. **Live execution.** Aidon executes only the steps you approved, in the live environment. It verifies the results by code again. If a step fails, it rolls back.

7. **Learning and persistence.** On success, Aidon persists the DAG to its file-based DAG library and updates its skill library. Skills follow a candidate → validated → trusted lifecycle; only trusted skills enter future plan prompts. The next similar goal can recall and adapt the saved workflow (mapping old goal words to new goal words, generalizing and re-instantiating nodes) rather than re-planning from zero, saving tokens and model calls.

Throughout the run, a governor enforces file-based caps on model calls, tokens, and learning events per conversation, and a trace log records the sequence of phases for inspection.

---

## Installation & Setup

**Prerequisites**

- Python 3.12 or later
- Ubuntu 22.04 (or a compatible Linux distribution)
- An NVIDIA GPU for local model inference (optional but recommended)
- A Baseten API key for the Muse Spark Open agentic model
- Docker (if you want to use the Docker sandbox backend or the desktop demo launcher)
- Optional: a Modal account (for remote sandbox and Clef inference), an Ollama installation (for the local Llama 3.2 chat model), and credentials for any integrations you plan to use (Fish Audio, Gmail, Slack, YouTube, etc.)

**Steps**

```sh
# 1. Run the setup script
./setup.sh

# 2. Fill in your own endpoint, API key, and model name in $AIDON_HOME/.env
#    (the setup script creates the home directory and a starter .env)

# 3. Launch the WebUI (served at http://127.0.0.1:8765/)
./launch.sh

#    — or — launch a conversational command-line chat
./launch.sh --cli

#    — or — run a one-shot goal from the terminal
./launch.sh goal "Plan a dinner for two"
```

You can also invoke the entry point directly:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

A single `compose.yaml` file at the repository root provides Docker Compose profiles for standard, development, desktop, and clean-home runs if you prefer containerised deployment.

---

## Usage

### Giving Aidon a goal

You can talk to Aidon in several ways, all of which feed the same goal loop:

- **WebUI chat** — open `http://127.0.0.1:8765/` after `./launch.sh` and type your goal in the chat panel.
- **Command line** — `./launch.sh goal "your goal here"` or `python -m src.system.main goal "your goal here"`.
- **WhatsApp / Slack** — message the configured bot with your goal. Approvals can also be sent as "approve" or "reject" replies in the same thread.
- **Voice** — if speech-to-text is enabled, speak your goal; Muse Voice Transcribe converts it to text before it enters the pipeline.

### What happens after you give a goal

Aidon enters the pipeline described above. In the WebUI you will see the run's phases, the DAG being built, sandbox output, and the approval card. On the command line, run stats and phase output are printed to stdout. On WhatsApp or Slack, you receive the approval card as a message and reply with your decision.

If you chose Ask mode (or the agent determines it needs more detail), Aidon will ask you clarifying questions in the same chat before it builds a plan. You can also attach a spec sheet (a structured Markdown document with goals, constraints, budget, and acceptance criteria) to skip the interview and provide the requirements directly.

### Spec sheets

A spec sheet is a Markdown document that describes the goal, constraints, budget, and acceptance criteria in a structured format. You can attach one to a conversation to skip the interview, or generate one from an Ask-mode session. The spec is verified before planning begins.

### Triggers and scheduling

Aidon includes a scheduler loop and a trigger system. You can configure recurring goals (for example, a daily research digest) that the scheduler enqueues automatically, subject to the same approval gate.

### v1 API and MCP

Aidon exposes a lightweight v1 HTTP API and an MCP (Model Context Protocol) server, so external tools or agents can submit goals, query run status, and retrieve results programmatically.

---

## Key Features

- **Natural-language goal input with optional interview.** Describe what you want in plain words. In Ask mode, Aidon interviews you to fill gaps and produces a verified spec before planning. No programming or prompt-engineering experience is required.

- **DAG-based planning.** Plans are directed acyclic graphs with explicit dependencies, deliverables, and acceptance criteria per node — not flat step lists. The DAG is editable in the WebUI and is the unit of recall and adaptation for future goals.

- **Sandbox-first execution.** Every step runs in an isolated environment (Modal, Docker, Bubblewrap, or SSH to a VM) before it is considered real. Resource limits (memory, CPU, file size, CPU seconds) are enforced. Verification is by code, not by model assertion.

- **Human-in-the-loop approval.** A fail-closed decision card gates every live action. Timeout means "no." Approvals can be given via the WebUI, command line, WhatsApp, or Slack.

- **Self-growing tool and skill library.** Aidon can draft new tools and plugins, sandbox-test them, scan them for unsafe patterns, and adopt them on your approval. Adopted tools are usable immediately in the current run and in every later goal. Skills progress through a candidate → validated → trusted lifecycle; only trusted skills influence future plans.

- **Persistent memory and recall.** A layered memory system (SQLite + FAISS, with Qdrant as an alternative backend, and optional sparse retrieval via FastEmbed/SPLADE) stores conversation episodes, knowledge-base entries, experience records, and an entity graph. Hybrid dense + sparse search retrieves relevant context for new goals.

- **Web and YouTube research.** A research agent fetches web pages (via Tavily or SearXNG) and YouTube metadata/transcripts, extracting facts with source attribution. Results are cached and fed into the planning prompt.

- **Image generation and editing.** Muse Image 1.0 is available as a tool for workflows that require generated or edited images. Generation is approval-gated and credit-aware.

- **Speech input and output.** Muse Voice Transcribe handles speech-to-text for voice goals. Fish Audio provides text-to-speech for spoken replies.

- **Social publishing.** One-way publishing to Threads and Instagram, plus YouTube search, metadata, and transcript retrieval.

- **GitHub, email, and document tools.** Built-in capabilities for GitHub operations, Gmail read and mail rules, document generation (PDF, Office formats), e-book handling, and chart creation.

- **Browser automation.** Playwright MCP integration for tasks that require interacting with web pages.

- **Governor and budgets.** File-based per-conversation caps on model calls, token usage, and learning events. The governor fails closed: if a cap is exceeded, the run pauses rather than overrunning.

- **Trace and run inspection.** Every run produces a trace log of its phases, model calls, and decisions, viewable in the WebUI.

- **Crash-resume checkpoints.** The DAG executor writes per-node checkpoints so that a crashed run can resume from the last completed node rather than restarting.

- **Adaptive workflow recall.** Successful DAGs are stored in a file-based library. When a new goal is similar to a stored workflow, Aidon adapts the old DAG (word-mapping, node generalisation, re-instantiation) rather than re-planning from scratch.

- **WebUI with DAG editor, run history, and settings.** The single-page WebUI at `http://127.0.0.1:8765/` provides chat, a visual DAG editor, run history with traces, approval handling, settings for models and integrations, and a labs page for experimental features.

- **CLI for scripting and one-shot goals.** The command-line interface supports conversational chat, one-shot goals, and inspection commands.

---

## Project Layout

```
src/
  system/        Entry point (main.py), config, model client, runtime helpers
  agentic/       Goal loop, DAG construction/adaptation, interview, planning,
                 verification, research, budgets, trace, learning cycle
  memory/        Memory stores (SQLite+FAISS, Qdrant), embeddings, knowledge
                 base, experience, entity graph, retention
  interface/     WebUI, messaging (WhatsApp, Slack), v1 API, MCP server,
                 approval gate, scheduler, triggers, run control
  capabilities/  Sandbox, tools, plugins, skills, search, voice, image,
                 video, GitHub, email, charts, browser automation, SAM
  social/        Threads/Instagram publishing, YouTube search and upload
docker/          Dockerfile, build rules, desktop demo launcher
compose.yaml     Docker Compose profiles (standard, dev, desktop, clean-home)
```

---

## Models & Supporting Stack

| Role | Model / Service |
|---|---|
| Main agentic reasoning | Muse Spark Open (Baseten API) |
| Front-end chat | Llama 3.2 (local Ollama) |
| Decision routing / ranking | Clef 9B (Modal-hosted) |
| Embeddings | Google EmbeddingGemma 2 (local, Sentence Transformers) |
| Image generation / editing | Muse Image 1.0 (Baseten API) |
| Speech-to-text | Muse Voice Transcribe (Meta Model API) |
| Text-to-speech | Fish Audio |
| Video segmentation | SAM (Meta Model API) |

**Infrastructure:** Modal (remote sandbox + Clef inference), Docker / Bubblewrap (local sandbox), SSH (VM target). Memory in SQLite + FAISS (default) or Qdrant. Web search via Tavily or SearXNG. Browser automation via Playwright MCP.

All keys and endpoints are stored in your local `$AIDON_HOME/.env`, outside the repository.

---

## Getting Help

- **Documentation** — see `docs/` for features, installation, configuration, usage, security notes, architecture, and roadmap.
- **DeepWiki** — interactive codebase documentation at [deepwiki.com/OppaAI/Aidon](https://deepwiki.com/OppaAI/Aidon).
- **Demo** — open `demo/assets/index.html` for the standalone intro deck.

Aidon is experimental. All code was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), and components are still being tested as features are added.