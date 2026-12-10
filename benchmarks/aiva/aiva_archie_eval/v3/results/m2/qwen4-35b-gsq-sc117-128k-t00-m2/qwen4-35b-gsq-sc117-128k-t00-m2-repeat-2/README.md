# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a single-agent system you talk to in plain language. You give it one goal — "plan a dinner for two", "build me a chart of these numbers", "edit this video" — and Aidon works out the steps itself, runs them in an isolated sandbox, checks its own work with code, asks you to approve anything that goes live, and remembers what it did so the next similar goal is cheaper and faster.

It exists because most people who want AI to do complex things don't know how to write the prompts or sequence the steps. Aidon takes that burden off the user: you state the outcome, and the agent plans, builds the capabilities it needs, and validates its results.

Aidon was built from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still experimental — not every planned agentic capability is implemented yet.

There is no central Aidon-hosted service. You run the app and its WebUI on your own computer or server; local model, memory, and sandbox options keep their data on that machine.

---

## How it works: from goal to completion

A run moves through seven stages. Each stage is a real part of the codebase, and each one either produces something checkable or hands control back to you.

### 1. Choose a mode

Aidon accepts a goal from chat, WhatsApp, Slack, or the command line, and then picks how to handle it:

- **Plan mode** is the default. The goal goes straight into planning.
- **Ask mode** runs a guided interview in the conversation. Aidon asks follow-up questions, fills in missing details, and turns your answers into a verified specification before it plans anything.
- An **attached spec sheet** can supply the requirements directly, and **Execute mode** runs straight through without an interview.

The interview and the spec are separate pieces: the interview collects answers in chat, and the spec is a structured object that can be verified, rendered as a Markdown sheet, saved, and reloaded from an attachment.

### 2. Research and recall

Before planning, Aidon gathers context from two directions:

- **External research** — web search and YouTube. Research results are treated as *sources*, not assertions: a fact is only carried forward if a source excerpt actually contains it.
- **Internal recall** — hybrid retrieval over past episodes and stored knowledge, using dense embeddings plus keyword/sparse matching. Recalled material is used as context for planning, and past failure lessons can be folded into the plan.

### 3. Plan as a DAG

The plan is not a loose list of steps. It is a directed acyclic graph of nodes, where each step carries its arguments, its deliverable, its acceptance criteria, and its dependencies. The graph can be validated, topologically ordered, converted into executable plan steps, and edited node by node.

Planning is also adaptive: if research changes the picture, the plan can be re-planned; if a saved workflow from a previous run is close enough to the current goal, it can be recalled and adapted rather than rebuilt from scratch.

### 4. Run in a sandbox and verify

Execution happens in an isolated workdir, not directly on your machine. The sandbox supports Modal Sandbox, Docker, Bubblewrap, a plain subprocess, or a VM reached over SSH, with limits on time, memory, processes, file size, and CPU, and network access controlled explicitly.

The tools the loop calls directly are sandbox tools, confined to the run's workdir. After execution, verification is done **by code**: deliverables are read back from disk (including text extracted from PDFs, office documents, and binary files), and each acceptance criterion is checked against the actual artifacts — including checks for currency totals against a budget, requested items, and exact requested content. An optional model-based second opinion exists but is off by default.

Only the steps that failed are repaired, and repair is capped at a small number of attempts.

### 5. Approve (you decide)

Before anything consequential goes live, Aidon presents a single decision card and waits. The approval gate fails closed on timeout — no answer means no live action. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

### 6. Go live

Only the actions you approved are executed. The live phase verifies its results and rolls back on failure, so a failed step doesn't silently leave the system in a half-done state.

### 7. Learn

After a run, Aidon persists what it learned: the DAG of the workflow, new or improved skills, and lessons from failures. The next similar goal can reuse and adapt that stored workflow instead of re-planning, which saves tokens and model calls.

Throughout a run, budgets and a governor cap the number of model calls, tokens, and learn operations, and the run is traced so you can see what happened.

---

## Installation and setup

**What you need**

- Python 3.12+ (the project is developed against Ubuntu 22.04, with NVIDIA acceleration supported).
- Your own model endpoint and API key. The main agentic model is Muse Spark Open, served through the Baseten API; a local Ollama serving Llama 3.2 handles lightweight conversational turns.
- Docker, if you want the Docker sandbox backend. Modal is used for the remote sandbox and for the decision-model inference endpoint.
- Optional, each requiring its own credentials or local configuration: Tavily or SearXNG (web search), YouTube Data API, Gmail API, Slack API, Fish Audio (text-to-speech), Playwright MCP (browser automation), FFmpeg and Pillow (video and image processing).

**Quickstart**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

**Configuration**

Configuration is loaded from the environment and from a `.env` file inside your Aidon home directory (`$AIDON_HOME`). Keys stay in your local configuration, outside this repository. The memory backend is chosen automatically — an existing or configured Qdrant store is preserved, otherwise SQLite + FAISS is preferred, falling back to Qdrant and then plain SQLite — and you can force a backend with `AIDON_MEMORY_BACKEND`.

**Docker**

`docker/` contains the Dockerfile and an opt-in desktop demo launcher, and `compose.yaml` is the single Docker Compose file, with standard, development, desktop, and clean-home profiles.

---

## Usage

**Give Aidon a goal in any of these ways:**

```sh
./launch.sh                       # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
python -m src.system.main goal "Plan a dinner for two"
```

You can also reach the same agent from WhatsApp or Slack, or through the v1 API and MCP surfaces.

**What happens after you send a goal:**

1. Aidon selects a mode (Plan by default; Ask for a guided interview; Execute to run straight through).
2. In Ask mode, it interviews you in the conversation and produces a verified spec. You can instead attach a spec sheet with the requirements already filled in.
3. It researches and recalls relevant context, then builds a DAG plan with steps, deliverables, and acceptance criteria.
4. It executes in the sandbox and verifies the results by code, repairing only failed steps.
5. It shows you one approval card before any live action. Reply to approve, or reply `approve` / `reject` on WhatsApp or Slack.
6. It executes only what you approved, verifies, and rolls back on failure.
7. It saves the workflow and any new skills for the next similar goal.

**Voice.** With voice enabled, you can speak to Aidon instead of typing: speech-to-text is handled by Muse Voice Transcribe, and spoken replies use Fish Audio text-to-speech.

**Images.** If a workflow needs an image, Muse Image 1.0 can generate or edit one as a tool — gated by approval and aware of credits.

---

## Key features

- **Natural language and interview as input.** You describe the goal in plain language; Aidon can interview you to fill in gaps, so no programming or prompt-engineering experience is required. The same conversation works in chat, WhatsApp, Slack, or the CLI.
- **Self-built tools and skills.** Aidon can draft a tool, test it in the sandbox, scan it for unsafe patterns, and adopt it after human approval. A plugin is a directory with a manifest and module files; once adopted, its tools are usable immediately in the current run and in every later goal. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills are offered to plan prompts.
- **Human in the loop.** Every consequential action passes through human review before it goes live. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts). The approval card fails closed on timeout.
- **DAG workflows that get reused.** Plans are DAGs with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work.
- **Verifiable execution.** Verification reads real artifacts back from disk and checks each acceptance criterion, rather than trusting the model's claim that it succeeded.
- **Pluggable memory.** SQLite + FAISS or Qdrant backends, dense embeddings via EmbeddingGemma 2, optional learned sparse retrieval, retention and pruning, redaction, and an entity graph.
- **Cost and autonomy controls.** Budgets and a file-based governor cap calls, tokens, and learns, and fail closed.

---

## Models and services

| Role | Model / service |
|---|---|
| Main agentic reasoning | Muse Spark Open (Baseten API) |
| Front-end chat | Llama 3.2 via local Ollama |
| Decision routing | Clef 9B (Modal-hosted endpoint) |
| Images (optional) | Muse Image 1.0 |
| Speech-to-text | Muse Voice Transcribe |
| Segmentation (video editing) | SAM |
| Text-to-speech | Fish Audio |
| Embeddings | EmbeddingGemma 2 (local, Sentence Transformers) |

---

## Where the code lives

Code is grouped under `src/`:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — memory stores, embeddings, records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing (Threads, Instagram) plus YouTube search, metadata, and transcripts

---

## Further reading

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon