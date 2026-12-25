# Aidon — Autonomous AI Agent for Safe, Verifiable Goal Execution

Aidon is an autonomous AI agent that turns a single goal, written in plain
human language, into a completed result. You tell it what you want; it figures
out the workflow, builds any capabilities it needs, validates its own work, and
only takes live actions after you approve them. It runs entirely on your own
machine (or your configured Modal account) — there is no central Aidon service
that stores your data.

Aidon was built for the Meta Global AI Developer Hackathon (October 26 –
November 4, 2026) and is experimental software still under active development.

---

## Overview

Many people want to use AI to accomplish complex tasks but do not know how to
write effective prompts or guide an model through the necessary steps. Aidon
closes that gap: it lets you express a goal in natural language — in chat, on
WhatsApp or Slack, or at the command line — and then plans, executes, and
verifies the work itself.

The agent is designed so that its autonomy never outruns your consent. Nothing
unproven goes live: work runs in a sandbox first, is verified by code, and only
failed steps are repaired (at most 3 attempts). A human reviews every
consequential action through a single decision card before it executes.

---

## How It Works — The Goal-Execution Pipeline

From the moment you give Aidon a goal until the work is done, the flow runs
through these steps:

### 1. Mode selection

Aidon starts by choosing how to handle your goal. The default is **Plan mode**,
which researches and plans automatically. **Ask mode** runs a guided interview
that turns your chat answers into a verified specification before any planning.
An attached spec sheet can also supply the requirements, or you can run
straight through in **Execute mode**.

### 2. Research and recall

Aidon researches your goal using web search and YouTube, and performs hybrid
recall over your past episodes and knowledge base. Research returns facts
backed by source excerpts rather than model assertions — a fact is only used
when a source excerpt actually contains it.

### 3. Planning

The plan is built as a **directed acyclic graph (DAG)** of steps, each with its
dependencies, deliverables, and acceptance criteria — not a loose to-do list.
This structure is what lets Aidon reason about what depends on what and what
"done" means for every step.

### 4. Sandbox execution

Plans run inside an isolated sandbox. Aidon supports four backends: **Modal
Sandbox**, **Docker**, **subprocess**, or a **VM over SSH**. Steps are verified
by code (with an optional model second opinion, off by default). Only failed
steps are repaired, capped at 3 attempts.

### 5. Human approval

Before any live action, you receive a single **decision card**. This is the
one human-in-the-loop checkpoint: it fails closed on timeout, and you can
respond with `approve` or `reject` directly from WhatsApp or Slack.

### 6. Live execution

Only the steps you approved go live. They are verified again, and if anything
fails, Aidon rolls back.

### 7. Learning

Successful runs persist their DAG and any new tools or skills. The next
similar goal can then recall and adapt that workflow, saving tokens and API
calls over time. Skills follow a candidate → validated → trusted lifecycle, and
only trusted skills enter plan prompts.

---

## Installation and Setup

Aidon requires **Python 3.12+** and runs on **Ubuntu 22.04** (and other Linux
distributions). It uses **Docker** for sandboxing and optionally **Modal** for
remote sandbox and inference hosting.

```sh
# 1. Clone and run the setup script
./setup.sh

# 2. Configure your models and API keys
# Edit $AIDON_HOME/.env with your endpoint, key, and model name

# 3. Launch the WebUI (runs at http://127.0.0.1:8765/)
./launch.sh

# Or run conversational command-line chat instead
./launch.sh --cli
```

The setup script installs local dependencies. Model keys and endpoints stay in
your local `.env` file, outside the repository.

---

## Usage

Aidon accepts goals through several interfaces:

```sh
# WebUI chat at http://127.0.0.1:8765/
./launch.sh

# Conversational command-line chat
./launch.sh --cli

# Run a goal directly
./launch.sh goal "Plan a dinner for two"

# Python entry point
python -m src.system.main goal "..."
```

You can also talk to Aidon over **WhatsApp** or **Slack** using the same
conversations that work in the WebUI and CLI.

After giving a goal, Aidon moves through the pipeline above: it may interview
you (in Ask mode), research, build a DAG plan, execute sandboxed steps, pause
for your approval, then run the live actions and learn from the result. The
`./launch.sh --cli` mode and the WebUI both show the conversation, the plan, and
the approval cards as they happen.

---

## Key Features

**Natural language and interview-driven input.** Aidon understands goals in
plain language and can interview you to fill in missing details — so anyone,
regardless of programming or AI experience, can drive the agent by talking to
it. The same conversation works in chat, on WhatsApp or Slack, or at the
command line. Plan mode is the default; Ask mode adds a guided interview that
produces a verified spec before planning.

**Self-growing capabilities through tools and skills.** Aidon drafts,
sandbox-tests, and adopts new tools and skills tailored to your task. A tool
plugin is a directory with a manifest and module files: it is tested in the
sandbox first, scanned for unsafe patterns, and adopted only on your approval.
After adoption the tool is usable immediately in the current run and every
later goal. Skills follow a candidate → validated → trusted lifecycle, and only
trusted skills enter plan prompts.

**Human approval for every consequential action.** Every live action passes
through a human review and approval card before it executes, with verification
and rollback on failure. Work runs in a sandbox first, is verified by code, and
only failed steps are repaired (at most 3 attempts). The approval card fails
closed on timeout, and you can approve or reject by replying on WhatsApp or
Slack.

**DAG workflows that persist and adapt.** Plans are directed acyclic graphs of
steps with dependencies, deliverables, and acceptance criteria. Successful
workflows are saved after a run and can be recalled and adapted to similar
goals, reducing repeated planning work over time.

**Hybrid memory with selective recall.** Aidon uses SQLite plus FAISS (with an
optional Qdrant store) and Google's EmbeddingGemma 2 to turn text and images
into dense embedding vectors. Recall searches both past conversational
episodes and a knowledge base, returning only facts supported by a source
excerpt.

**Multi-model stack.** The main agentic reasoning model is **Muse Spark Open**
(from Baseten). Optional **Muse Image 1.0** generates and edits images for
workflows that need them; **Muse Voice Transcribe** lets you speak to the agent
instead of typing; a local **Ollama** serve of **Llama 3.2** handles the
front-end chat experience; **Clef 9B** (served on Modal) handles compact
routing and ranking decisions; and **Fish Audio** provides text-to-speech
output.

---

## Supported Models and Services

| Role | Model / Service |
|------|-----------------|
| Main agentic model | Muse Spark Open (via Baseten API) |
| Speech-to-text | Muse Voice Transcribe (via Meta Model API) |
| Image generation (optional) | Muse Image 1.0 (via Meta Model API) |
| Segmentation (video editing) | SAM (via Meta Model API Responses API) |
| Front-end chat | Llama 3.2 (local Ollama) |
| Decision routing | Clef 9B (via Modal) |
| Embeddings | Google EmbeddingGemma 2 (local, Sentence Transformers + PyTorch) |
| Vector / memory store | SQLite + FAISS, or Qdrant |
| Text-to-speech | Fish Audio |
| Sandbox / inference hosting | Modal (local fallback: Bubblewrap, Docker, subprocess, or SSH VM) |

Model choices and endpoints are configured through `$AIDON_HOME/.env`. Keys
stay in your local configuration, outside the repository.

---

## Project Layout

The code lives in `src/`, grouped into logical directories rather than placed
flat:

```
src/
  system/        — config, model client, CLI entry point
  agentic/       — goal loop, DAG, planning, research, validation
  capabilities/  — sandbox, tools, plugins, search, voice, image, video
  interface/     — WebUI, messaging, v1 API, approvals, run control
  memory/        — SQLite+FAISS and Qdrant stores, embeddings, knowledge base
  social/        — one-way social publishing, YouTube search and transcripts
```

Run it directly with `python -m src.system.main goal "..."`, or through the
`./launch.sh` wrapper script.

---

## Status

Aidon is **experimental** software. It was built over a 10-day hackathon and
not all planned agentic capabilities are implemented yet. Some roadmap items —
such as a deterministic plan validator, a dedicated live toolset, and
procedural 3D asset generation — are ideas for the future and are not yet
present in the codebase.