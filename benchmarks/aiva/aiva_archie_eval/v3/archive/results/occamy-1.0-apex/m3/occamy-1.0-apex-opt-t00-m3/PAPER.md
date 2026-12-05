# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution with Self-Grown Capabilities

## Abstract

Aidon is an autonomous AI agent designed to execute user goals expressed in natural language while maintaining human oversight and verifiable outcomes. Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon addresses the gap between users who want to accomplish complex tasks with AI and those who lack the prompt-engineering or procedural knowledge to guide an agent step-by-step. The system accepts a goal through chat, WhatsApp, Slack, or the command line, optionally interviews the user to produce a verified specification, researches the task via web and YouTube sources, constructs a directed acyclic graph (DAG) plan with explicit deliverables and acceptance criteria, and executes steps in an isolated sandbox. Every consequential action passes through a human approval gate that fails closed on timeout. Failed steps are repaired automatically with a bounded number of attempts, and live actions are verified with rollback on failure. After successful runs, Aidon persists the DAG and any newly created tools or skills, enabling recall and adaptation for similar future goals. The agent grows its own capabilities through a plugin and skill system that is sandbox-tested, security-scanned, and adopted only after human approval. The architecture is grounded in a modular source tree with a SQLite+FAISS (or Qdrant) memory store, hybrid dense-sparse retrieval, and a model stack centered on Meta's Muse Spark Open reasoning model, with supporting local and cloud services.

## 1. Introduction

Many people wish to use AI to accomplish complex, multi-step tasks, yet effective use typically requires knowing how to write good prompts, break work into steps, and verify intermediate results. Aidon addresses this problem by letting the agent itself figure out the workflow needed to complete a user's goal, while minimizing time and token usage. The user provides a single goal in plain language; Aidon handles research, planning, execution, verification, and learning.

The contributions of Aidon, as realized in the hackathon snapshot, are:

- **Natural-language and interview-driven input.** Users without programming or AI experience can drive the agent by talking to it. The default Plan mode proceeds directly from goal to plan; Ask mode runs a guided interview that produces a verified specification before planning; an attached spec sheet can also supply requirements; and Execute mode runs straight through.
- **DAG-structured planning.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step.
- **Sandboxed execution with code-based verification.** Steps execute in an isolated sandbox (Modal Sandbox, Docker, subprocess, or a VM over SSH). Verification is performed by code, with an optional model second opinion that is off by default. Only failed steps are repaired, with a cap of three attempts.
- **Human-in-the-loop decision gate.** Every consequential action passes through a human approval card before going live. The gate fails closed on timeout, and approvals can be given by replying "approve" or "reject" on WhatsApp or Slack.
- **Self-grown capabilities.** Aidon can draft, sandbox-test, and adopt new tools and skills. A tool plugin is a directory containing a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Workflow recall and adaptation.** Successful workflows are persisted as DAGs and can be recalled and adapted to similar goals, reducing repeated planning work over time.

## 2. Related Work

Aidon sits within the broader space of autonomous AI agents that aim to execute goals end-to-end. Prior approaches in this space vary along several dimensions: the extent to which they rely on structured planning versus reactive loops, whether they execute in isolated environments, how much human oversight they require, and whether they can extend their own toolkits. Some systems use fixed toolsets invoked by a reasoning model; others allow dynamic tool creation. Some execute purely in sandboxed environments with code-based checks; others rely primarily on model-generated reflections.

Aidon combines several of these strands: DAG-based planning, sandboxed execution with code verification, a human approval gate, and a self-extension mechanism for tools and skills. Unlike systems that use a static tool inventory, Aidon can generate and adopt new capabilities during operation. Unlike purely reactive agents, it constructs explicit dependency graphs and acceptance criteria. The design choice to fail the approval gate closed on timeout and to limit repair attempts reflects a deliberate safety posture rather than a claim of superior throughput. This paper describes Aidon's architecture as implemented in the snapshot; it does not compare quantitatively to other systems, as no such benchmarks are provided in the repository.

## 3. Method / Architecture

Aidon's goal-execution pipeline proceeds in ordered phases from the user's goal to completion. The following subsections describe each step in order.

### 3.1 Goal Intake and Mode Selection

The user provides a goal in plain language through one of four interfaces: the WebUI chat, WhatsApp, Slack, or the command line. The system supports three operational modes:

- **Plan mode (default).** The agent proceeds directly from the goal toward research, planning, and execution.
- **Ask mode.** The agent conducts a guided interview with the user to fill in missing details, producing a verified specification before planning begins. An attached spec sheet can also supply requirements directly.
- **Execute mode.** The agent runs straight through without interview or additional specification steps.

The mode is selected at the start of the run and influences whether the interview runner is invoked.

### 3.2 Interview and Specification (Ask Mode)

When Ask mode is active, the `InterviewRunner` engages the user in a conversation to resolve ambiguities. It loads any attached spec sheet, pre-fills the specification from previous exchanges when available, and records the question-answer dialogue. The output is a `Spec` object that is verified against a schema before planning proceeds. The spec includes budget constraints and other goal parameters parsed from the conversation or the spec sheet.

### 3.3 Research and Recall

Before planning, Aidon gathers factual information. The `Researcher` component performs web search (via Tavily or SearXNG) and YouTube retrieval (via the YouTube Data API), returning `Source` objects that carry excerpts and citations. Facts are only accepted if a source excerpt contains them, rather than relying on model assertions. Concurrently, the memory system performs hybrid recall over past episodes and knowledge bases. The embedding layer uses Google EmbeddingGemma 2 for dense vectors, with optional FAISS CPU indexes and keyword-based sparse retrieval (via FastEmbed/SPLADE when enabled). Memory points are stored in SQLite, with optional FAISS for dense search or Qdrant as an alternative backend. The recall is hybrid, combining dense and sparse rankings via reciprocal rank fusion.

### 3.4 Planning and DAG Construction

The `PlanningMixin` (invoked within `GoalRunner`) constructs a plan as a directed acyclic graph. Each node in the DAG represents a step with associated deliverables and acceptance criteria. The planner can adapt previously saved workflows to the new goal using the `adapt` module, which generalizes old nodes, builds a word mapping between the old and new goals, and instantiates a template. The DAG is validated for acyclicity and topological order before execution. If research reveals that the initial plan is insufficient, the agent can replan.

### 3.5 Sandbox Execution

The DAG is executed by `DAGExecutor`, which runs steps in an isolated `Sandbox`. The sandbox supports multiple backends: Modal Sandbox, Docker, subprocess, or a VM over SSH. Each sandbox invocation is confined to a work directory with resource limits (memory, CPU, file size, CPU seconds). Steps that require network access can be allowed or denied. The executor supports parallel execution of independent nodes and maintains crash-resume checkpoints keyed by node ID, so a interrupted run can resume from the last completed step.

### 3.6 Code-Based Verification

After each step (or plan segment), the `verify` module checks deliverables against acceptance criteria using code, not model assertion. Built-in criteria include budget-currency checks (validating monetary amounts), requested-exact-content checks, and requested-shopping-item checks. The verifier can read deliverable files, extract text from PDFs and Office documents, and validate structured outputs. An optional model verifier (the "second opinion") is off by default. Only failed steps are repaired, with a maximum of three attempts per the `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` constants.

### 3.7 Human Approval Gate

Before any live (non-sandboxed) action, the `ApprovalGate` presents a decision card to the user. The gate blocks until the user responds, with a configurable timeout. On timeout, the gate fails closed (the decision is treated as a rejection). Approvals can be given by replying "approve" or "reject" on WhatsApp or Slack. The gate context includes the kind of action, a title, and a body describing what is being approved.

### 3.8 Live Execution and Rollback

Once approved, live actions are executed. The system verifies the outcome and rolls back on failure. The `plan_is_reversible` helper and the `SIDE_EFFECT_TOOL_WORDS` list identify actions that modify external state and thus require the approval gate and rollback handling.

### 3.9 Learning and Persistence

After a successful run, Aidon persists the DAG via `DagStore`, a file-based library that saves the goal, nodes, memory, and layout. The `learn_cycle` runs an idle self-improvement loop over the skill library, consolidating skills and retiring weak ones. New tools and skills created during the run are adopted into the plugin registry and skill library, making them available for the current run and all future goals. The `adapt` module enables recall and adaptation of past workflows for similar goals, reducing repeated planning work.

### 3.10 Capability Growth: Plugins and Skills

The plugin system (`plugins.py`, `plugin_scan.py`, `plugin_acceptance.py`) allows Aidon to draft, test, and adopt new tools. A tool plugin is a directory containing a manifest and module files. The adoption flow is:

1. **Drafting.** A new tool or skill is generated.
2. **Sandbox testing.** The plugin is tested in the sandbox first.
3. **Security scanning.** The plugin is scanned for unsafe patterns (blocking types, secret leakage, size limits).
4. **Human approval.** The `ask_plugin_approval` gate requests adoption approval from the user.
5. **Commit.** On approval, the plugin is committed to the registry and becomes usable immediately in the current run and every later goal.

Skills follow a lifecycle managed by `skill_lifecycle.py`: candidate → validated → trusted. Only trusted skills enter plan prompts. The `LifecycleStore` records success, failure, and learn events, and a governor caps the number of learns per day.

### 3.11 Model Stack

Aidon's model stack is composed of several models and services:

- **Muse Spark Open** (via Baseten API) is the main agentic reasoning engine, handling goal understanding, interviewing, plan and DAG construction, workflow recall and adaptation, step repair, and result verification. Lightweight phases can use a fast model tier to keep costs down.
- **Muse Image 1.0** generates and edits images for workflows that require them, through the same API key and endpoint as the chat model. Generation is approval-gated and credit-aware.
- **Muse Voice Transcribe** provides speech-to-text, letting users speak to the agent in natural language.
- **Llama 3.2** (served locally via Ollama) handles the front-end chat experience, keeping expensive Muse Spark calls focused on agentic planning and tool work.
- **Clef 9B** (served on Modal) handles compact routing and ranking decisions, including intent routing and workflow selection.
- **EmbeddingGemma 2** (loaded locally via Sentence Transformers and PyTorch) produces dense embedding vectors for memory recall.
- **SAM** (Segmentation Model) is used for video editing tasks via the Meta Model API Responses API.
- **Fish Audio** provides text-to-speech for voice output.

### 3.12 Memory Architecture

The memory framework (`memory.py`, `stores.py`) supports multiple collection types: short-term conversation records, episodic memories (goal runs), and knowledge-base entries. The `Memory` class wraps an embedder and a store, with automatic backend selection: it prefers SQLite+FAISS, falls back to Qdrant, then to plain SQLite. The entity graph (`entity_graph.py`) tracks relationships between entities, and the knowledge base (`kb.py`) stores factual information. Redaction (`redaction.py`) filters sensitive content. Retention policies (`retention.py`) prune stale memories and protect important ones.

### 3.13 System Layout

The source code is organized in `src/` into six groups:

- `system/` — configuration, model client, and the `main.py` entry point.
- `memory/` — SQLite+FAISS and Qdrant stores, EmbeddingGemma embeddings, entity graph, knowledge base, experience, and redaction.
- `agentic/` — goal loop, DAG, adaptation, interview, validation, budgets, trace, and research.
- `interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval gate, and run control.
- `capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video.
- `social/` — one-way social publishing to Threads and Instagram, plus YouTube search, metadata, and transcripts.

The entry point is `src/system/main.py`, runnable via `python -m src.system.main goal "..."` or `./launch.sh goal "..."`.

## 4. Evaluation

This section describes what Aidon can do, grounded solely in the provided snapshot. No benchmark numbers, accuracy figures, or speed claims are reported, as the repository does not provide them.

**Natural-language goal execution.** Aidon accepts a goal in plain language and executes it end-to-end. The README and the `GoalRunner.run` signature confirm that the agent takes a goal string, an optional spec, a research report, and a list of live actions, and produces a `RunReport`.

**Multi-interface input.** The agent works through a WebUI (served at `127.0.0.1:8765` by default), WhatsApp, Slack, and the command line. The `interface/` directory contains `webui.py`, `whatsapp.py`, `slack_inbound.py`, `slack_polling.py`, `messaging.py`, and `repl.py` (command-line chat), confirming these interfaces.

**Guided interview.** Ask mode runs a structured interview via `InterviewRunner.start_from_message`, producing a verified `Spec`. The `spec.py` module defines the `Spec` dataclass with a `verify` method and a Markdown spec-sheet template.

**Research with sources.** The `Researcher` component fetches web pages and YouTube content, returning `ResearchReport` objects with `Source` entries that carry excerpts. The `research_allow.py` and `research_cache.py` modules define allowlists and caching for research queries.

**DAG planning with adaptation.** The `DAG` class supports adding, removing, modifying, and reordering nodes, with topological ordering and strict validation. The `adapt_dag` and `compose_dags` functions adapt saved workflows to new goals. The `dag_store.py` module persists DAGs to files.

**Sandboxed execution.** The `Sandbox` class runs commands in an isolated work directory with resource limits, supporting Modal, Docker, subprocess, and SSH backends. The `DAGExecutor` runs steps with checkpoint-based crash recovery and parallel execution.

**Code-based verification.** The `verify` module checks deliverables against criteria such as budget currency and exact content. The `verifier_model.py` module provides an optional model second opinion. The `plan_guard.py` and `image_guard.py` modules guard plan and image generation steps.

**Human approval gate.** The `ApprovalGate` in `interface/approval.py` presents decision cards and blocks on timeout with a fail-closed policy. The `preapproval.py` and `preapproval_gate.py` modules support pre-approval configurations.

**Self-grown capabilities.** The plugin system (`plugins.py`, `plugin_scan.py`, `plugin_acceptance.py`) drafts, tests, scans, and adopts new tools. The `skill_library.py`, `skill_lifecycle.py`, and `skill_import.py` modules manage the candidate → validated → trusted skill lifecycle. The `plugin_generation.py` and `mcp_acquisition.py` modules handle automated tool generation and MCP tool acquisition.

**Workflow recall and adaptation.** The `dag_store.py` `DagStore` saves and lists persisted DAGs. The `adapt.py` module generalizes old workflows and instantiates templates for new goals. The `experience.py` module tracks experience records and a DAG similarity threshold.

**Memory and recall.** The `Memory` class with `SQLiteFaissStore` (or `QdrantStore`) supports hybrid dense-sparse retrieval. The `entity_graph.py` module tracks entity relationships, and the `kb.py` module stores knowledge-base entries. The `recall_budget.py` module controls recall costs.

**Governor and budgets.** The `Governor` class enforces file-based caps on calls, tokens, and learns per conversation, failing closed when limits are reached. The `budgets.py` and `counting.py` modules track resource usage.

**Trace and metrics.** The `trace.py` module records run traces, and the `metrics.py` and `autonomy_metrics.py` modules track execution metrics. The `delivery_summary.py` and `report.py` modules produce run summaries.

**Social publishing.** The `social/` directory contains `social.py` for one-way publishing to Threads and Instagram, and `youtube.py` / `youtube_transcript.py` for YouTube search and transcript retrieval.

**3D and game-asset primitives.** The `capabilities/unity.py` and `vrm_check.py` modules provide cube, sphere, and cylinder primitives, though the README notes that usable meshes for arbitrary game assets are not yet generated.

## 5. Limitations

The following limitations are grounded in the snapshot:

- **Experimental status.** The README flags Aidon as "experimental" and states that the entire codebase was built during a 10-day hackathon. The note explicitly says "not all planned agentic capabilities are implemented yet."
- **No quantitative evaluations.** The repository provides no benchmark numbers, accuracy figures, or speed measurements. Any performance claims would be invented.
- **3D game-asset generation is incomplete.** The roadmap section states that cube, sphere, and cylinder primitives exist, but a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet.
- **No dedicated live toolset subsystem.** Individual live tools exist (e.g., YouTube, webcam), but a dedicated live toolset subsystem distinct from sandbox tools is not yet built.
- **Sandbox backend spike is not implemented.** A Tier-2 backend behind the isolation seam is planned, with bubblewrap staying default until probes say otherwise.
- **Deterministic plan validation is not implemented.** The roadmap calls for a canonical plan format plus a cross-file validator so that plan, ledger, and deliverables must agree by code before approval, but this is not yet in the repository.
- **Biological Simulation Layer is not implemented.** The fruit fly connectome and bio-inspired neural circuit exploration are listed as future directions only.
- **Model verifier is off by default.** The optional model second opinion for verification is disabled by default, meaning verification relies primarily on code-based checks.
- **Approval gate timeout is fail-closed.** While this is a safety feature, it means that if a user does not respond in