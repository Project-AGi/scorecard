# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an autonomous AI agent built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). You give it one goal in plain language — in chat, on WhatsApp or Slack, or on the command line — and it plans the workflow, builds the capabilities it needs, verifies its work in a sandbox, asks you to approve before anything goes live, and learns from the result so the next similar goal reuses and adapts what it did before. It is designed for people without programming or AI experience: you do not need to know how to write effective prompts or guide an AI through the steps.

## How it works

Aidon runs a goal-execution pipeline from a single natural-language goal to a completed, verified outcome:

1. **Choose a mode.** Plan mode is the default. You can also choose Ask mode for a guided interview that turns chat answers into a verified spec before planning, attach a spec sheet to provide requirements directly, or run straight through in Execute mode.
2. **Research and recall.** Aidon performs web search and YouTube research, plus hybrid recall over past episodes and knowledge — facts come only from a source excerpt containing them.
3. **Plan.** Aidon constructs steps, deliverables, and acceptance criteria as a directed acyclic graph (DAG) of steps with dependencies, not a loose list — so the agent knows what depends on what and what "done" means for each step.
4. **Sandbox.** The plan executes in an isolated workdir — Modal Sandbox, Docker, subprocess, or a VM over SSH — verified by code (with an optional model second opinion, off by default). Only failed steps are repaired, at most 3 attempts.
5. **Approve (you).** Every consequential action passes through one decision card before it goes live. The approval card fails closed on timeout, and approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.
6. **Live.** Only the approved work executes live, is re-verified, and rolls back on failure.
7. **Learn.** Successful workflows are saved as DAGs and new skills enter the lifecycle (candidate → validated → trusted); trusted skills are reused in later plan prompts, and saved workflows are recalled and adapted to similar goals to reduce repeated planning work.

## Installation and setup

Aidon requires Python 3.12+, Ubuntu 22.04, NVIDIA-accelerated hardware, and a sandbox/runtime stack (Modal Sandbox or Docker). Memory can use SQLite + FAISS or Qdrant. Supporting integrations (Tavily or SearXNG for web search, YouTube Data API, Gmail API, Slack API, Playwright MCP, FFmpeg, Pillow, Three.js/three-vrm) require their own configuration or credentials when used.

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

The app and WebUI run on your own computer or server. Local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers. Keys remain in your local Aidon configuration, outside this repository.

## Usage

- **Chat** — talk to Aidon through the WebUI or the command-line chat.
- **Messaging** — the same conversation works on WhatsApp or Slack, including approve/reject replies on the approval card.
- **Command line** — `./launch.sh goal "..."` or `python -m src.system.main goal "..."`.
- **Modes** — Plan (default), Ask (guided interview that produces a verified spec), Execute (straight through).
- **Spec sheet** — attach a spec sheet to provide requirements directly, or let Ask mode interview you into one.

## Key features

- **Natural-language goals and interviewing** — goals are understood in plain language; Ask mode interviews the user to fill in missing details and produces a verified spec.
- **DAG-based planning** — plans are represented as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria.
- **Sandbox execution and verification** — work runs in an isolated workdir (Modal Sandbox, Docker, subprocess, or VM over SSH), is verified by code, and only failed steps are repaired (at most 3 attempts), with an optional model second opinion off by default.
- **Human-in-the-loop approval** — one decision card before any live action, fail-closed on timeout, with approvals possible via WhatsApp or Slack replies.
- **Tool and skill creation** — Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche ones tailored to a user's task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Memory and recall** — SQLite + FAISS (preferred) or Qdrant stores memory points and metadata; optional FastEmbed/SPLADE adds learned sparse retrieval. Past episodes and knowledge are recalled and applied to similar goals.
- **Workflow learning** — eligible successful workflows are saved as DAGs and recalled and adapted to similar goals, reducing repeated planning work.
- **Models and providers** — Muse Spark Open (Baseten API) is the reasoning engine for goal understanding, interviewing, plan and DAG construction, recall/adaptation, step repair, and result verification, with lightweight phases able to use a fast tier; Muse Image 1.0 generates and edits images/diagrams (approval-gated and credit-aware); Muse Voice Transcribe provides speech-to-text; Llama 3.2 via local Ollama handles the front-end chat; Clef 9B (Modal) handles compact routing/ranking decisions; EmbeddingGemma 2 (Sentence Transformers + PyTorch) embeds text and images; Fish Audio provides text-to-speech; SAM supports video-editing segmentation.

## Repository guide

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant stores, embeddings, application records, entity graph, KB, experience, redaction
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing (Threads and Instagram), plus YouTube search, metadata, and transcripts
- `docker/` — Dockerfile, build-ignore rules, and the opt-in desktop demo launcher
- `compose.yaml` — the single Docker Compose file, with standard, development, desktop, and clean-home profiles

Guides: features, installation, configuration, usage, security notes, architecture, and roadmap are in `docs/`.

## Roadmap

Aidon is still under active development. Not all planned agentic capabilities are implemented yet. Some post-hackathon ideas include a dedicated live toolset, stronger sandbox backends, deterministic plan validation, and procedural 3D game-asset generation.

---

This README is a guide to the pinned snapshot of Aidon at commit `5ecbbdec` (2026-11-04). It does not claim features beyond what the snapshot documents.