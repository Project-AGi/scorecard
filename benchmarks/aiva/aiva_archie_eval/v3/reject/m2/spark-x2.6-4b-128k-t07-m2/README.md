# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an autonomous AI agent that takes a goal expressed in plain natural language and does the rest: it plans, researches, executes, verifies, and learns so that the goal is completed safely and verifiably without you having to write a workflow by hand.

Aidon was built as part of the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), and it is still under active development. It is an experimental project, so some planned agentic capabilities are not yet fully implemented.

---

## Overview

Aidon solves a simple problem: many people want to use AI to accomplish complex tasks, but they do not know how to write effective prompts or guide an AI through the necessary steps. Aidon bridges that gap by letting users express their goal in natural language while the agent plans the workflow, builds the capabilities it needs, and validates its work.

Give Aidon one goal in plain language. It will:

1. **Choose a mode** — Plan mode is the default. Choose Ask mode for a guided interview that turns chat answers into a verified spec; an attached spec sheet can also provide the requirements, or run straight through in Execute mode.
2. **Research and recall** — web search and YouTube, plus hybrid recall over past episodes and knowledge, facts only if a source excerpt contains them
3. **Plan** — steps, deliverables, and criteria, as a DAG, not a loose list
4. **Sandbox** — execute in Modal Sandbox, Docker, subprocess, or on a VM over SSH, verify by code (with an optional model second opinion, off by default), repair only failed steps, at most 3 attempts
5. **Approve (you)** — one decision card before any live action, fail-closed on timeout
6. **Live** — execute only what was approved, verify, rollback on failure
7. **Learn** — persist the DAG and new skills, so the next similar goal reuses and adapts, saving tokens and calls

The demo uses Meta's Model API at runtime for Muse Spark reasoning and optional Muse Image and speech-to-text features, alongside the supporting services described in the README.

---

## How it works

Aidon runs a goal-execution pipeline from the user's goal to completion. Every step of the flow is part of the system; the agent drives each one, while the human makes one decision at a time.

1. **Choose a mode.** Aidon starts in Plan mode by default. In Ask mode, the agent interviews the user in chat to collect missing details, turning the conversation into a verified specification before planning. You can also attach a spec sheet that provides the requirements, or run straight through in Execute mode when you are comfortable with the agent's plan.

2. **Research and recall.** Before planning, Aidon can research the goal using web search and YouTube, and it recalls hybrid knowledge from past episodes and the project's knowledge base. Facts are only used when a source excerpt actually contains them, so the agent does not rely on unverified assertions.

3. **Plan.** Instead of a loose list of tasks, Aidon produces a plan represented as a directed acyclic graph (DAG) of steps. Each step has dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step.

4. **Sandbox.** The plan is executed in an isolated sandbox — Modal Sandbox, Docker, subprocess, or a VM connected over SSH, depending on the configured setup. Execution is verified by code. An optional model second opinion can be enabled to double-check the result, but it is off by default to keep costs down. If a step fails, Aidon repairs only that failed step, with at most 3 attempts total.

5. **Approve (you).** Before any live action goes out, Aidon shows one decision card. The gate fails closed on timeout, meaning if the approval cannot be obtained in time, no consequential action proceeds. Approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.

6. **Live.** Only the actions that were approved are executed live. After execution, Aidon verifies the result, and if it fails, it rolls back the affected work so nothing unproven goes live.

7. **Learn.** After a successful run, Aidon persists the DAG and any new tools or skills it created. The next similar goal can reuse and adapt those saved workflows, reducing repeated planning work and saving tokens and calls.

---

## Installation and setup

Aidon is a Python project that runs on Ubuntu 22.04 with Python 3.12 or newer, and it supports Docker. It is a local application: it has no central Aidon-hosted service, so you run the app and the WebUI on your own computer or server.

To get it running, follow the setup steps in the repository's setup script, then configure your own endpoint, key, and model name in the Aidon home's environment file, and launch the app.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

### Prerequisites

- Python 3.12 or newer
- Ubuntu 22.04
- Docker (for sandbox and local execution options)
- An Aidon home directory, configured through the environment file (`$AIDON_HOME/.env`) containing your endpoint, API key, and model name

---

## Usage

Aidon accepts a goal in several ways, depending on how you prefer to interact:

- **WebUI** — open the WebUI at `http://127.0.0.1:8765/` and start a conversation with a goal.
- **Messaging** — start a goal in chat, on WhatsApp, or on Slack.
- **Command line** — type a goal directly on the command line, for example `./launch.sh goal "Plan a dinner for two"`, or use `python -m src.system.main goal "..."`.

After you give Aidon a goal, it follows the pipeline described in the previous section:

1. It chooses a mode. Plan mode is the default; Ask mode offers a guided interview that turns chat answers into a verified spec; an attached spec sheet can also provide the requirements.
2. It researches and recalls relevant knowledge from past episodes and the knowledge base.
3. It plans the goal as a DAG of steps with deliverables and acceptance criteria.
4. It executes the plan in the sandbox, verifies each step by code, repairs only failed steps (at most 3 attempts), and shows one approval card before any live action.
5. It executes only the approved actions, verifies the live result, rolls back on failure, and persists the DAG and any new skills so the next similar goal can reuse and adapt them.

A few configuration points matter for everyday use:

- **Models.** The main agentic model is Muse Spark Open, served from the Baseten API. Optional features use dedicated models: Muse Image 1.0 for image generation and editing, Muse Voice Transcribe for speech-to-text, and SAM for video segmentation. A local Ollama instance serving Llama 3.2 handles lightweight front-end chat turns.
- **Memory.** Memory is stored with SQLite plus FAISS or Qdrant, using the Google EmbeddingGemma 2 embedding model. The backend can be forced with `AIDON_MEMORY_BACKEND`.
- **Sandbox and hosting.** Sandbox execution can run in Modal Sandbox, Docker, subprocess, or via SSH to a VM. Modal also hosts the optional Clef decision model used for routing and ranking decisions.
- **Search and integrations.** Tavily or SearXNG can be used for web search, and YouTube Data API, Gmail API, and Slack API provide their respective features. Playwright MCP supports browser automation, and optional integrations such as Fish Audio (text-to-speech), Three.js and three-vrm (3D avatar viewer), FFmpeg and Pillow (video and image processing) are supported when configured.

All keys and credentials stay in your local Aidon configuration, outside the repository. Aidon has no central hosted service, so local model, memory, and sandbox data stay on your machine. If you use Modal, the configured sandbox work directory is sent to Modal for remote execution.

---

## Key features

- **Natural-language goal execution.** You can express a goal in plain language in chat, on WhatsApp or Slack, or on the command line. Aidon handles planning, execution, verification, and learning without you needing to write a workflow by hand.
- **Verified specs and interviews.** Aidon supports a default Plan mode, a guided Ask mode that interviews you to build a verified specification, and an attached spec sheet for detailed requirements.
- **DAG-based planning.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows the workflow structure and what "done" means for each step.
- **Sandboxed, verifiable execution.** Work runs in an isolated sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts). Consequential actions require human approval before they go live, and the approval gate fails closed on timeout.
- **Human-in-the-loop decision control.** Every consequential action passes through a human approval card before it goes live. Approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.
- **Self-improvement via tools and skills.** Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows. Tool plugins are directories with a manifest and module files, tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Workflow recall and adaptation.** Successful workflows are saved as DAGs. They can be recalled and adapted to similar goals, reducing repeated planning work over time.
- **Rich supporting stack.** Local Ollama chat, a Clef 9B decision model for routing, SQLite/FAISS/Qdrant memory with EmbeddingGemma embeddings, Fish Audio for speech output, and optional search, email, messaging, browser automation, and 3D viewer integrations.

---

## Supported layout

The code lives in `src/`, grouped into logical directories rather than a flat layout:

- `src/system/` — configuration, model clients, and `main.py`, the entry point
- `src/agentic/` — goal loop, DAG, adapt, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, KB, experience, redaction
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts
- `docker/` — Dockerfile, build ignore rules, and the opt-in desktop demo launcher
- `compose.yaml` — the single Docker Compose file, with standard, development, desktop, and clean-home profiles

Run it with `python -m src.system.main goal "..."`, or `./launch.sh goal "..."`.

---

## Future work

Aidon is still under active development. The following items are ideas only, for direction; the full items are not in this repository:

- Procedural 3D game-asset generation (primitives exist, but arbitrary meshes are not yet generated).
- A dedicated live toolset as a subsystem, distinct from sandbox tools (individual live tools exist, but the dedicated subsystem does not yet).
- A stronger sandbox backend behind the isolation seam, with bubblewrap staying the default until the probes say otherwise.
- Deterministic plan validation, with a canonical plan format and a cross-file validator so plan, ledger, and deliverables agree by code before approval.
- A biological simulation layer with a fruit fly connectome, exploring bio-inspired neural circuits, reinforcement learning with reward signals, adaptive neural processes, and emergent decision-making, as a long-term open research question.