# Aidon

## Overview

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it a goal in plain language, and Aidon plans the work, carries it out step by step, checks the results, and asks for your approval before anything consequential goes live.

Aidon exists for people who have a goal but do not want to break it down into prompts, steps, and checks themselves. Instead of asking the user to guide an AI through every detail, Aidon figures out a workflow for the goal, works inside a sandbox first, verifies deliverables by code, and keeps a human in the loop for decisions that matter.

Aidon is experimental and under active development. It was built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and not all planned agentic capabilities are implemented yet.

## How It Works

Aidon follows the same goal-execution pipeline from the first message to completion:

1. **Choose a mode.** Plan mode is the default. In Ask mode, Aidon interviews the user in chat to fill in missing details and turns the answers into a verified spec. A user can also attach a spec sheet that provides the requirements, or run straight through in Execute mode.
2. **Research and recall.** Aidon searches the web and YouTube and recalls past episodes and knowledge from memory. Research is meant to be grounded in sources: facts should come from source excerpts, not model assertions.
3. **Plan as a DAG.** Aidon builds a plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria. This makes clear what depends on what and what "done" means for each step.
4. **Execute in a sandbox.** The plan runs first in an isolated environment — Modal Sandbox, Docker, subprocess, or on a VM over SSH — rather than directly in the live world.
5. **Verify and repair.** Deliverables are verified by code against the plan's criteria. Only failed steps are repaired, at most 3 attempts.
6. **Approve.** Before any live action, Aidon presents one decision card for human review. The approval card fails closed on timeout, so an unanswered approval does not become approval. Approvals can also be given by replying approve or reject on WhatsApp or Slack.
7. **Go live only with approval.** Only the approved work is executed live. Live execution is verified, with rollback on failure.
8. **Learn.** Successful workflows are persisted as DAGs and skills so the next similar goal can recall and adapt a past workflow instead of starting from scratch, saving tokens and calls.

The same conversation model works in the WebUI, on WhatsApp or Slack, or on the command line.

## Installation and Setup

Aidon is a Python 3.12+ project, shown for Ubuntu 22.04. It runs on your own computer or server; there is no central Aidon-hosted service. Configuration lives in your local Aidon home, in a `.env` file.

To get started:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run a goal directly with `python -m src.system.main goal "..."` or `./launch.sh goal "..."`.

Before first use, set your model endpoint, API key, and model name in `$AIDON_HOME/.env`. Optional integrations — such as Modal, Docker, Ollama, web search, YouTube, Gmail, Slack, Fish Audio, and Playwright MCP — need their own local configuration or credentials when used.

## Usage

### Give Aidon a goal

Use any of these entry points:

- **WebUI:** `./launch.sh` opens the WebUI at `http://127.0.0.1:8765/`.
- **Command line chat:** `./launch.sh --cli` starts a conversational chat.
- **Direct goal:** `./launch.sh goal "Plan a dinner for two"`.
- **Messaging:** talk to Aidon on WhatsApp or Slack.

### What happens after that

After you give a goal, Aidon follows the pipeline above:

- In **Plan mode** (default), Aidon moves from the goal to research, planning, sandbox execution, verification, approval, and live execution.
- In **Ask mode**, Aidon first interviews you to build a verified spec, then plans from that spec.
- You can also attach a **spec sheet** to provide requirements directly, or use **Execute mode** to run straight through.

During a run, Aidon may ask for approval on a decision card before a live action. Reply approve or reject in the WebUI, CLI, WhatsApp, or Slack as applicable. If approval times out, the card fails closed.

## Key Features

### Plain-language goals and interviews

Aidon understands goals in natural language. In Ask mode, it interviews the user to fill in missing details and produces a verified spec before planning, so people without programming or AI experience can drive it simply by talking to it.

### DAG-based planning

Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria — not loose lists. Successful, eligible workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Sandbox-first, verified execution

Work runs in a sandbox first — Modal Sandbox, Docker, subprocess, or a VM over SSH — and is verified by code. Only failed steps are repaired, at most 3 attempts.

### Human approval for consequential actions

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Nothing unproven goes live, and the approval card fails closed on timeout.

### Tools and skills that grow with use

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche ones tailored to a user's task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Memory and recall

Aidon keeps memory in SQLite + FAISS, with Qdrant as an alternative backend, and uses EmbeddingGemma 2 for embeddings. Past episodes and knowledge are recalled to inform new goals and to adapt past workflows.

### Models and supporting services

- **Muse Spark Open** — the reasoning engine for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results.
- **Llama 3.2 via local Ollama** — lightweight front-end chat turns.
- **Clef 9B** — compact routing and ranking decisions, including intent routing and workflow selection.
- **Muse Image 1.0** — optional image generation and editing for workflows that need it, approval-gated.
- **Muse Voice Transcribe** — speech-to-text so users can speak goals in natural language.
- **Fish Audio** — text-to-speech output.
- **SAM** — segmentation for video editing workflows.

### Code layout

Code lives in `src/`, grouped by concern:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/agentic/` — goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/memory/` — memory stores, embeddings, application records, entity graph, knowledge base, experience, redaction
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/social/` — one-way social publishing (Threads and Instagram) plus YouTube search, metadata, and transcripts