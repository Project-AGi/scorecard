# Aidon

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it one goal in plain language — it does the rest.

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon bridges that gap: you express a goal in natural language, and the agent plans the work, builds the capabilities it needs, and validates its work before anything goes live.

Aidon is experimental and still under active development. It was built during the Meta Global AI Developer Hackathon, from October 26 to November 4, 2026.

## How it works

Aidon follows a goal-execution pipeline from the user's goal to completion:

1. **Choose a mode.** Plan mode is the default. In Ask mode, Aidon runs a guided interview that turns chat answers into a verified spec. An attached spec sheet can also provide the requirements, or a goal can run straight through in Execute mode.
2. **Research and recall.** Aidon searches the web and YouTube, and recalls past episodes and knowledge using hybrid recall. Facts are taken only if a source excerpt contains them.
3. **Plan.** Aidon builds a plan as a directed acyclic graph (DAG) of steps, with dependencies, deliverables, and acceptance criteria — not a loose list.
4. **Sandbox.** The plan is executed in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — and verified by code, with an optional model second opinion (off by default). Only failed steps are repaired, at most 3 attempts.
5. **Approve.** Before any live action, one decision card asks for human approval. The approval fails closed on timeout.
6. **Live.** Only what was approved is executed live, then verified, with rollback on failure.
7. **Learn.** The DAG and any new skills are persisted, so the next similar goal can reuse and adapt them, saving tokens and calls.

## Installation and setup

Aidon runs on your own computer or server. There is no central Aidon-hosted service.

Requirements from the project badges and quickstart include:

- Python 3.12+
- Ubuntu 22.04
- Docker (supported)
- NVIDIA-accelerated setup, as indicated by the project badges

To get started:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and `.env`. Keys remain in your local Aidon configuration, outside the repository. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers.

## Usage

Give Aidon a goal in plain language, in chat, on WhatsApp or Slack, or on the command line. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

```sh
./launch.sh goal "Plan a dinner for two"
./launch.sh --cli
python -m src.system.main goal "..."
```

After you give a goal, Aidon chooses a mode, researches and recalls, plans as a DAG, runs the plan in a sandbox, verifies it by code, repairs only failed steps, and asks for approval before any live action. You can also give approvals by replying `approve` or `reject` on WhatsApp or Slack.

## Key features

### Natural language and interview input

Aidon understands goals in plain natural language and can interview the user to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it. Plan mode is the default; Ask mode produces a verified spec before planning.

### Tools and skills it grows itself

Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Human in the loop

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent's autonomy never outruns its owner's consent. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the approval card itself fails closed on timeout.

### DAG workflows from successful runs

Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Models and supporting stack

- **Main agentic model:** Muse Spark Open, from the Baseten API — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results.
- **Front-end chat:** Local Ollama serving Llama 3.2 handles lightweight conversational turns.
- **Decision model:** Clef 9B handles compact routing and ranking decisions, including intent routing and workflow selection; Modal serves the Clef inference endpoint.
- **Speech to text:** Muse Voice Transcribe lets users speak to the agent in natural language.
- **Images:** Muse Image 1.0 generates and edits images and diagrams for workflows that need them, through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware.
- **Segmentation:** SAM, via the Meta Model API Responses API, for video editing.
- **Speech output:** Fish Audio provides text-to-speech.
- **Memory:** EmbeddingGemma 2 turns text and images into embedding vectors. SQLite stores memory points and metadata, with optional FAISS CPU indexes for dense vectors; Qdrant is an alternative store. The backend can be forced with `AIDON_MEMORY_BACKEND`.
- **Execution:** Modal runs the configured remote sandbox and Clef inference service. Local execution also supports Bubblewrap and Docker; an SSH connection can target a VM the owner already operates.
- **Other optional integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation; Three.js and three-vrm for the optional 3D avatar viewer. FFmpeg and Pillow support video and image processing.

## Project layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, KB, experience, and redaction
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, and research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts
- `docker/` — Dockerfile, build ignore rules, and the opt-in desktop demo launcher
- `compose.yaml` — the single Docker Compose file, with standard, development, desktop, and clean-home profiles