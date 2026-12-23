# Aidon

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it one goal in plain language — it does the rest.

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon bridges that gap by letting users express goals in natural language while the agent plans, builds the capabilities it needs, and validates its work. It aims to use as little time and tokens as possible.

Aidon is still under active development. It was built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and not all planned agentic capabilities are implemented yet.

## How It Works

Aidon follows a goal-execution pipeline from the user's goal to completion:

1. **Choose a mode.** Plan mode is the default. Choose Ask mode for a guided interview that turns chat answers into a verified spec. An attached spec sheet can also provide the requirements, or run straight through in Execute mode.
2. **Research and recall.** Aidon uses web search and YouTube, plus hybrid recall over past episodes and knowledge. Facts are used only if a source excerpt contains them.
3. **Plan.** Aidon creates steps, deliverables, and acceptance criteria as a directed acyclic graph (DAG), not a loose list. The DAG shows what depends on what and what "done" means for each step.
4. **Sandbox.** Work executes in Modal Sandbox, Docker, subprocess, or on a VM over SSH. Results are verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.
5. **Approve.** Before any live action, one decision card asks for human approval. The approval card fails closed on timeout.
6. **Live.** Only what was approved is executed live. Results are verified, with rollback on failure.
7. **Learn.** The DAG and new skills are persisted, so the next similar goal can reuse and adapt them, saving tokens and calls.

## Installation and Setup

Aidon requires Python 3.12 or later. The project badges list Ubuntu 22.04 and NVIDIA acceleration.

To get started:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
```

Aidon has no central Aidon-hosted service: run the app and WebUI on your own computer or server. Keys remain in your local Aidon configuration, outside this repository.

## Usage

Give Aidon a goal in plain language in chat, on WhatsApp or Slack, or on the command line. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

```sh
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run it directly:

```sh
python -m src.system.main goal "..."
```

After giving a goal, Aidon chooses a mode, researches and recalls relevant information, builds a DAG plan, tests the work in a sandbox, asks for approval before any live action, executes only what was approved, and then learns from the run so similar goals can reuse the workflow.

Approvals can also be given by replying approve or reject on WhatsApp or Slack.

## Key Features

### Human natural language and interview input

Aidon understands goals in plain natural language and can interview the user to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it. Plan mode is the default; Ask mode provides a guided interview that produces a verified spec before planning.

### Grows its own capabilities with tools and skills

Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Human in the loop for decisions

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent's autonomy never outruns its owner's consent. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts).

### DAG workflows from successful runs

Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

## Models and Supporting Stack

- **Main agentic model:** Muse Spark Open, from the Baseten API. It handles goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down.
- **Front-end chat:** Local Ollama serving Llama 3.2 handles lightweight conversational turns.
- **Decision model:** Clef 9B, served by Modal, handles compact routing and ranking decisions, including intent routing and workflow selection.
- **Images, optional:** Muse Image 1.0 generates and edits images and diagrams for workflows that need them, with generation approval-gated and credit-aware.
- **Speech to text:** Muse Voice Transcribe lets users speak to the agent in natural language instead of typing.
- **Speech output:** Fish Audio provides text-to-speech.
- **Segmentation, for video editing:** SAM, via the Meta Model API Responses API.
- **Memory:** Google EmbeddingGemma 2 turns text and images into dense embedding vectors. SQLite stores memory points and metadata; optional FAISS CPU indexes dense vectors. Qdrant is an alternative store. Set `AIDON_MEMORY_BACKEND` to force a backend.
- **Sandbox and inference hosting:** Modal runs the configured remote sandbox and Clef inference service. For local execution, Aidon also supports Bubblewrap and Docker; an SSH connection can target a VM the owner already operates.
- **Other optional integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation; Three.js and three-vrm for the optional 3D avatar viewer. FFmpeg and Pillow support video and image processing.