# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon lets you give it a goal in plain language — in chat, on WhatsApp or Slack, or on the command line — and it plans, builds the capabilities it needs, validates its work, and only acts live with your approval. It was built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development, with status **experimental**.

## Overview

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses that gap by letting users express goals in natural language while the agent figures out a workflow, plans it as steps with deliverables and acceptance criteria, executes it first in a sandbox, verifies the results by code, and asks a human before any live action.

Aidon runs on your own computer or server. There is no central Aidon-hosted service: you run the app and WebUI yourself, and local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers. Keys remain in your local Aidon configuration, outside this repository.

## How It Works

Aidon follows the same goal-execution pipeline for each goal:

1. **Choose a mode.** Plan mode is the default. Choose Ask mode for a guided interview that turns chat answers into a verified spec; an attached spec sheet can also provide the requirements, or run straight through in Execute mode. In Ask mode, Aidon interviews the user in chat to fill in missing details and produces a verified spec before planning.

2. **Research and recall.** Aidon uses web search and YouTube, plus hybrid recall over past episodes and knowledge. Facts are taken only if a source excerpt contains them — research is based on sources, not model assertions.

3. **Plan.** Aidon creates a plan as a directed acyclic graph (DAG) of steps, not a loose list. Each step has dependencies, deliverables, and acceptance criteria, so Aidon knows what depends on what and what “done” means for each step.

4. **Sandbox.** Aidon executes the plan first in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH, with Bubblewrap also supported for local execution. Work runs in an isolated workdir before anything goes live.

5. **Verify and repair.** Results are verified by code against the plan’s criteria. An optional model second opinion is available, off by default. Only failed steps are repaired, at most 3 attempts.

6. **Approve.** Before any live action, one decision card asks for human approval. The approval card fails closed on timeout — if there is no decision, nothing goes live. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

7. **Live.** Aidon executes only what was approved, verifies again, and rolls back on failure.

8. **Learn.** Eligible successful workflows are saved as DAGs and new skills are persisted, so the next similar goal can recall and adapt a past workflow instead of planning from scratch, saving tokens and calls.

## Installation and Setup

You need Python 3.12+ and, for the configured setup, Ubuntu 22.04. Aidon also uses supporting services and models described below, configured through your local `.env`.

To get started:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run a goal directly with:

```sh
python -m src.system.main goal "..."
```

## Usage

Give Aidon a goal in plain language. The ways to talk to it are:

- **WebUI** — `./launch.sh` opens the WebUI at `http://127.0.0.1:8765/`.
- **Command-line chat** — `./launch.sh --cli` for a conversational command-line chat.
- **Command-line goal** — `./launch.sh goal "Plan a dinner for two"` (or `python -m src.system.main goal "..."`).
- **Messaging** — the same conversation works on WhatsApp or Slack.

After you give a goal, Aidon chooses a mode (Plan by default, Ask for an interview that produces a verified spec, or Execute), researches and recalls relevant past work, builds a DAG plan, runs it in a sandbox, verifies it by code, repairs only failed steps if needed, asks you to approve before any live action, executes only the approved part live, and learns from the successful run for next time.

## Key Features

### Natural language and interview as source input

Aidon understands goals in plain natural language and can interview the user to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it. Plan mode is the default; Ask mode produces a verified spec before planning. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

### Grows its own capabilities with tools and skills

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche ones tailored to a user’s own task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Human in the loop for decisions

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent’s autonomy never outruns its owner’s consent. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the approval card itself fails closed on timeout.

### DAG workflows that are recalled and adapted

Plans are represented as DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Memory, research, and models

- **Main agentic model:** Muse Spark Open, from the Baseten API — the reasoning engine for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down.
- **Front-end chat:** Local Ollama serving Llama 3.2 handles lightweight conversational turns, keeping more expensive Muse Spark calls focused on agentic planning and tool work.
- **Decision model:** Clef 9B handles compact routing and ranking decisions, including intent routing and workflow selection; Modal serves the Clef inference endpoint.
- **Memory:** Google EmbeddingGemma 2 turns text and images into embedding vectors. With `sqlite-faiss` or `sqlite`, SQLite stores memory points and metadata with optional FAISS CPU indexes; with `qdrant`, Qdrant stores points under the Aidon home or at the configured server. Set `AIDON_MEMORY_BACKEND` to force a backend.
- **Speech and images:** Muse Voice Transcribe provides speech-to-text; Fish Audio provides text-to-speech; Muse Image 1.0 generates and edits images and diagrams when a workflow requires them, with generation approval-gated and credit-aware; SAM supports segmentation for video editing.
- **Optional integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation. These require their own local configuration or credentials when used.

## Project Layout

Code lives in `src/`, grouped by role:

- `src/system/` — config, model client, and `main.py`, the entry point.
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, embeddings, application records, entity graph, knowledge base, experience, and redaction.
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, and research.
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video.
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts.

Aidon is still under active development — not all planned agentic capabilities are implemented yet.