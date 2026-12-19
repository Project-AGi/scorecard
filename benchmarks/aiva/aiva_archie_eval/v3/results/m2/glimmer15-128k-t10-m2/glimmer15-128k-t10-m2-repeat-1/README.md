# Aidon

## Overview

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it a goal in plain language, and Aidon plans the work, carries it out in a sandbox, verifies the results, and asks for your approval before anything goes live.

Aidon exists to close the gap between wanting an AI to accomplish a complex task and knowing how to guide it step by step. Instead of requiring effective prompts or detailed instructions, you state the goal naturally — in chat, on WhatsApp or Slack, or on the command line — and Aidon figures out the workflow, builds or reuses the capabilities it needs, and validates its work before presenting it to you.

Aidon is experimental and under active development. It was built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and not all planned agentic capabilities are implemented yet.

## How It Works

Aidon follows a goal-execution pipeline from your goal to completion:

1. **Choose a mode.** Plan mode is the default. In Ask mode, Aidon interviews you in chat to fill in missing details and turns your answers into a verified spec before planning. You can also supply an attached spec sheet as the requirements, or run straight through in Execute mode.

2. **Research and recall.** Aidon searches the web and YouTube and recalls past episodes and knowledge from memory. Facts are taken only when a source excerpt contains them, rather than from model assertion alone.

3. **Plan as a DAG.** Aidon builds a plan as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria — not a loose list — so it knows what depends on what and what "done" means for each step. Eligible successful workflows are saved and can be recalled and adapted to similar goals.

4. **Execute in a sandbox.** Work runs first in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — where it is verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.

5. **Approve.** Before any live action, you get one decision card. The approval fails closed on timeout, so unapproved work does not go live. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

6. **Go live.** Only what was approved is executed live, then verified, with rollback on failure.

7. **Learn.** Aidon persists the DAG and new skills, so the next similar goal can reuse and adapt them, saving tokens and calls.

Throughout, a human stays in the loop for consequential decisions: nothing unproven goes live.

## Installation and Setup

Aidon requires Python 3.12 or later and is shown for Ubuntu 22.04. It runs on your own computer or server — there is no central Aidon-hosted service.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run a goal directly:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

Configuration is loaded from the environment and `.env` in the Aidon home (`$AIDON_HOME`). Keys stay in your local Aidon configuration, outside this repository.

## Usage

Give Aidon a goal in plain language, in any of these ways:

- **WebUI** — `./launch.sh` opens the WebUI at `http://127.0.0.1:8765/`.
- **Command-line chat** — `./launch.sh --cli` for a conversational command-line chat.
- **Direct goal** — `./launch.sh goal "Plan a dinner for two"` or `python -m src.system.main goal "..."`.
- **Messaging** — the same conversation works on WhatsApp or Slack.

After you give a goal, Aidon chooses a mode (Plan by default, Ask for a guided interview, or Execute), researches and recalls relevant past work, builds a DAG plan, executes it in a sandbox, verifies it by code, and presents an approval card before any live action. Successful runs are saved so similar goals can reuse and adapt them.

## Key Features

- **Natural language and interview input.** Aidon understands goals in plain natural language and can interview you to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it. Plan mode is the default; Ask mode produces a verified spec before planning.

- **Grows its own capabilities.** Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche ones tailored to your task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

- **Human in the loop for decisions.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the approval card itself fails closed on timeout.

- **DAG workflows that are reused.** Plans are DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

- **Research with sources.** Web search and YouTube research, plus hybrid recall over past episodes and knowledge, with facts taken only from source excerpts.

- **Sandboxed, verifiable execution.** Execution in Modal Sandbox, Docker, subprocess, or on a VM over SSH, with code-based verification and an optional model second opinion (off by default).

- **Memory and models.** Memory uses SQLite + FAISS, with Qdrant as an option, and EmbeddingGemma 2 for embeddings. The main agentic model is Muse Spark Open via the Baseten API; Llama 3.2 via local Ollama handles front-end chat; Clef 9B via Modal handles compact routing and ranking decisions; Muse Image 1.0 generates and edits images when a workflow requires them; Muse Voice Transcribe provides speech-to-text; Fish Audio provides text-to-speech; and SAM supports segmentation for video editing.