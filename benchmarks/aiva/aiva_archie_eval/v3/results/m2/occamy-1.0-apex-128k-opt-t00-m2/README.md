# Aidon — Autonomous AI Agent for Safe, Verifiable Goal Execution

## Overview

Aidon is an autonomous AI agent that takes a goal written in plain language and handles the rest: it figures out the workflow, builds any tools or skills it needs, runs the work in an isolated environment, verifies the result by code, and only then asks you to approve anything that goes live. It was built during the Meta Global AI Developer Hackathon to solve a straightforward problem: many people want to accomplish complex tasks with AI but don't know how to write effective prompts or guide a model step by step. Rather than requiring you to script the process, Aidon plans the workflow itself and uses as little time and tokens as possible.

The agent runs on your own machine. Local model, memory, and sandbox options keep your data on your computer, and the project ships with optional remote compute and cloud integrations you can enable. Aidon is experimental and under active development, with the hackathon codebase representing the first working implementation of its planned agentic capabilities.

## How It Works: The Goal-Execution Pipeline

When you give Aidon a goal, it moves through a fixed pipeline from your initial request to a completed, verified result.

**1. Mode selection.** Aidon first determines how to approach your goal. Plan mode is the default and runs the full pipeline automatically. Ask mode pauses for a guided interview: the agent asks you questions in chat, turns your answers into a verified specification sheet, and uses that spec before planning. You can also attach a spec sheet directly or run straight through in Execute mode, which skips the interview and planning detours.

**2. Research and recall.** Before planning, Aidon gathers facts rather than relying on model assertions. It performs web and YouTube research and runs hybrid recall across your past conversations, knowledge base, and stored experiences. Facts are only used when a source excerpt actually contains them.

**3. Planning as a DAG.** The agent builds a directed acyclic graph (DAG) instead of a loose task list. Each step in the graph carries its dependencies, deliverables, and acceptance criteria, so the agent always knows what must finish before something else can start and exactly what "done" means for each step.

**4. Sandbox execution and verification.** The plan runs inside an isolated sandbox. Aidon supports running locally via subprocess or Docker, remotely via Modal Sandbox, or on a VM over SSH. It verifies each step by code, with an optional model second opinion that is off by default. Only failed steps are repaired, and repairs are limited to a maximum of three attempts.

**5. Human approval.** Before any consequential action goes live, Aidon presents a single decision card. You review it and approve or reject. The approval gate fails closed on timeout, meaning nothing proceeds automatically if you don't respond. You can approve or reject directly from WhatsApp or Slack.

**6. Live execution.** Once approved, Aidon executes only the actions you sanctioned. It verifies the live result and rolls back on failure, so unproven work never reaches your real environment.

**7. Learning and persistence.** After completion, Aidon persists the successful DAG and any new tools or skills it created. The next time you give it a similar goal, it recalls and adapts that workflow, reducing repeated planning and saving tokens and API calls.

## Installation and Setup

Aidon runs on Python 3.12+ and is tested on Ubuntu 22.04. The entire application and its WebUI run locally; you only need to provide your own API keys and model endpoints in a local configuration file.

**Prerequisites**
- Python 3.12 or higher
- A local Aidon home directory (set via `$AIDON_HOME`)
- An `.env` file in the Aidon home directory containing your endpoint, API key, and model name
- Optional local services: Ollama (for the local Llama 3.2 chat model), Docker or Bubblewrap (for sandboxing)
- Optional cloud services: Modal (for remote sandbox and decision-model inference), Fish Audio (text-to-speech), and credentials for web search, YouTube, Gmail, or Slack if you plan to use those integrations

**Get it started**

```sh
# 1. Run the setup script
./setup.sh

# 2. Fill in your endpoint, key, and model name in the environment file
#    (located at $AIDON_HOME/.env)

# 3. Launch the WebUI in your browser
./launch.sh

# Alternative: launch the conversational command-line chat
./launch.sh --cli
```

If you prefer containerized deployment, the repository includes a `compose.yaml` file with standard, development, desktop, and clean-home profiles.

## Usage

You can talk to Aidon in plain language through four interfaces: the built-in WebUI, the command line, WhatsApp, or Slack. The same conversation works identically across all of them.

**Give it a goal**

```sh
# From the command line, pass a goal directly
./launch.sh goal "Plan a dinner for two"

# Or start an interactive chat and type your goal
./launch.sh --cli
```

**Choose how it handles the goal.** By default, Aidon enters Plan mode and runs the full pipeline. Switch to Ask mode if you want the agent to interview you first and produce a verified spec. You can also attach a spec sheet to provide requirements upfront, or use Execute mode to run straight through.

**What happens next.** After you submit a goal, Aidon researches the topic, builds a dependency-aware DAG plan, executes the steps in an isolated sandbox, verifies the output by code, and pauses for your approval before anything goes live. Once you approve, it runs the approved actions, verifies the final result, rolls back on failure, and saves the workflow and any new skills for future use. You can monitor progress, review traces, adjust budgets, and manage tools and plugins through the WebUI or messaging interfaces.

## Key Features

- **Natural language and interview-driven input.** Describe your goal in everyday words, and Aidon will ask you targeted questions to fill in missing details. No programming or AI expertise is required, and the same conversation flows across chat, WhatsApp, Slack, and the command line.
- **Self-growing capabilities.** Aidon can draft, sandbox-test, and adopt its own tools and skills. New plugins are tested in isolation, scanned for unsafe patterns, and adopted only after your approval. Skills follow a candidate-to-validated-to-trusted lifecycle, and only trusted skills enter planning prompts.
- **Human-in-the-loop decision making.** Every consequential action passes through your review before it goes live. Work runs in a sandbox first, is verified by code, failed steps are repaired with a three-attempt limit, and the approval card fails closed on timeout. You can approve or reject from anywhere you chat with the agent.
- **DAG workflow generation and reuse.** Plans are stored as directed acyclic graphs that capture step dependencies, deliverables, and acceptance criteria. Successful workflows are saved and can be recalled and adapted for similar future goals, cutting down repeated planning work over time.