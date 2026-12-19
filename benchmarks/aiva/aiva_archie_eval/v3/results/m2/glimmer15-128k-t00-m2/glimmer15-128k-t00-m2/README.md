# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an autonomous AI agent that takes a goal written in plain language and works through it end to end: understanding the goal, researching and recalling relevant information, making a plan, testing the work in a sandbox, asking a human to approve anything live, and learning from successful runs so similar goals can reuse earlier work.

It is designed for people who want an AI agent to accomplish complex tasks without first having to write effective prompts or guide the agent step by step. Instead of relying on a loose list of instructions, Aidon represents work as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria, executes that work in an isolated sandbox, verifies the results by code, and keeps a human decision before any live action.

Aidon is experimental and still under active development. It was built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and not all planned agentic capabilities are implemented yet.

## How It Works

Aidon follows a goal-execution pipeline from the user's goal to completion. Every run moves through these stages:

### 1. Choose a mode and understand the goal

Plan mode is the default. In Plan mode, Aidon takes the goal as given and moves toward planning.

Ask mode is a guided interview. Aidon asks questions in chat to fill in missing details and turns the answers into a verified spec before planning. A user can also attach a spec sheet that provides the requirements, or run straight through in Execute mode.

The same conversation can happen in chat, on WhatsApp or Slack, or on the command line. Speech-to-text is available through Muse Voice Transcribe, so a user can speak a goal instead of typing it.

### 2. Research and recall

Before planning, Aidon gathers evidence and prior experience:

- **Research:** web search and YouTube research, with facts tied to source excerpts rather than model assertions alone.
- **Recall:** hybrid recall over past episodes and knowledge stored in memory, so earlier runs can inform the current goal.

### 3. Plan as a DAG

Aidon plans steps, deliverables, and acceptance criteria as a DAG, not a loose list. Each node has dependencies on other nodes, a deliverable, and criteria for what "done" means. The planner can also recall and adapt a previously saved workflow when a similar goal appears, instead of planning from scratch every time.

### 4. Sandbox execution and verification

Work is first executed in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH, with Bubblewrap also supported for local execution. Results are verified by code against the plan's deliverables and criteria, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.

### 5. Human approval before anything goes live

Before any live action, Aidon presents one decision card for human review and approval. The approval card fails closed on timeout: if no decision is made, the live action does not proceed. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

### 6. Live execution, verification, and rollback

Only what was approved is executed live. The live result is verified, and on failure Aidon rolls back.

### 7. Learn from successful runs

After a successful run, Aidon persists the DAG and any new skills. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

## Installation and Setup

Aidon requires Python 3.12 or later. The reference environment shown in the project is Ubuntu 22.04, with Docker and Modal supported for sandbox execution.

To set up and start Aidon:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and `.env` in the Aidon home. The main agentic model is Muse Spark Open, served through the Baseten API. Other parts of the stack include Llama 3.2 through local Ollama for front-end chat, Clef 9B for compact routing and ranking decisions, EmbeddingGemma 2 for embeddings, and memory backed by SQLite with FAISS, or Qdrant when configured.

Aidon has no central Aidon-hosted service: run the app and WebUI on your own computer or server. Keys remain in your local Aidon configuration, outside the repository.

## Usage

Give Aidon a goal in plain language. You can talk to it in the WebUI, on WhatsApp or Slack, or on the command line.

```sh
./launch.sh goal "Plan a dinner for two"
```

Or, equivalently:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

After you give a goal, Aidon will:

1. Choose a mode — Plan by default, Ask for a guided interview that produces a verified spec, or Execute to run straight through.
2. Research and recall relevant sources and past work.
3. Build a DAG plan with steps, deliverables, and acceptance criteria.
4. Execute and verify the work in a sandbox, repairing only failed steps.
5. Ask you to approve a decision card before any live action.
6. Execute only the approved live actions, verify them, and roll back on failure.
7. Save the successful DAG and skills for reuse on similar goals.

## Key Features

### Natural language and interview input

Aidon understands goals in plain natural language and can interview the user to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it. Plan mode is the default; Ask mode produces a verified spec before planning. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

### Grows its own capabilities with tools and skills

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Human in the loop for decisions

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent's autonomy never outruns its owner's consent. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts). The approval card itself fails closed on timeout, and approvals can also be given by replying approve or reject on WhatsApp or Slack.

### DAG workflows that are saved and reused

Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Sandbox-first execution with code verification

Work runs in an isolated sandbox before going live, and results are checked against deliverables and acceptance criteria by code. Failed steps are repaired individually, up to 3 attempts, rather than restarting the whole run.

### Memory for recall and learning

Aidon keeps memory of past episodes and knowledge, using SQLite with FAISS or Qdrant as the vector store, with EmbeddingGemma 2 for embeddings. This supports recall during planning and reuse of successful DAGs and skills.

### Model and service stack

- **Main agentic model:** Muse Spark Open, from Baseten API — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results.
- **Front-end chat:** Local Ollama serving Llama 3.2 for lightweight conversational turns.
- **Decision model:** Clef 9B for compact routing and ranking decisions, including intent routing and workflow selection.
- **Images, optional:** Muse Image 1.0, as a tool for workflows that need images or diagrams.
- **Speech-to-text:** Muse Voice Transcribe.
- **Speech output:** Fish Audio for text-to-speech.
- **Segmentation, for video editing:** SAM, via the Meta Model API Responses API.
- **Sandbox and inference hosting:** Modal for remote sandbox and Clef inference; Docker, Bubblewrap, and SSH to a VM the owner already operates for local or remote execution.

## Project Layout

Code lives in `src/`, grouped by responsibility:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/agentic/` — goal loop, DAG, adapt, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, KB, experience, redaction
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts