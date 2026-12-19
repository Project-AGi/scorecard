# Aidon

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it a goal in plain language, and it plans the work, prepares it in a sandbox, verifies it, asks for human approval before anything goes live, and learns reusable workflows from successful runs.

Aidon is designed for people who want an AI agent to accomplish complex tasks without needing to write effective prompts or guide the agent step by step. Instead of relying on a loose list of instructions, Aidon turns a goal into a structured plan with dependencies, deliverables, and acceptance criteria, then checks the result with code before treating it as done.

Aidon is still experimental and under active development. It was built for the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and not all planned agentic capabilities are implemented yet.

## How It Works

Aidon follows a goal-execution pipeline from the user's goal to completion:

1. **Choose a mode.** Plan mode is the default. In Ask mode, Aidon interviews the user in chat to fill in missing details and produce a verified spec before planning. An attached spec sheet can also provide the requirements. Execute mode runs straight through.
2. **Research and recall.** Aidon uses web search and YouTube research, plus hybrid recall over past episodes and knowledge. Facts are taken only if a source excerpt contains them.
3. **Plan as a DAG.** Aidon creates a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, so it knows what depends on what and what “done” means for each step.
4. **Sandbox and verify.** Work runs in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — and is verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.
5. **Approve.** Before any live action, one decision card is shown for human approval. The approval card fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack.
6. **Execute live.** Only approved work is executed live. Results are verified, and rollback is used on failure.
7. **Learn.** Eligible successful workflows are saved as DAGs and skills, so a similar goal can recall and adapt a past workflow instead of starting from scratch, reducing repeated planning work, tokens, and calls.

Tools and skills follow the same safety pattern. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. After adoption, its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

## Installation and Setup

Aidon requires Python 3.12 or later. The project badges also indicate Ubuntu 22.04, Docker support, and NVIDIA acceleration. Aidon runs locally on your own computer or server; there is no central Aidon-hosted service.

To install and start Aidon:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

After running `./setup.sh`, fill in your endpoint, key, and model name in `$AIDON_HOME/.env` before launching. Configuration is loaded from the environment and `.env`.

You can also run a goal directly with the Python entry point:

```sh
python -m src.system.main goal "..."
```

## Usage

### Give Aidon a Goal

Give Aidon a goal in plain language. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

Ways to talk to Aidon:

- **WebUI:** Run `./launch.sh` and open http://127.0.0.1:8765/.
- **Command-line chat:** Run `./launch.sh --cli`.
- **Direct goal command:** Run `./launch.sh goal "Your goal here"` or `python -m src.system.main goal "..."`.
- **Messaging:** Use WhatsApp or Slack for conversation and for approving or rejecting actions.

### What Happens After That

After you give a goal, Aidon chooses a mode — Plan by default, Ask for a guided interview that produces a verified spec, or Execute to run straight through. It then researches and recalls relevant past work, builds a DAG plan, executes and verifies in a sandbox, asks for approval before live actions, and, after approval, executes and verifies live work with rollback on failure. Successful workflows may be saved for reuse on similar goals.

## Key Features

### Natural Language and Interview Input

Aidon understands goals in plain natural language and can interview the user to fill in missing details. Ask mode turns chat answers into a verified spec before planning, so people without programming or AI experience can drive the agent by talking to it.

### Grows Its Own Capabilities

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its workflows, including niche ones tailored to a user's task. Tool plugins are scanned and adopted only on human approval. Skills move through candidate, validated, and trusted states, and only trusted skills enter plan prompts.

### Human in the Loop for Decisions

Every consequential action passes through human review and approval before it goes live. Work runs in a sandbox first, is verified by code, and only failed steps are repaired. The approval card fails closed on timeout, and approvals can be given on WhatsApp or Slack.

### DAG Workflows and Learning

Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Research with Sources

Aidon performs research using web search and YouTube, and uses hybrid recall over past episodes and knowledge. Facts are taken only if a source excerpt contains them.

### Models and Supporting Stack

- **Main agentic model:** Muse Spark Open, from Baseten API, for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Front-end chat:** Local Ollama serving Llama 3.2 handles lightweight conversational turns.
- **Decision model:** Clef 9B handles compact routing and ranking decisions, including intent routing and workflow selection. Modal serves the Clef inference endpoint.
- **Images, optional:** Muse Image 1.0 generates and edits images and diagrams when a workflow requires them, with generation approval-gated and credit-aware.
- **Speech to text:** Muse Voice Transcribe provides speech-to-text.
- **Speech output:** Fish Audio provides text-to-speech.
- **Segmentation:** SAM, for video editing, via the Meta Model API Responses API.
- **Memory:** EmbeddingGemma 2 turns text and images into embeddings. Memory uses SQLite with FAISS, or Qdrant, depending on configuration. Set `AIDON_MEMORY_BACKEND` to force a backend.
- **Execution:** Modal, Docker, Bubblewrap, subprocess, and SSH to a VM the owner already operates.

## Project Layout

Code lives in `src/`, grouped by responsibility:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, embeddings, application records, entity graph, knowledge base, experience, and redaction
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, and research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts