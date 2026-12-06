# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

## Overview

Aidon is an autonomous AI agent that lets you accomplish complex tasks by simply telling it what you want, in plain language. Instead of requiring you to write detailed prompts, scripts, or step-by-step instructions, you give it a single goal and it figures out the workflow itself. It researches the task, plans a structured workflow, tests that plan in an isolated sandbox, verifies its own work with code, checks in with you before taking any real-world action, and then carries out the approved work while rolling back if something fails. Over time, it remembers what worked, adapts past workflows to new goals, and can even draft, test, and adopt new tools and skills tailored to your tasks.

Aidon was built to close the gap between wanting to use AI for real work and needing prompting or programming skill to direct it. It exists so anyone can drive an autonomous agent by talking to it, while keeping the agent's autonomy bounded by human consent and code-level verification rather than blind model output.

## How It Works: The Goal-Execution Pipeline

The entire flow runs as a single goal loop, from the moment you state a goal until the result is delivered and remembered.

1. **Mode selection.** You can interact with Aidon in three modes. **Plan mode** is the default: it takes your goal and runs the full pipeline. **Ask mode** turns the interaction into a guided interview, where your chat answers are assembled into a verified specification before any planning begins. You can also attach a spec sheet directly, or skip straight to **Execute mode** to run the goal without interview or re-planning.
2. **Research and recall.** Before planning, Aidon gathers facts rather than relying on model assertions. It runs web search and YouTube retrieval, and performs hybrid recall across your past conversations, episodes, and stored knowledge. A fact is only used when a source excerpt actually contains it.
3. **Planning.** The agent drafts a plan represented as a directed acyclic graph (DAG). Instead of a loose to-do list, each node in the graph has explicit dependencies, deliverables, and acceptance criteria, so the agent always knows what must happen first and what "done" means for every step.
4. **Sandbox execution.** The plan's steps run first in an isolated sandbox. Aidon supports several backends: a remote sandbox on Modal, Docker, a local subprocess, or a VM reached over SSH. Each step is verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, and repairs are capped at three attempts.
5. **Human approval.** Before anything goes live, you are shown a single decision card summarizing the planned live actions. The card fails closed on timeout, meaning no action proceeds if you don't respond. You can approve or reject it directly from WhatsApp or Slack by replying `approve` or `reject`.
6. **Live execution.** Once approved, Aidon executes only the approved steps in the live environment. It verifies the outcome and rolls back on failure, so unproven work never reaches your real systems.
7. **Learning.** After a successful run, the DAG and any newly created tools or skills are persisted. The next time you give a similar goal, Aidon recalls the stored workflow, adapts it to the new context, and reuses what already worked, saving tokens and API calls.

## Installation and Setup

Aidon runs entirely on your own machine or server; there is no central Aidon-hosted service. Your configuration and API keys live in your local Aidon home directory, outside the repository.

**What you need:**
- Python 3.12+ (Ubuntu 22.04 is the recommended host)
- A local chat model via Ollama (Llama 3.2 handles the front-end conversational turns)
- An inference backend for the agentic reasoning model (Baseten is the documented option)
- A sandbox backend of your choice: Modal, Docker, Bubblewrap (local), or SSH to a VM
- A memory backend: SQLite with FAISS is the default, with optional Qdrant support

**Get it started:**

```sh
# Clone the repository, then run the setup script
./setup.sh

# Fill in your endpoint, API key, and model name in the environment file
# (this lives in your Aidon home directory, not in the repo)
$AIDON_HOME/.env
```

Once configured, start the agent with:

```sh
./launch.sh            # launches the WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run the goal loop directly from Python:

```sh
python -m src.system.main goal "..."
```

## Usage

You can talk to Aidon through four interfaces: the built-in WebUI, the command line, WhatsApp, or Slack. The same conversation and goal flow works identically across all of them.

**Giving Aidon a goal:**
- Speak or type a goal in plain language, or attach a spec sheet with your requirements.
- Choose **Plan mode** (default) to let the agent research, plan, and execute autonomously.
- Choose **Ask mode** if you'd prefer the agent to interview you first and produce a verified specification before it starts planning.
- Use **Execute mode** to run a goal straight through when you already have a clear spec.

**What happens after you give the goal:**
Aidon enters the goal loop described above: it recalls relevant past work, researches the task with source-backed facts, builds a DAG plan, sandbox-tests it, presents you with an approval card, runs the approved work live, and finally persists the workflow and any new skills. Throughout the process it sends you updates and decision requests through whichever interface you're using, and it delivers the final result on that same surface.

## Key Features

- **Natural language and interview-driven input.** Describe what you want in everyday words. If details are missing, Ask mode interviews you to build a verified spec, so users with no programming or AI experience can drive the agent.
- **Self-extending tools and skills.** Aidon can draft its own tools and skills, test them in the sandbox, scan them for unsafe patterns, and adopt them only after your approval. Tools plug in immediately and persist across runs. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter planning prompts.
- **Human-in-the-loop decision making.** Every consequential live action passes through a single approval card. The gate fails closed on timeout, repairs are capped at three attempts, verification runs by code, and failed live steps roll back. The agent's autonomy never outruns your consent.
- **DAG-based workflow planning.** Plans are directed acyclic graphs with explicit dependencies, deliverables, and acceptance criteria. Successful workflows are saved and can be recalled and adapted to similar future goals, reducing repeated planning.
- **Sandbox-first execution.** Work runs in an isolated environment (Modal, Docker, subprocess, or SSH VM) before it ever touches your live systems, with code-based verification and an optional model second opinion.
- **Hybrid memory and recall.** Aidon stores conversations, episodes, and knowledge using SQLite with FAISS vector indexing by default, with an optional Qdrant backend. Recall combines dense, sparse, and keyword signals so the agent grounds its work in your actual history and source excerpts.