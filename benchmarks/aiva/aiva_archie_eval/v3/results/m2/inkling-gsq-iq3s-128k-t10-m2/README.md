# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an autonomous agent you talk to in plain language — in chat, on WhatsApp or Slack, or on the command line — and give it one goal. It figures out the workflow itself: it researches, plans the work as a DAG (directed acyclic graph) of steps, executes in a sandbox, verifies the result by code, asks you to approve before anything goes live, and learns from the run so the next similar goal reuses and adapts the workflow.

It exists because many people want to use AI to accomplish complex tasks but don't know how to write effective prompts or guide an AI through the necessary steps. Aidon bridges that gap: the user expresses a goal in natural language, and the agent plans, builds the capabilities it needs, and validates its work.

## How it works

The goal-execution pipeline, from the user's goal to completion:

1. **Choose a mode.** Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec before planning; an attached spec sheet can also supply the requirements; or run straight through in Execute mode.
2. **Research and recall.** Web search and YouTube, plus hybrid recall over past episodes and knowledge — facts are used only if a source excerpt contains them.
3. **Plan.** Steps, deliverables, and acceptance criteria are constructed as a DAG, not a loose list, so the agent knows what depends on what and what "done" means for each step.
4. **Sandbox.** Execute in Modal Sandbox, Docker, subprocess, or on a VM over SSH. Work runs in the sandbox first, is verified by code (with an optional model second opinion, off by default), and only failed steps are repaired — at most 3 attempts.
5. **Approve (you).** One decision card before any live action; the approval card fails closed on timeout. Approvals can also be given by replying "approve" or "reject" on WhatsApp or Slack.
6. **Live.** Execute only what was approved, verify, and roll back on failure.
7. **Learn.** Persist the DAG and new skills, so the next similar goal reuses and adapts the workflow — reducing repeated planning work over time.

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Nothing unproven goes live.

## Installation and setup

Aidon requires Python 3.12+ and Ubuntu 22.04 (per the project badges). The quickstart:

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

Configuration lives in the Aidon home (`$AIDON_HOME`), with keys and endpoints kept in a local `.env` outside the repository. The project is experimental and under active development; not all planned agentic capabilities are implemented yet.

## Usage

Give Aidon a goal in plain language, in chat, on WhatsApp or Slack, or on the command line. The ways to talk to it:

- **WebUI** — `./launch.sh` opens the web interface at `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for conversational chat, or `./launch.sh goal "..."` (or `python -m src.system.main goal "..."`) to run a goal directly.
- **WhatsApp / Slack** — the same conversation works there; approvals can also be given by replying "approve" or "reject".

After you give a goal, Aidon chooses a mode (Plan by default, Ask for a guided interview, or Execute), researches and recalls, plans the DAG, executes in the sandbox, verifies, and presents an approval card before anything goes live.

## Key features

- **Human natural language and interview as source input** — understands goals in plain language and can interview the user to fill in missing details, so people without programming or AI experience can drive the agent by talking to it.
- **Grows its own capabilities** — drafts, sandbox-tests, and adopts tools and skills that plug into agentic workflows, including niche ones tailored to a user's task. A tool plugin is a directory with a manifest and module files: tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Human in the loop for decisions** — every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the approval card fails closed on timeout.
- **DAG graph generation of workflows** — plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.
- **Research with sources** — web search and YouTube, plus hybrid recall over past episodes and knowledge; facts are used only if a source excerpt contains them.
- **Memory** — SQLite + FAISS (preferred) or Qdrant vector stores with EmbeddingGemma 2 embeddings, with plain SQLite as a fallback; keyword vectors are used when optional FastEmbed/SPLADE is not enabled.
- **Sandbox execution** — Modal Sandbox, Docker, subprocess, or a VM over SSH, with Bubblewrap and Docker for local execution.
- **Optional image and speech** — Muse Image 1.0 generates and edits images and diagrams (generation approval-gated and credit-aware); Muse Voice Transcribe provides speech-to-text; Fish Audio provides text-to-speech.
- **Social publishing** — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts.

## Models and supporting stack

- **Main agentic model:** Muse Spark Open (from Baseten API) — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Front-end chat:** local Ollama serving Llama 3.2 for lightweight conversational turns.
- **Decision model:** Clef 9B (Modal-served) for compact routing and ranking decisions.
- **Embeddings:** Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch.
- **Speech:** Muse Voice Transcribe (speech-to-text); Fish Audio (text-to-speech).
- **Segmentation:** SAM, via the Meta Model API Responses API, for video editing.
- **Supporting services:** Modal (sandbox and Clef inference hosting), Tavily or SearXNG (web search), YouTube Data API, Gmail API, Slack API, Playwright MCP (browser automation), FFmpeg and Pillow (video/image processing), Three.js and three-vrm (optional 3D avatar viewer).

Aidon has no central Aidon-hosted service: run the app and WebUI on your own computer or server. Local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers.

## Layout

Code lives in `src/`, grouped, not flat:

- `src/system/` — config, model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, KB, experience, redaction
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts
- `docker/` — Dockerfile, build ignore rules, and the opt-in desktop demo launcher
- `compose.yaml` — the single Docker Compose file, with standard, development, desktop, and clean-home profiles

Run it with `python -m src.system.main goal "..."`, or `./launch.sh goal "..."`. `src/` itself has no modules at the top level, only `__init__.py` and the groups.

## Documentation

The repository ships guides in `docs/`: Features, Installation, Configuration, Usage, Security notes, Architecture, and Roadmap.