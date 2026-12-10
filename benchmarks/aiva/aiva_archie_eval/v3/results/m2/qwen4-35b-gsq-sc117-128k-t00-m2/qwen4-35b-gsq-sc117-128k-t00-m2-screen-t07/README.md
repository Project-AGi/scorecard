# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is an agent you give a goal to in plain language. You do not write prompts, define steps, or wire up a workflow — you say what you want done, and Aidon works out how to do it, does the work in a sandbox, shows you its result, and asks you to approve anything that goes live.

It exists to close a simple gap: many people want AI to complete complex tasks but do not know how to prompt an AI or guide it through the necessary steps. Aidon lets the user express the goal conversationally while the agent plans, builds the capabilities it needs, and validates its own work. The design goal is to spend as little time and as few tokens as possible.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It is experimental and still under active development; not all planned agentic capabilities are implemented yet.

---

## How it works: the goal-execution pipeline

A single goal runs through one pipeline. Every run is planned before it is executed, executed before it is trusted, and trusted before it is allowed to touch anything outside the sandbox.

1. **Mode selection.** Aidon picks a mode for the conversation. **Plan mode is the default**: the goal goes straight to research and planning. **Ask mode** runs a guided interview that turns your chat answers into a verified specification before any planning happens. An attached spec sheet can supply the requirements instead, and **Execute mode** runs straight through when the requirements are already settled.

2. **Intake and interview.** The goal and anything you attach are taken as the source input. In Ask mode, an interview fills in missing details in the conversation itself (not through forms or cards) and produces a specification that is verified before it is used. The interview can prefill from an earlier, related goal, and a spec sheet can be attached and parsed rather than typed out.

3. **Research and recall.** Before planning, Aidon gathers real background rather than model assertions. It uses web search and YouTube, and it recalls from its own memory over past episodes and stored knowledge. The rule is evidence-based: facts are only accepted when a source excerpt contains them. Research results are cached, and a deep-research path is available for heavier questions.

4. **Planning.** The agent turns the goal into steps, each with a deliverable and acceptance criteria, expressed as a **directed acyclic graph (DAG)** rather than a loose list. The graph records what depends on what, which lets Aidon know what "done" means per step and what may run in parallel. Recall and research feed the plan, along with failure lessons from earlier runs and the text of trusted skills. Plans can be repaired and replanned when research or execution reveals a problem.

5. **Sandbox execution.** Steps run in an isolated sandbox — a Modal remote sandbox, Docker, a local subprocess, bubblewrap, or a VM over SSH — with resource limits applied (memory, process count, file size, CPU seconds, timeouts) and network access controlled. Only the sandbox tools are executed directly by the loop, and file writes can be versioned.

6. **Verification by code, then repair.** Each step is checked by code, not by the model's opinion: deliverables are read from the work directory, and criteria are checked against the actual artifacts (including currency/budget totals, requested shopping items, and exact requested content). An optional model verifier can give a second opinion, and it is off by default. Only failed steps are repaired, and a step is retried at most 3 attempts. Execution is checkpointed, so a run can resume from its partial results after a crash.

7. **Human approval.** Before any consequential or live action, Aidon presents one decision card and waits for you. The gate fails closed on timeout — no approval means no live action. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

8. **Live execution.** Only what you approved is executed live, then verified again. If a live step fails, Aidon rolls back.

9. **Learning.** After a successful run, the DAG and any new or improved skills are persisted. Eligible successful workflows are saved to a file-based DAG library and can later be recalled and adapted to a similar goal — the stored workflow is generalized and re-instantiated for the new goal rather than replayed blindly, and tools and skills are adapted with it. This is what makes later, similar goals cheaper in tokens and model calls. An idle learn cycle can also work over the skill library on its own, consolidating and retiring skills under a daily cap.

Throughout the run, a governor enforces file-based caps on model calls, tokens, and learns per conversation and fails closed when a cap is reached, and a trace records what happened so a run can be inspected afterwards.

---

## Installation and setup

Aidon has **no central Aidon-hosted service**. You run the app and the WebUI on your own computer or server, and keys stay in your local Aidon configuration, outside the repository.

Target environment: Python 3.12+ on Ubuntu 22.04, with NVIDIA acceleration supported. Docker is supported; Modal provides the remote sandbox and the Clef inference endpoint.

```sh
./setup.sh

# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env

./launch.sh                    # WebUI at http://127.0.0.1:8765/
./launch.sh --cli              # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from `.env` in the Aidon home directory (`$AIDON_HOME`). There you set the model endpoint, API key, and model name used at runtime.

What you will typically configure:

- **Agentic model:** Muse Spark Open, through the Baseten API — endpoint, key, and model name.
- **Front-end chat:** a local Ollama instance serving Llama 3.2. Aidon speaks Ollama's native chat API and the model choice is configurable.
- **Decision model:** Clef 9B, served by Modal, used for compact routing and ranking decisions such as intent routing and workflow selection. The model ID is configurable.
- **Optional Meta models:** Muse Image 1.0 for image generation and editing, and Muse Voice Transcribe for speech-to-text, both through the Meta Model API with the same key and endpoint as the chat model. SAM is used for segmentation in video editing.
- **Speech output:** Fish Audio for text-to-speech.
- **Memory backend:** EmbeddingGemma 2 (`google/embeddinggemma-2`) is loaded locally through Sentence Transformers and PyTorch. Stores can be SQLite with optional FAISS CPU indexes, or Qdrant. Selection prefers an existing or configured Qdrant store, otherwise SQLite+FAISS, falling back to Qdrant and then plain SQLite; set `AIDON_MEMORY_BACKEND` to force a backend. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled.
- **Optional integrations** each need their own local configuration or credentials when used: Tavily or SearXNG for web search, YouTube Data API, Gmail API, Slack API, Playwright MCP for browser automation, FFmpeg and Pillow for video and image processing, and Three.js / three-vrm for the optional 3D avatar viewer.

Docker packaging lives in `docker/` (Dockerfile, build ignore rules, and an opt-in desktop demo launcher), and `compose.yaml` is the single Compose file with standard, development, desktop, and clean-home profiles.

---

## Usage

You talk to Aidon the same way in every surface: state a goal.

- **WebUI** at `http://127.0.0.1:8765/` after `./launch.sh`.
- **Command line** with `./launch.sh --cli` for a conversational session, or a single goal directly:

```sh
./launch.sh goal "Plan a dinner for two"
# or, equivalently:
python -m src.system.main goal "Plan a dinner for two"
```

- **WhatsApp and Slack** — the same conversation surface, including approvals by replying `approve` or `reject`.
- **API and MCP** — a v1 HTTP API and an MCP server/client are exposed for programmatic use.

**What happens after you send a goal:** Aidon selects a mode (Plan by default, Ask for an interview, or Execute when requirements are already attached), researches and recalls, builds a DAG plan with deliverables and acceptance criteria, runs it in the sandbox, verifies it by code, repairs only the failed steps, and then shows you a decision card. Approve, and only the approved actions run live, verified, with rollback on failure. Reject or let the card time out, and nothing goes live. The workflow and any new skills are then persisted for reuse.

---

## Key features

- **Natural language and interview as input.** Goals are understood in plain language, and a guided interview can fill in missing details and produce a verified spec, so people without programming or AI experience can drive an autonomous agent by talking to it.
- **Self-built tools and skills.** Aidon can draft a tool, test it in the sandbox, scan it for unsafe patterns, and adopt it on human approval. A tool plugin is a directory with a manifest and module files; once adopted, its tools are usable immediately in the current run and in every later goal. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Human-in-the-loop decisions.** Every consequential action passes through human review before going live, with verification and rollback on failure. The approval gate fails closed on timeout. Nothing unproven goes live: work runs in a sandbox first and is verified by code.
- **DAG workflows and workflow reuse.** Plans are graphs of steps with dependencies, deliverables, and acceptance criteria. Successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.
- **Isolated execution backends.** Modal remote sandbox, Docker, bubblewrap, subprocess, or an SSH target VM, with resource limits and controlled network access.
- **Evidence-based verification.** Deliverables are read and criteria checked by code, with derived criteria for budgets, requested items, and exact requested content; an optional model verifier can add a second opinion and is off by default.
- **Memory and retrieval.** Hybrid recall over episodic and knowledge stores with dense and sparse ranking, short-term conversational context, promotion of episodic memory to long-term, an entity graph, a knowledge base, redaction, and retention pruning.
- **Budgets, tracing, and resumability.** Per-conversation caps on calls, tokens, and learns that fail closed; run traces and formatted run statistics; crash-resume checkpoints that let a run continue from partial results.
- **Multimodal and media capabilities.** Image generation and editing, speech-to-text, text-to-speech, segmentation for video editing, charts, documents and office output, video processing, webcam and live capture, uploads, and computer-use/X11 driving.
- **Integrations and publishing.** GitHub tools, Gmail read and rules, YouTube search, metadata, transcripts and upload, RSS, one-way social publishing to Threads and Instagram, and Playwright MCP for browser automation.
- **Scheduling and triggers.** Triggers and a scheduler loop can start work on their own schedule.
- **Local-first by default.** Local model, memory, and sandbox options keep their data on your machine; if you select Modal, the configured sandbox workdir is sent to Modal, and integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to those providers.

---

## Where the code lives

Code is under `src/`, grouped rather than flat:

- `src/system/` — configuration, the model client, and `main.py`, the entry point.
- `src/memory/` — SQLite+FAISS and Qdrant stores, EmbeddingGemma embeddings, application records, entity graph, knowledge base, experience, redaction.
- `src/agentic/` — the goal loop, DAG, adaptation, swarm, interview, validation, budgets, trace, research.
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video.
- `src/social/` — one-way social publishing (Threads, Instagram) plus YouTube search, metadata, and transcripts.
- `docker/` and `compose.yaml` — container packaging and Compose profiles.

There are no top-level modules in `src/`; only `__init__.py` and the groups above.

---

## Project status and further reading

Aidon was built in a 10-day hackathon and is still under development, with components being tested as features are added. Roadmap items that are **not** built include arbitrary 3D game-asset mesh generation (only cube, sphere, and cylinder primitives exist today), a dedicated live toolset as its own subsystem, a stronger sandbox backend (a spike behind the isolation seam, with bubblewrap remaining the default), deterministic cross-file plan validation, and a biological simulation layer.

For more detail, read the guides in this repository:

- `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams.
- `docs/INSTALLATION.md` — prerequisites, setup, and launch.
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home.
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- `docs/SECURITY.md` — trust boundaries and safe operation.
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries.
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon.