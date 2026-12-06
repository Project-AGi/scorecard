# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

[![Repo](https://img.shields.io/badge/Repo-OppaAI%2FAidon-D9578C)](https://github.com/OppaAI/Aidon)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
![Status](https://img.shields.io/badge/Status-experimental-orange.svg)

---

## Overview

Aidon is an autonomous AI agent that takes a single goal written in plain
natural language and carries it out end to end. You tell it what you want —
in a chat window, on WhatsApp or Slack, or at the command line — and it
figures out the workflow, builds any capabilities it needs, verifies its own
work, checks with you before doing anything consequential, and then learns
from the experience so the next similar goal is faster and cheaper.

Aidon was built from scratch during the Meta Global AI Developer Hackathon
(October 26–November 4, 2026). It is marked experimental.

The problem it addresses is straightforward: many people want to use AI to
accomplish complex tasks but do not know how to write effective prompts or
guide an agent step by step. Aidon bridges that gap by letting you express a
goal in everyday language while the agent plans, executes, and validates the
work — using as little time and tokens as possible.

Aidon has no central Aidon-hosted service. You run the app and its WebUI on
your own computer or server. Local models, memory, and sandbox options keep
your data on that machine.

---

## How it works

Aidon runs one goal through a fixed pipeline, from the user's words to a
verified result. Every step is described below.

### 1. Choose a mode

The first decision is which mode to run in. **Plan mode** is the default:
you give the agent a goal and it proceeds automatically. **Ask mode** runs a
guided interview, asking you questions to fill in missing details, and
produces a verified spec before any planning happens — useful when you do not
want to write a perfect prompt up front. If you attach a spec sheet, Aidon
can read your requirements directly from it. There is also an **Execute
mode** that runs straight through.

### 2. Research and recall

Before planning, Aidon gathers information. It performs web search and
YouTube research, and combines that with hybrid recall over past episodes
and stored knowledge. Research returns facts backed by source excerpts — a
fact is only used when a source excerpt actually contains it.

### 3. Plan

Aidon builds a plan represented as a directed acyclic graph (DAG). Unlike a
loose to-do list, each step in the DAG has explicit dependencies, a
deliverable, and acceptance criteria, so the agent knows what depends on
what and what "done" means for every step.

### 4. Sandbox

The plan executes inside a sandbox — one of Modal Sandbox, Docker,
subprocess, or a VM reached over SSH. Work runs in isolation first and is
verified by code. An optional model second opinion is available but off by
default. Only failed steps are repaired, at most three attempts.

### 5. Approve

Before any live action, you review a single decision card. The card fails
closed on timeout — if no response is given, the action does not proceed.
Approvals can also be handed in by replying `approve` or `reject` on
WhatsApp or Slack.

### 6. Live

Only the steps you approved execute for real. Each live step is verified,
and on failure Aidon rolls back.

### 7. Learn

After a successful run, Aidon persists the DAG and any new skills. The next
similar goal can recall and adapt that workflow, saving tokens and API
calls. Skills follow a candidate → validated → trusted lifecycle, and only
trusted skills enter future plan prompts.

---

## Installation and setup

Aidon requires Python 3.12+ and has been tested on Ubuntu 22.04. NVIDIA GPU
acceleration is supported, and the project ships with Docker and Docker
Compose support.

Clone the repository, then run the setup script:

```sh
./setup.sh
```

Next, fill in your endpoint, API key, and model name in the `.env` file
inside your Aidon home directory:

```sh
# Edit with your own credentials
$AIDON_HOME/.env
```

The Aidon home directory holds your configuration, memory, and sandbox
state. Your keys stay in this local configuration, outside the repository.

### Running with Docker

A single `compose.yaml` file defines the app, with standard, development,
desktop, and clean-home profiles:

```sh
docker compose --profile standard up
```

---

## Usage

You can talk to Aidon several ways: in the WebUI, on WhatsApp or Slack, or
from the command line.

Start the WebUI and open it in a browser:

```sh
./launch.sh
# WebUI at http://127.0.0.1:8765/
```

For a conversational command-line chat:

```sh
./launch.sh --cli
```

Or run a goal directly from the command line:

```sh
./launch.sh goal "Plan a dinner for two"
```

You can also invoke the entry point directly with Python:

```sh
python -m src.system.main goal "..."
```

### What happens after you give a goal

Once you submit a goal, Aidon picks a mode, researches, builds a DAG plan,
executes it in a sandbox, verifies the work, shows you an approval card
before any live action, runs the approved steps for real, and finally learns
from the run. In Ask mode it first interviews you to produce a verified spec.

---

## Key features

- **Natural language and interview input.** Aidon understands goals in plain
  language and can interview you to fill in missing details. Plan mode is
  the default; Ask mode produces a guided interview that yields a verified
  spec before planning. The same conversation works in chat, on WhatsApp or
  Slack, or on the command line.

- **Self-growing capabilities.** Aidon drafts, sandbox-tests, and adopts new
  tools and skills that plug into its agentic workflows, including niche
  tools tailored to your task. A tool plugin is a directory with a manifest
  and module files: it is tested in the sandbox first, scanned for unsafe
  patterns, and adopted only after your approval, after which its tools are
  usable immediately and in every later goal. Skills follow a candidate →
  validated → trusted lifecycle, with only trusted skills entering plan
  prompts.

- **Human in the loop for decision.** Every consequential action passes
  through human review before it goes live. Work runs in a sandbox first, is
  verified by code, and only failed steps are repaired (at most 3 attempts).
  The approval card fails closed on timeout, and you can approve or reject
  from WhatsApp or Slack.

- **DAG workflow graphs.** Plans are directed acyclic graphs of steps with
  dependencies, deliverables, and acceptance criteria. Eligible successful
  workflows are saved and can be recalled and adapted to similar goals,
  reducing repeated planning work over time.

- **Hybrid memory and recall.** A SQLite + FAISS vector store is the
  default, with Qdrant as an optional backend. Google EmbeddingGemma 2 turns
  text and images into dense embedding vectors, and hybrid ranking combines
  dense and sparse retrieval. Past episodes and stored knowledge are recalled
  during research and planning.

- **Model-powered reasoning.** Muse Spark Open, served through the Baseten
  API, is the main agentic reasoning engine. Llama 3.2, served locally
  through Ollama, handles the front-end chat experience. Optional Muse Image
  1.0 generates and edits images, and Muse Voice Transcribe lets you speak to
  the agent instead of typing.

- **Sandboxed execution.** Goals run in an isolated workspace. Aidon supports
  Modal Sandbox, Docker, subprocess, and VM-over-SSH backends, with resource
  limits and optional Bubblewrap isolation.

- **Budgets and governance.** A file-based governor caps calls, tokens, and
  self-improvement actions per conversation, failing closed when limits are
  reached.

---

## Project layout

Code lives in `src/`, grouped into modules rather than laid out flat.

- `src/system/` — configuration, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma
  embeddings, application records, entity graph, knowledge base, experience,
  and redaction
- `src/agentic/` — goal loop, DAG, adaptation, interview, validation,
  budgets, trace, and research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler,
  approval, and run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search,
  voice, GitHub, email, image, charts, Playwright MCP, SAM, and video
- `src/social/` — one-way social publishing and YouTube search, metadata, and
  transcripts
- `docker/` — Dockerfile, build ignore rules, and the opt-in desktop demo
  launcher
- `compose.yaml` — the single Docker Compose file, with standard,
  development, desktop, and clean-home profiles

`src/` itself has no top-level modules beyond `__init__.py` and the group
directories.

---

## Models

- **Main agentic model:** Muse Spark Open, from the Baseten API.
- **Speech, when voice is on:** Muse Voice Transcribe, speech-to-text only.
- **Images, optional, only if a workflow requires one:** Muse Image 1.0, as a
  tool rather than the agent.
- **Segmentation, for video editing:** SAM, via the Meta Model API Responses
  API.

### Supporting stack (non-Meta)

- **Front-end chat:** Local Ollama serving Llama 3.2 handles lightweight
  conversational turns, keeping the more expensive Muse Spark calls focused
  on agentic planning and tool work.
- **Decision model:** Clef 9B handles compact routing and ranking decisions,
  including intent routing and workflow selection. The model ID is
  configurable; Modal serves the Clef inference endpoint.
- **Embedding model and vector store (RAG):** Google EmbeddingGemma 2,
  loaded locally through Sentence Transformers and PyTorch. `sqlite-faiss`
  or `sqlite` stores memory points and metadata; optional FAISS CPU indexes
  dense vectors. With `qdrant`, Qdrant stores points under the Aidon home or
  at a configured server. Set `AIDON_MEMORY_BACKEND` to force a backend.
  Optional FastEmbed/SPLADE adds learned sparse retrieval.
- **Speech output:** Fish Audio provides text-to-speech.
- **Sandbox and inference hosting:** Modal runs the configured remote
  sandbox and Clef inference service. For local execution, Aidon also
  supports Bubblewrap and Docker, and an SSH connection can target a VM the
  owner already operates.
- **Other optional integrations:** Tavily or SearXNG for web search; YouTube
  Data API, Gmail API, and Slack API for their respective features;
  Playwright MCP for browser automation; FFmpeg and Pillow for video and
  image processing. These require their own local configuration or
  credentials when used.

---

## Future directions

Aidon is under active development. The repository points to post-hackathon
ideas for direction, including procedural 3D game-asset generation, a
dedicated live toolset, a stronger sandbox backend, deterministic plan
validation, and bio-inspired neural circuit research. These are ideas only,
and most are not yet in the repository.