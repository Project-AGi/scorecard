# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon lets you give it a goal in plain language — in chat, on WhatsApp or Slack, or on the command line — and it plans, executes, verifies, and learns from the work. It is built for people who want an AI agent to accomplish complex tasks without first having to write effective prompts or guide the agent step by step: Aidon figures out the workflow, builds the capabilities it needs, and validates its work before anything goes live.

Aidon is experimental and still under active development. It was built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and not all planned agentic capabilities are implemented yet.

## How It Works

Aidon follows the same goal-execution pipeline for each run:

1. **Choose a mode.** Plan mode is the default. In Plan mode, Aidon plans and executes a goal directly. Ask mode is a guided interview that turns your chat answers into a verified spec before planning. An attached spec sheet can also provide the requirements. Execute mode runs straight through.

2. **Research and recall.** Aidon can use web search and YouTube, and recall past episodes and knowledge from memory. Facts are taken only if a source excerpt contains them, rather than relying on model assertions.

3. **Plan.** Aidon builds a plan as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria — not a loose list. The DAG records what depends on what and what "done" means for each step.

4. **Sandbox.** Steps run first in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — rather than live. Results are verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.

5. **Approve.** Before any live action, one decision card asks for human approval. The approval card fails closed on timeout, so an unanswered approval does not go live. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

6. **Live.** Only what was approved is executed live, then verified again, with rollback on failure.

7. **Learn.** Eligible successful workflows are saved as DAGs and skills, so the next similar goal can recall and adapt them instead of planning from scratch, saving tokens and calls.

## Installation and Setup

Aidon runs on your own computer or server; there is no central Aidon-hosted service. The quickstart uses the included setup and launch scripts.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You will need to configure your own endpoint, API key, and model name in `$AIDON_HOME/.env` before launching. The project targets Python 3.12+ and Ubuntu 22.04.

## Usage

Give Aidon a goal in plain language. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

```sh
./launch.sh goal "Plan a dinner for two"
# or, equivalently:
python -m src.system.main goal "Plan a dinner for two"
```

After you give a goal, Aidon will:

- In **Ask mode**, interview you in chat to fill in missing details and produce a verified spec before planning.
- In **Plan mode** (the default), research and recall relevant past work, build a DAG plan, run it in a sandbox, and verify it.
- Present a decision card for your approval before any live action.
- Execute only the approved steps live, verify the result, and persist the successful workflow for reuse.

A spec sheet can also supply requirements directly, instead of an interview. See `docs/USAGE.md` for the WebUI and messaging, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.

## Key Features

### Natural language and interview input

Aidon understands goals in plain natural language and can interview the user to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it. Plan mode is the default; Ask mode produces a verified spec before planning, and the same conversation works in chat, on WhatsApp or Slack, or on the command line.

### Grows its own capabilities

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche ones tailored to a user's task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Human in the loop for decisions

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent's autonomy never outruns its owner's consent. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the approval card itself fails closed on timeout.

### DAG workflows that are recalled and adapted

Plans are represented as DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Memory, research, and verification

Aidon keeps memory in SQLite with FAISS, with Qdrant as an option, using EmbeddingGemma 2 embeddings for recall over past episodes and knowledge. Research uses source excerpts for facts, and verification checks deliverables against acceptance criteria by code.

### Models and supporting stack

- **Muse Spark Open** (via Baseten API) — the reasoning engine: goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Llama 3.2** via local Ollama — front-end chat experience.
- **Muse Image 1.0** — generates and edits images and diagrams for workflows that need them, approval-gated and credit-aware.
- **Muse Voice Transcribe** — speech-to-text, so users can speak to the agent in natural language.
- **SAM** — segmentation, for video editing.
- **Clef 9B** (via Modal) — compact routing and ranking decisions, including intent routing and workflow selection.
- **Fish Audio** — text-to-speech output.

Optional integrations include Tavily or SearXNG for web search, YouTube Data API, Gmail API, and Slack API, Playwright MCP for browser automation, and FFmpeg and Pillow for video and image processing. Each requires its own local configuration or credentials when used.

## Project Layout

Code lives in `src/`, grouped by responsibility:

- `src/system/` — config, model client, and `main.py`, the entry point.
- `src/agentic/` — goal loop, DAG, adapt, interview, validation, budgets, trace, research.
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, embeddings, application records, entity graph, and knowledge base.
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video.
- `src/social/` — one-way social publishing (Threads and Instagram), plus YouTube search, metadata, and transcripts.

Further reading: `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.