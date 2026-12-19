# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an autonomous AI agent that takes a goal written in plain language and works through it step by step: understanding the goal, researching what is needed, planning the work as a graph of dependent steps, testing the work in a sandbox, asking a human to approve consequential actions, executing only what was approved, verifying the result, and learning from successful runs for next time.

It is built for people who want an AI agent to accomplish complex tasks without first having to write precise prompts or guide the agent through every step themselves. The user states the goal; Aidon plans, builds or reuses the capabilities it needs, validates its work, and keeps a human in control before anything live happens.

Aidon is experimental and under active development. It was built between October 26 and November 4, 2026, for the Meta Global AI Developer Hackathon. Not all planned agentic capabilities are implemented yet.

## How It Works

Aidon follows the same core flow for a goal, from the first message to completion:

1. **Choose a mode and clarify the goal.** Plan mode is the default. In Ask mode, Aidon interviews the user in chat to fill in missing details and turn the answers into a verified spec. A user can also attach a spec sheet that provides the requirements, or run straight through in Execute mode. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

2. **Research and recall.** Aidon gathers information from web search and YouTube, and recalls relevant past episodes and knowledge from its memory. Facts are drawn only from source excerpts, not from model assertions alone. Past successful workflows can also be recalled and adapted to a similar goal instead of planning from scratch every time.

3. **Plan as a DAG.** Aidon turns the goal into a directed acyclic graph (DAG) of steps, with dependencies between steps, deliverables, and acceptance criteria for each step. The DAG makes explicit what depends on what and what "done" means for each step.

4. **Sandbox and verify.** Work is first executed in an isolated environment — a Modal Sandbox, Docker, a local subprocess, or a VM over SSH — rather than live. Results are verified by code against the acceptance criteria, with an optional model second opinion that is off by default. Only failed steps are repaired, for at most 3 attempts.

5. **Approve before anything goes live.** Every consequential action passes through one decision card for human review and approval before it goes live. The approval card fails closed on timeout: if there is no decision, the action does not proceed. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

6. **Execute live, verify, and roll back on failure.** Only what was approved is executed live. The result is verified, and rollback is used on failure, so the agent's autonomy does not outrun the owner's consent.

7. **Learn from the run.** Eligible successful workflows are saved as DAGs, and new skills are persisted. A later similar goal can recall and adapt that workflow, reducing repeated planning work.

Aidon also grows its own capabilities over time. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. Once adopted, its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

## Installation and Setup

Aidon runs on your own computer or server. There is no central Aidon-hosted service: the app and WebUI run locally, and keys stay in the local Aidon configuration, outside the repository.

**Requirements**

- Python 3.12 or newer
- Ubuntu 22.04 (the environment the project targets)
- Docker, if you want to use the Docker sandbox or Docker Compose profiles
- API keys and endpoints for the models and services you choose to use, entered in your local configuration

The main agentic model is Muse Spark Open, served through the Baseten API. The front-end chat model is Llama 3.2, served through local Ollama. Optional features use additional services, such as Muse Image 1.0 for images, Muse Voice Transcribe for speech-to-text, Fish Audio for text-to-speech, Modal for remote sandbox and Clef inference, and Tavily or SearXNG for web search. Each integration needs its own local configuration or credentials when used.

**Install and start**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

A goal can also be run directly with:

```sh
python -m src.system.main goal "..."
```

Memory is stored locally under the Aidon home. The default memory backend is SQLite with FAISS, with Qdrant as an alternative. The embedding model is Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch. Set `AIDON_MEMORY_BACKEND` to force a memory backend.

## Usage

### Give Aidon a goal

Give Aidon a goal in plain language, in any of these ways:

- **WebUI** — start `./launch.sh` and use the WebUI at http://127.0.0.1:8765/
- **Command-line chat** — start `./launch.sh --cli` for a conversational command-line chat
- **Command-line goal** — `./launch.sh goal "Your goal here"`
- **WhatsApp or Slack** — talk to Aidon in the same conversation style as chat; approvals can be given by replying approve or reject

### What happens after that

By default, Aidon runs in Plan mode. To get a more complete specification first, choose Ask mode: Aidon interviews the user to fill in missing details and produces a verified spec before planning. An attached spec sheet can also provide the requirements.

After the goal is understood, Aidon researches and recalls relevant past work, builds a DAG plan, executes and verifies it in a sandbox, and then presents a decision card before any live action. Only approved actions go live, are verified, and are rolled back on failure. Successful workflows are then saved so similar future goals can reuse and adapt them.

### Other entry points

The codebase also includes a v1 API and MCP support for connecting Aidon to other tools and clients, and triggers and scheduling for runs that are set up through the WebUI and messaging interfaces. These use the same goal, plan, sandbox, approval, and learning flow described above.

## Key Features

### Natural-language goals and interviewing

Aidon understands goals in plain natural language and can interview the user to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it. Plan mode is the default; Ask mode produces a verified spec before planning.

### DAG planning with acceptance criteria

Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so Aidon knows what depends on what and what "done" means for each step. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Sandboxed execution and code verification

Work runs in a sandbox first — Modal Sandbox, Docker, subprocess, or a VM over SSH — and is verified by code, with an optional model second opinion off by default. Only failed steps are repaired, at most 3 attempts. Nothing unproven goes live.

### Human approval before live actions

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. The approval card fails closed on timeout, and approvals can be given by replying approve or reject on WhatsApp or Slack.

### Tools and skills that Aidon grows

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche tools tailored to a user's own task. Tool plugins are scanned for unsafe patterns and adopted only on human approval. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Research with sources

Research uses web search and YouTube, with facts drawn from source excerpts rather than model assertions alone. Research reports feed into planning, so plans are built on retrieved evidence.

### Memory that reuses past work

Aidon keeps memory of past episodes and knowledge, stored with SQLite + FAISS or Qdrant, using EmbeddingGemma 2 embeddings. Recall over past episodes and knowledge lets Aidon adapt previous workflows to similar goals instead of replanning from scratch.

### Multiple models for different jobs

- **Muse Spark Open** (Baseten API) — the reasoning engine for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down.
- **Llama 3.2** (local Ollama) — front-end chat experience, keeping expensive reasoning-model calls focused on agentic planning and tool work.
- **Clef 9B** (Modal) — compact routing and ranking decisions, including intent routing and workflow selection.
- **Muse Image 1.0** — generates and edits images and diagrams for workflows that need them, approval-gated and credit-aware.
- **Muse Voice Transcribe** — speech-to-text, so users can speak to the agent in natural language.
- **Fish Audio** — text-to-speech output.
- **SAM** — segmentation, for video editing workflows.

## Project Layout

Code lives in `src/`, grouped by responsibility:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/agentic/` — the goal loop, DAG planning and execution, interview, research, validation, budgets, and trace
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, video, and related capabilities
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, and approval
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, embeddings, and knowledge and experience records
- `src/social/` — one-way social publishing, plus YouTube search, metadata, and transcripts