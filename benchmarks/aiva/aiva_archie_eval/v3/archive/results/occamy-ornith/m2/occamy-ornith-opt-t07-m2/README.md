# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is a personal AI agent you talk to in plain language. You give it a single goal — "Plan a dinner for two," "Research the best running shoes," "Write a Python script that cleans up my files" — and it figures out the workflow, does the work, and shows you the result before anything permanent happens. It was built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and runs entirely on your own machine.

## Overview

Most people want to use AI to get real things done, but don't know how to write good prompts or guide an agent step by step. Aidon closes that gap. Instead of you writing a detailed plan, Aidon plans it for you: it researches the task, builds a workflow, executes it in a sandbox, gets your approval, and only then does the live work. If something fails, it repairs itself up to three times. After a successful run, it saves the workflow so the next similar goal starts faster and cheaper.

Everything runs locally — your data stays on your machine. When you choose cloud options (Modal), only the configured sandbox workdir leaves your machine.

## How it works

Aidon follows a seven-step pipeline from the moment you state a goal to the moment it is done.

**1. Choose a mode.** Three entry points exist. **Plan mode** (the default) takes your goal and runs the full pipeline. **Ask mode** interviews you first — the agent asks questions to fill in missing details and produces a verified spec sheet before any planning happens. You can also attach a spec sheet directly, or run straight through in **Execute mode**.

**2. Research and recall.** Aidon searches the web and YouTube for facts, and simultaneously recalls relevant past episodes and knowledge stored in its memory. Research returns facts tied to source excerpts — not the model's assertions.

**3. Plan.** The agent builds a plan as a directed acyclic graph (DAG). Each step has a deliverable and acceptance criteria, and dependencies between steps are explicit, so Aidon knows what depends on what and what "done" means for every step.

**4. Sandbox.** The plan executes inside a sandbox — an isolated workspace. Backends available are Modal Sandbox, Docker, local subprocess, or a VM over SSH. Aidon verifies the work by code (with an optional model second opinion, off by default), repairs only the failed steps, and retries each step at most three times.

**5. Approve (you).** Before any live, irreversible action, Aidon presents a single decision card. You review it and approve or reject. The card fails closed on timeout — if you don't respond, the action does not go live.

**6. Live.** Only the steps you approved execute for real. Each is verified, and on failure Aidon rolls back.

**7. Learn.** The DAG and any new tools or skills created during the run are persisted. The next similar goal can recall and adapt that workflow, saving tokens and API calls.

## Installation and setup

**Requirements**

- Python 3.12 or higher
- Ubuntu 22.04
- Docker (for local sandboxing)
- Ollama (for the local front-end chat model, Llama 3.2)
- A Baseten API key (for the main agentic model, Muse Spark Open)
- A Modal account (optional, for remote sandbox and inference)

**Get started**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

The setup script installs dependencies and prepares the Aidon home directory. You then configure your API endpoint, key, and model name in the `.env` file at `$AIDON_HOME/.env`. Keys stay in your local configuration, outside the repository.

## Usage

There are several ways to talk to Aidon.

**WebUI.** Run `./launch.sh` and open http://127.0.0.1:8765/ in your browser. Type a goal and chat with the agent.

**Command line.** Run `./launch.sh --cli` for a conversational terminal chat, or pass a goal directly:

```sh
./launch.sh goal "Plan a dinner for two"
```

You can also run it as a Python module:

```sh
python -m src.system.main goal "..."
```

**Messaging apps.** The same conversation works on WhatsApp and Slack — send a message and Aidon responds there.

After you give a goal, Aidon moves through the seven-step pipeline described above. In Ask mode it interviews you first; in Plan mode it proceeds straight to research and planning. You'll be prompted to review the approval card before anything goes live.

## Key features

**Natural language and interview input.** Describe your goal in everyday language. If details are missing, Aidon interviews you in chat to build a verified spec — no prompt-writing or AI knowledge required. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

**Self-growing capabilities.** Aidon can draft, sandbox-test, and adopt new tools and skills tailored to your task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on your approval. Once adopted, its tools work immediately and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

**Human in the loop for decision-making.** Every consequential action passes through human review before it goes live. Verification happens by code, only failed steps are repaired (at most three attempts), the approval card fails closed on timeout, and you can approve or reject by replying "approve" or "reject" on WhatsApp or Slack. Nothing unproven goes live.

**DAG workflow generation and recall.** Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. After a successful run, eligible workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

**Local-first stack.** A local Ollama instance serves Llama 3.2 for front-end chat, keeping the expensive agentic model focused on planning and tool work. Memory uses SQLite with optional FAISS or Qdrant. Sandbox and inference run locally or on Modal. Aidon has no central hosted service — you run the app and WebUI on your own computer or server.

## Models

Aidon's main agentic reasoning engine is Muse Spark Open, accessed through the Baseten API. Optional Muse Image 1.0 generates and edits images when a workflow needs them, and Muse Voice Transcribe converts your speech to text when voice input is on. Supporting models and services — Llama 3.2 (local Ollama), Clef 9B (decision routing), EmbeddingGemma 2 (memory embeddings), SAM (segmentation), and Fish Audio (speech output) — handle their respective roles. Meta models power the core agentic reasoning and the optional image and speech-to-text features; the supporting stack handles local conversation, decision routing, memory, voice output, and execution.

## Project layout

Code lives in `src/`, grouped into logical modules:

- `src/system/` — configuration, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, embeddings, knowledge base, and experience
- `src/agentic/` — goal loop, DAG, planning, interview, verification, research, and learning
- `src/interface/` — WebUI, messaging, approval gate, API, and run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, and integrations
- `src/social/` — social publishing and YouTube search

The demo was built during the Meta Global AI Developer Hackathon and is still under active development. Not all planned agentic capabilities are implemented yet.