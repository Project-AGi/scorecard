# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a self-hosted agent you drive in plain language. You give it one goal — a sentence, like *"Plan a dinner for two"* — and Aidon turns that goal into a workflow, runs the work in a sandbox, checks the results with code, asks you before anything goes live, and remembers what it learned so the next similar goal is cheaper and faster.

It exists because many people want AI to handle complex tasks but do not know how to write effective prompts or how to walk an AI through the necessary steps. Aidon tries to close that gap: you describe the outcome you want, and the agent figures out the workflow, builds any tools it needs, and validates its own work before handing control back to a human.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is marked **experimental**. Components are still being tested as features are added, and not every planned agentic capability is implemented yet. It is licensed under Apache-2.0.

---

## How it works: the goal-execution pipeline

The path from your goal to a finished result runs through the following steps.

1. **Choosing a mode.** Plan mode is the default. Ask mode runs a guided interview that turns your chat answers into a verified spec before any planning happens. You can also hand in an attached spec sheet to supply the requirements directly, or skip straight into Execute mode.
2. **Research and recall.** Aidon gathers context: web search and YouTube search, plus hybrid recall over past episodes and stored knowledge. Facts are only accepted if a source excerpt actually contains them — no model assertion passes as evidence.
3. **Planning.** The goal becomes a directed acyclic graph, not a loose list of steps. Each node carries dependencies, an expected deliverable, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step.
4. **Sandbox execution and verification.** Work runs in an isolated sandbox — Modal Sandbox, Docker, subprocess, or a VM over SSH — and each step is verified by code that reads the deliverables. An optional model can give a second opinion on verification, but this is off by default. If a step fails, only the failed step is repaired, and at most three attempts are made.
5. **Your approval.** Before anything consequential happens live, Aidon presents a single decision card. It fails closed on timeout: no answer means no live action.
6. **Live execution.** Only the work you approved is executed for real, then verified again, with rollback if it fails.
7. **Learning.** The run's DAG and any new skills are persisted. Eligible successful workflows are stored and can be recalled and adapted to a similar goal, and trusted skills become available in plan prompts — so the next time you ask for something close to it, Aidon reuses and adapts what it already knows instead of planning from scratch.

While a run is in flight, a governor enforces file-based caps on model calls, tokens, and learn events for that conversation, and it fails closed as well. Execution is checkpointed per node, so a run can resume from where it stopped rather than starting over, and steps can run in parallel where their dependencies allow it.

---

## Installation and setup

**What you need**

- Python 3.12+
- Ubuntu 22.04 (NVIDIA acceleration is supported for local model work)
- An API endpoint and key for the agentic model
- Docker, if you want to run Aidon in containers

**Getting started**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env

./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from a `.env` file inside the Aidon home directory. The entry point is `src/system/main.py`, so the CLI form works directly too:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

Containers are supported through a `docker/` directory and a single `compose.yaml` with standard, development, desktop, and clean-home profiles. See `docs/INSTALLATION.md` and `docs/CONFIGURATION.md` for prerequisites, environment variables, and the home directory layout.

**Where your data lives.** Aidon has no central Aidon-hosted service; you run the app and WebUI on your own machine or server, and local model, memory, and sandbox options keep their data there. If you choose Modal, the configured sandbox workdir is sent to Modal for remote execution, and integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to their providers. Keys stay in your local Aidon configuration, outside the repository.

---

## Usage

**Ways to talk to Aidon**

- **WebUI** at `http://127.0.0.1:8765/` after `./launch.sh`
- **Command line** with `./launch.sh --cli`, for a conversational session
- **One-shot CLI goal** with `./launch.sh goal "..."` or `python -m src.system.main goal "..."`
- **WhatsApp and Slack**, for the same conversation from a messaging app

**What happens after you give it a goal**

Aidon reads the goal, then works through the pipeline above. In Plan mode you get a plan of steps with deliverables and acceptance criteria. In Ask mode you are interviewed in chat until a verified spec is produced, and that spec is what planning uses. You can supply a spec sheet as an attachment to provide requirements yourself.

**Approving work**

Consequential actions stop at a decision card. You approve it to let the action go live; the card fails closed on timeout. Approvals can also be given by replying `approve` or `reject` in WhatsApp or Slack. Tools and plugins wait for your approval before adoption, and approvals for newly drafted tools go through the same gate.

**Running something else**

Scheduled and triggered runs, a v1 API, and MCP integration are documented in `docs/USAGE.md`, along with budgets, trace output, and research/live-execution behaviour.

---

## Key features

- **Natural language and interview as input.** Goals are expressed in ordinary language; Aidon can interview you to fill in missing details, so people without programming or AI experience can drive an agent conversationally. The same conversation works in the chat UI, on WhatsApp or Slack, or on the command line.
- **Verified specs.** The interview produces a structured specification that is checked before planning, and a spec sheet can be attached directly instead of running the interview.
- **Sandbox-first execution with code verification.** Work runs isolated, is checked by reading deliverables and matching them against acceptance criteria, and only failed steps are repaired — up to three attempts, with an optional model second opinion that is off by default.
- **Human approval for consequential actions.** One decision card before live execution, verification afterwards, rollback on failure, and fail-closed timeouts. Autonomy never outruns your consent.
- **Tool and skill growth.** A tool plugin is a directory containing a manifest and module files. Candidates are tested in the sandbox, scanned for unsafe patterns, and adopted only on human approval; once adopted, their tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills are included in plan prompts.
- **Self-adapting DAG workflows.** Plans are graphs with dependencies, deliverables, and acceptance criteria. Successful runs can be saved to a DAG library, then recalled and adapted to similar goals instead of replayed blindly, which reduces repeated planning work, tokens, and calls. This lets Aidon edit its own workflow by task.
- **Memory and knowledge.** Conversations, episodes, and knowledge are stored and recalled with hybrid retrieval. SQLite+FAISS is preferred, with Qdrant as a fallback (automatic selection prefers an existing configured store, otherwise SQLite+FAISS, then Qdrant, then plain SQLite); `AIDON_MEMORY_BACKEND` forces a choice. Dense embeddings come from Google EmbeddingGemma 2 loaded locally; optional learned sparse retrieval can be enabled, with keyword vectors used otherwise. Retention and pruning, promotion of episodes into long-term memory, and redaction are part of the memory framework.
- **Research as evidence.** A researcher fetches sources with an allowlist and caching, and facts are only credited when a source excerpt contains them. A deeper research path is available for goals that need it.
- **Capability growth and idle improvement.** An idle learn cycle works over the skill library, consolidating and retiring entries under their own daily caps, and a governor caps calls, tokens, and learn events per conversation.
- **Runs you can inspect.** Budget caps, trace output, elapsed timing, and formatted run statistics make a completed run checkable rather than asserted.
- **A broad capability surface.** The capabilities layer covers sandbox and execution, tools and plugins, search, voice, GitHub, email, image generation, charts, Unity, Playwright MCP browser automation, SAM segmentation, and video, with one-way social publishing to Threads and Instagram plus YouTube search, metadata, and transcripts in the social layer. Optional integrations — Tavily or SearXNG for search, YouTube Data API, Gmail API, Slack API, FFmpeg and Pillow for media work — each need their own local configuration or credentials.

---

## Models and services

Meta models do the main agentic work: **Muse Spark Open** (via the Baseten API) handles goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results, with lightweight phases able to use a fast model tier. **Muse Voice Transcribe** provides speech-to-text so you can speak instead of typing, and **Muse Image 1.0** generates or edits images and diagrams as a tool — approval-gated and credit-aware. **SAM** supplies segmentation for video editing through the Meta Model API.

Supporting, non-Meta components:

- **Front-end chat:** local Ollama serving Llama 3.2 handles lightweight conversational turns, using Ollama's native chat API; the model choice is configurable. This keeps the expensive Muse Spark calls focused on agentic planning and tool work.
- **Decision model:** Clef 9B, served on Modal, handles compact routing and ranking decisions such as intent routing and workflow selection. The model ID is configurable.
- **Embeddings and vector store:** Google EmbeddingGemma 2 via Sentence Transformers and PyTorch, with the SQLite/FAISS/Qdrant backends described above. All one interface, many models are abstracted behind a single model client.
- **Speech output:** Fish Audio for text-to-speech.
- **Sandbox and hosting:** Modal for the remote sandbox and Clef inference; Bubblewrap and Docker for local execution; an SSH connection can target a VM you already run.

---

## Project layout

`src/` is grouped, not flat — there are no top-level modules besides `__init__.py`:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — memory stores, embedder, conversations, knowledge base, experience, entity graph, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — Threads and Instagram publishing, plus YouTube search, metadata, and transcripts
- `docker/` and `compose.yaml` — container build and profiles

---

## Guides

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is neither built nor demoed

Aidin is under active development. If you want to know what is real today versus what is planned, `docs/ROADMAP.md` is the place to read before you build on top of it.