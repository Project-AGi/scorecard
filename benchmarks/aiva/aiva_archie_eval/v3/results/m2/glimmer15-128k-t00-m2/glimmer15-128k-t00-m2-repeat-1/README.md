# Aidon

## Overview

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it a goal in plain language, and it plans the work, carries it out in an isolated sandbox, checks the result by code, asks for human approval before anything goes live, and learns from successful runs so similar goals can reuse what worked before.

It is aimed at people who want an AI agent to accomplish a task but do not necessarily know how to write detailed prompts or guide the agent step by step. Instead of requiring the user to manage the workflow, Aidon figures out the workflow itself, builds the capabilities it needs, and validates its work before presenting it.

Aidon runs on your own computer or server. It has no central Aidon-hosted service. Local model, memory, and sandbox options keep their data on that machine; if you choose Modal for remote sandbox execution or other optional integrations, the data required for that feature goes to the provider you configured.

## How It Works

Aidon follows the same overall flow for a goal:

1. **Choose a mode and understand the goal.** Plan mode is the default: Aidon takes the goal and begins planning. In Ask mode, Aidon interviews the user in chat to fill in missing details and turn the answers into a verified spec before planning. A user can also supply an attached spec sheet with the requirements. Execute mode runs straight through. The conversation can take place in the WebUI, on WhatsApp or Slack, or on the command line.

2. **Research and recall.** Aidon searches the web and YouTube and recalls relevant past episodes and knowledge from memory. Research is meant to be factual: facts are taken only when a source excerpt contains them, rather than from model assertion alone.

3. **Plan as a DAG.** Aidon represents the plan as a directed acyclic graph (DAG) of steps, with dependencies between steps, deliverables, and acceptance criteria for each step — not just a loose list. The plan states what depends on what and what “done” means for each step.

4. **Execute in a sandbox.** The plan runs in an isolated environment — Modal Sandbox, Docker, subprocess, Bubblewrap, or a VM over SSH — so unproven work does not go live directly.

5. **Verify by code.** Aidon checks deliverables and criteria by code. An optional model second opinion exists, but it is off by default. If a step fails, only the failed steps are repaired, at most 3 attempts.

6. **Approve before anything goes live.** Before any live action, a decision card asks the human to approve or reject. The approval card fails closed on timeout: if there is no decision, the action does not go live. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

7. **Execute live, then verify and roll back on failure.** Only what was approved is executed live. Results are verified again, and rollback happens on failure.

8. **Learn.** Eligible successful workflows are saved as DAGs and new skills, so the next similar goal can be recalled and adapted rather than planned from scratch, saving tokens and calls.

## Installation and Setup

Aidon requires Python 3.12 or newer. The project is shown for Ubuntu 22.04, and uses a local home directory (`$AIDON_HOME`) for configuration and data.

To install and start Aidon:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

`./launch.sh` starts the WebUI by default. The `--cli` option starts a conversational command-line chat. The `goal` command runs a single goal directly from the command line.

You will need to provide your own endpoint, key, and model name in `$AIDON_HOME/.env` after running `./setup.sh`. Aidon keeps those keys in your local Aidon configuration, outside the repository.

Optional features require their own local configuration or credentials when used, including web search (Tavily or SearXNG), YouTube, Gmail, Slack, browser automation via Playwright MCP, and other integrations listed in the project documentation.

## Usage

### Give Aidon a goal

You can talk to Aidon in plain natural language, in any of these ways:

- **WebUI:** start with `./launch.sh` and open <http://127.0.0.1:8765/>.
- **Command line chat:** start with `./launch.sh --cli`.
- **Single goal from the command line:**

  ```sh
  ./launch.sh goal "Plan a dinner for two"
  # Equivalent entry point:
  python -m src.system.main goal "Plan a dinner for two"
  ```

- **Messaging:** the same conversation works on WhatsApp or Slack.

### What happens after you give a goal

Depending on the mode, Aidon will either start planning directly (Plan mode, the default), interview you to build a verified spec first (Ask mode), accept an attached spec sheet, or run straight through (Execute mode). Then it researches and recalls relevant material, builds a DAG plan, executes it in a sandbox, verifies the results by code, and asks for your approval before any live action.

If you approve, Aidon executes only the approved actions live, verifies again, and rolls back on failure. Successful runs may be saved for reuse on similar goals.

## Key Features

### Natural-language goals and interviews

Aidon understands goals in plain language. In Ask mode, it interviews the user to fill in missing details and produces a verified spec before planning. This lets people without programming or AI experience drive an autonomous agent by talking to it.

### DAG workflow planning

Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Sandbox-first execution with verification and repair

Work runs in a sandbox first — Modal Sandbox, Docker, subprocess, Bubblewrap, or a VM over SSH — and is verified by code. Only failed steps are repaired, at most 3 attempts.

### Human approval before live actions

Every consequential action passes through human review and approval before it goes live. The approval card fails closed on timeout, and approvals can be given by replying approve or reject on WhatsApp or Slack.

### Tools and skills that Aidon can grow

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its workflows. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. After adoption, its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Research with sources

Aidon’s research uses web search and YouTube, with facts taken from source excerpts rather than model assertion alone.

### Memory and recall

Aidon keeps memory in SQLite with FAISS, or optionally Qdrant, using EmbeddingGemma 2 for embeddings. It recalls past episodes and knowledge to inform new goals, and persists successful DAGs and skills for reuse.

### Supporting models and services

- **Muse Spark Open** (via Baseten API) is the main agentic reasoning model: goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results.
- **Llama 3.2**, served through local Ollama, handles lightweight front-end chat turns.
- **Clef 9B** handles compact routing and ranking decisions, including intent routing and workflow selection.
- **Muse Image 1.0** generates and edits images and diagrams for workflows that need them, through the same API key and endpoint as the chat model.
- **Muse Voice Transcribe** provides speech-to-text so users can speak to the agent instead of typing.
- **Fish Audio** provides text-to-speech output.

## Project Layout

For developers, the code lives in `src/`, grouped by responsibility:

- `src/system/` — configuration, model client, and `main.py`, the entry point.
- `src/agentic/` — goal loop, DAG, planning, interview, validation, budgets, trace, and research.
- `src/memory/` — memory stores, embeddings, application records, knowledge base, experience, and redaction.
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, email, image, and other capabilities.
- `src/social/` — one-way social publishing and YouTube search, metadata, and transcripts.

## Status

Aidon is experimental and still under active development. Not all planned agentic capabilities are implemented yet.