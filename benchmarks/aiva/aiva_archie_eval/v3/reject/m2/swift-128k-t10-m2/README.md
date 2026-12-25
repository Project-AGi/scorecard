# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an autonomous AI agent that takes a goal expressed in plain natural language and carries it through to completion — researching, planning, sandbox-testing, getting your approval, executing, verifying, and learning from the result — so that a person with no programming or AI experience can drive a capable agent simply by talking to it.

It was built in ten days for the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still under active development.

---

## How It Works: The Goal-Execution Pipeline

From the moment you hand Aidon a goal to the moment it reports back, the work flows through seven stages. Every stage is visible to you, and the two stages that matter most for safety — sandbox testing and human approval — are mandatory before anything touches your real environment.

### 1. Choose a mode

Aidon starts in **Plan mode** by default. You can also choose **Ask mode**, which runs a guided interview in chat: the agent asks you questions, fills in a structured spec sheet with goals, constraints, deliverables, and acceptance criteria, and saves that spec before any planning begins. A pre-written spec sheet can also be attached to a conversation. For goals that need no planning, Aidon can run straight through in **Execute mode**.

### 2. Research and recall

Before planning, Aidon gathers context. It performs web search (Tavily or SearXNG) and pulls YouTube transcripts through the YouTube Data API. At the same time it queries its own memory store — a hybrid search over dense embeddings (EmbeddingGemma 2) and sparse keyword vectors, backended by SQLite + FAISS by default with Qdrant as an optional alternative — to recall past episodes, learned skills, and stored knowledge. Facts enter the plan only if a fetched source excerpt actually contains them; the agent does not invent research.

### 3. Plan as a DAG

The agent (powered by Muse Spark Open via the Baseten API) builds the plan not as a flat list but as a **directed acyclic graph**: nodes are steps, edges are dependencies, and every node carries a deliverable and one or more acceptance criteria. The DAG is validated for acyclicity and reachability. If research returns new information, the plan is replanned (up to a bounded number of times). Eligible past workflows are recalled from the DAG library, generalized, and adapted to the new goal rather than replayed blindly, so repeated planning work shrinks over time.

### 4. Sandbox execution and verification

Before anything runs "for real," every step executes inside a **sandbox**. The backend is configurable: Modal Sandbox (remote), Docker, a local subprocess under Bubblewrap, or an SSH connection to a VM you already operate. Inside the sandbox the agent's tool calls (file reads/writes, shell commands, calculations, etc.) are confined to a per-run workdir with resource limits.

After the sandbox pass, a **verifier** checks each deliverable against its acceptance criteria by code — file existence, content patterns, numeric ledger totals, PDF/Office text extraction — not by asking the model to assert "done." An optional model second-opinion verifier can be enabled but is off by default. Only steps that failed verification are repaired, and at most three repair attempts are made per step.

### 5. Human approval

Before any live (non-sandbox) action, Aidon presents a single **approval decision card** to you. The card describes what will run, what it touches, and what "success" looks like. The gate is **fail-closed on timeout**: if you do not respond in time, the action is not taken. You can approve or reject from the WebUI, by replying "approve" or "reject" on WhatsApp or Slack, or from the command line.

### 6. Live execution

Only the approved actions run outside the sandbox. Each is verified the same way as in the sandbox. If a live step fails, Aidon performs a **rollback** of the side effects it introduced, then reports what happened.

### 7. Learn

After a successful run, the DAG, any new skills, and the episode details are persisted to the memory store and the DAG library. Skills move through a **candidate → validated → trusted** lifecycle managed by a lifecycle store with per-skill success/failure counts and a daily learn governor. Only trusted skills are injected into future plan prompts. The next similar goal can recall, generalize, and adapt the saved workflow, reducing tokens and model calls.

An idle **learn cycle** can also run over the skill library to consolidate, retire, and prune skills on a schedule.

---

## Installation and Setup

### Prerequisites

- **Python 3.12+**
- **Ubuntu 22.04** (or compatible Linux)
- An **NVIDIA GPU** is recommended (the repo targets NVIDIA-accelerated inference)
- A **Baseten API key** for the Muse Spark Open agentic model (and Muse Image / Muse Voice Transcribe if you use those features)
- **Ollama** running locally for the Llama 3.2 front-end chat model
- A **Modal** account for remote sandbox and Clef 9B decision-model inference (if you use Modal; Docker and subprocess backends work without it)
- Optional credentials for the integrations you want: Fish Audio (TTS), Gmail, Slack, YouTube, Tavily/SearXNG, Playwright MCP, etc.

### Quickstart

```sh
# Clone the repo and run the setup script.
# It writes a .env template to $AIDON_HOME/.env — fill in your
# Baseten endpoint, API key, and model name (plus any other
# provider keys you plan to use).
./setup.sh

# Start the WebUI at http://127.0.0.1:8765/
./launch.sh

# Or start a conversational command-line chat
./launch.sh --cli

# Or run a one-shot goal directly
./launch.sh goal "Plan a dinner for two"
```

You can also invoke the entry point directly:

```sh
python -m src.system.main goal "Summarize this week's news on autonomous agents"
```

A single `compose.yaml` provides Docker Compose profiles (`standard`, `development`, `desktop`, `clean-home`) if you prefer to run the whole stack in containers.

### Configuration

All configuration is loaded from environment variables and a `.env` file under the Aidon home directory (`$AIDON_HOME`, default `~/.aidon`). Key settings include:

- Baseten API endpoint, key, and model name for the agentic model
- Ollama endpoint and model for front-end chat
- Modal endpoint for remote sandbox and Clef 9B inference
- Memory backend choice (`AIDON_MEMORY_BACKEND`: auto, `sqlite-faiss`, `qdrant`, `sqlite`)
- Execution backend (Modal, Docker, subprocess, SSH)
- Approval timeout, budget caps, and other governor limits
- Provider keys for optional integrations (Fish Audio, Gmail, Slack, YouTube, search, etc.)

Keys stay in your local Aidon configuration; they are not stored in the repository.

---

## Usage

### Ways to talk to Aidon

| Surface | How |
|---|---|
| **WebUI** | Open `http://127.0.0.1:8765/` after `./launch.sh`. Chat, review plans and DAGs, approve/reject actions, browse runs, edit settings. |
| **Command line** | `./launch.sh --cli` for an interactive chat, or `./launch.sh goal "..."` for a one-shot goal. |
| **WhatsApp** | Connect via the messaging interface; approve by replying `approve` or `reject`. |
| **Slack** | Connect via the Slack interface; same approve/reject replies. |
| **v1 REST API** | Programmatic access to runs, goals, and settings. |
| **MCP (Model Context Protocol)** | Aidon can act as an MCP server or client for tool discovery and dispatch. |

### Giving Aidon a goal

1. **State the goal in plain language** in any of the surfaces above. Example: *"Research the top 5 open-source LLMs under 8B parameters, write a comparison table, and save it as a PDF."*
2. **Aidon chooses a mode.** Plan mode is the default. If you are in Ask mode it will interview you to fill gaps in the spec.
3. **Watch the pipeline progress.** Research findings, the proposed DAG, sandbox results, and the approval card appear as the run advances. A trace of model calls, token counts, and elapsed time is recorded for the run.
4. **Approve or reject** the live-action card. The approval card lists exactly what will run and what it touches.
5. **Receive the result.** Aidon delivers a summary with deliverables, verification evidence, and any rollback notes. The DAG and learned skills are saved.

### Spec sheets

In Ask mode (or when you want to skip the interview), you can attach a pre-written spec sheet. The spec is a structured Markdown document with fields for goal, constraints, deliverables, acceptance criteria, and budget. Aidon parses it, verifies completeness, and uses it as the planning input.

### Triggers and scheduler

Aidon includes a scheduler loop and a triggers module that can wake the agent on a schedule or on external events, running goals without manual initiation.

---

## Key Features

- **Natural-language goals with interview.** Give a goal in plain words. In Ask mode, the agent interviews you in chat to produce a verified spec before planning, so non-technical users can drive the agent conversationally.

- **DAG-based planning.** Plans are directed acyclic graphs with explicit dependencies, per-step deliverables, and acceptance criteria. The agent can adapt a saved DAG to a new goal by generalizing and re-instantiating nodes rather than starting from scratch.

- **Sandbox-first execution.** Every step runs in isolation (Modal, Docker, Bubblewrap, subprocess, or SSH to a VM) before any live action. Resource limits (memory, CPU, file size, timeout) are enforced. Only failed steps are repaired, bounded to three attempts.

- **Code-based verification.** Deliverables are checked by programmatic criteria — file checks, text extraction (PDF, Office), numeric ledger validation, content pattern matching — not by model self-report. An optional model verifier adds a second opinion (off by default).

- **Human-in-the-loop approval.** A fail-closed approval gate sits between sandbox and live execution. Approve or reject from the WebUI, WhatsApp, Slack, or CLI. Timeout means "no."

- **Self-growing tool and skill library.** The agent can draft new tools and skills as plugin directories with a manifest and module files. Each new plugin is sandbox-tested, scanned for unsafe patterns (secret leakage, known blocking types), and adopted only on explicit human approval. Skills follow a candidate → validated → trusted lifecycle; only trusted skills enter future plan prompts.

- **Hybrid memory and recall.** Episodic conversations, knowledge-base entries, and experience records are stored with dense embeddings (EmbeddingGemma 2) and optional sparse (SPLADE/FastEmbed) vectors. Retrieval combines dense and sparse ranking (reciprocal rank fusion) over SQLite + FAISS or Qdrant. An entity graph and failure-lessons store add structured context.

- **Research with sourced facts.** Web search and YouTube transcript fetching are built in. Facts enter the plan only when a fetched excerpt contains them, not from model assertion. Research results are cached and can be scoped by allowlist.

- **Crash-resume checkpoints.** The DAG executor records per-node results so that an interrupted run can resume from the last completed node rather than restarting.

- **Governor and budgets.** A file-based governor caps model calls, tokens, and learned skills per conversation per day. Per-run budgets track spending. The governor fails closed: if a cap is hit, the run pauses rather than continuing.

- **Multi-surface interaction.** WebUI, CLI, WhatsApp, Slack, v1 REST API, and MCP server/client — the same conversation and approval flow works across surfaces.

- **Voice input and output.** Muse Voice Transcribe handles speech-to-text so you can speak goals; Fish Audio handles text-to-speech for spoken replies.

- **Image generation and segmentation.** Muse Image 1.0 generates and edits images/diagrams as a tool (approval-gated, credit-aware). SAM (Segment Anything Model) is available for video-editing workflows.

- **One-way social publishing.** Threads and Instagram publishing, plus YouTube upload with metadata and transcript handling.

- **No central service.** Aidon runs on your own machine or server. Local model (Ollama), memory, and sandbox options keep data on that machine. Choosing Modal sends the sandbox workdir to Modal for remote execution; optional integrations (Fish Audio, Gmail, Slack) send only the data each feature requires to their respective providers.

---

## Repository Layout

```
src/
  system/          # Config, model client, CLI entry point (main.py), runtime helpers
  agentic/         # Goal loop, DAG, planning, interview, research, verification,
                   #   adapt/recall, learn cycle, governor, trace, budgets
  capabilities/    # Sandbox, tools, plugins, skills, search, voice, image,
                   #   video, email, GitHub, charts, browser (Playwright MCP), SAM
  interface/       # WebUI, messaging (WhatsApp/Slack), v1 API, MCP server/client,
                   #   approval gate, scheduler, run control, triggers
  memory/          # Memory store (SQLite+FAISS / Qdrant), embeddings, entity
                   #   graph, KB, experience, retention, redaction
  social/          # Threads / Instagram publishing, YouTube search & upload
docker/            # Dockerfile, build rules, desktop demo launcher
compose.yaml       # Docker Compose (standard, development, desktop, clean-home)
```

---

## Status

Aidon is **experimental**. It was built during a 10-day hackathon and is under active development. Not all planned agentic capabilities are implemented yet. See the Roadmap in `docs/ROADMAP.md` for what is built, what is in progress, and what is post-hackathon.