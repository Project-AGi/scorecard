# Aidon

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it one goal in plain language — it does the rest: it plans the work, tests it in a sandbox, asks you to approve it before anything goes live, executes what you approved, and learns from the result so a similar goal can reuse the same workflow next time.

Aidon exists to bridge the gap between wanting an AI to accomplish a complex task and knowing how to prompt it or guide it through the necessary steps. Instead of requiring programming or AI experience, you can talk to Aidon in natural language, and Aidon figures out the workflow, builds the capabilities it needs, and validates its work.

Aidon was built during the Meta Global AI Developer Hackathon, between October 26 and November 4, 2026. It is experimental and still under active development.

## How it works

Aidon follows a goal-execution pipeline from your goal to completion:

1. **Choose a mode.** Plan mode is the default. In Ask mode, Aidon runs a guided interview that turns your chat answers into a verified spec. An attached spec sheet can also provide the requirements, or you can run straight through in Execute mode.
2. **Research and recall.** Aidon searches the web and YouTube, and recalls past episodes and knowledge from memory using hybrid recall. Facts are taken only if a source excerpt contains them.
3. **Plan.** Aidon creates a plan as a directed acyclic graph (DAG) of steps, with dependencies, deliverables, and acceptance criteria — not a loose list — so it knows what depends on what and what "done" means for each step.
4. **Sandbox.** The plan executes in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — and is verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.
5. **Approve.** Before any live action, one decision card asks you to approve. The approval fails closed on timeout, so nothing unproven goes live without your consent. Approvals can also be given by replying approve or reject on WhatsApp or Slack.
6. **Live.** Only what was approved is executed live, then verified, with rollback on failure.
7. **Learn.** The DAG and new skills are persisted, so the next similar goal recalls and adapts the saved workflow, reducing repeated planning work and saving tokens and calls.

## Installation and setup

Aidon runs on your own computer or server; there is no central Aidon-hosted service. The project targets Python 3.12+ and Ubuntu 22.04, and supports Docker.

To get started:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run it directly:

```sh
python -m src.system.main goal "..."
```

## Usage

Give Aidon a goal in plain language in chat, on WhatsApp or Slack, or on the command line. The same conversation works across chat, WhatsApp or Slack, and the command line.

After you give a goal, Aidon chooses a mode (Plan by default, or Ask for a guided interview that produces a verified spec, or Execute), researches and recalls relevant information, builds a DAG plan, tests it in a sandbox, and asks for your approval before any live action. You approve or reject the decision card, Aidon executes only what was approved, verifies the result, and saves the successful workflow for future reuse.

## Key features

- **Human natural language and interview as source input.** Aidon understands goals in plain natural language and can interview you to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it.
- **Grows its own capabilities with tools and skills creation.** Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche ones tailored to your task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Keeps a human in the loop for decisions.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent's autonomy never outruns its owner's consent. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the approval card itself fails closed on timeout.
- **DAG graph generation of workflows after successful runs.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.
- **Research with sourced facts.** Web search and YouTube research, plus hybrid recall over past episodes and knowledge, with facts only if a source excerpt contains them.
- **Sandboxed, verifiable execution.** Execution in Modal Sandbox, Docker, subprocess, or on a VM over SSH, with Bubblewrap and Docker also supported for local execution, verified by code and repaired step by step.
- **Memory.** SQLite + FAISS is preferred, with Qdrant as a fallback and plain SQLite as another option. You can force a backend with `AIDON_MEMORY_BACKEND`.

## Models and supporting stack

- **Main agentic model:** Muse Spark Open, from the Baseten API — the reasoning engine for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results.
- **Chat model:** Llama 3.2, served through local Ollama, handles the front-end chat experience.
- **Decision model:** Clef 9B, served by Modal, handles compact routing and ranking decisions.
- **Embedding model:** Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch, turns text and images into dense embedding vectors.
- **Speech:** Muse Voice Transcribe for speech-to-text, and Fish Audio for text-to-speech.
- **Images:** Muse Image 1.0 generates and edits images and diagrams for workflows that need them.
- **Segmentation:** SAM, via the Meta Model API Responses API, for video editing.

Other optional integrations include Tavily or SearXNG for web search, the YouTube Data API, Gmail API, and Slack API, Playwright MCP for browser automation, and Three.js with three-vrm for the optional 3D avatar viewer. FFmpeg and Pillow support video and image processing. These integrations require their own local configuration or credentials when used.

## Project layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, embeddings, application records, entity graph, knowledge base, experience, and redaction
- `src/agentic/` — goal loop, DAG, adaptation, interview, validation, budgets, trace, and research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video
- `src/social/` — one-way social publishing for Threads and Instagram, plus YouTube search, metadata, and transcripts