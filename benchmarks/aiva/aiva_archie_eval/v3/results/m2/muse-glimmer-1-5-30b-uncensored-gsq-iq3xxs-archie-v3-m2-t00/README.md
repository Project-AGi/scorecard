# Aidon

Aidon is an autonomous AI agent for safe, verifiable goal execution.

You give Aidon one goal in plain language, and Aidon plans the work, carries it out, checks the result, and asks you before anything goes live. It is built for people who want an AI to accomplish complex tasks without needing to write effective prompts or guide the AI step by step — Aidon figures out the workflow itself, using as little time and tokens as possible.

Aidon is experimental and still under active development. It was built during the Meta Global AI Developer Hackathon, between October 26 and November 4, 2026, and not all planned agentic capabilities are implemented yet.

## How it works

Aidon follows the same goal-execution pipeline for each goal:

1. **Choose a mode.** Plan mode is the default. In Ask mode, Aidon runs a guided interview that turns your chat answers into a verified spec before planning. You can also provide requirements through an attached spec sheet, or run straight through in Execute mode.
2. **Research and recall.** Aidon searches the web and YouTube, and recalls past episodes and knowledge using hybrid recall. Facts are taken only if a source excerpt contains them.
3. **Plan.** Aidon creates a plan as a directed acyclic graph (DAG) of steps, with dependencies, deliverables, and acceptance criteria for each step, so it knows what depends on what and what "done" means.
4. **Sandbox.** Aidon executes the plan in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — and verifies the result by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.
5. **Approve.** Before any live action, one decision card asks you to approve. The approval fails closed on timeout, so nothing unproven goes live without your decision. Approvals can also be given by replying approve or reject on WhatsApp or Slack.
6. **Live.** Aidon executes only what was approved, verifies the result, and rolls back on failure.
7. **Learn.** Aidon persists the DAG and new skills, so the next similar goal can reuse and adapt the saved workflow, saving tokens and calls.

## Installation and setup

Aidon is set up for Python 3.12+ on Ubuntu 22.04, with Docker supported. Run the setup script, then fill in your own endpoint, key, and model name in `$AIDON_HOME/.env`:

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

Aidon has no central Aidon-hosted service: run the app and WebUI on your own computer or server. Local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution, and integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers. Keys remain in your local Aidon configuration, outside this repository.

## Usage

Give Aidon a goal in plain language in chat, on WhatsApp or Slack, or on the command line. The same conversation works across chat, WhatsApp or Slack, and the command line.

```sh
./launch.sh goal "Plan a dinner for two"
```

After you give a goal, Aidon follows the pipeline described above: it chooses a mode, researches and recalls, plans as a DAG, executes in a sandbox, verifies by code, asks you to approve before any live action, executes only what was approved, and then learns from the run so similar goals can reuse the workflow.

You can also start the WebUI at http://127.0.0.1:8765/ with `./launch.sh`, or use conversational command-line chat with `./launch.sh --cli`.

## Key features

- **Natural language and interview input.** Aidon understands goals in plain natural language and can interview you to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it. Plan mode is the default; Ask mode produces a verified spec before planning.
- **Grows its own capabilities.** Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche ones tailored to your task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Human in the loop.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent's autonomy never outruns its owner's consent. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the approval card itself fails closed on timeout.
- **DAG workflows that are reused.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.
- **Memory.** Aidon keeps memory in SQLite + FAISS, with Qdrant as an alternative backend, using EmbeddingGemma 2 embeddings. It recalls past episodes and knowledge when planning a new goal.
- **Models and supporting services.** Muse Spark Open is the main agentic model, used for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Llama 3.2, served through local Ollama, handles lightweight front-end chat turns. Muse Image 1.0 can generate and edit images and diagrams when a workflow needs them, Muse Voice Transcribe provides speech-to-text, SAM supports segmentation for video editing, Clef 9B handles compact routing and ranking decisions, and Fish Audio provides text-to-speech.

## Project layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, embeddings, application records, entity graph, knowledge base, experience, and redaction
- `src/agentic/` — goal loop, DAG, adaptation, interview, validation, budgets, trace, and research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts