# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a single-agent system you talk to in plain language. You give it one goal — "plan a dinner for two", "research X and write it up" — and Aidon works out the steps itself, runs them in a sandbox, checks its own work with code, asks you to approve anything that goes live, and remembers what it did so the next similar goal is cheaper and faster.

It exists because most people who want AI to do complex things don't know how to write the prompts or sequence the steps. Aidon moves that work onto the agent: you state the goal, the agent plans, builds the capabilities it needs, and validates its results — while keeping a human in the loop for every consequential decision.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It is **experimental**: components are still being tested as features are added, and not all planned agentic capabilities are implemented yet.

---

## How it works: the goal-execution pipeline

A run is a single pipeline. Every stage below is part of the flow from your goal to completion.

**1. Mode selection.** Aidon picks how to handle your input. **Plan mode** is the default. **Ask mode** runs a guided interview that turns your chat answers into a verified spec before any planning happens. You can also attach a spec sheet to supply the requirements directly, or run straight through in **Execute mode**.

**2. Interview and spec (when needed).** In Ask mode, an interview runner asks follow-up questions in chat — not in forms or cards — and fills in a structured specification. The spec is a data model with placeholders that can be *verified* before it is used, and it can be rendered as a Markdown spec sheet. An attached spec sheet is parsed and loaded instead of re-asking, and answers from a previous related conversation can pre-fill it.

**3. Research and recall.** Before planning, Aidon gathers context from two directions:

- *External research* — web search and YouTube. A researcher fetches sources and produces a research report of `Source` and claim records. Facts are only accepted when a source excerpt actually contains them, rather than being asserted by the model.
- *Internal recall* — hybrid retrieval over past episodes and stored knowledge. Memory is embedded with a local embedding model and searched across a vector store, with optional learned sparse retrieval; keyword vectors are used when sparse retrieval is not enabled.

**4. Planning as a DAG.** The agent builds a plan as a **directed acyclic graph**, not a loose list. Each node carries its arguments, a deliverable, its dependencies, and acceptance criteria, so the system knows what depends on what and what "done" means for each step. The DAG can be validated, topologically ordered, converted into plan steps, and edited (add, remove, modify, reorder). Research can trigger a re-plan, and past failure lessons are folded into the plan prompt.

**5. Sandbox execution and verification.** Steps run in an isolated workdir through a sandbox — Modal Sandbox, Docker, a local subprocess, or a VM over SSH — with resource limits applied. The sandbox reports a result object with an `ok()` check.

Verification is done **by code**, not by assertion: deliverables are read back from the workdir, and criteria are checked against real content (including text extracted from PDFs and office documents, ledger totals, currency amounts, and requested items). An optional model second opinion exists but is **off by default**.

**6. Repair.** Only failed steps are repaired, and repair attempts are capped (at most 3 attempts). The DAG executor writes checkpoints as it goes, so a run can resume from partial results, and independent steps can be executed in parallel.

**7. Human approval.** Before anything goes live, a single decision card is presented to you through the approval gate. The gate **fails closed on timeout** — no answer means no live action. You can also approve or reject by replying `approve` or `reject` on WhatsApp or Slack.

**8. Live execution.** Only the approved actions run. The result is verified again, and if it fails, the run rolls back.

**9. Learning.** The completed DAG and any new skills are persisted. On the next similar goal, a saved workflow is recalled and **adapted** to the new goal — generalized and re-instantiated rather than replayed blindly — which saves tokens and model calls. An idle learn cycle can also consolidate and improve the skill library between runs, subject to daily caps.

Throughout the run, a **governor** enforces file-based caps on model calls, tokens, and learn operations, and fails closed when a cap is exceeded. Budgets, a trace, and run control sit alongside the loop so a run can be inspected and managed.

---

## Installation and setup

Aidon targets **Python 3.12+** on **Ubuntu 22.04**, with NVIDIA acceleration supported. Docker is supported, and a `compose.yaml` provides standard, development, desktop, and clean-home profiles.

There is **no central Aidon-hosted service** — you run the app and WebUI on your own computer or server. Keys stay in your local Aidon configuration, outside the repository.

```sh
# 1. Set up the project
./setup.sh

# 2. Fill in your own endpoint, key, and model name in $AIDON_HOME/.env

# 3. Start it
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from a `.env` file in the Aidon home directory. The config object exposes the working directory, library directory, and ingest path, and creates the home directory if it is missing.

**Models you need to configure.** The main agentic model is **Muse Spark Open**, served from the Baseten API; it handles goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down. Optional Meta models include **Muse Image 1.0** (image and diagram generation, approval-gated and credit-aware), **Muse Voice Transcribe** (speech-to-text), and **SAM** (segmentation for video editing). **Llama 3.2**, served through local Ollama, handles the front-end chat experience, and **Clef 9B** handles compact routing and ranking decisions such as intent routing and workflow selection.

**Memory backends.** Embeddings are produced locally with Google EmbeddingGemma 2 via Sentence Transformers and PyTorch. Points and metadata are stored in SQLite, with optional FAISS CPU indexes for dense vectors, or in Qdrant. Automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite. Set `AIDON_MEMORY_BACKEND` to force a backend.

**Optional integrations** require their own local configuration or credentials when used: Tavily or SearXNG for web search, the YouTube Data API, Gmail API, and Slack API, Playwright MCP for browser automation, Fish Audio for text-to-speech, and FFmpeg and Pillow for video and image processing.

---

## Usage

You can talk to Aidon in four ways, and the same conversation works across all of them:

- **WebUI** — start it with `./launch.sh` and open `http://127.0.0.1:8765/`.
- **Command line** — `./launch.sh --cli` for conversational chat, or a one-shot goal:

```sh
./launch.sh goal "Plan a dinner for two"
# equivalent:
python -m src.system.main goal "Plan a dinner for two"
```

- **WhatsApp** and **Slack** — send your goal as a message. Approvals can be given by replying `approve` or `reject`.
- **Voice** — with voice enabled, speech-to-text lets you speak your goal instead of typing it; text-to-speech provides spoken output.

**What happens after you send a goal.** Aidon selects a mode (Plan by default, Ask for an interview, or Execute to run straight through). If it needs details, it interviews you in chat and produces a verified spec. It then researches and recalls relevant context, builds a DAG plan, executes it in the sandbox, verifies the deliverables by code, and repairs only the failed steps. When a live action is required, you receive one approval card — it fails closed if you don't answer. Approved actions run, are verified, and roll back on failure. Finally, the DAG and any new skills are saved for reuse.

You can also attach a spec sheet to supply requirements up front, and the WebUI includes a DAG editor backed by a file-based DAG library.

---

## Key features

**Natural language and interview as input.** Goals are expressed in plain language, and a guided interview fills in missing details, so people without programming or AI experience can drive an autonomous agent by talking to it. The resulting spec is verified before planning begins.

**Self-built tools and skills.** Aidon can draft a tool, test it in the sandbox, and adopt it. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval — after which its tools are usable immediately in the current run and in every later goal. Skills follow a **candidate → validated → trusted** lifecycle, and only trusted skills enter plan prompts.

**Human in the loop.** Every consequential action passes through human review and approval before it goes live. The approval card fails closed on timeout, approvals can be given by replying `approve` or `reject` on WhatsApp or Slack, and nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired, at most 3 attempts.

**DAG workflows that get reused.** Plans are DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

**Other capabilities in the codebase.** Web search and YouTube research, GitHub and Gmail tools, image generation and editing, charts, documents and office output, video processing, segmentation, webcam and computer use, browser automation via Playwright MCP, one-way social publishing to Threads and Instagram, scheduled triggers, a v1 API, and MCP server/client support.

---

## Where things live in the code

Code lives in `src/`, grouped rather than flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point
- `src/memory/` — SQLite + FAISS and Qdrant stores, embeddings, records, entity graph, knowledge base, experience, redaction
- `src/agentic/` — the goal loop, DAG, adaptation, interview, validation, budgets, trace, research
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video
- `src/social/` — one-way social publishing and YouTube search, metadata, and transcripts
- `docker/` and `compose.yaml` — container build and launch profiles

---

## Further reading

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams
- `docs/INSTALLATION.md` — prerequisites, setup, and launch
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP
- `docs/SECURITY.md` — trust boundaries and safe operation
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon