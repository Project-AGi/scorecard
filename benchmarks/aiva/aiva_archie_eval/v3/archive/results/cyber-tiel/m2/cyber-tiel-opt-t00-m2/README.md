# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Give Aidon one goal in plain language, and it plans the work, builds the capabilities it needs, executes in isolation, verifies its own output, checks with you before consequential actions, and learns from the run so the next similar goal is faster.

## Overview

Aidon exists because many people want to use AI to accomplish complex tasks but don't know how to write effective prompts or guide an agent step by step. Instead of forcing a user to design the workflow, Aidon lets the agent figure out the workflow itself, while using as little time and tokens as possible.

You talk to Aidon in natural language — in the WebUI, on WhatsApp or Slack, or on the command line. Aidon understands the goal, optionally interviews you to fill in missing details, researches, plans a workflow, runs it in an isolated sandbox, verifies the result by code, and asks you for approval before anything goes live. It keeps a human in the loop for every consequential decision, and it persists what it learned so future goals can reuse and adapt past workflows.

Aidon has no central Aidon-hosted service: you run the app and its WebUI on your own computer or server. Local models, memory, and sandbox options keep their data on that machine.

## How it works

### Modes

Every run starts by choosing a mode:

- **Plan mode (default):** the agent researches, plans, and executes toward your goal.
- **Ask mode:** a guided interview turns your chat answers into a verified specification before planning. An attached spec sheet can also supply the requirements.
- **Execute mode:** run straight through without the interview.

### The goal-execution pipeline

From the moment you give a goal to the moment it is done, the flow runs like this:

1. **Choose a mode.** Plan is the default. Ask mode runs an interview that asks questions to fill in missing details and produces a verified spec you can review; an attached spec sheet can provide the requirements instead; or you run straight through in Execute mode.
2. **Research and recall.** Aidon runs web search and YouTube research, and does hybrid recall over past episodes and stored knowledge. Facts are only taken in when a source excerpt actually contains them, rather than trusting a model's assertion.
3. **Plan.** The goal is turned into a plan made of steps, deliverables, and acceptance criteria, represented as a directed acyclic graph (DAG) so the agent knows what depends on what and what "done" means for each step. Past similar workflows can be recalled and adapted to this goal instead of being replayed blindly.
4. **Sandbox.** The plan executes inside an isolated sandbox — Modal Sandbox, Docker, a local subprocess (Bubblewrap), or a VM over SSH. Work is verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.
5. **Approve (you).** Before any live action, a single decision card is shown to you. The approval card fails closed on timeout, so nothing unproven goes live if you don't respond.
6. **Live.** Only what you approved is executed live. The result is verified, and on failure Aidon rolls back.
7. **Learn.** The DAG and any new skills are persisted, so the next similar goal can reuse and adapt them, saving tokens and calls.

In Ask mode, the interview runs first: the agent asks questions to complete the specification, records the exchange, and saves a verified spec that gates planning.

## Installation and setup

Aidon targets **Python 3.12+** on **Ubuntu 22.04**. It runs on your own machine or server, with optional remote compute through Modal.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Equivalent entry points:

```sh
python -m src.system.main goal "..."
```

What you need to set up:

- **`$AIDON_HOME/.env`** — your endpoint, API key, and model name for the models you use (for example Muse Spark Open from Baseten, and the optional Muse Image and transcription models).
- **Local Ollama** serving Llama 3.2 for the front-end chat experience (model choice is configurable).
- **A memory backend** — SQLite + FAISS is preferred, with Qdrant as an option; the embedding model is Google EmbeddingGemma 2, loaded locally.
- **A sandbox backend** — Modal for remote execution, or local Bubblewrap/Docker, or an SSH target VM.
- **Optional integrations** — web search (Tavily or SearXNG), YouTube Data API, Gmail API, Slack API, Playwright MCP, Fish Audio for text-to-speech, and FFmpeg/Pillow for media. These require their own local configuration or credentials when used.

A single `compose.yaml` provides standard, development, desktop, and clean-home Docker Compose profiles.

## Usage

### Talking to Aidon

You can give Aidon a goal through any of these surfaces:

- The **WebUI** at `http://127.0.0.1:8765/`
- **WhatsApp** or **Slack**
- The **command line**, via `./launch.sh` or `python -m src.system.main`

You can also attach a spec sheet to supply requirements, or speak to the agent in natural language through speech-to-text.

### What happens after you send a goal

Aidon chooses a mode (Plan by default; Ask for a guided interview; Execute to go straight through), then researches and recalls past work, plans a DAG of steps with deliverables and criteria, executes in a sandbox with code-based verification, shows you one approval card before any live action, runs only what you approved with rollback on failure, and finally persists the DAG and any new skills. Budgets and a governor cap calls, tokens, and learnings and fail closed. Approvals can also be given by rep