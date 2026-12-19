# Aidon

## Overview

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it a goal in plain language, and it plans the work, executes it in a sandbox, verifies the results, and asks for human approval before anything goes live.

Aidon was built to close the gap between wanting to use AI for complex tasks and knowing how to guide it step by step. Instead of requiring effective prompts or detailed instructions, a user can simply state a goal. Aidon then figures out a workflow for completing it, builds or reuses the capabilities it needs, and validates its work.

Aidon is experimental and under active development. It was built between October 26 and November 4, 2026, for the Meta Global AI Developer Hackathon, and not all planned agentic capabilities are implemented yet.

## How It Works

Aidon follows the same core loop for each goal:

1. **Choose a mode.** Plan mode is the default. In Plan mode, Aidon plans the goal directly. Ask mode uses a guided interview to turn conversation into a verified spec before planning. A user may also attach a spec sheet that provides the requirements, or run straight through in Execute mode.
2. **Research and recall.** Aidon uses web search and YouTube research, together with hybrid recall over past episodes and knowledge. Facts are kept only when supported by a source excerpt.
3. **Plan as a DAG.** Aidon creates a plan as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria, so it knows what depends on what and what “done” means for each step.
4. **Sandbox execution.** Steps run in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — rather than directly in the live environment.
5. **Verify by code.** Results are verified by code. An optional model second opinion is available, off by default. Only failed steps are repaired, at most 3 attempts.
6. **Human approval.** Before any live action, the user receives one decision card. The approval card fails closed on timeout, so an unanswered approval does not become an approval. Approvals can also be given by replying approve or reject on WhatsApp or Slack.
7. **Live execution.** Only what was approved is executed live. Results are verified again, and rollback is used on failure.
8. **Learn.** Successful workflows are persisted as DAGs and new skills, so the next similar goal can reuse and adapt them, reducing repeated planning work.

## Installation and Setup

Aidon requires Python 3.12+ and is shown in the project badges for Ubuntu 22.04. It runs locally on your own computer or server; Aidon has no central Aidon-hosted service.

Use the provided setup script, configure your endpoint, key, and model name in `$AIDON_HOME/.env`, then launch:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run a goal directly with:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

## Usage

Give Aidon a goal in plain language. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

After you give a goal, Aidon chooses the mode, researches and recalls relevant information, builds a DAG plan, executes it in a sandbox, verifies it, and asks for approval before live execution.

Typical entry points are:

- **WebUI:** `./launch.sh` — WebUI at `http://127.0.0.1:8765/`
- **Command-line chat:** `./launch.sh --cli`
- **Direct goal:** `./launch.sh goal "Plan a dinner for two"`

In Ask mode, answer the interview questions so Aidon can produce a verified spec before planning. In Plan mode, Aidon proceeds with planning. In Execute mode, it runs straight through. An attached spec sheet can also provide the requirements.

## Key Features

### Natural language and interview input

Aidon understands goals in plain natural language and can interview the user to fill in missing details. Plan mode is the default; Ask mode produces a verified spec before planning. This makes it usable for people without programming or AI experience.

### Self-grown tools and skills

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche tools tailored to a user's task. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. After adoption, its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Human in the loop for decisions

Every consequential action passes through human review and approval before it goes live. Work runs in a sandbox first, is verified by code, and only failed steps are repaired. The approval card fails closed on timeout, and approvals can be given by replying approve or reject on WhatsApp or Slack.

### DAG workflows that are reused

Plans are represented as DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Research with sources

Aidon performs web search and YouTube research, and uses hybrid recall over past episodes and knowledge. Facts are kept only if a source excerpt contains them.

### Sandbox execution and verification

Execution can run in Modal Sandbox, Docker, subprocess, or on a VM over SSH. Results are verified by code, with an optional model second opinion off by default. Failed steps are repaired only, at most 3 attempts.

### Memory

Aidon uses SQLite + FAISS, with Qdrant as an option, for memory and knowledge. EmbeddingGemma 2 (`google/embeddinggemma-2`) turns text and images into dense embedding vectors. The memory backend can be forced with `AIDON_MEMORY_BACKEND`.

### Models and supporting services

- **Main agentic model:** Muse Spark Open, from Baseten API — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Front-end chat:** Local Ollama serving Llama 3.2 handles lightweight conversational turns.
- **Decision model:** Clef 9B, served through Modal, handles compact routing and ranking decisions, including intent routing and workflow selection.
- **Images:** Muse Image 1.0 generates and edits images and diagrams when a workflow requires them, through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware.
- **Speech to text:** Muse Voice Transcribe lets users speak to the agent in natural language.
- **Speech output:** Fish Audio provides text-to-speech.
- **Segmentation:** SAM, via the Meta Model API Responses API, for video editing.
- **Other integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation; Three.js and three-vrm for the optional 3D avatar viewer. FFmpeg and Pillow support video and image processing.