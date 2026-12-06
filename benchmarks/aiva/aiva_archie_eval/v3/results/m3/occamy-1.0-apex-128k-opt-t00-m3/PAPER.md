# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution with Adaptive DAG Workflows

## Abstract

Aidon is an autonomous AI agent designed for safe, verifiable goal execution. Built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon accepts a goal expressed in natural language and autonomously plans, executes, verifies, and learns from the workflow. The agent supports three operational modes — Plan (default), Ask (a guided interview that produces a verified specification), and Execute — and operates through chat, WhatsApp, Slack, or the command line. Its execution pipeline follows a seven-stage flow: mode selection, research and recall, DAG-based planning, sandboxed execution with code verification, human approval gating, live execution with rollback, and post-run learning. Aidon's distinguishing design principles are (1) keeping a human in the loop for every consequential decision via fail-closed approval cards, (2) verifying results by code rather than model assertion, (3) adapting previously successful workflows to new goals through DAG adaptation, and (4) growing its own capabilities through a sandbox-tested, human-approved plugin and skill system with a candidate → validated → trusted lifecycle. The system is self-hosted with no central Aidon service; data remains on the user's machine unless remote backends (e.g., Modal for sandboxing or inference) are explicitly selected.

## Introduction

Many users wish to leverage AI for complex, multi-step tasks but lack the expertise to write effective prompts or guide an agent through the necessary steps. Aidon addresses this gap by enabling goal expression in plain natural language while the agent autonomously determines the workflow required to accomplish it. The system was developed as a hackathon project over ten days and remains under active development.

The primary contributions of Aidon are:

1. **A goal-execution pipeline** that progresses from natural language goal intake through research, DAG-based planning, sandboxed execution, human approval, live execution, and learning — with verification at each stage.
2. **An adaptive DAG workflow representation** where plans are directed acyclic graphs encoding steps, deliverables, dependencies, and acceptance criteria, rather than loose task lists. Successful workflows are persisted and can be recalled and adapted to similar future goals.
3. **A human-in-the-loop approval gate** that requires human consent before any consequential live action, with fail-closed timeout behavior and multi-surface approval (chat, WhatsApp, Slack).
4. **A capability growth system** in which the agent can draft, sandbox-test, and adopt new tools and skills, with safety scanning and human approval gating. Skills follow a staged lifecycle before entering plan prompts.
5. **A verifiable execution model** where sandboxed steps are verified by code (with an optional, off-by-default model second opinion), only failed steps are repaired (capped at three attempts), and live actions include rollback on failure.

## Related Work

Aidon sits within the broader landscape of autonomous AI agent systems. Like many contemporary agentic frameworks, it decomposes goal execution into planning, tool use, and verification phases. However, rather than citing specific prior systems — which are outside the scope of this snapshot — we note that Aidon's design choices diverge from typical agent architectures in several respects: it prioritizes human approval gating as a hard boundary before live actions, uses code-based verification rather than relying on model self-assessment, represents plans as adaptive DAGs with dependency tracking, and treats capability acquisition (tool/skill creation) as a first-class, lifecycle-governed process. The system's emphasis on self-hosting and local data retention also distinguishes it from agent platforms that depend on central hosted services.

## Method / Architecture

Aidon's architecture follows a sequential goal-execution pipeline. The following describes every step of the flow from the user's goal to completion, as documented in the repository README and reflected in the source tree.

### 7.1 Mode Selection

The user provides a goal in natural language. Aidon supports three modes:

- **Plan mode (default):** The agent researches, plans, and executes autonomously with human approval gates.
- **Ask mode:** The agent conducts a guided interview with the user to fill in missing details, producing a verified specification before planning. An attached spec sheet can also supply requirements directly.
- **Execute mode:** The agent runs the goal straight through without interview or extended planning.

The mode selection is reflected in the `GoalRunner` constructor, which accepts a `mode` parameter, and in the `InterviewRunner` class, which handles the Ask mode interview flow.

### 7.2 Research and Recall

Once the mode is selected, Aidon performs research and recall. The `Researcher` class fetches facts from web sources (with an allowlist of permitted URLs) and YouTube, producing a `ResearchReport` with source-attributed facts rather than model assertions. Concurrently, the memory system performs hybrid recall over past episodes and knowledge bases using dense (EmbeddingGemma 2) and sparse (keyword or FastEmbed/SPLADE) retrieval, ranked via reciprocal rank fusion. The `PlanningMixin._research_and_replan` method integrates research findings into the plan.

### 7.3 DAG-Based Planning

Aidon represents plans as directed acyclic graphs (DAGs) rather than linear task lists. The `DAG` class (`dag.py`) manages nodes (`DAGNode`) with dependencies, deliverables, and acceptance criteria. The `PlanningMixin._plan` method constructs the initial DAG. The DAG structure encodes what depends on what and defines what "done" means for each step via deliverables and acceptance criteria. The `verify.py` module provides code-based verification criteria (e.g., budget currency checks, exact content matching, shopping item verification) that are applied to deliverables.

### 7.4 Sandbox Execution with Code Verification

The DAG is executed in an isolated sandbox. The `Sandbox` class (`sandbox.py`) runs commands in an isolated working directory with configurable resource limits (memory, CPU, file size, CPU seconds) and supports multiple backends: Modal Sandbox, Docker, subprocess (Bubblewrap), or a VM over SSH. The `DAGExecutor` class (`dag_executor.py`) executes the DAG with crash-resume checkpoints, supporting both sequential and parallel execution.

Verification occurs at each step: the `verify_plan` function and criterion functions in `verify.py` check deliverables by code (e.g., parsing PDFs, extracting office document text, validating currency amounts). Only failed steps are repaired, with a cap of three total attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS` in `run_types.py`). An optional model-based second opinion (`verifier_model.py`) is off by default.

### 7.5 Human Approval Gate

Before any live (non-sandboxed) action, the `ApprovalGate` (`interface/approval.py`) presents a decision card to the user. The gate fails closed on timeout — if the user does not respond within the configured `timeout_seconds`, the decision defaults to rejection. Approvals can be given by replying "approve" or "reject" on WhatsApp or Slack. The `Decision` type encodes the human's choice. This gate ensures that "nothing unproven goes live" and that the agent's autonomy never outruns the owner's consent.

### 7.6 Live Execution with Rollback

Once approved, the `PlanRunMixin._execute_plan` method (in `plan_run.py`) executes the approved steps in the live environment. The `run_finalization.py` module handles post-execution cleanup and finalization. If a live action fails, the system performs rollback. The `plan_is_reversible` function in `run_types.py` determines whether a plan step can be rolled back.

### 7.7 Learning and Workflow Persistence

After a successful run, Aidon persists the DAG and any new skills. The `DagStore` (`dag_store.py`) provides a file-based library for saving DAGs keyed by goal slug. The `adapt.py` module enables adaptation of past workflows to new goals: `adapt_experience` generalizes nodes from a past experience, builds a word mapping between the old and new goal, and instantiates a template DAG for the new goal. The `dag_similarity_threshold` in `memory/experience.py` governs when past workflows are recalled as candidates for adaptation.

The `learn_cycle.py` module runs an idle self-improvement cycle over the skill library, consolidating skills and retiring low-value ones. The `LifecycleStore` (`skill_lifecycle.py`) tracks skills through their candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### 7.8 Capability Growth: Tools and Skills

Aidon can draft, sandbox-test, and adopt new tools and skills. The plugin system (`plugins.py`, `plugin_scan.py`, `plugin_generation.py`, `plugin_acceptance.py`) handles this:

- A **tool plugin** is a directory containing a manifest and module files.
- Plugins are first tested in the sandbox (`plugin_scan.py` scans for unsafe patterns, `BLOCKING_TYPES` and `SECRET_RE` define safety rules).
- Adoption requires human approval via `ask_plugin_approval` and `commit_plugin`.
- Once adopted, tools are usable immediately in the current run and in all subsequent goals.
- **Skills** follow a candidate → validated → trusted lifecycle managed by `LifecycleStore`. Only trusted skills enter plan prompts.

The `capability_interview.py` and `capability_triage.py` modules handle capability discovery and interview-based capability specification.

### 7.9 Memory and Knowledge System

The memory system (`memory/memory.py`, `memory/stores.py`) provides episodic, semantic, and knowledge-base storage. The `Memory` class wraps an `Embedder` (EmbeddingGemma 2 via Sentence Transformers and PyTorch) and a pluggable store backend. Store options include `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore` (SQLite + FAISS for dense vectors), and `QdrantStore`. The `EntityGraph` (`entity_graph.py`) and `KB` (`kb.py`) provide structured knowledge representation. The `Experience` and `failure_lessons.py` modules capture lessons from past runs for future planning.

### 7.10 Model Routing and Infrastructure

The `ModelClient` interface (`model_client.py`) abstracts the underlying model provider. Implementations include `HttpModelClient` (generic HTTP), `NativeModelClient` (native API), and `MetaModelAPIClient` (Meta Model API). The `model_router.py` routes requests to appropriate models. The `ClefClient` (`clef_client.py`) handles routing and ranking decisions via Clef 9B on Modal. The `Governor` (`governor.py`) enforces file-based caps on calls, tokens, and learns per conversation, failing closed when limits are reached.

### 7.11 Interface Layer

The interface layer (`interface/`) supports multiple surfaces: a WebUI (`webui.py` with associated pages and components), a conversational CLI (`repl.py`, `cli_parser.py`), WhatsApp (`whatsapp.py`), and Slack (`slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`). The `v1.py` module exposes a REST API, and `mcp_server.py`/`mcp_client.py` provide MCP (Model Context Protocol) integration. The `triggers.py` and `scheduler_loop.py` modules support scheduled and trigger-based execution.

## Evaluation

Aidon's capabilities, as described in the snapshot, are evaluated here honestly based solely on the provided codebase and documentation. No benchmark numbers, accuracy figures, or speed claims are made, as the snapshot contains no such measurements.

**Natural language goal intake and interview.** Aidon accepts goals in plain natural language via chat, WhatsApp, Slack, or CLI. In Ask mode, the `InterviewRunner` conducts a guided interview to produce a verified `Spec` (`spec.py`), which is parsed from a spec sheet or built interactively. The `Spec.verify` method validates the specification.

**DAG-based planning and execution.** The `DAG` class supports node addition, removal, modification, reordering, and validation (including strict validation). Plans are represented with steps, deliverables, and acceptance criteria. The `DAGExecutor` executes the DAG with checkpoint-based crash recovery.

**Sandboxed execution.** The `Sandbox` class isolates command execution with resource limits and supports multiple backends (Modal, Docker, subprocess/Bubblewrap, SSH to VM). The `ToolRegistry` (`tools.py`) manages sandbox-executed tools.

**Code-based verification.** The `verify.py` module provides verification criteria checkable by code, including budget currency validation, shopping item verification, and exact content matching. It includes utilities for extracting text from PDFs and office documents.

**Human approval gating.** The `ApprovalGate` presents decision cards and fails closed on timeout. Approvals can be given via reply on WhatsApp or Slack.

**Workflow adaptation.** The `adapt.py` module generalizes past DAGs to new goals via word mapping and template instantiation. The `DagStore` persists and retrieves DAGs. The `dag_similarity_threshold` determines recall eligibility.

**Capability growth.** The plugin system (`plugins.py`, `plugin_scan.py`) enables drafting, sandbox-testing, and adopting new tools with human approval. The `skill_lifecycle.py` module manages the candidate → validated → trusted skill lifecycle.

**Memory and recall.** The `Memory` class with `SQLiteFaissStore` or `QdrantStore` provides hybrid dense/sparse retrieval. Episodic and semantic memory are supported, with retention and pruning policies (`retention.py`).

**No benchmark measurements are reported in the snapshot.** The README notes that the project is "still under active development" and that "not all planned agentic capabilities are implemented yet." The `ROADMAP.md` (referenced but not included in the snapshot) distinguishes between built, not-built, and post-hackathon items.

## Limitations

Based on the snapshot, Aidon has the following limitations:

1. **Incomplete agentic capabilities.** The README explicitly states that "not all planned agentic capabilities are implemented yet" and that the codebase was built during a 10-day hackathon. The `ROADMAP.md` (referenced but not in the snapshot) documents items that are "NOT built, NOT demoed."

2. **No procedural 3D game-asset generation.** The roadmap lists this as a post-hackathon idea. Cube, sphere, and cylinder primitives exist, but a game maker asking for an arbitrary crate, chair, or sword receives no usable mesh yet.

3. **No dedicated live toolset subsystem.** Individual live tools exist (e.g., YouTube, webcam), but a dedicated live toolset subsystem distinct from sandbox tools is not yet implemented.

4. **No deterministic plan validation.** The roadmap lists "deterministic plan validation" (a canonical plan format plus a cross-file validator ensuring plan, ledger, and deliverables agree by code before approval) as a future item, not yet built.

5. **Sandbox backend is not yet Tier-2.** The roadmap mentions a "stronger sandbox backend (spike)" as a future item, with bubblewrap staying default until probes indicate otherwise.

6. **Model verifier is off by default.** The optional model-based second opinion for verification (`verifier_model.py`) is disabled by default, meaning verification relies primarily on code-based criteria.

7. **No central service; self-hosted only.** Aidon runs on the user's machine or server. While this keeps data local, it means remote capabilities (Modal sandbox, Clef inference, Fish Audio TTS) require the user to configure those services themselves.

8. **No benchmark numbers reported.** The snapshot contains no accuracy, speed, or efficiency benchmark results. Claims about performance are absent.

9. **3D avatar viewer is optional and not core.** The Three.js/three-vrm integration for the 3D avatar viewer is listed as an optional integration, not a core capability.

## Conclusion

Aidon is an autonomous AI agent that accepts natural language goals and executes them through a seven-stage pipeline: mode selection, research and recall, DAG-based planning, sandboxed execution with code verification, human approval gating, live execution with rollback, and learning. Its key design contributions are (1) adaptive DAG workflows that are persisted and re-adapted across goals, (2) a fail-closed human approval gate ensuring human consent precedes every consequential live action, (3) code-based verification rather than model assertion, and (4) a lifecycle-governed system for growing capabilities through sandbox-tested, human-approved tools and skills. The system is self-hosted, with local data retention and optional remote backends for sandboxing and inference. Built during a 10-day hackathon, Aidon remains under active development, with several planned capabilities (deterministic plan validation, dedicated live toolset, procedural 3D asset generation) scheduled for post-hackathon implementation.

## References

1. **Aidon README** — `README.md` in the OppaAI/Aidon repository (commit 5ecbbdec, 2026-11-04). Describes the project's purpose, four hackathon capabilities, model stack, quickstart, and roadmap. Available at: https://github.com/OppaAI/Aidon

2. **Aidon source tree** — `src/` directory listing (commit 5ecbbdec, 2026-11-04). Shows the modular layout: `system/`, `memory/`, `agentic/`, `interface/`, `capabilities/`, `social/`, and `docker/`.

3. **Aidon core structure (v1 snapshot)** — Signature-level view of 24 flow-critical files in `src/`, including `system/main.py`, `system/model_client.py`, `system/config.py`, `system/runtime.py`, `agentic/loop.py`, `agentic/interview.py`, `agentic/spec.py`, `agentic/research.py`, `agentic/planning.py`, `agentic/dag.py`, `agentic/adapt.py`, `agentic/dag_executor.py`, `agentic/plan_run.py`, `agentic/verify.py`, `agentic/dag_store.py`, `agentic/learn_cycle.py`, `agentic/governor.py`, `memory/memory.py`, `memory/stores.py`, `capabilities/sandbox.py`, `capabilities/tools.py`, `capabilities/plugins.py`, `capabilities/skill_lifecycle.py`, and `interface/approval.py`.

4. **Aidon documentation** — Referenced guides including `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md` (referenced in README; contents not included in snapshot).

5. **Aidon DeepWiki** — Community-maintained documentation at https://deepwiki.com/OppaAI/Aidon (referenced in README).

6. **Aidon license** — Apache-2.0 (referenced in README badge).