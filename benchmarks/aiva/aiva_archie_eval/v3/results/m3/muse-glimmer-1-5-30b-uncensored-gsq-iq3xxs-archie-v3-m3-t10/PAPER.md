# Aidon: A Human-Gated Autonomous Agent for Verifiable Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026. It takes a goal expressed in plain natural language — in chat, on WhatsApp or Slack, or on the command line — and plans, executes, verifies, and learns from the work required to complete it. Aidon represents plans as directed acyclic graphs (DAGs) of steps with dependencies, deliverables, and acceptance criteria. Work is first executed in a sandbox and verified by code, with only failed steps repaired, at most three attempts. Consequential live actions require human approval before they go live, with verification and rollback on failure, and the approval gate fails closed on timeout. Successful workflows and skills are persisted so similar later goals can recall and adapt previous work instead of planning from scratch. Meta models power the main agentic reasoning and optional image and speech-to-text features, supported by local conversation, decision-routing, embedding, memory, and execution services. The pinned snapshot provides a system description and source layout, but no benchmark measurements.

## Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by letting users express goals in natural language while the agent plans, builds capabilities it needs, and validates its work.

Its central contribution is a goal-execution pipeline that separates planning, sandboxed trial execution, human approval, live execution, and learning. Plans are not loose lists but DAGs with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired. Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so autonomy does not outrun the owner's consent.

Aidon also grows its own capabilities. Tools and skills can be drafted, sandbox-tested, scanned for unsafe patterns, and adopted only on human approval, after which their tools are usable immediately in the current run and in every later goal. Skills move through a candidate, validated, and trusted lifecycle, and only trusted skills enter plan prompts.

## Related Work

Aidon is presented as one approach among autonomous-agent systems that take natural-language goals and act over multiple steps. In general terms, such approaches differ in how they represent plans, whether they test work before committing it, whether humans approve consequential actions, and whether successful runs are reused.

Aidon relates to approaches that use a model for planning and tool use, but it adds an explicit DAG representation, code-based verification in a sandbox, a fail-closed human approval gate before live action, and persistence and adaptation of successful workflows. It also relates to approaches that acquire tools or skills during execution, but its adoption process combines sandbox testing, safety scanning, and human approval, and restricts plan prompts to trusted skills. These comparisons are kept general and descriptive; the snapshot does not cite other papers or systems, and no external citations are invented here.

## Method / Architecture

### Goal intake and mode selection

A user gives Aidon a goal in plain language in chat, on WhatsApp or Slack, or on the command line. Aidon chooses a mode. Plan mode is the default. Ask mode provides a guided interview that turns chat answers into a verified spec; an attached spec sheet can also provide the requirements, or the goal can run straight through in Execute mode. The same conversation works across chat, WhatsApp or Slack, and the command line.

The system entry point is `src/system/main.py`, with configuration loaded from the environment and `.env` by `src/system/config.py`. Runtime construction helpers are shared by CLI and service startup in `src/system/runtime.py`.

### Research and recall

After intake, Aidon researches and recalls relevant material. It uses web search and YouTube, plus hybrid recall over past episodes and knowledge. Facts are accepted only if a source excerpt contains them.

Research is implemented in `src/agentic/research.py` and related research modules. Memory is implemented in `src/memory/`, with SQLite and FAISS preferred and Qdrant as a fallback. Text and images are embedded with Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch. With `sqlite-faiss` or `sqlite`, SQLite stores memory points and metadata and optional FAISS CPU indexes dense vectors; with `qdrant`, Qdrant stores points under the Aidon home or at a configured server. Automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite. `AIDON_MEMORY_BACKEND` can force a backend.

### Planning as a DAG

Aidon then plans steps, deliverables, and acceptance criteria as a DAG, not a loose list. Planning is implemented in `src/agentic/planning.py` and `src/agentic/dag.py`, which supports adding, modifying, removing, and reordering nodes, validation, topological ordering, conversion to plan steps, and adaptation of saved DAGs.

Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work. Adaptation is implemented in `src/agentic/adapt.py` and `src/agentic/dag_executor.py`, the latter including crash-resume checkpoints. Saved DAGs are also managed by `src/agentic/dag_store.py`.

### Sandbox execution and verification

Aidon executes the plan in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — and verifies it by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most three attempts. The sandbox implementation is `src/capabilities/sandbox.py`; the goal loop is `src/agentic/loop.py`, with plan execution coordinated by `src/agentic/plan_run.py` and verification by `src/agentic/verify.py`.

Sandbox tools are the tools the loop executes directly, implemented in `src/capabilities/tools.py`. For local execution, Aidon also supports Bubblewrap and Docker; an SSH connection can target a VM the owner already operates. Modal runs the configured remote sandbox and the Clef inference service.

### Human approval

Before any live action, Aidon presents one decision card. The approval gate fails closed on timeout, and approvals can also be given by replying approve or reject on WhatsApp or Slack. The gate is implemented in `src/interface/approval.py`.

### Live execution

Aidon then executes only what was approved, verifies the result, and rolls back on failure. Live execution therefore follows approval rather than preceding it.

### Learning

Finally, Aidon persists the DAG and new skills, so the next similar goal reuses and adapts them, saving tokens and calls. Learning over the skill library is also supported by an idle self-improvement cycle in `src/agentic/learn_cycle.py`.

### Models and supporting services

Muse Spark Open, served from the Baseten API, is the reasoning engine: goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down. Muse Image 1.0 generates and edits images and diagrams for workflows that need them, with generation approval-gated and credit-aware. Muse Voice Transcribe provides speech-to-text via a transcribe tool backed by Meta's transcription API. Llama 3.2, served through local Ollama, handles the front-end chat experience. SAM, via the Meta Model API Responses API, supports segmentation for video editing.

Other supporting services are non-Meta. Clef 9B, served by Modal, handles compact routing and ranking decisions, including intent routing and workflow selection. Fish Audio provides text-to-speech. Optional integrations include Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation; Three.js and three-vrm for the optional 3D avatar viewer; and FFmpeg and Pillow for video and image processing. These integrations require their own local configuration or credentials when used.

A model client provides one interface with multiple clients behind it, implemented in `src/system/model_client.py`.

### Tools, plugins, and skills

A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. Plugin handling is implemented in `src/capabilities/plugins.py` and related plugin modules. After adoption, its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, implemented in `src/capabilities/skill_lifecycle.py`, and only trusted skills enter plan prompts.

### Interfaces and layout

Code lives in `src/`, grouped rather than flat:

- `src/system/` — config, model client, and `main.py`, the entry point.
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, KB, experience, and redaction.
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, and research.
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video.
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts.

Aidon has no central Aidon-hosted service: the app and WebUI run on the user's own computer or server. Local model, memory, and sandbox options keep their data on that machine. If Modal is selected, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers. Keys remain in local Aidon configuration, outside the repository.

Budgets are enforced through a governor concept with file-based caps, fail-closed behaviour, implemented in `src/agentic/governor.py`.

## Evaluation

The snapshot describes what Aidon can do, but it gives no benchmark numbers, accuracy figures, or speed claims. No measurement is therefore claimed for planning quality, verification accuracy, token savings, call counts, latency, or success rates. Where the snapshot does not measure something, that absence is stated rather than filled in.

From the snapshot alone, Aidon can accept goals in natural language through chat, WhatsApp, Slack, or the command line; interview users to fill missing details and produce a verified spec; research with web search and YouTube while grounding facts in source excerpts; recall past episodes and knowledge; construct DAG plans with dependencies, deliverables, and acceptance criteria; execute plans in a sandbox; verify by code; repair only failed steps up to three attempts; require human approval before live actions; verify live results and roll back on failure; create, sandbox-test, scan, and adopt tools and skills; and persist successful DAGs and skills for reuse and adaptation on similar goals.

The project was built from scratch between October 26 and November 4, 2026, for the Meta Global AI Developer Hackathon, and is marked experimental and under active development. A three-minute demo video is described as coming soon, and the WebUI launch address is given as `http://127.0.0.1:8765/`. The snapshot does not report quantitative evaluation results for these capabilities.

## Limitations

Aidon is still under active development — built during a 10-day hackathon — and not all planned agentic capabilities are implemented yet. Components continue to be tested as more features are added and deployed.

Post-hackathon items described as ideas only, not fully in the repository, include:

- **Procedural 3D game-asset generation.** Cube, sphere, and cylinder primitives exist; a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet.
- **A dedicated live toolset.** Individual live tools exist (YouTube, webcam); a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet exist.
- **A stronger sandbox backend (spike).** A Tier-2 backend behind the isolation seam is proposed, with Bubblewrap staying default until probes say otherwise.
- **Deterministic plan validation.** A canonical plan format plus a cross-file validator, so plan, ledger, and deliverables must agree by code before approval, is not yet built.
- **A Biological Simulation Layer with fruit fly connectome.** This is a long-term open research direction involving bio-inspired neural circuits, reinforcement learning with reward signals, adaptive neural processes, and emergent decision-making; whether increasingly integrated learning, memory, motivation, and self-regulation could give rise to more complex agent behaviours — and, as an open question, whether any form of machine sentience could emerge — is presented as an investigation, not a result.

The snapshot also notes that the demo video is still to come, and that optional integrations require their own local configuration or credentials when used. No quantitative limits on accuracy, speed, or coverage are given in the snapshot, and none are invented here.

## Conclusion

Aidon contributes a human-gated, verifiable goal-execution pipeline: natural-language intake, optional interview to a verified spec, research and hybrid recall, DAG planning, sandboxed execution and code verification with bounded repair, fail-closed human approval, live execution with rollback, and persistence and adaptation of successful workflows and skills. Its design keeps autonomy tied to human consent and grounds work in sandbox evidence before it goes live. The snapshot presents it as an experimental, actively developing hackathon system, with qualitative capabilities described but no benchmark measurements reported.

## References

- Aidon repository, OppaAI/Aidon, pinned snapshot commit `5ecbbdec`, 2026-11-04.
- Aidon README — project description, hackathon capabilities, quickstart, models, supporting stack, layout, and future items.
- Aidon `TREE` snapshot — source tree for `src/`, excluding `vendor` and static files.
- Aidon `STRUCTURE` snapshot — v1 core structure: signatures, imports, classes, and functions, without bodies, for 24 flow-critical files.
- Aidon `docs/FEATURES.md` — the four hackathon capabilities and Mermaid workflow diagrams.
- Aidon `docs/INSTALLATION.md` — prerequisites, setup, and launch.
- Aidon `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home.
- Aidon `docs/USAGE.md` — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
- Aidon `docs/SECURITY.md` — trust boundaries and safe operation.
- Aidon `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries.
- Aidon `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon, NOT built, NOT demoed.