# Aidon

**Autonomous AI agent for safe, verifiable goal execution.** Give Aidon a goal in plain language and it plans, builds the capabilities it needs, executes the work in a sandbox, verifies the results, routes consequential decisions to you, and remembers what it learned for next time.

---

## Overview

Aidon is an experimental autonomous agent that turns a single human-written goal into a completed result. It was built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) to solve a simple problem: many people want to use AI to accomplish complex, multi-step tasks, but don't want to write detailed prompts or manually orchestrate each step.

Instead of following a fixed script, Aidon figures out the workflow itself. You talk to it in plain language; it researches your goal, builds a dependency-structured plan, runs the work in an isolated sandbox, checks the output against code-based verification, pauses for your approval on anything that goes live, and finally persists the workflow and any new skills so that similar goals run faster and cheaper the next time. It runs entirely on your own machine or server, with no central Aidon-hosted service.

---

## How It Works

Aidon follows a single, repeatable goal-execution pipeline from the moment you state a goal until the result is verified and stored.

**1. Goal intake and mode selection**  
You give Aidon a goal through any supported conversation surface. Aidon then selects an execution mode: **Plan mode** (the default), **Ask mode** (a guided interview that turns your answers into a verified requirement spec), or **Execute mode** (runs straight through using the spec). You can also attach a spec sheet directly to provide the requirements.

**2. Research and recall**  
Before planning, Aidon gathers factual context. It performs web and YouTube search and runs a hybrid recall over its own past conversations, knowledge base, and stored memories. It only treats information as fact when a retrieved source excerpt actually contains it.

**3. Planning as a DAG**  
Aidon drafts the workflow as a directed acyclic graph (DAG) rather than a loose to-do list. Each node in the graph represents a workflow step with explicit dependencies, a deliverable, and acceptance criteria. If a useful workflow from a past goal is similar enough, Aidon recalls and adapts it instead of rebuilding the plan from scratch.

**4. Sandboxed execution and code verification**  
The plan runs inside an isolated sandbox. Available backends include a remote Modal sandbox, Docker, local subprocess execution, or a VM reached over SSH. Each step is verified by code against the acceptance criteria. An optional model-based second opinion is available but off by default. If a step fails, Aidon repairs only that failed step, retrying at most three times, then saves checkpoints so it can resume after interruptions.

**5. Human approval**  
Before anything goes live, Aidon pauses and presents you with a single decision card covering the consequential actions. If you don't respond before the timeout, the card fails closed (it defaults to rejecting). You can approve or reject directly from the conversation.

**6. Live execution**  
Once approved, Aidon executes only the actions you signed off on. It verifies the live output and rolls back on failure, so nothing unapproved or unverified ever persists to your machine.

**7. Learning and persistence**  
After a successful run, Aidon persists the DAG and any newly adopted tools or skills. Future goals that resemble this one can recall and adapt the workflow and skills, which reduces planning effort, tokens, and API calls over time.

---

## Installation and Setup

Aidon runs on Python 3.12+ (validated on Ubuntu 22.04). It uses Docker for container-based sandboxing or Modal for remote sandboxes and inference; local conversation and memory keep their data on your machine.

1. Prepare the repository and run the setup script:
```sh
./setup.sh
```

2. Configure your environment variables. Edit the `.env` file in your Aidon home directory to set your endpoint, API key, and model name:
```sh
# Edit the configuration file for your agent model and services
$AIDON_HOME/.env
```

3. Start the app. Choose the interface that suits you:
```sh
./launch.sh              # launches the WebUI at http://127.0.0.1:8765/
./launch.sh --cli        # conversational command-line chat
./launch.sh goal "Plan a dinner for two"   # run a goal directly
```

You can also invoke the entry point directly from the source tree:
```sh
python -m src.system.main goal "Your goal here"
```

Supporting services such as local Ollama (for the front-end chat model), a Baseten endpoint (for the agentic reasoning model), optional Fish Audio (text-to-speech), and search/embedding providers require their own credentials or local setup when you want to use those features.

---

## Usage

You can talk to Aidon the way you'd talk to a person. It accepts goals through four surfaces:

- **WebUI** — a browser interface at `http://127.0.0.1:8765/`
- **Command line** — `./launch.sh goal "..."` for scripted or direct use
- **WhatsApp** and **Slack** — replies are routed back and forth as messages

You can also attach a **spec sheet** to provide structured requirements up front, after which Aidon fills in any missing details through its Ask-mode interview rather than guessing.

Once you submit a goal, the pipeline described above takes over: mode selection → research → DAG planning → sandbox execution → code verification → your approval card → live execution → learning. While it works, you'll see conversational updates and, when a live action is ready, a decision card asking you to approve or reject. You can also reply `approve` or `reject` directly on WhatsApp or Slack without opening the WebUI. All configuration, memory, and sandbox work are managed through the Aidon home directory (`$AIDON_HOME`), keeping your keys and data local.

---

## Key Features

- **Natural-language goals and guided interviews** — State your intent in plain language. In Ask mode, Aidon asks targeted questions to build a verified spec sheet before planning, so non-technical users can drive the agent by conversing.
- **DAG-based workflow planning** — Plans are structured graphs of steps with explicit dependencies, deliverables, and acceptance criteria, so the agent always knows what depends on what and what "done" means for each step.
- **Sandboxed, code-verified execution** — Work runs in an isolated sandbox (Modal, Docker, subprocess, or SSH VM) and is checked against the criteria by code. Only failed steps are repaired, with a hard limit of three attempts, and checkpoints allow crash recovery.
- **Human-in-the-loop decision gating** — Every consequential action is held behind a single approval card that fails closed on timeout. You stay in control, and nothing unapproved goes live.
- **Self-expanding tools and skills** — Draft new tools as plugin directories (manifest + module files), sandbox-test them, scan them for unsafe patterns, and adopt them after your approval. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter future plans.
- **Hybrid memory and recall** — A local embedding model (EmbeddingGemma 2) powers dense and sparse retrieval over a SQLite store with optional FAISS indexes, with an optional Qdrant backend. Past episodes, knowledge, and adaptions are recalled contextually to speed up similar future goals.
- **Multi-surface conversation with optional voice** — Interact through the WebUI, CLI, WhatsApp, or Slack. Optional speech-to-text lets you speak your goals, and text-to-speech can read responses back out loud.
- **Workflow reuse across goals** — Successful DAGs and skills are persisted and adapted to new but similar goals, reducing repeated planning and model calls over time.

---

*Note: Aidon is experimental and under active development. It was built during a 10-day hackathon, and some planned agentic capabilities are not yet implemented or demoed.*