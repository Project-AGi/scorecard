# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an autonomous AI agent that takes a goal stated in plain language and works through it as a planned, checked, and human-approved run. It is designed for people who want an AI to accomplish complex tasks without first having to write effective prompts or guide the agent step by step: the user states the goal, Aidon plans the work, executes it first in a sandbox, verifies the results, asks for approval before anything live happens, and learns from successful runs so similar goals can reuse earlier work.

Aidon is experimental and under active development. It was built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and not all planned agentic capabilities are implemented yet.

## How It Works

Aidon follows a goal-execution pipeline from the user's goal to completion:

1. **Choose a mode.** Plan mode is the default. In Plan mode, Aidon plans from the goal as given. Ask mode runs a guided interview that turns chat answers into a verified spec before planning. A user can also attach a spec sheet to provide the requirements, or run straight through in Execute mode.

2. **Research and recall.** Aidon gathers evidence before planning. Research uses web search and YouTube, with facts taken only when a source excerpt contains them. It also recalls past episodes and knowledge from memory, so earlier runs can inform the current one.

3. **Plan as a DAG.** Aidon builds a plan as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria, rather than a loose list. The DAG records what depends on what and what "done" means for each step.

4. **Execute in a sandbox and verify.** Steps run first in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — rather than live. Results are verified by code against the plan's criteria, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.

5. **Approve before anything goes live.** Every consequential action passes through human review and approval before it goes live. One decision card is presented before any live action, and the approval card fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

6. **Execute live, verify, and roll back on failure.** Only what was approved is executed live. The live result is verified, and rollback is used on failure.

7. **Learn from the run.** Eligible successful workflows are saved as DAGs and new skills are persisted, so the next similar goal can recall and adapt a past workflow instead of planning from scratch, saving tokens and calls.

The same conversation works in chat, on WhatsApp or Slack, or on the command line.

## Installation and Setup

Aidon runs on your own computer or server; it has no central Aidon-hosted service. The project targets Python 3.12+ and Ubuntu 22.04.

To get started:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and `.env` in the Aidon home (`$AIDON_HOME`). Keys stay in that local configuration, outside the repository. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers.

## Usage

Give Aidon a goal in plain language. The ways to talk to it are:

- **WebUI:** `./launch.sh` opens the WebUI at `http://127.0.0.1:8765/`.
- **Command-line chat:** `./launch.sh --cli` starts a conversational command-line chat.
- **Direct goal:** `./launch.sh goal "Plan a dinner for two"`, or equivalently `python -m src.system.main goal "..."`.
- **Messaging:** the same conversation works on WhatsApp or Slack.

After giving a goal, Aidon chooses a mode (Plan by default, Ask for a guided interview to a verified spec, or Execute), researches and recalls relevant past work, builds a DAG plan, runs it in a sandbox, verifies it by code, and asks for approval before any live action. On approval, it executes live, verifies again, and learns from the result.

## Key Features

### Natural language and interview input

Aidon understands goals in plain natural language and can interview the user to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it. Plan mode is the default; Ask mode produces a verified spec before planning, and an attached spec sheet can also provide the requirements.

### Grows its own capabilities with tools and skills

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Human in the loop for decisions

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent's autonomy never outruns its owner's consent. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the approval card itself fails closed on timeout.

### DAG workflows that are recalled and adapted

Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Research with sources

Research produces facts with sources rather than model assertions. Web search and YouTube are used, and facts are taken only if a source excerpt contains them.

### Memory for recall and learning

Aidon keeps memory in SQLite + FAISS, with Qdrant as an alternative backend. EmbeddingGemma 2 turns text and images into dense embedding vectors for hybrid recall over past episodes and knowledge. Set `AIDON_MEMORY_BACKEND` to force a backend; otherwise automatic selection preserves an existing or configured Qdrant store, prefers SQLite+FAISS, and falls back to Qdrant, then plain SQLite.

### Models and supporting stack

- **Main agentic model:** Muse Spark Open, from the Baseten API — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down.
- **Front-end chat:** Local Ollama serving Llama 3.2 handles lightweight conversational turns, keeping more expensive Muse Spark calls focused on agentic planning and tool work.
- **Decision model:** Clef 9B, served through Modal, handles compact routing and ranking decisions, including intent routing and workflow selection.
- **Images, optional:** Muse Image 1.0 generates and edits images and diagrams for workflows that need them, through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware.
- **Speech:** Muse Voice Transcribe provides speech-to-text; Fish Audio provides text-to-speech.
- **Segmentation, for video editing:** SAM, via the Meta Model API Responses API.
- **Sandbox and hosting:** Modal runs the configured remote sandbox and Clef inference service. For local execution, Aidon also supports Bubblewrap and Docker; an SSH connection can target a VM the owner already operates.

Other optional integrations include Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation; and FFmpeg and Pillow for video and image processing. These require their own local configuration or credentials when used.

## Project Layout

Code lives in `src/`, grouped by responsibility:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, embeddings, application records, entity graph, knowledge base, experience, and redaction
- `src/agentic/` — goal loop, DAG, adaptation, interview, validation, budgets, trace, and research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video
- `src/social/` — one-way social publishing (Threads and Instagram), plus YouTube search, metadata, and transcripts