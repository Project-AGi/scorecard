# Aidon: A Human-in-the-Loop Autonomous Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent for safe, verifiable goal execution, built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026. A user gives Aidon a goal in plain natural language through chat, WhatsApp, Slack, or the command line, and Aidon plans, executes, verifies, and learns from the result. The system first chooses a mode — Plan mode by default, Ask mode for a guided interview that produces a verified spec, or Execute mode — then researches and recalls relevant information, constructs a plan as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria, executes the plan in a sandbox, and verifies it by code before requesting human approval for any live action. Only approved actions go live, with verification and rollback on failure. Successful workflows are persisted as DAGs and skills, so similar later goals can reuse and adapt them instead of repeating planning work. Aidon grows its own capabilities by drafting, sandbox-testing, scanning, and adopting tools and plugins, with skills progressing through a candidate, validated, and trusted lifecycle. The snapshot describes an experimental Python 3.12 system using Muse Spark Open as its main agentic model, with supporting models and services for chat, decision routing, embeddings, memory, speech, images, and sandboxed execution. No benchmark measurements are reported in the snapshot.

## 1. Introduction

Many people want AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this problem by letting users express goals in natural language while the agent itself figures out the workflow, builds capabilities it needs, and validates its work.

Aidon contributes a goal-execution pipeline in which planning, sandbox execution, verification, human approval, live execution, and learning are explicit stages rather than a single unexamined model response. Its central ideas are:

- **Natural-language and interview input.** Goals can be given in plain language, and Ask mode can interview the user to fill in missing details so that a verified spec is produced before planning.
- **DAG-based planning.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria.
- **Sandbox-first execution.** Work runs in a sandbox first, is verified by code, and only failed steps are repaired, at most three attempts.
- **Human approval before live action.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure.
- **Capability growth.** Tools and plugins are drafted, sandbox-tested, scanned for unsafe patterns, and adopted only on human approval; skills follow a candidate to validated to trusted lifecycle.
- **Reuse through learning.** Eligible successful workflows are saved as DAGs and can be recalled and adapted to similar goals.

Aidon is described in its README as experimental and still under active development. All code in the repository was written from scratch during the hackathon period, and not all planned agentic capabilities are implemented yet.

## 2. Related Work

Aidon relates to general approaches to autonomous agents in which a language model receives a goal, decomposes it into steps, uses tools, and acts on the user's behalf. Aidon differs in emphasis rather than by claiming a new model architecture: it separates planning from execution, represents plans as dependency graphs, requires code-based verification before approval, keeps a human decision before live effects, and persists successful workflows for reuse.

It also relates to agent systems that acquire tools or skills during operation. Aidon's version of this idea is gated: a new tool plugin is tested in the sandbox, scanned, and adopted only after human approval, and only trusted skills enter plan prompts.

Related approaches also commonly use retrieval over past work. Aidon uses hybrid recall over past episodes and knowledge, but restricts factual claims to those supported by a source excerpt, according to the README's description of research and recall.

This paper does not invent citations to real prior papers. The related-work discussion is therefore deliberately general and grounded only in the Aidon snapshot.

## 3. Method / Architecture

### 3.1 Overview

The code lives in `src/`, grouped rather than flat:

- `src/system/` — configuration, model client, and `main.py`, the entry point.
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, embeddings, application records, entity graph, knowledge base, experience, and redaction.
- `src/agentic/` — goal loop, DAG, adaptation, interview, validation, budgets, trace, and research.
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video.
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts.

Aidon has no central Aidon-hosted service: the app and WebUI run on the user's own computer or server. Local model, memory, and sandbox options keep their data on that machine. If Modal is selected, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers. Keys remain in local Aidon configuration, outside the repository.

### 3.2 Goal-execution pipeline

The pipeline proceeds in the following order.

#### 1. Choose a mode

Plan mode is the default. In Ask mode, a guided interview turns chat answers into a verified spec. An attached spec sheet can also provide the requirements, or the run can proceed straight through in Execute mode. The same conversation works in chat, on WhatsApp or Slack, or on the command line. The WebUI is available at `http://127.0.0.1:8765/` when launched with `./launch.sh`, and `./launch.sh --cli` provides conversational command-line chat.

#### 2. Research and recall

Aidon performs web search and YouTube research, plus hybrid recall over past episodes and knowledge. Facts are taken only if a source excerpt contains them. Supporting integrations include Tavily or SearXNG for web search, the YouTube Data API for YouTube features, Gmail API and Slack API for their respective features, and Playwright MCP for browser automation. These integrations require their own local configuration or credentials when used.

#### 3. Plan as a DAG

Aidon plans steps, deliverables, and criteria as a directed acyclic graph, not a loose list. The DAG representation records what depends on what and what "done" means for each step. Saved workflows can be recalled and adapted to similar goals. The snapshot includes DAG construction, adaptation, composition, validation, storage, and execution with crash-resume checkpoints.

#### 4. Sandbox execution and verification

The plan executes in Modal Sandbox, Docker, subprocess, or on a VM over SSH. Local execution also supports Bubblewrap and Docker. Execution is verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most three attempts. The `Sandbox` component runs a command in an isolated workdir, or says so loudly when isolation is not available, and applies resource limits.

#### 5. Human approval

Before any live action, one decision card is presented. The approval card fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack. The approval gate is the human decision point before any live action.

#### 6. Live execution

Only what was approved is executed live. Live execution is followed by verification, with rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only then proceeds after approval.

#### 7. Learn

Aidon persists the DAG and new skills, so the next similar goal reuses and adapts them, saving tokens and calls. Skills follow a candidate, validated, and trusted lifecycle, and only trusted skills enter plan prompts. Eligible successful workflows are saved and can be recalled and adapted, reducing repeated planning work over time.

### 3.3 Models and supporting stack

The main agentic model is Muse Spark Open, from the Baseten API. It handles goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down.

Other models and services in the snapshot are:

- **Front-end chat:** Llama 3.2, served through local Ollama, handles lightweight conversational turns. Aidon supports Ollama's native chat API, and the model choice is configurable.
- **Decision model:** Clef 9B, served through Modal, handles compact routing and ranking decisions, including intent routing and workflow selection. The model ID is configurable.
- **Images:** Muse Image 1.0 generates and edits images and diagrams for workflows that need them, through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware.
- **Speech to text:** Muse Voice Transcribe provides speech-to-text via a transcribe tool backed by Meta's transcription API.
- **Segmentation:** SAM, via the Meta Model API Responses API, is used for video editing.
- **Speech output:** Fish Audio provides text-to-speech.
- **Embeddings and memory:** Google EmbeddingGemma 2 (`google/embeddinggemma-2`), loaded locally through Sentence Transformers and PyTorch, turns text and images into dense embedding vectors. SQLite stores memory points and metadata; optional FAISS CPU indexes dense vectors. Qdrant is an alternative store under the Aidon home or at a configured server. Automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite. `AIDON_MEMORY_BACKEND` can force a backend. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled.

The model client provides one interface with multiple clients behind it, including HTTP, native, and Meta Model API clients, and a fake client for testing.

### 3.4 Tools, plugins, and skills

A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate to validated to trusted lifecycle, and only trusted skills enter plan prompts.

The capability layer includes tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video. Other optional integrations include Three.js and three-vrm for the optional 3D avatar viewer, and FFmpeg and Pillow for video and image processing.

### 3.5 Interfaces and control

The interface layer includes the WebUI, messaging for WhatsApp and Slack, a v1 API, MCP client and server support, triggers, a scheduler, approval handling, and run control. The system entry point is `src/system/main.py`, runnable as `python -m src.system.main goal "..."` or `./launch.sh goal "..."`.

## 4. Evaluation

The snapshot describes what Aidon can do, but reports no benchmark numbers, accuracy figures, or speed claims. No measurement is given for task success rate, latency, token use, cost, or user satisfaction, so none are claimed here.

From the snapshot alone, Aidon can:

- Accept goals in plain natural language through chat, WhatsApp, Slack, or the command line.
- Interview the user in Ask mode to produce a verified spec, or accept an attached spec sheet.
- Research the web and YouTube and recall past episodes and knowledge with source-excerpt support for facts.
- Construct plans as DAGs with steps, deliverables, dependencies, and acceptance criteria.
- Execute plans in a sandbox, verify by code, and repair only failed steps, at most three attempts.
- Require human approval before live actions, fail closed on timeout, and accept approve or reject replies on WhatsApp or Slack.
- Execute only approved actions live, verify them, and roll back on failure.
- Persist successful DAGs and skills for recall and adaptation to similar goals.
- Draft, sandbox-test, scan, and adopt tools and plugins on human approval, and move skills through candidate, validated, and trusted states.
- Use Muse Spark Open for agentic reasoning, Llama 3.2 via Ollama for front-end chat, Clef 9B for routing and ranking, EmbeddingGemma 2 for embeddings, Fish Audio for text-to-speech, Muse Voice Transcribe for speech-to-text, Muse Image 1.0 for images, and SAM for segmentation in video editing.
- Store memory with SQLite + FAISS preferred and Qdrant as fallback, or plain SQLite.

Because the snapshot gives no measurements, effectiveness, efficiency, and reliability remain unquantified in this paper.

## 5. Limitations

Aidon is experimental and still under active development. It was built during a ten-day hackathon, and not all planned agentic capabilities are implemented yet. Components continue to be tested as more features are added and deployed.

The README lists future, post-hackathon items that are ideas only and not fully in the repository:

1. **Procedural 3D game-asset generation.** Cube, sphere, and cylinder primitives exist; a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet.
2. **Dedicated live toolset.** Individual live tools exist (YouTube, webcam); a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet exist.
3. **Stronger sandbox backend (spike).** A Tier-2 backend behind the isolation seam is proposed, with Bubblewrap staying default until probes say otherwise.
4. **Deterministic plan validation.** A canonical plan format plus a cross-file validator, so plan, ledger, and deliverables must agree by code before approval, is not yet present.
5. **Biological Simulation Layer with Fruit fly connectome.** This is a long-term open research direction concerning bio-inspired neural circuits, reinforcement learning with reward signals, adaptive neural processes, and emergent decision-making, including the open question of whether any form of machine sentience could emerge. It is not presented as an implemented capability.

Other limits follow from the design and configuration described in the snapshot. Aidon has no central Aidon-hosted service, so setup, credentials, and local configuration are the user's responsibility. Optional integrations require their own local configuration or credentials when used. If Modal is selected, the configured sandbox workdir is sent to Modal; integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers. The demo video is marked "coming soon" in the README. Finally, the snapshot contains no benchmark measurements, so quantitative claims about performance cannot be made.

## 6. Conclusion

Aidon is an experimental autonomous agent that turns a plain-language goal into a verified, human-approved result. Its contribution is a pipeline that moves from mode selection and interview or spec, through research and recall, DAG planning, sandbox execution and code verification, human approval, live execution with rollback, and learning by persisting DAGs and skills. Tools and plugins are grown through sandbox testing, scanning, and human adoption, and skills become trusted before entering plan prompts. The snapshot presents a working design and codebase built in ten days, but without benchmark measurements and with several planned capabilities still to be implemented.

## References

- Aidon README — project description, hackathon capabilities, models, supporting stack, layout, quickstart, and future items.
- Aidon repository, commit 5ecbbdec, 2026-11-04 — pinned snapshot used for this paper.
- `docs/FEATURES.md` — the four hackathon capabilities and Mermaid workflow diagrams.
- `docs/INSTALLATION.md` — prerequisites, setup, and launch.
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home.
- `docs/USAGE.md` — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- `docs/SECURITY.md` — trust boundaries and safe operation.
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries.
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon.
- `src/` tree and core structure signatures — `src/system/`, `src/agentic/`, `src/capabilities/`, `src/interface/`, `src/memory/`, and `src/social/` modules as listed in the pinned snapshot.