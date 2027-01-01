# Aidon

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it one goal in plain language, and it plans the work, tests it in a sandbox, asks you to approve any live action, executes what you approved, and learns from the result so similar goals can reuse past work.

Aidon was built during the Meta Global AI Developer Hackathon, from October 26 to November 4, 2026. It is experimental and still under active development.

## Overview

Many people want to use AI to accomplish complex tasks, but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon bridges that gap: instead of requiring programming or prompt-engineering skill, you state a goal in natural language, and Aidon figures out a workflow, builds or uses the capabilities it needs, and validates its work before anything goes live.

Aidon is designed so that autonomy does not outrun consent. Work is first tried in a sandbox, verified by code, and presented for human approval before live actions. Only approved work runs live, with verification and rollback on failure.

## How it works

Aidon follows a goal-execution pipeline from your goal to completion:

1. **Choose a mode.** Plan mode is the default. In Ask mode, Aidon interviews you to turn chat answers into a verified spec. You can also provide requirements through an attached spec sheet, or run straight through in Execute mode.

2. **Research and recall.** Aidon researches with web search and YouTube, and recalls relevant past episodes and knowledge using hybrid memory recall. Research facts are kept only when a source excerpt contains them.

3. **Plan.** Aidon creates a plan as a directed acyclic graph (DAG) of steps, with dependencies, deliverables, and acceptance criteria, rather than as a loose list.

4. **Sandbox.** Aidon executes the plan in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — and verifies the results by code. A model second opinion is optional and off by default. Only failed steps are repaired, for at most 3 attempts.

5. **Approve.** Before any live action, you make one decision on an approval card. The approval fails closed on timeout, so work does not go live without a decision. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

6. **Live.** Aidon executes only what was approved, verifies the result, and rolls back on failure.

7. **Learn.** Aidon persists the DAG and new skills, so the next similar goal can recall and adapt the saved workflow, saving repeated planning work, tokens, and calls.

## Installation and setup

Aidon requires Python 3.12 or later. The documented setup uses Ubuntu 22.04, with Docker and NVIDIA-accelerated options supported.

Run the setup script, then fill in your own endpoint, key, and model name in `$AIDON_HOME/.env`:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
```

You can also run a goal directly from the command line:

```sh
./launch.sh goal "Plan a dinner for two"
python -m src.system.main goal "..."
```

## Usage

Give Aidon a goal in plain language through chat, on WhatsApp or Slack, or on the command line. The same conversation works across those surfaces.

For the WebUI, start Aidon with `./launch.sh` and open http://127.0.0.1:8765/. For conversational command-line chat, use:

```sh
./launch.sh --cli
```

To give Aidon a goal directly, use:

```sh
./launch.sh goal "Plan a dinner for two"
```

After you give a goal, Aidon chooses a mode, researches and recalls relevant information, builds a DAG plan, tests it in a sandbox, asks for approval before live actions, executes the approved work, and saves the workflow and skills for future reuse.

## Key features

- **Natural-language input and interview.** Aidon understands goals in plain language and can interview you to fill in missing details. Ask mode produces a verified spec before planning, so people without programming or AI experience can drive an autonomous agent simply by talking to it.

- **Self-grown tools and skills.** Aidon can draft, sandbox-test, and adopt tools and skills that plug into its workflows, including niche ones tailored to a user's task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate, validated, trusted lifecycle, and only trusted skills enter plan prompts.

- **Human approval for consequential actions.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired.

- **DAG workflows and reuse.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

- **Sandboxed, verified execution.** Execution can run in Modal Sandbox, Docker, subprocess, or on a VM over SSH, with code-based verification and repair of failed steps only.

- **Memory and recall.** Aidon keeps memory using SQLite with FAISS, with Qdrant as an alternative backend, and uses EmbeddingGemma 2 embeddings for recall over past episodes and knowledge.

- **Model support.** Muse Spark Open, from Baseten, is the main agentic model for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Llama 3.2, served through local Ollama, handles lightweight front-end chat. Optional features include Muse Image 1.0 for images, Muse Voice Transcribe for speech-to-text, and Fish Audio for text-to-speech.