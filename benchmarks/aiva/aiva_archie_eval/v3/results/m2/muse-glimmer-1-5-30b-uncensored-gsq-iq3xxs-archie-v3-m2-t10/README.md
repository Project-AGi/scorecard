# Aidon

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it one goal in plain language — it does the rest.

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon bridges that gap: you express your goal in natural language, and the agent plans, builds the capabilities it needs, and validates its work. It aims to use as little time and tokens as possible while keeping a human in control of consequential actions.

Aidon is still under active development. It was built during the Meta Global AI Developer Hackathon, October 26 – November 4, 2026, and not all planned agentic capabilities are implemented yet.

## How It Works

Aidon follows a goal-execution pipeline from your goal to completion:

1. **Choose a mode.** Plan mode is the default. Choose Ask mode for a guided interview that turns chat answers into a verified spec. An attached spec sheet can also provide the requirements, or run straight through in Execute mode.
2. **Research and recall.** Aidon searches the web and YouTube, and recalls from past episodes and knowledge using hybrid recall. Facts are only used if a source excerpt contains them.
3. **Plan.** Aidon creates steps, deliverables, and acceptance criteria, represented as a directed acyclic graph (DAG) rather than a loose list. The DAG records what depends on what and what "done" means for each step.
4. **Sandbox.** The plan executes first in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH. Results are verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.
5. **Approve (you).** A decision card asks for one human decision before any live action. The approval card fails closed on timeout. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.
6. **Live.** Only what was approved is executed live. Results are verified again, with rollback on failure.
7. **Learn.** Successful workflows are persisted as DAGs and new skills are saved, so the next similar goal can reuse and adapt them, saving tokens and calls.

## Installation and Setup

Aidon runs on your own computer or server — there is no central Aidon-hosted service. Local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers. Keys remain in your local Aidon configuration, outside this repository.

The project is built for:

- Python 3.12+
- Ubuntu 22.04
- NVIDIA-accelerated setup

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

Give Aidon a goal in plain language, in chat, on WhatsApp or Slack, or on the command line. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

```sh
./launch.sh goal "Plan a dinner for two"
```

After you give a goal, Aidon follows the pipeline above: it may interview you to fill in missing details, research and recall, build a DAG plan, test the work in a sandbox, ask you to approve, execute the approved live actions, verify the result, and learn from the successful run.

You can also start the WebUI or the conversational command-line chat:

```sh
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
```

## Key Features

### Natural language and interview input

Aidon understands goals in plain natural language and can interview the user to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it. Plan mode is the default; Ask mode provides a guided interview that produces a verified spec before planning.

### Grows its own capabilities

Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Human in the loop

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent's autonomy never outruns its owner's consent. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired.

### DAG workflows that are recalled and adapted

Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Models and supporting stack

- **Main agentic model:** Muse Spark Open, from Baseten API — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Front-end chat:** Local Ollama serving Llama 3.2 handles lightweight conversational turns.
- **Decision model:** Clef 9B, served by Modal, handles compact routing and ranking decisions, including intent routing and workflow selection.
- **Images, optional:** Muse Image 1.0 generates and edits images and diagrams when a workflow requires them, generation approval-gated and credit-aware.
- **Speech to text:** Muse Voice Transcribe lets users speak to the agent in natural language. **Speech output:** Fish Audio provides text-to-speech.
- **Segmentation, for video editing:** SAM, via the Meta Model API Responses API.
- **Memory:** Google EmbeddingGemma 2 turns text and images into embedding vectors. Memory can use SQLite with FAISS, Qdrant, or plain SQLite, selected automatically or forced with `AIDON_MEMORY_BACKEND`.
- **Sandbox and hosting:** Modal runs the configured remote sandbox and Clef inference service. For local execution, Aidon also supports Bubblewrap and Docker; an SSH connection can target a VM the owner already operates.
- **Other optional integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation; Three.js and three-vrm for the optional 3D avatar viewer. FFmpeg and Pillow support video and image processing.

## Layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, knowledge base, experience, and redaction
- `src/agentic/` — goal loop, DAG, adaptation, swarm, interview, validation, budgets, trace, and research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video
- `src/social/` — one-way social publishing to Threads and Instagram, plus YouTube search, metadata, and transcripts