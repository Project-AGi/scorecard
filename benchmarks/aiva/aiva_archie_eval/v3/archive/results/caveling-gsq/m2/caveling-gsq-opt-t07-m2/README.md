# Aidon

Autonomous AI agent for safe, verifiable goal execution.

Give Aidon one goal in plain language — in chat, on WhatsApp or Slack, or on the command line — and it researches, plans, executes in a sandbox, verifies its work, asks for human approval, and learns from the result.

## What is Aidon?

Aidon is an autonomous agent built for the Meta Global AI Developer Hackathon. It exists so people without programming or AI experience can drive an agent by simply talking to it. You express a goal in natural language; Aidon figures out the workflow itself, plans it as a DAG of steps, runs it in an isolated sandbox, verifies the output by code, passes consequential actions through human approval, and persists what it learned so the next similar goal reuses and adapts it.

Aidon is still under active development and is marked experimental. Not all planned capabilities are implemented yet.

## How it works

The goal-execution pipeline, from a user's goal to completion:

1. **Choose a mode.** Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec before planning. An attached spec sheet can also provide the requirements, or Execute mode can run straight through.
2. **Research and recall.** Web search and YouTube, plus hybrid recall over past episodes and knowledge — facts only if a source excerpt contains them.
3. **Plan.** Steps, deliverables, and acceptance criteria are constructed as a directed acyclic graph (DAG), not a loose list, so the agent knows what depends on what and what "done" means for each step.
4. **Sandbox.** Steps execute in an isolated workdir — Modal Sandbox, Docker, subprocess, or a VM over SSH — with resource limits and isolation enforced.
5. **Verify.** Results are verified by code against the deliverables and criteria (evidence, not assertion), with an optional model second opinion, off by default. Failed steps are repaired, at most 3 attempts.
6. **Approve.** One decision card is presented before any live action; it fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack.
7. **Live.** Only approved actions go live; verify again, and roll back on failure.
8. **Learn.** The DAG and new skills are persisted, so the next similar goal reuses and adapts the saved workflow, reducing repeated planning work.

## Installation and setup

Requirements: Python 3.12+, Ubuntu 22.04, NVIDIA acceleration (for local models), and a configured endpoint/key/model in the Aidon home `.env`. Optional backends include Modal, Docker, Bubblewrap, or SSH. Memory backends are SQLite+FAISS or Qdrant.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh
```

Quickstart:

```sh
./launch.sh                 # WebUI at http://127.0.0.1:8765/
./launch.sh --cli           # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run it directly:

```sh
python -m src.system.main goal "..."
```

Configuration lives in the Aidon home (`$AIDON_HOME/.env`), not in the repository. `AIDON_MEMORY_BACKEND` forces a memory backend; automatic selection preserves an existing/configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite.

## Usage

- **WebUI** — `./launch.sh` starts the web interface at `http://127.0.0.1:8765/`.
- **CLI** — `./launch.sh --cli` for conversational chat, or `./launch.sh goal "..."` / `python -m src.system.main goal "..."` to give a goal directly.
- **Messaging** — the same conversation works on WhatsApp or Slack; approvals can be given by replying approve or reject there.
- **Modes** — Plan (default), Ask (guided interview producing a verified spec), Execute (straight through). A spec sheet can be attached as the requirements.

After a goal is given, Aidon runs the pipeline above and presents an approval card before any live action; only approved work goes live.

## Key features

- **Natural-language goals and interview** — goals understood in plain language, with a guided interview (Ask mode) to fill missing details; works in chat, WhatsApp/Slack, or CLI.
- **Tools/skills creation** — drafts, sandbox-tests, and adopts tools and skills that plug into agentic workflows. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts.
- **Human-in-the-loop decisions** — every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Work runs in a sandbox first and is verified by code; nothing unproven goes live. Approval cards fail closed on timeout.
- **DAG workflows** — plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.
- **Research** — web search and YouTube, plus hybrid recall over past episodes and knowledge; facts only when a source excerpt contains them.
- **Verification and repair** — code-based verification of deliverables and criteria, with at most 3 repair attempts per failed step; optional model second opinion (off by default).
- **Memory** — SQLite + FAISS (or Qdrant) with EmbeddingGemma embeddings; optional FastEmbed/SPLADE sparse retrieval.
- **Approval and governance** — file-based governor with fail-closed caps on calls, tokens, and learns; fail-closed approval gate.
- **Persistence and learning** — DAGs and skills are persisted so later goals reuse and adapt them.

## Models and stack

- **Main agentic model:** Muse Spark Open (Baseten API) — goal understanding, interviewing, planning and DAG construction, recall/adaptation, repair, verification.
- **Images (optional):** Muse Image 1.0, approval-gated and credit-aware.
- **Speech-to-text:** Muse Voice Transcribe.
- **Front-end chat:** local Ollama serving Llama 3.2.
- **Decision model:** Clef 9B (Modal) for compact routing and ranking.
- **Embeddings/vector store:** Google EmbeddingGemma 2 via Sentence Transformers + PyTorch; SQLite+FAISS or Qdrant.
- **Speech output:** Fish Audio (TTS).
- **Segmentation (video):** SAM via the Meta Model API.
- **Sandbox/inference hosting:** Modal; local execution via Bubblewrap/Docker; SSH to a VM.

## Layout

Code lives in `src/`, grouped, not flat:

- `src/system/` — config, model client, entry point (`main.py`)
- `src/memory/` — memory stores, embeddings, application records, entity graph, KB, experience, redaction
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way publishing (Threads, Instagram), YouTube search/metadata/transcripts

`src/` has no modules at the top level, only `__init__.py` and the groups.