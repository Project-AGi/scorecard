# 🤖 Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an autonomous AI agent that takes a goal expressed in plain natural language and carries it through to completion — planning the work, building the capabilities it needs, executing in a sandbox, asking you for approval before anything goes live, and learning from the run so the next similar goal is faster and cheaper. It is designed so that a person with no programming or AI background can drive a working agent simply by talking to it.

Aidon has no central hosted service. You run the app and its WebUI on your own computer or server; local model, memory, and sandbox options keep your data on that machine.

---

## How It Works: The Goal-Execution Pipeline

When you hand Aidon a goal, the following steps occur in order:

1. **Mode selection.** Plan mode is the default. You can choose **Ask mode** for a guided interview that turns your chat answers into a verified spec before any planning begins, or run straight through in **Execute mode** if you already have a spec sheet attached.

2. **Research and recall.** Aidon performs web search (Tavily or SearXNG) and YouTube lookups, and runs a hybrid recall over its memory of past episodes, knowledge points, and saved experiences. Facts are included only when a source excerpt actually contains them.

3. **Planning.** The agent constructs a plan as a **directed acyclic graph (DAG)** of steps, each with deliverables, dependencies, and acceptance criteria. This is not a flat list; the DAG encodes what depends on what and what "done" means for every step. If a saved, eligible workflow from a previous successful run is similar enough, Aidon adapts it to the new goal rather than planning from scratch.

4. **Sandbox execution.** The plan is executed inside an isolated sandbox — Modal Sandbox, Docker, a subprocess with resource limits, Bubblewrap, or a remote VM over SSH. Each step is verified by code (an optional model second-opinion verifier is available but off by default). Only failed steps are repaired, with at most three repair attempts.

5. **Human approval.** Before any live (side-effect) action, a single decision card is presented to you. The gate is **fail-closed on timeout**: if you do not respond in time, the action does not go live. You can also approve or reject by replying on WhatsApp or Slack.

6. **Live execution.** Only the actions you approved are executed. Results are verified, and if a live step fails, Aidon rolls back.

7. **Learning.** The completed DAG and any new skills are persisted to memory. Eligible successful workflows are saved to a DAG library so that a future similar goal can recall and adapt them, reducing repeated planning work and saving tokens and model calls.

Throughout the pipeline, a **governor** enforces file-based caps on model calls, tokens, and learning events per conversation, and the system fails closed if a cap is exceeded.

---

## Installation and Setup

### Prerequisites

- Python 3.12 or later
- Ubuntu 22.04 (or compatible Linux)
- An NVIDIA GPU is recommended for local model inference (Ollama, EmbeddingGemma)
- A Baseten API key for Muse Spark Open (the main agentic model)
- Optional: Modal account (for remote sandbox and Clef inference), Docker, a local Ollama installation, Fish Audio key (TTS), and credentials for any integrations you want to use (Slack, Gmail, YouTube, Tavily/SearXNG, etc.)

### Steps

```sh
# 1. Clone the repository and run the setup script
./setup.sh

# 2. Fill in your own endpoint, API key, and model name in $AIDON_HOME/.env
#    (the setup script creates the home directory and a template .env)

# 3. Launch the WebUI (default)
./launch.sh
#    → opens at http://127.0.0.1:8765/

#    …or launch the conversational command-line chat
./launch.sh --cli

#    …or run a one-shot goal from the terminal
./launch.sh goal "Plan a dinner for two"
```

You can also invoke the entry point directly:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

A single `compose.yaml` file at the repo root provides Docker Compose profiles for standard, development, desktop, and clean-home runs.

### Configuration

All configuration is loaded from the environment and a `.env` file inside the Aidon home directory (`$AIDON_HOME`). Key settings include:

- Model endpoints, API keys, and model names (Muse Spark, Ollama/Llama 3.2, Clef 9B, EmbeddingGemma 2, Fish Audio, etc.)
- Memory backend selection (`AIDON_MEMORY_BACKEND`: `sqlite-faiss`, `sqlite`, or `qdrant`)
- Sandbox backend (Modal, Docker, subprocess, Bubblewrap, SSH)
- Budget and governor limits
- Integration credentials (Slack, Gmail, YouTube, search providers, etc.)

Keys remain in your local Aidon configuration, outside the repository.

---

## Usage: Giving Aidon a Goal

You can talk to Aidon through several surfaces:

| Surface | How |
|---|---|
| **WebUI** | Open `http://127.0.0.1:8765/` after `./launch.sh` |
| **Command line** | `./launch.sh --cli` for interactive chat, or `./launch.sh goal "…"` for a one-shot goal |
| **WhatsApp** | Send a message to the configured WhatsApp number |
| **Slack** | Message the configured Slack channel or DM |
| **v1 API / MCP** | Programmatic access via the v1 HTTP API or MCP server |

### What happens after you send a goal

1. Aidon picks a mode (Plan by default; Ask if you want an interview; Execute if a spec is attached).
2. In **Ask mode**, the agent interviews you in chat to fill in missing details and produces a verified spec sheet before planning.
3. It researches (web, YouTube) and recalls relevant past work from memory.
4. It builds a DAG plan.
5. It executes the plan in the sandbox, verifies each step, and repairs failures (up to 3 attempts).
6. It presents an approval card for any live actions. You approve, reject, or let it time out (fail-closed).
7. Approved actions run live; failures roll back.
8. The DAG and any new skills are saved for future reuse.

You can also attach a **spec sheet** (a structured Markdown document) to skip the interview and go straight to planning.

---

## Key Features

- **Natural-language goal input with optional interview.** Give a goal in plain language. In Ask mode, Aidon interviews you to fill gaps and produces a verified spec before planning. The same conversation works in chat, on WhatsApp, on Slack, or on the command line.

- **DAG-based planning.** Plans are directed acyclic graphs with explicit dependencies, deliverables, and acceptance criteria per step — not a flat list. The DAG is validated, can be adapted from a saved workflow, and is persisted after a successful run.

- **Sandboxed execution with code verification.** Work runs in an isolated environment (Modal, Docker, subprocess, Bubblewrap, or SSH to a VM). Steps are verified by code; an optional model verifier is available. Only failed steps are repaired, at most three attempts.

- **Human-in-the-loop approval gate.** Every consequential (live) action passes through a decision card before it goes live. The gate fails closed on timeout. Approvals can also be given by replying on WhatsApp or Slack.

- **Self-growing tools and skills.** Aidon can draft, sandbox-test, and adopt new tools and plugins. A plugin is a directory with a manifest and module files; it is tested in the sandbox, scanned for unsafe patterns, and adopted only on human approval. Skills follow a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts.

- **Hybrid memory and recall.** Memory uses SQLite with optional FAISS dense-vector indexes (or Qdrant), with EmbeddingGemma 2 embeddings. It stores episodic conversation history, knowledge points, experiences, and an entity graph. Recall is hybrid (dense + sparse/keyword) with retention-based ranking.

- **Workflow recall and adaptation.** Successful DAGs are saved to a file-based DAG library. When a new goal is similar to a saved workflow, Aidon adapts the DAG (generalizing and re-instantiating nodes) rather than planning from scratch, saving tokens and model calls.

- **Multi-surface interface.** WebUI, conversational CLI, WhatsApp, Slack, v1 HTTP API, and MCP server. A scheduler and trigger system support recurring or event-driven goals.

- **Speech input and output.** Muse Voice Transcribe handles speech-to-text so you can speak to the agent. Fish Audio provides text-to-speech for spoken replies.

- **Image generation and editing.** Muse Image 1.0 is available as a tool for workflows that need images or diagrams, gated by approval and credit-aware.

- **Research with sources.** A research module fetches web pages and YouTube content, extracting facts with source attribution. Facts appear in the plan only when a source excerpt contains them.

- **Governor and budgets.** File-based caps on model calls, tokens, and learning events per conversation. The governor fails closed when a cap is exceeded.

- **Crash-resume checkpoints.** The DAG executor writes per-node checkpoints so a crashed run can resume from the last completed step rather than starting over.

- **Plugin and skill lifecycle.** Plugins are scanned for unsafe patterns, sandbox-tested, and adopted on human approval. Skills progress through candidate → validated → trusted states. A daily learn cycle consolidates the skill library.

- **Social publishing and YouTube integration.** One-way publishing to Threads and Instagram, plus YouTube search, metadata, transcript, and upload capabilities.

- **No central hosted service.** Everything runs on your machine or your chosen cloud (Modal for remote sandbox and Clef inference). Local options keep data local.

---

## Repository Layout

```
src/
  system/        # config, model client, main.py entry point
  agentic/       # goal loop, DAG, adapt, interview, validation, budgets, trace, research
  memory/        # SQLite+FAISS / Qdrant stores, embeddings, entity graph, KB, experience
  interface/     # WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
  capabilities/  # sandbox, tools/plugins, search, voice, GitHub, email, image, video, etc.
  social/        # Threads/Instagram publishing, YouTube search/upload/transcripts
docker/          # Dockerfile, build rules, desktop demo launcher
compose.yaml     # Docker Compose (standard, dev, desktop, clean-home profiles)
```

---

## Models and Services

| Role | Model / Service |
|---|---|
| Main agentic reasoning | Muse Spark Open (Baseten API) |
| Front-end chat | Llama 3.2 (local Ollama) |
| Decision routing / ranking | Clef 9B (Modal) |
| Embeddings | EmbeddingGemma 2 (local, Sentence Transformers + PyTorch) |
| Image generation / editing | Muse Image 1.0 (Baseten API) |
| Speech-to-text | Muse Voice Transcribe (Meta Model API) |
| Text-to-speech | Fish Audio |
| Segmentation (video) | SAM (Meta Model API) |
| Web search | Tavily or SearXNG |
| Sandbox / remote compute | Modal, Docker, Bubblewrap, SSH |
| Memory store | SQLite + FAISS (preferred) or Qdrant |

---

## Status

Aidon is **experimental**. The entire codebase was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). Not all planned agentic capabilities are implemented yet. See `docs/ROADMAP.md` for what is built, what is not built, and what is post-hackathon.