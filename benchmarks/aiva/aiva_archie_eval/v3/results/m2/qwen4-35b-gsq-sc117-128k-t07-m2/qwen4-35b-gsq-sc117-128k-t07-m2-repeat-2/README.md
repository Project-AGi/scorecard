# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a single-agent system you talk to in plain language. You give it one goal — "plan a dinner for two", "produce a report on X" — and Aidon works out the steps itself, runs them in a sandbox, checks its own work with code, asks you to approve anything consequential, and then does it. It remembers what it learned so the next similar goal is cheaper and faster.

It exists because most people who want to use AI for complex tasks don't know how to write effective prompts or how to walk an AI through the necessary steps. Aidon's answer is to let the AI figure out the workflow for its user's goal, while using as little time and tokens as possible. The user supplies intent; the agent supplies the plan, the tooling, and the verification.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is explicitly experimental: not all planned agentic capabilities are implemented yet.

---

## How it works: the goal-execution pipeline

A run is a single pipeline. Every stage below is part of the normal flow.

**1. Mode selection.** When a goal arrives, Aidon picks a mode. **Plan mode** is the default. **Ask mode** runs a guided interview that turns your chat answers into a verified spec before any planning happens. You can also attach a spec sheet, which supplies the requirements directly, or run straight through in **Execute mode**. The interview happens in the conversation, not in forms: the agent asks for what is missing, prefills from what you already said, and writes a spec it can verify.

**2. Research and recall.** Before planning, Aidon gathers real material rather than model assertions. It can do web search and YouTube research, and it does hybrid recall over past episodes and stored knowledge. Facts are only accepted when a source excerpt actually contains them; research results are kept as sources plus claims, with an allowlist, grants, and caching.

**3. Planning as a DAG.** The plan is not a loose list of steps. It is a directed acyclic graph of steps, each with dependencies, a deliverable, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. Research can trigger a replan, and failed steps can be repaired and re-planned within bounded limits.

**4. Sandbox execution and verification.** The plan runs in an isolated workdir. Backends include Modal Sandbox, Docker, a local subprocess, Bubblewrap, or a VM over SSH. The sandbox applies resource limits (timeout, memory, process count, file size, CPU seconds) and can be told whether network access is allowed. Results are verified **by code** — reading deliverables, extracting text from PDFs, office documents and binaries, checking budgets and requested items — with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.

**5. Your approval.** Before anything goes live, one decision card is presented to you. The gate fails closed on timeout: no answer means no live action. You can also approve or reject by replying `approve` or `reject` on WhatsApp or Slack.

**6. Live execution.** Only the approved actions run. The result is verified again, and on failure the run rolls back.

**7. Learning.** The DAG and any new skills are persisted. The next similar goal recalls and adapts the saved workflow instead of re-planning from scratch, which saves tokens and model calls. Adaptation generalizes the saved nodes and re-instantiates them for the new goal rather than replaying them blindly.

Alongside the pipeline, a **governor** enforces file-based caps on model calls, tokens, and learns, and fails closed. Runs are traced, and the DAG executor writes checkpoints so a run can resume after a crash.

---

## Installation and setup

**What you need**

- Python 3.12+ (the project's stated environment is Ubuntu 22.04, with NVIDIA acceleration supported).
- Docker is supported; the repo ships a `docker/` directory with a Dockerfile and a single `compose.yaml` with standard, development, desktop, and clean-home profiles.
- A model endpoint, API key, and model name. The main agentic model is Muse Spark Open served from the Baseten API. In the configured setup, local Ollama serving Llama 3.2 handles lightweight conversational turns, and Modal serves the Clef 9B decision endpoint.
- Optional integrations need their own credentials when used: Tavily or SearXNG for web search, YouTube Data API, Gmail API, Slack API, Playwright MCP, Fish Audio for speech output, FFmpeg and Pillow for media processing.

**Getting started**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and a `.env` file under the Aidon home (`$AIDON_HOME`), which the app creates and uses for its workdir, library, and ingest paths. Keys stay in your local Aidon configuration, outside the repository.

There is **no central Aidon-hosted service**: you run the app and WebUI on your own computer or server, and local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to their providers.

Memory backend selection is automatic: an existing or configured Qdrant store is preserved, otherwise SQLite + FAISS is preferred, falling back to Qdrant and then plain SQLite. Set `AIDON_MEMORY_BACKEND` to force a backend. Embeddings come from Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch.

---

## Usage

**Ways to give Aidon a goal**

- The **WebUI** at `http://127.0.0.1:8765/` after `./launch.sh`.
- **Command-line chat**: `./launch.sh --cli`.
- **One-shot goal from the shell**: `./launch.sh goal "..."` or `python -m src.system.main goal "..."`.
- **Messaging**: the same conversation works over WhatsApp and Slack, including approvals by replying `approve` or `reject`.
- The interface layer also exposes a **v1 API** and **MCP** server/client modules, plus triggers and a scheduler for running work without a human present.

**What happens after you send a goal**

Aidon selects a mode, and in Ask mode interviews you until the spec is complete and verified. It researches and recalls relevant material, builds a DAG plan with deliverables and acceptance criteria, executes it in the sandbox, verifies the results by code, repairs only the failed steps (up to 3 attempts), and then presents a single approval card. Approve it and only the approved actions run live, verified, with rollback on failure. The DAG and any new skills are then stored for reuse.

You can also attach a spec sheet to supply requirements up front, or use Execute mode to run straight through.

---

## Key features

- **Natural language and interview as input.** Goals in plain language, with an interview that fills in missing details, so people without programming or AI experience can drive an autonomous agent by talking to it.
- **Self-built tools and skills.** Aidon drafts tools, tests them in the sandbox, scans them for unsafe patterns, and adopts them only on human approval. A tool plugin is a directory with a manifest and module files; once adopted, its tools are usable immediately in the current run and in every later goal. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Human-in-the-loop decisions.** Every consequential action passes human review before it goes live, with verification and rollback on failure. The approval card fails closed on timeout.
- **DAG workflows and reuse.** Plans are DAGs with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.
- **Sandboxed execution with multiple backends.** Modal Sandbox, Docker, Bubblewrap, subprocess, or SSH to a VM you operate, with resource limits and an explicit isolation requirement.
- **Code-based verification.** Deliverables are checked by reading and parsing them, not by trusting the model. An optional model verifier can be enabled; it is off by default.
- **Memory and RAG.** SQLite + FAISS or Qdrant stores, EmbeddingGemma embeddings, episodic and knowledge collections, an entity graph, redaction, retention and pruning, and optional learned sparse retrieval.
- **Governor and budgets.** File-based caps on calls, tokens, and learns, failing closed.
- **Crash-resume and run control.** DAG execution checkpoints, resume, and run control.
- **Capability modules.** Search, voice and audio, image generation, SAM segmentation for video editing, charts, documents and office output, GitHub and email tools, Playwright MCP for browser automation, Unity, webcam and live tools, and one-way social publishing to Threads and Instagram plus YouTube search, metadata, and transcripts.
- **Idle self-improvement.** A learn cycle runs over the skill library under a governor, consolidating and retiring skills.

---

## Models and services

| Role | Model / service |
|---|---|
| Main agentic model | Muse Spark Open (Baseten API) |
| Front-end chat | Llama 3.2 via local Ollama |
| Decision model | Clef 9B (Modal-served endpoint) |
| Embeddings | Google EmbeddingGemma 2, local |
| Speech-to-text | Muse Voice Transcribe |
| Text-to-speech | Fish Audio |
| Images (optional) | Muse Image 1.0 |
| Segmentation | SAM, via the Meta Model API Responses API |

Muse Spark Open is the reasoning engine: goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down. Image generation is approval-gated and credit-aware, and is only used when a workflow requires an image.

---

## Project layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point.
- `src/memory/` — SQLite + FAISS and Qdrant stores, embeddings, records, entity graph, knowledge base, experience, redaction.
- `src/agentic/` — the goal loop, DAG, adaptation, interview, validation, budgets, trace, research.
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video.
- `src/social/` — one-way publishing to Threads and Instagram, plus YouTube search, metadata, and transcripts.

`docker/` holds the Dockerfile and the opt-in desktop demo launcher; `compose.yaml` is the single Compose file.

---

## Status and roadmap

Aidon is under active development and was built during a 10-day hackathon. Items that are direction only, not built: procedural 3D game-asset generation beyond cube, sphere, and cylinder primitives; a dedicated live toolset as a subsystem; a stronger sandbox backend (a spike, with Bubblewrap staying the default); deterministic plan validation with a canonical plan format and cross-file validator; and a biological simulation layer exploring bio-inspired neural circuits.

## Further reading

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams.
- `docs/INSTALLATION.md` — prerequisites, setup, and launch.
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home.
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- `docs/SECURITY.md` — trust boundaries and safe operation.
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries.
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon.