# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution via Adaptive DAG Workflows

## Abstract

Aidon is an autonomous AI agent for safe, verifiable goal execution, built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It addresses a common barrier to AI-assisted work: many users have goals they want accomplished but lack the prompt-engineering skill to guide an agent step by step. Aidon closes this gap by accepting goals in plain natural language, optionally interviewing the user to produce a verified specification, researching with sourced facts, planning the work as a directed acyclic graph (DAG) of steps with deliverables and acceptance criteria, executing in isolated sandboxes, and routing every consequential live action through human approval before execution. Its agentic reasoning engine is Meta's Muse Spark Open model; supporting models include Llama 3.2 for local front-end chat, Muse Image 1.0 for optional image generation, Muse Voice Transcribe for speech-to-text, SAM for segmentation, Fish Audio for text-to-speech, Clef 9B for compact routing and ranking decisions, and EmbeddingGemma 2 for dense retrieval. Memory is hybrid: SQLite plus FAISS with an optional Qdrant backend. Aidon grows its own capabilities — tools, skills, and plugins are drafted, sandbox-tested, scanned for unsafe patterns, and adopted only after human approval, with skills following a candidate-to-validated-to-trusted lifecycle. After successful runs, workflows are persisted as DAGs and can be recalled and adapted to similar future goals, reducing repeated planning. Aidon runs entirely on the user's own machine or server with no central hosted service; Modal is an optional remote sandbox and inference backend. The project is experimental and under active development.

## 1. Introduction

A large and growing number of people want to use AI to accomplish complex, multi-step tasks, yet effective use of current agents still demands skills many users do not have: writing good prompts, decomposing a goal into steps, validating intermediate results, and deciding when work is actually complete. Aidon was created to address this problem directly — to let a user state a goal in everyday language and let the agent figure out the workflow, using as little time and tokens as possible, while keeping the human in control of consequential decisions.

Aidon's contributions, as realized in this snapshot, are:

- **Natural-language and interview-driven input.** A user can drive the agent by talking, typing, or attaching a spec sheet. In the default Plan mode the agent proceeds directly; in Ask mode it conducts a guided interview that produces a verified specification before any planning occurs.
- **Sourced research.** Rather than relying on model assertions, Aidon conducts web and YouTube research and attaches sources to its findings.
- **DAG-based planning.** Plans are directed acyclic graphs whose nodes carry steps, dependencies, deliverables, and acceptance criteria — not loose task lists.
- **Sandboxed, verified execution.** Work runs in isolated sandboxes (Modal, Docker, Bubblewrap, subprocess, or SSH-targeted VMs). Deliverables are checked against acceptance criteria by code, with an optional model second opinion. Only failed steps are repaired, bounded to a maximum number of attempts.
- **Human-in-the-loop approval.** A single decision card gates every live action, failing closed on timeout. Approvals can be given in chat, or by replying `approve` / `reject` on WhatsApp or Slack.
- **Capability growth.** Tools and skills are created, tested in the sandbox, scanned for unsafe patterns, and adopted only on human approval; trusted skills then enter plan prompts in future runs.
- **Workflow memory and adaptation.** Successful workflows are persisted as DAGs and recalled and adapted to similar goals, so repeated planning work is reduced over time.
- **Self-hosted and portable.** There is no central Aidon-hosted service; the app, WebUI, local models, and memory run on the user's own machine, with Modal as an optional remote backend.

## 2. Related Work

Aidon sits within the broader area of autonomous AI agents that aim to execute open-ended user goals. It shares lineage with earlier general-purpose agent frameworks that decompose goals into executable steps and with systems that emphasize human oversight of autonomous action. Its emphasis on verified, evidence-backed research rather than ungrounded model assertions aligns with the broader retrieval-augmented and tool-using agent literature. Its capability-growth mechanism — drafting tools, testing them in a sandbox, scanning for safety, and adopting only on human approval — relates to work on extensible agent toolkits and plugin systems. Its use of DAG-structured plans with dependencies and deliverables connects to workflow and orchestration approaches in agentic systems.

Aidon differs from many prior agents in its specific combination of priorities: an interview-first interface for non-technical users, a strict isolation seam with fail-closed approval gating, code-based verification of deliverables, and a file-based memory of adapted DAG workflows. It is worth noting that Aidon was built during a 10-day hackathon and remains experimental; several planned agentic capabilities are not yet implemented. This paper describes only what is present in the pinned codebase snapshot.

## 3. Method / Architecture

This section describes Aidon's goal-execution pipeline in order, from the user's goal to completion, following the flow-critical components in `src/`.

### 3.1 Entry and configuration

The system entry point is `src/system/main.py` (`main`), which constructs the runtime environment, loads configuration, and hands control to the goal loop. `src/system/config.py` (`Config`) loads settings from the environment and a `.env` file, establishing the Aidon home directory, working directory, library directory, and ingest path. `src/system/runtime.py` provides shared construction helpers — the memory instance (`_make_memory`), the governor (`_make_governor`), the sandbox (`_run_sandbox`), the web researcher (`_make_web_researcher`), and the deep-researcher factory (`make_deep_researcher`) — used by both the CLI and the WebUI startup paths.

### 3.2 Model abstraction

`src/system/model_client.py` defines a single chat interface (`ModelClient`) behind which any model can sit. Concretes include `HttpModelClient`, `NativeModelClient`, and `MetaModelAPIClient` (the latter for Meta's Model API used by Muse Spark Open, Muse Image 1.0, and Muse Voice Transcribe). `FakeClient` supports testing and demo modes. This unification lets Aidon route lightweight conversational turns to a local, cheap model and agentic planning and tool work to the reasoning model.

### 3.3 Mode selection

On receiving a goal, Aidon chooses one of three modes:

- **Plan mode (default):** the agent proceeds to research and planning immediately.
- **Ask mode:** the agent first conducts a guided interview to fill in missing details, producing a verified spec before planning.
- **Execute mode:** the agent runs straight through from an attached spec sheet or the goal alone.

Mode selection is handled within the goal loop (`src/agentic/loop.py`, `GoalRunner`), which also supports an attached spec sheet as an alternative requirements source.

### 3.4 Interview and verified specification

In Ask mode, `src/agentic/interview.py` (`InterviewRunner`) conducts a bounded, turn-taking interview in chat. It can also load an attached spec sheet (`load_attached_spec`). The interview produces a `Spec` (`src/agentic/spec.py`), which carries placeholders, budget fields, and acceptance-relevant details. `Spec.verify` validates the specification, and `spec_sheet`/`spec_sheet_md` render it as a human-readable sheet. Only a verified spec advances to planning.

### 3.5 Research with sources

`src/agentic/research.py` (`Researcher`) performs research with facts anchored to sources. It fetches URLs (with an allowlist, grant checks, and optional local-fetch control), runs parallel tool calls, and returns a `ResearchReport` containing `Source` objects. The research phase also integrates hybrid recall over past episodes and knowledge base entries. `src/agentic/research_allow.py` and `src/agentic/research_cache.py` govern what may be researched and cache results to reduce repeated calls. A deep-research mode (`make_deep_researcher`, invoked via `src/agentic/deep_research.py`) provides a more thorough research pass when configured.

### 3.6 Planning as a DAG

Planning is coordinated by `src/agentic/planning.py` (`PlanningMixin._plan`), which constructs a `Plan` (`src/agentic/run_types.py`) and its DAG (`src/agentic/dag.py`). The DAG is a collection of `DAGNode` objects, each describing a step, its arguments, deliverable, dependencies (`depends_on`), and acceptance criteria. `DAG.validate` / `DAG.validate_strict` check structural integrity; `topological_order` determines execution order. The planner incorporates research context, failure lessons from past runs (`_failure_lessons_note`), and skill/tool availability. If research reveals the plan is inadequate, `_research_and_replan` replans, up to a bounded number of replans (`MAX_REPLANS`).

### 3.7 Capability triage and tool/skill acquisition

Before and during planning, Aidon determines which tools and skills are needed. `src/agentic/capability_triage.py` and `src/agentic/capability_int