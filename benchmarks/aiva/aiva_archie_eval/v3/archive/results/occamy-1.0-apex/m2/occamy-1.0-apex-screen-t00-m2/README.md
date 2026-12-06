# Overview

Aidon is an autonomous AI agent that takes a goal written in plain language and sees it through to completion. Instead of you writing step-by-step prompts, scripts, or API calls, you tell Aidon what you want, and it figures out the workflow, builds any tools it needs, checks its own work, and only takes live actions with your approval. It was created during the Meta Global AI Developer Hackathon to solve a simple problem: many people want to use AI for complex tasks but don't know how to guide an AI through the necessary steps. Aidon bridges that gap by letting users drive an autonomous agent just by talking to it, while keeping the agent's autonomy bounded by human consent and code-based verification. The project is experimental and under active development.

# How It Works

The entire flow runs inside a single goal loop. When you give Aidon a goal, it first chooses an execution mode. The default is Plan mode, which moves straight to research and planning. Ask mode triggers a guided interview: the agent asks you questions to fill in missing details, then produces a verified specification sheet before it plans. You can also skip the interview entirely by attaching a spec sheet, or run straight through in Execute mode.

Next, Aidon researches your goal. It runs web and YouTube search and combines the results with hybrid recall from its memory of past conversations and stored knowledge. It treats model-generated facts with caution, accepting facts only when a source excerpt actually contains them.

With research in hand, it builds a plan represented as a directed acyclic graph (DAG). Rather than a loose to-do list, each DAG step carries a deliverable and acceptance criteria, so the agent always knows what depends on what and what "done" means for every step. If a similar goal was completed before, Aidon can recall and adapt that past workflow instead of planning from scratch.

The plan then executes inside an isolated sandbox. Supported backends include a Modal Sandbox, Docker, a local subprocess, or a remote VM over SSH. Execution is verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, up to three attempts.

Before anything goes live, you see a single decision card. You review the proposed action and approve or reject it. If you don't respond before the timeout, the card fails closed and denies the action. Once approved, Aidon executes only the approved actions in the live environment, verifies the result, and rolls back automatically if something fails.

Finally, the run enters a learning phase. The completed DAG and any newly created tools or skills are persisted to your local memory. The next time you give it a similar goal, Aidon recalls and adapts that workflow, saving tokens and calls.

# Installation and Setup

Aidon runs on your own machine or server; there is no central Aidon-hosted service. You will need Python 3.12+, Ubuntu 22.04, Docker, and an Ollama instance for the local chat experience. Remote sandboxes and model inference use Modal, and the agent's reasoning models require a Baseten API key. All keys and endpoints live in a `.env` file inside your Aidon home directory (`$AIDON_HOME`), kept outside the repository.

```sh
# 1. Run the setup script
./setup.sh

# 2. Fill in your endpoint, key, and model name in $AIDON_HOME/.env

# 3. Start the WebUI (opens at http://127.0.0.1:8765/)
./launch.sh

# Alternative: conversational CLI
./launch.sh --cli
```

# Usage

You can talk to Aidon through the WebUI, the conversational command-line interface, WhatsApp, Slack, or the CLI. Give it a goal in plain language, and it handles the rest.

```sh
# Run a goal directly from the command line
./launch.sh goal "Plan a dinner for two"

# Or run the Python entry point directly
python -m src.system.main goal "..."
```

By default, Aidon enters Plan mode and begins researching and planning. If you want it to interview you first, switch to Ask mode so it asks clarifying questions and produces a verified spec sheet before planning. You can also attach a spec sheet directly to provide requirements. After you submit the goal, Aidon researches, plans, and executes inside a sandbox, pausing only for your approval on the decision card before any live action. You can approve or reject actions directly from WhatsApp or Slack by replying `approve` or `reject`. Once approved, it runs the live steps, verifies the outcome, and saves the workflow for future runs.

# Key Features

- **Natural language and interview-driven input.** Understands goals in everyday language and can interview you to fill in missing details, so anyone can drive the agent without coding or prompt engineering. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

- **Self-growing capabilities.** Drafts, sandbox-tests, and adopts new tools and skills that plug into its workflows. A tool plugin is tested in the sandbox first, scanned for unsafe patterns, and adopted only on your approval. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter planning prompts.

- **Human-in-the-loop decision gating.** Every consequential action passes through a human review card before going live. Work runs in a sandbox first, is verified by code, only failed steps are repaired (up to three attempts), and the approval card fails closed on timeout. Rollback happens automatically on failure, so the agent's autonomy never outpaces your consent.

- **DAG-based workflow memory.** Plans are stored as directed acyclic graphs with dependencies, deliverables, and acceptance criteria. Successful workflows are saved and can be recalled and adapted for similar future goals, reducing repeated planning work over time.

- **Local-first, multi-model stack.** Reasoning runs on Muse Spark Open, with optional image generation (Muse Image 1.0) and speech-to-text (Muse Voice Transcribe). Local Ollama (Llama 3.2) handles lightweight chat, Clef 9B routes decisions, and memory uses SQLite with FAISS or Qdrant. Everything runs on your own machine, keys stay in your local configuration, and only the data needed for a specific feature is sent to external providers.