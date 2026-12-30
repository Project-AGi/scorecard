# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a single agent you talk to in plain language. You give it one goal — "plan a dinner for two", "produce a report about X" — and it works out the steps, runs them in a sandbox, checks its own work with code, asks you before anything goes live, and remembers what it learned so the next similar goal is cheaper and faster.

It exists because most people who want to use AI for a complex task don't know how to write the prompts or sequence the steps themselves. Aidon's answer is to let the agent build the workflow, using as little time and tokens as it can manage, while keeping a human in the loop for every consequential decision.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It is experimental and still under active development: not every planned agentic capability is implemented yet.

---

## How it works: from a goal to completion

A run moves through a fixed pipeline. Each stage is a separate module in `src/`, and the pipeline is driven by the goal loop (`src/agentic/loop.py`).

1. **Mode selection.** When a goal arrives, Aidon picks a mode. **Plan mode** is the default. **Ask mode** runs a guided interview in chat that turns your answers into a verified specification. You can also attach a spec sheet to supply the requirements directly, or run straight through in **Execute mode**.
2. **Interview and spec (Ask mode only).** The interview runner (`src/agentic/interview.py`) asks questions in conversation — not in form cards — and fills in a `Spec` (`src/agentic/spec.py`) built from a template. The spec is verified and can be rendered as a Markdown sheet you can edit and attach back. An attached sheet can be parsed and loaded instead of interviewing.
3. **Research and recall.** Aidon gathers real sources rather than relying on model assertions: web search and YouTube, plus hybrid recall over past episodes and knowledge in its memory store. A fact counts only if a source excerpt contains it. Research results are returned as a report with sources (`src/agentic/research.py`).
4. **Planning.** The agent produces steps, deliverables, and acceptance criteria as a **directed acyclic graph (DAG)** — not a loose list — so it knows what depends on what and what "done" means for each step (`src/agentic/planning.py`, `src/agentic/dag.py`). If research changes the picture, it replans. Failure lessons from earlier runs are folded into the plan.
5. **Sandbox execution and verification.** The plan runs in a sandbox — Modal Sandbox, Docker, a local subprocess, or a VM over SSH — inside an isolated workdir with resource limits (`src/capabilities/sandbox.py`). Each step's output is verified **by code**: deliverable files are read and checked against the acceptance criteria (`src/agentic/verify.py`). An optional model second opinion is available and is **off by default**. Only failed steps are repaired, at most 3 attempts. The DAG executor checkpoints completed nodes so a crashed run can resume instead of restarting.
6. **Human approval.** Before any live action, one decision card is presented (`src/interface/approval.py`). The gate **fails closed on timeout** — no answer means no live action. In messaging surfaces you can reply `approve` or `reject`.
7. **Live execution.** Only the approved actions run. They are verified again afterwards, and rolled back on failure.
8. **Learning.** The DAG and any new skills are persisted. On a later, similar goal the saved workflow is recalled and adapted rather than replayed blindly, which saves tokens and model calls. An idle learn cycle can also consolidate and retire entries in the skill library (`src/agentic/learn_cycle.py`).

Throughout a run, a **governor** caps model calls, tokens, and learns per conversation and fails closed when a cap is hit (`src/agentic/governor.py`), and a trace records what happened.

---

## Installation and setup

### Prerequisites

- **Python 3.12+**
- **Ubuntu 22.04** (the environment the project targets)
- **Docker** — optional, for local sandboxing and containerised runs
- API credentials for the model endpoints you choose (see Configuration below)

### Setup

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env

./launch.sh                        # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                  # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also skip the launcher and call the entry point directly:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

### Configuration

Configuration is loaded from the environment and a `.env` file under the Aidon home directory (`$AIDON_HOME/.env`) by `src/system/config.py`. Put your own API endpoint, key, and model name there.

- `AIDON_MEMORY_BACKEND` forces a memory backend. Without it, Aidon preserves an existing or configured Qdrant store, otherwise prefers SQLite + FAISS, then falls back to Qdrant, then plain SQLite.
- The chat model, agentic model, decision model, and image model are configurable; the model client layer (`src/system/model_client.py`) supports an HTTP API client, a native chat-API client, and a fake client for testing.
- Optional integrations (web search, YouTube, Gmail, Slack, Fish Audio, Playwright MCP) each need their own credentials when you use them.

### Docker

`compose.yaml` is the single Compose file, with standard, development, desktop, and clean-home profiles. `docker/` holds the Dockerfile, build ignore rules, and an opt-in desktop demo launcher.

---

## Usage

### Ways to talk to Aidon

- **WebUI** — `./launch.sh` serves the interface at `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for a conversational chat, or pass a goal directly to `./launch.sh goal "..."` / `python -m src.system.main goal "..."`.
- **WhatsApp and Slack** — the same conversation works from messaging; approvals can be answered by replying `approve` or `reject`.
- **API and MCP** — a v1 API and an MCP interface live in `src/interface/` for programmatic use.

### What happens after you send a goal

Aidon chooses a mode, and in the default Plan mode it researches and recalls, builds a DAG plan, executes it in the sandbox, verifies the results by code, and then presents a single approval card before anything live. You approve or reject; approved actions execute and are verified and rolled back on failure; the run's DAG and any new skills are stored for the next similar goal.

Ask mode instead interviews you first and produces a verified spec before planning. An attached spec sheet, or Execute mode, can supply requirements and run straight through.

### Voice

With voice on, speech-to-text is handled by Muse Voice Transcribe, so you can speak your goal instead of typing. Fish Audio provides spoken output.

---

## Key features

- **Natural language and interview as input.** Goals are expressed in plain language; Ask mode interviews you to fill in gaps, producing a verified spec before planning. No programming or prompt-writing experience is required.
- **Self-built tools and skills.** Aidon can draft a tool, test it in the sandbox, scan it for unsafe patterns, and adopt it after human approval. A plugin is a directory with a manifest and module files; once adopted its tools work immediately in the current run and in every later goal. Skills move through a `candidate → validated → trusted` lifecycle, and only trusted skills enter plan prompts.
- **Human-in-the-loop decisions.** Every consequential action passes through a review and approval card, which fails closed on timeout. Nothing unproven goes live: work runs in a sandbox first, verification is done by code, and only failed steps are repaired (at most 3 attempts).
- **DAG workflows that get reused.** Plans are DAGs with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved to a file-based DAG library and can be recalled and adapted to similar goals, reducing repeated planning work.
- **Evidence-based research.** Web search and YouTube sources are fetched and cited; recalled facts require a matching source excerpt.
- **Code-based verification.** Deliverables are read and checked against criteria — including text extraction from PDF, office, and binary files — rather than trusting the model's word.
- **Pluggable sandboxes.** Modal remote sandbox, Docker, local subprocess with bubblewrap, or an SSH-connected VM you already operate.
- **Memory.** SQLite + FAISS or Qdrant vector stores with EmbeddingGemma embeddings, hybrid dense/sparse retrieval, retention and pruning, episodic-to-long-term promotion, and conversation context.
- **Budgets and governance.** Per-conversation caps on model calls, tokens, and learns, enforced fail-closed.
- **Media and integrations.** Image generation, charts, documents, video processing, segmentation for video editing, GitHub, Gmail, RSS, webcam, browser automation via Playwright MCP, and one-way social publishing.

---

## Where things live in the code

Code is grouped under `src/`:

- `src/system/` — configuration, model client, and `main.py`, the entry point
- `src/memory/` — memory stores, embeddings, records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing and YouTube search, metadata, and transcripts

---

## Models and services

- **Agentic reasoning:** Muse Spark Open via the Baseten API — goal understanding, interviewing, plan and DAG construction, recall and adaptation, repair, and verification. Lightweight phases can use a fast model tier.
- **Front-end chat:** Llama 3.2 served by local Ollama, keeping expensive agentic calls focused on planning and tool work.
- **Decision routing:** Clef 9B via Modal for compact routing and ranking, including intent routing and workflow selection.
- **Images:** Muse Image 1.0, used as a tool when a workflow requires one, approval-gated and credit-aware.
- **Speech:** Muse Voice Transcribe for speech-to-text; Fish Audio for text-to-speech.
- **Segmentation:** SAM for video editing.
- **Embeddings:** Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch.
- **Hosting:** Modal for remote sandbox and decision inference; Docker and bubblewrap for local sandboxing; SSH for a VM you run.

## Data and privacy

There is no central Aidon-hosted service: you run the app and WebUI on your own machine or server, and local model, memory, and sandbox options keep their data there. If you choose Modal, the configured sandbox workdir is sent to Modal; integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to those providers. API keys stay in your local Aidon configuration, outside this repository.

---

## Further reading

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, core loop, spec sheets, plugins, triggers, budgets, API, MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, security boundaries
- `docs/ROADMAP.md` — what is built, what is not, and what is post-hackathon