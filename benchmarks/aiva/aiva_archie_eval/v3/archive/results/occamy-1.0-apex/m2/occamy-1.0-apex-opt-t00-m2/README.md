# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

## Overview

Aidon is an autonomous AI agent that takes a goal written in plain language and works through it end-to-end. Instead of you writing step-by-step prompts, scripts, or workflows, you simply tell it what you want to accomplish. Aidon figures out the plan, builds any tools or skills it needs, tests its work in an isolated sandbox, verifies the results with code, and only takes live actions after your explicit approval.

It exists to make complex, multi-step AI tasks accessible to people without prompting or coding experience. Rather than you guiding the AI through every step, Aidon plans the workflow itself while using as little time and tokens as possible. Everything it produces is grounded in evidence and source excerpts rather than model assertions, and its autonomy is deliberately bounded so it never moves faster than your consent.

Aidon is experimental and was built during a 10-day hackathon; it is under active development and not all planned capabilities are implemented yet.

## How It Works

The goal-execution pipeline runs from your initial request all the way to a verified, persisted outcome. Here is what happens at each stage:

1. **Mode selection** — You can run in **Plan mode** (the default), **Ask mode**, or **Execute mode**. Plan mode has Aidon research and plan for you. Ask mode starts a guided interview that turns your answers into a verified specification before any planning happens. You can also attach a spec sheet directly, or run straight through in Execute mode.

2. **Research and recall** — Aidon searches the web and YouTube, and performs hybrid recall across your past conversations, knowledge base, and stored experiences. Information is only treated as fact when a source excerpt actually contains it, so the plan is built on evidence rather than model assertions.

3. **Planning** — The goal is broken down into explicit steps, each with its own deliverable and acceptance criteria. These are organized as a directed acyclic graph (DAG) rather than a loose to-do list, so Aidon always knows what depends on what and what "done" means for every step.

4. **Sandbox execution** — The plan runs inside an isolated environment first. Aidon supports Modal Sandbox, Docker, local subprocesses, or a remote VM over SSH. Each step is verified by code (with an optional model second opinion that is off by default). Only failed steps are repaired, up to three attempts, and the run can be resumed from checkpoints if interrupted.

5. **Human approval** — Before anything goes live, you receive a single decision card summarizing the intended live actions. The card fails closed on timeout, and you can approve or reject it directly from the conversation (including by replying on WhatsApp or Slack). Nothing unproven goes live.

6. **Live execution** — Only the actions you approved are executed in the live environment. The results are verified again, and if anything fails, Aidon rolls back the failed steps.

7. **Learning** — Once a run succeeds, the DAG and any newly created tools or skills are persisted. The next time you give a similar goal, Aidon recalls and adapts that workflow instead of replanning from scratch, saving tokens and API calls over time.

## Installation and Setup

Aidon runs on your own machine or server; there is no central Aidon-hosted service. Your configuration, memory, and sandbox workdir stay local unless you explicitly choose remote execution.

**What you need:**
- Python 3.12+ (Ubuntu 22.04 recommended)
- Docker for local sandboxing (or a Modal account for remote sandbox and inference)
- API access for the models and services you plan to use (Baseten for the main agentic model, optional Meta Model API models, a local Ollama instance for front-end chat, Modal for the decision model, Fish Audio for speech output, and optional search/embedding providers)

**Get it started:**

```sh
# Clone and run the setup script
./setup.sh

# Configure your endpoint, API key, and model name in the environment file
# (located at $AIDON_HOME/.env)

# Start the WebUI in your browser
./launch.sh            # WebUI at http://127.0.0.1:8765/

# Or use the conversational command-line interface
./launch.sh --cli

# Or hand it a goal directly
./launch.sh goal "Plan a dinner for two"
```

You can also run Aidon programmatically from the source tree:

```sh
python -m src.system.main goal "..."
```

`$AIDON_HOME` is Aidon's home directory. It holds your `.env` configuration, memory stores, skill library, and saved workflows. You can set `AIDON_MEMORY_BACKEND` to force a memory backend (SQLite+FAISS is the default; Qdrant is available as an alternative).

## Usage

**How to talk to Aidon:**
You can give Aidon a goal through the WebUI chat, the command line, WhatsApp, or Slack. The same conversation flows work across all of them. Speak or type your goal in plain language, and Aidon will handle the rest.

**Choosing a mode:**
- **Plan (default):** Aidon researches, plans, and executes with approval gates.
- **Ask:** Aidon interviews you to fill in missing details, then produces a verified spec before planning. You can also attach a spec sheet to provide requirements directly.
- **Execute:** Skips the interview and planning discussion and runs the goal straight through.

**What happens after you give a goal:**
Aidon researches your request, builds a dependency-aware DAG plan, executes and verifies each step inside a sandbox, presents you with an approval card for any live actions, runs only what you approved, and finally persists the workflow and any new capabilities. You stay in the loop through the approval card and conversation, and you can approve, reject, or reply from wherever you're chatting.

## Key Features

- **Natural-language and interview-driven input** — Describe goals conversationally without needing to know prompting techniques or write code. Ask mode interviews you to fill in gaps and produces a verified specification before planning begins.

- **Self-extending tool and skill system** — Aidon can draft, sandbox-test, and adopt custom tools and skills tailored to your task. Tools are scanned for unsafe patterns and adopted only after your approval. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter planning prompts.

- **Sandbox-first execution with code verification** — Every plan runs in isolation first across multiple supported backends (Modal, Docker, subprocess, or SSH VM). Steps are verified by code rather than opinion, failed steps are repaired up to three times, and live actions roll back on failure.

- **Human-gated decision making** — A single approval card blocks every consequential live action. It fails closed on timeout, and you can approve or reject it directly from chat, WhatsApp, or Slack replies. The agent's autonomy never outruns your consent.

- **DAG-based planning and workflow memory** — Plans are directed acyclic graphs with explicit dependencies, deliverables, and acceptance criteria. Successful workflows are saved and can be recalled and adapted for similar future goals, reducing repeated planning work.

- **Hybrid memory and recall** — Text and images are converted to dense vectors using EmbeddingGemma 2, stored in SQLite with FAISS (or Qdrant), and ranked with hybrid retrieval. Conversations, knowledge, and past experiences are recalled contextually to inform new plans.

- **Budget governance** — A file-based governor caps API calls, tokens, and learning cycles per conversation, failing closed when limits are reached so runs stay predictable and cost-controlled.

*Note: Aidon is experimental and built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). The codebase is under active development, and some planned agentic capabilities are not yet implemented.*