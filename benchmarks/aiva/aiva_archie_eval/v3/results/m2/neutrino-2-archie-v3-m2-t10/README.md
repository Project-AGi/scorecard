# Aidon

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it one goal in plain language — in chat, on WhatsApp or Slack, or on the command line — and Aidon plans the work, does it in a sandbox, asks you to approve consequential actions, runs only what you approved, and learns from what happened so the next similar goal reuses what worked.

It was built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and remains under active development.

## How it works

Aidon moves from goal to completion through a pipeline of stages:

1. **Choose a mode.** The default is Plan mode. Alternatives are **Ask mode**, a guided interview that turns chat answers into a verified spec, an attached spec sheet, and **Execute mode** for straight-through execution. The same conversation works in chat, on WhatsApp or Slack, or on the command line.
2. **Research and recall.** Aidon performs web search and YouTube work, plus hybrid recall over past episodes and knowledge. Facts are retained only when a source excerpt contains them.
3. **Plan.** Aidon builds steps, deliverables, and acceptance criteria as a directed acyclic graph (DAG) of work, not a loose list — the agent knows what depends on what and what "done" means for each step.
4. **Sandbox.** Execution runs in an isolated environment (Modal Sandbox, Docker, subprocess, or a VM over SSH). Results are verified by code, with an optional model second opinion (off by default). Only failed steps are repaired, at most 3 attempts.
5. **Approve (you).** Every consequential action passes through a one-decision card before it goes live. The approval card fails closed on timeout. Approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.
6. **Live.** Only approved work is executed. It is verified, and on failure it rolls back.
7. **Learn.** Eligible successful workflows are persisted as DAGs. They can be recalled and adapted to similar goals later, saving repeated planning work in tokens and calls. New tools and skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

## Installation and setup

Aidon needs Python 3.12+, and a baseten-served Muse Spark endpoint, key, and model name, which are filled in under the Aidon home's `.env`. Run with:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Or run it directly:

```sh
python -m src.system.main goal "..."
```

`compose.yaml` defines the Docker Compose profiles (standard, development, desktop, and clean-home); `docker/` contains the Dockerfile, build ignore rules, and an opt-in desktop demo launcher.

Key components in the source tree:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite+FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts

## Usage

A user talks to Aidon in one of the available surfaces and provides a goal:

- Chat, WhatsApp, and Slack, or conversational command-line chat (`./launch.sh --cli`).
- A goal passed on the command line: `./launch.sh goal "..."` or `python -m src.system.main goal "..."`.
- Plan mode by default, Ask mode for a guided interview, or an attached spec sheet to supply requirements.

After a goal is given, Aidon runs the pipeline: selects a mode, researches and recalls relevant experience, builds a DAG plan, executes in a sandbox, and pauses at approval gates before any live action. The user reviews and approves (or rejects) on the decision card, or via WhatsApp/Slack replies.

## Key features

- **Natural-language goal execution** — goals are given in plain language, in chat or message form, without programming or AI knowledge required on the user's part.
- **Guided interview** — Ask mode interviews the user and produces a verified spec before planning; a spec sheet can also be attached with the requirements.
- **Plan as DAG** — plans are represented as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria.
- **Sandboxed execution with coded verification** — work runs in an isolated sandbox and is verified by code; only failed steps are repaired, at most 3 attempts; a model second opinion is optional and off by default.
- **Human-in-the-loop approval** — consequential actions pass through a one-decision card that fails closed on timeout; no unproven work goes live, and failures are verified and rolled back.
- **Tool/skill creation** — Aidon drafts, sandbox-tests, scans for unsafe patterns, and only adopted tools and skills (after human approval) are usable in the current run and later goals; skills follow a candidate → validated → trusted lifecycle.
- **Memoized, adapted workflows** — successful workflows are saved as DAGs, recalled and adapted to similar goals, and reduce repeated planning and token costs.
- **Research with sources** — web search and YouTube are used, with facts retained only from source excerpts.
- **Memory stack** — EmbeddingGemma embeddings with SQLite stores and optional FAISS CPU indexes, or Qdrant, with automatic selection, a forced-backend override (`AIDON_MEMORY_BACKEND`), and optional FastEmbed/SPLADE sparse retrieval.
- **Voice and images** — Muse Voice Transcribe supports speech-to-text; optional Muse Image 1.0 can generate or edit images for workflows needing them, with generation approval-gated and credit-aware.

## Models and supporting stack

- **Main agentic model:** Muse Spark Open, from Baseten API — reasoning for goal understanding, interviewing, plan/DAG construction, recall, adaptation, step repair, and result verification. Lightweight phases may use a fast-model tier.
- **Images, optional:** Muse Image 1.0 through the same API key and endpoint; generation is approval-gated and credit-aware.
- **Speech, when voice is on:** Muse Voice Transcribe, speech-to-text only.
- **Front-end chat:** Local Ollama serving Llama 3.2 handles lightweight conversational turns; the model choice is configurable.
- **Decision model:** Clef 9B (deployed) handles compact routing and ranking decisions, including intent routing and workflow selection, via Modal inference.
- **Embedding model/vector store (RAG):** Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch (`sqlite-faiss`, `sqlite`, or `qdrant` backends); optional FastEmbed/SPLADE sparse retrieval.
- **Speech output:** Fish Audio provides text-to-speech.
- **Sandbox hosting:** Modal runs the configured remote sandbox and Clef inference; local execution supports Bubblewrap and Docker, and SSH can target a VM the owner operates.
- **Optional integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API; Playwright MCP for browser automation; Three.js and three-vrm for an optional 3D avatar viewer; FFmpeg and Pillow for video and image processing.

Aidon is not a central hosted service: run the app and WebUI on your own computer or server. If Modal is selected, the configured sandbox workdir is sent to Modal for remote execution; Fish Audio, Gmail, or Slack send the data required for that feature to their providers. Keys remain in local Aidon configuration, outside this repository.

## What is not built yet

Aidon was under active development during the hackathon and is still in progress. Not built (yet): 3D game-asset generation beyond primitives, a dedicated live toolset as a subsystem, a Tier-2 sandbox backend, or deterministic plan validation via a canonical plan format and cross-file validator. The biological simulation layer is an open-research question, not a shipped capability.