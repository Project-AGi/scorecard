# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution with Evolving Capabilities

## Abstract

Aidon is an experimental autonomous AI agent that takes a user's goal expressed in plain natural language and carries it to completion while keeping a human in the loop for decision-critical actions. Built from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon chains four core capabilities: (1) natural-language and interview-driven intake that produces a verified goal specification; (2) research and recall over web/YouTube sources and the agent's own episodic and knowledge memory, retrieved via hybrid dense/sparse vectors; (3) planning as a directed acyclic graph of steps with deliverables and acceptance criteria, executed in isolated sandboxes with code-based verification, rollback, and bounded repair; and (4) persistence of successful workflows and newly adopted tools/skills so that similar future goals reuse and adapt prior work. Tool and skill acquisition follows a safe pipeline — draft, sandbox-test, scan for unsafe patterns, and adopt only on human approval — and skills progress through a candidate → validated → trusted lifecycle. Every consequential live action passes through a fail-closed human approval gate before execution. This paper describes Aidon's architecture and flow-critical components as captured in the codebase snapshot, along with its capabilities and limitations.

## 1. Introduction

Many people want to use AI to accomplish complex, multi-step tasks but lack the prompt-engineering or procedural guidance needed to steer an agent reliably. Aidon addresses this by letting users drive an autonomous agent through conversation — in a web chat, on WhatsApp or Slack, or on the command line — giving it a goal in everyday language and letting the agent figure out the workflow.

Aidon's contributions are:

- **A goal-driven execution pipeline** that turns a natural-language goal, optionally refined by an interview into a verified specification, into a plan, executes it in isolated sandboxes, verifies outcomes by code, and only then proceeds to live actions.
- **A human-in-the-loop decision gate** so that nothing unverified goes live: sandbox work is verified by code (with an optional, off-by-default model second opinion), only failed steps are repaired (at most three attempts), approval cards fail closed on timeout, and live execution verifies with rollback on failure.
- **Self-growing capabilities** through a tool and skill system: plugins are tested in the sandbox first, scanned for unsafe patterns, and adopted only after human approval; skills follow a candidate → validated → trusted lifecycle, with only trusted skills entering plan prompts.
- **DAG-based workflow storage and adaptation**: plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Successful workflows are persisted, revived for similar goals, and adapted rather than replayed blindly.

Aidon is intentionally lightweight on tokens and time: its memory system recalls prior episodes and knowledge, and successful DAGs are reused and adapted across runs. All code in the repository was written during the hackathon window, and the project remains experimental.

## 2. Related Work

Aidon sits in the broad space of autonomous AI agent systems that combine large language/model reasoning with tool use and memory. Like many agentic frameworks, it decouples planning from execution and uses structured representations (here, directed acyclic graphs) to manage dependencies and deliverables. Its emphasis on sandbox isolation, code-based verification before and after execution, and human approval of consequential actions aligns with safety-oriented agent designs that prioritize guardrails and reversibility over raw autonomy.

Aidon differs in its specific combination of features: an interview mode that converses with the user to produce a verified spec before planning, a skill/plugin system whose adoption is gated by sandbox testing and human approval, fail-closed approval cards, and workflow adaptation from stored DAGs rather than pure replay. It also deliberately minimizes infrastructure: there is no central hosted service; the app, WebUI, local models, memory, and sandbox options run on the user's own machine or server, with only option `al` remote services (e.g., Modal sandboxes, Baseten model inference) sending the data required for those specific features to their providers.

Several design choices reflect practical constraints rather than novel theory: using a fast local model for lightweight conversational turns while reserving the main agentic reasoning model for planning and tool work, and preferring SQLite+FAISS with a Qdrant fallback for memory to keep the memory layer lightweight and configurable.

## 3. Method / Architecture

Aidon's execution flow runs from the user's goal to completion through a sequence of stages. The following describes each stage and the flow-critical components that implement it, in order.

### 3.1 Intake and Mode Selection

The user supplies a goal in natural language via the WebUI, WhatsApp, Slack, or the command line. Aidon supports three modes of operation:

- **Plan mode (default)** — the goal proceeds directly to research and planning.
- **Ask mode** — an interactive interview, conducted in chat rather than through approval cards, asks the user clarifying questions and assembles a verified specification.
- **Execute mode** — the goal runs straight through, optionally guided by an attached spec sheet.

The interview flow is implemented in `src/agentic/interview.py` (`InterviewRunner`), which records the question–answer exchanges and produces a `Spec` in `src/agentic/spec.py`. The `Spec` model can be parsed from an attached Markdown spec sheet (`parse_spec_sheet`), validated (`Spec.verify`), and later reproduced as a spec sheet (`spec_sheet`, `spec_sheet_md`). Budgets embedded in the spec are parsed by `_parse_budget`.

### 3.2 Research and Recall

Before planning, Aidon grounds the goal in facts rather than model assertions. The `Researcher` in `src/agentic/research.py` fetches sources with an allowlist and grant structure, returning a `ResearchReport` of claims backed by `Source` excerpts. Web search is provided via optional Tavily or SearXNG integrations, and YouTube sources are handled through the `src/social/youtube.py` / `src/social/youtube_transcript.py` modules and playground the video-playback capability in `src/capabilities/video.py`.

Recall draws on Aidon's memory framework in `src/memory/`. The `Memory` class (`src/memory/memory.py`) records episodic and short-term conversation points and supports `recall`/`recall_both` over collections using hybrid ranking (`_hybrid_search` in `src/memory/stores.py`), combining dense vectors from the EmbeddingGemma 2 embedder (`src/memory/embedder.py`) with optional sparse (FastEmbed/SPLADE) and keyword vectors, and, at the SQLite layer, uses SQLite for metadata and FAISS for dense indexes, with Qdrant as an optional backend (`src/memory/stores.py`: `SQLiteFaissStore`, `QdrantStore`). An entity graph (`src/memory/entity_graph.py`) and a knowledge base (`src/memory/kb.py`) store structured facts and memory points, and `src/memory/experience.py` ties the experience library and DAG similarity threshold (`dag_similarity_threshold`) to recall for workflow reuse. Only facts present in a source excerpt are retained.

### 3.3 Planning as a DAG

Aidon plans by building a directed acyclic graph rather than a loose task list. The `DAG` class (`src/agentic/dag.py`) manages `DAGNode` entries with dependencies, deliverables, and acceptance criteria, and supports `modify`, `reorder`, `validate`/`validate_strict`, and `topological_order`. The `PlanningMixin` in `src/agentic/planning.py` constructs plans (`_plan`), replans when research changes the picture (`_research_and_replan`), and incorporates failure lessons (`_failure_lessons_note`).

The plan types and execution contracts are defined in `src/agentic/run_types.py` (`Plan`, `Step`, `RunReport`, and constants such as `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`). The `DAG` can be materialized into plan steps via `to_plan_steps`.

### 3.4 Adapting Prior Workflows

Rather than replan everything from scratch, Aidon recalls successful past DAGs and adapts them. `src/agentic/adapt.py` defines `adapt_experience`, which generalizes nodes of a prior experience (`generalize_nodes`), builds a word mapping between the old and new goal (`_word_map`, `distinctive_words`, `goal_shape_for`), and instantiates an adapted template (`instantiate_template`, `adapt_tools_skills`). `src/agentic/dag.py` further supports this through `adapt_dag`, `compose_dags`, and `combine_dags`.

### 3.5 Sandbox Execution

Plans execute in isolated sandboxes. `src/capabilities/sandbox.py` defines the `Sandbox` class, which runs commands with resource limits (memory, CPU time, file size, process count) and configurable backends, preferring isolation when required. The supported backends — Modal Sandbox, Docker, subprocess, and VM over SSH — are documented in the README and selected via configuration.

The only tools the main loop executes directly are sandbox tools registered in `src/capabilities/tools.py` (`ToolRegistry`, `Tool`, `ToolResult`), which operate within the sandbox's workdir. `_run_sandbox` and `_run_workspace` in `src/system/runtime.py` wire the sandbox into a run given the config and run id.

### 3.6 Verification

Aidon verifies by code, not by assertion. `src/agentic/verify.py` provides `verify_plan` and concrete acceptance criteria such as `budget_currency_criteria`, `requested_exact_content_criteria`, and `requested_shopping_item_criteria`. Deliverable text extraction is supported for several formats (PDF, office documents, binary), via `_extract_pdf_text`, `_extract_office_text`, and `_extract_binary_text` in `src/agentic/verify.py` and `src/capabilities/documents.py` / `src/capabilities/ebook.py`.

The model can be enlisted as an optional second opinion (`src/agentic/verifier_model.py`, `_model_verifier_wanted`), which is off by default. A `critic` mode (`src/agentic/critic.py`, `_critic_wanted`, `_resolve_critic_mode`) provides additional structural review. A readiness/plan guard (`src/agentic/plan_guard.py`) and `src/agentic/image_guard.py` gate plan-level and image-related safety checks.

### 3.7 Repair and Retry

Only failed steps are repaired, and the agent retries at most three times (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS` in `src/agentic/run_types.py`). `src/agentic/plan_run.py` (`PlanRunMixin`, `_execute_plan`) coordinates plan-wide validation, repair, and execution. `src/agentic/repair.py` holds the repair logic, and `src/agentic/clef_recovery.py` provides recovery path support. Checkpointing in `src/agentic/dag_executor.py` (`DAGExecutor`) enables crash-resume within a run, with `_set_checkpoint`/`_get_checkpoint` keyed per node.

### 3.8 Human Approval Gate

Before any live action, Aidon presents a decision card to the human. `src/interface/approval.py` defines `ApprovalGate` and `Decision`, with a `timeout_seconds` after which the gate fails closed, and a `policy` determining how approval is requested. Approvals can be given by replying `approve` or `reject` on WhatsApp or Slack, or through the WebUI. `src/interface/preapproval.py` and `src/interface/preapproval_gate.py` handle pre-approval logic, and `src/interface/preapproval_gate.py` / `src/agentic/plan_guard.py` the preflight and live boundaries.

### 3.9 Live Execution and Rollback

Once approved, live actions execute in the chosen backend (`src/capabilities/execution.py`). `src/agentic/plan_execution.py` handles the live phase, which verifies outcomes and rolls back on failure. `src/agentic/run_finalization.py` (`RunFinalizationMixin`) finalizes the run, and `src/agentic/delivery_summary.py` / `src/interface/result_delivery.py` / `src/interface/reply_delivery.py` deliver the result to the user through the configured surface. `src/agentic/plan_run.py` and `src/agentic/run_types.py` define `SIDE_EFFECT_TOOL_WORDS` and `plan_is_reversible` to distinguish reversible sandbox work from live side effects.

### 3.10 The Goal Loop

The central orchestrator is `GoalRunner` in `src/agentic/loop.py`, whose `run` method wires together intake, research, planning, sandbox execution, verification, approval, live execution, and finalization. It consumes a `ModelClient` from `src/system/model_client.py`, a `Sandbox`, an `ApprovalGate`, a `memory` object, a `Governor` (`src/agentic/governor.py`) for conversation-level caps on calls, tokens, and learns, and optional components including a `researcher`, `deep_researcher`, `clef_client` (`src/agentic/clef_client.py`), `acquisition_governor` (`src/capabilities/acquisition_governor.py`), `semantic_router` (`src/agentic/semantic_router.py`), and a `kernel` mode controller (`src/agentic/kernel.py`). Supporting mix-ins handle `ToolDispatchMixin`, `PlanningMixin`, `PlanExecutionMixin`, `PlanRunMixin`, `RunSupportMixin`, and `RunFinalizationMixin`.

### 3.11 Tool, Skill, and Plugin Acquisition

Aidon grows its capabilities through the system in `src/capabilities/plugins.py` and `src/capabilities/skill_library.py`. A plugin is a directory with a manifest and module files. `src/capabilities/plugin_scan.py` scans plugins for blocking patterns (`BLOCKING_TYPES`, `SECRET_RE`, `MAX_PLUGIN_BYTES`) and enforces a capability policy (`_capability_policy`). `src/capabilities/plugin_acceptance.py` (`adoption_gate`, `ask_plugin_approval`) requires human approval before adoption, after which `PluginRegistry.commit_plugin` registers the tools. The `capability_registry` (`src/capabilities/capability_registry.py`) and `capability_lookup` (`src/capabilities/capability_lookup.py`) govern capability lifecycle.

Skills follow a candidate → validated → trusted lifecycle (`src/capabilities/skill_lifecycle.py`), with `LifecycleStore` recording success, failure, and learn events, and `governor_check` capping daily learns. `src/capabilities/skill_import.py` imports skills, `src/capabilities/skill_test_backend.py` conducts sandbox-based skill tests, and `src/capabilities/tool_discovery.py` / `src/capabilities/tool_catalog.py` surface available tools. New skills enter plan prompts only when trusted.

### 3.12 Persistence and Self-Improvement

Successful DAGs are persisted for reuse. `src/agentic/dag_store.py` (`DagStore`) saves DAGs keyed by goal slug with memory, layout, and `merge` support. `src/agentic/experience.py` (and `src/memory/experience.py`) store experience records that power recall-based adaptation. The idle `run_learn_cycle` in `src/agentic/learn_cycle.py` performs self-improvement over the skill library (consolidation, survivor notes, auto-retirement). `src/agentic/file_versions.py` preserves versioned writes within runs.

### 3.13 Memory, Administration, and Observability

Aidon tracks budgets and usage. `src/agentic/budgets.py` and `src/agentic/counting.py` track per-run token and call budgets, and `src/agentic/budgets.py` integrates with the `Governor` which enforces conversation-level caps, records calls/tokens/learns, and fails closed. `src/agentic/trace.py` and `src/agentic/trace_*` provide trace records of the run. `src/agentic/direction.py` / `src/agentic/question_dates.py` record directional metadata, and `src/agentic/elapsed.py` / `src/agentic/metrics.py` record elapsed time and run statistics (`format_run_stats`, `format_elapsed` in `src/agentic/run_types.py`). `src/agentic/autonomy_metrics.py` and `src/interface/autonomy.py` measure the run's autonomy profile. `src/agentic/checkpoint.py` and `src/agentic/resume.py` support checkpointing and resuming interrupted runs.

### 3.14 Model Routing and Interfaces

Aidon routes model calls through `src/system/model_client.py`, which provides a common `ModelClient` interface implemented by `HttpModelClient`, `NativeModelClient`, and `MetaModelAPIClient` (for Baseten-hosted models such as Muse Spark Open), plus a `FakeClient` for testing. `src/system/model_router.py` and `src/agentic/clef_client.py` handle routing to the decision model (Clef 9B) for compact routing and ranking decisions.

User-facing interfaces live in `src/interface/`. `webui.py` / `src/interface/webui_*.py` serve the WebUI (`src/system/cli_webui.py`), `whatsapp.py` and `src/interface/slack_*.py` handle WhatsApp and Slack inbound/outbound, `src/interface/mcp_*.py` provide MCP clients and servers, `src/interface/v1.py` exposes a v1 HTTP API, and `src/interface/triggers.py` / `src/interface/scheduler_loop.py` and `src/interface/scheduler_loop.py` support scheduled and trigger-driven runs. `src/interface/run_control.py` governs run start/stop, and `src/interface/mode_stops.py` controls mode-conditional stop conditions.

### 3.15 Startup and Configuration

`src/system/main.py` is the entry point (`main(argv)`), delegating to `build_parser`/`src/system/cli_parser.py` for CLI mode, `run_webui` for the WebUI, and `src/system/runtime.py` for constructing the sandbox, governor, memory (`_LazyMemory`), researchers, and network gating (`_network_available`, `_scheduled_gate`, `_startup_style`). `src/system/config.py` loads `Config` from environment variables and `.env` (via `load_dotenv`), and `src/system/diagnostics.py` provides diagnostic reporting. Security boundaries and trust policies are documented in the codebase and enforced via `src/capabilities/security_gate.py`, `src/capabilities/security_probe.py`, and `src/capabilities/security_rules/`.

## 4. Evaluation

This section describes what Aidon can do as evidenced by the snapshot. No benchmark numbers, accuracy figures, or speed claims are included, because the snapshot does not provide measurements of any kind; where measurements would be expected, this paper states that they are absent rather than inventing them.

**Intake and specification.** Aidon accepts goals by chat, WhatsApp, Slack, or CLI. It conducts an interview in Ask mode that produces a validated `Spec` (with budget parsing), and it can ingest an attached spec sheet. This is demonstrated by the presence of `InterviewRunner`, `Spec`, `parse_spec_sheet`, and the `mode_stops` / CLI `goal` command entry points.

**Research and recall.** Aidon performs research with source-attributed facts via `Researcher`/`ResearchReport`/`Source`, supports web search (Tavily/SearXNG) and YouTube retrieval, and recalls episodic and knowledge memory using hybrid dense/sparse retrieval with an entity graph. The README confirms the embedding model (EmbeddingGemma 2), FAISS/Qdrant backends, and the knowledge base/redaction components.

**DAG planning and adaptation.** Aidon builds plans as DAGs with dependencies, deliverables, and acceptance criteria, validates them, and adapts recalled workflows to new goals via `adapt_dag`/`adapt_experience`. This is corroborated by `DAG`, `DAGNode`, `dag_from_experience`, and the `DagStore`.

**Sandbox execution with verification.** Sandbox tool execution through `ToolRegistry`, resource-limited `Sandbox` backends, code-based verification criteria in `verify.py`, optional model verification, and a bounded repair loop (three-attempt cap) are all present.

**Human-gated live execution.** The `ApprovalGate` with fail-closed timeout, pre-approval gates, and live-phase verification/rollback are present, with approval accepted via reply on WhatsApp/Slack and the WebUI.

**Self-growing capabilities.** Plugin adoption (manifest + module directory), sandbox testing, scanning for unsafe patterns, human approval, and the candidate → validated → trusted skill lifecycle are implemented.

**Workflow learning.** Successful DAGs are persisted (`DagStore`), experience is recalled for adaptation, and an idle self-improvement cycle (`run_learn_cycle`) consolidates the skill library.

**Voice and media road. The README documents optional speech-to-text (Muse Voice Transcribe), image generation (Muse Image 1.0, approval-gated and credit-aware), voice output (Fish Audio), and segmentation (SAM) as roadmap/integration points, with supporting code in `src/capabilities/voice.py`, `src/capabilities/image_gen.py`, `src/capabilities/sam.py`, and `src/capabilities/video.py`. These are described here as declared integrations documented by the README and corresponding modules; the snapshot does not provide performance measurements for them.

The README states the project showcases four hackathon capabilities (natural-language/interview intake, self-growing tool/skill capabilities, human-in-the-loop decision approval, and DAG workflow generation/adaptation). The implementation is noted as under development, built over a ten-day hackathon, with planned agentic capabilities still to be implemented.

## 5. Limitations

The following limitations are grounded in the snapshot and the project's own documentation; they are things the snapshot shows as absent, incomplete, or explicitly experimental.

- **Under development status.** The README describes Aidon as still under active development, built during a 10-day hackathon, with not all planned agentic capabilities implemented. Nothing here should be read as a production-ready assessment.
- **No measured evaluation numbers.** The snapshot contains no benchmark tables, accuracy figures, token/speed measurements, or latency studies. The `src/agentic/benchmark.py`, `src/agentic/eval.py`, and `src/agentic/autonomy_metrics.py` modules exist, but their existence does not constitute measurement results; no quantitative claims are made in this paper.
- **Adaptation quality is unmeasured.** DAG adaptation via `adapt_dag`/`adapt_experience` is implemented, but the snapshot provides no similarity-threshold tuning results or adaptation accuracy data beyond the presence of `dag_similarity_threshold` in `src/memory/experience.py`.
- **Limited completed integration scope.** Optional media features (image generation, speech-to-text, text-to-speech, segmentation) are documented as declared integrations rather than fully shipped, measured capabilities. The README marks some areas as roadmap (e.g., dedicated live toolset, deterministic plan validation, stronger sandbox backend).
- **Post-hackathon items are not in the repository.** Procedural 3D game-asset generation, a dedicated live toolset, stronger sandbox backend, deterministic plan validation, and the biological simulation layer are explicitly future directions. Small parts of the first two may exist, but none of these are implemented capabilities and should not be counted as such.
- **Sandbox backend defaults.** Isolation uses subprocess/bubblewrap by default; the remote Modal sandbox backend is opt-in, and the snapshot documents only a spike toward a Tier-2 backend behind the isolation seam.
- **No central service; credential management is local.** Aidon runs on the user's machine; remote features (Modal, Baseten, Fish Audio, Gmail, Slack) require the user's own credentials. The reliability and availability of those remote services are outside Aidon's code and not measured here.

## 6. Conclusion

Aidon is an experimental autonomous agent that converts a natural-language goal into a verified specification, plans it as a DAG, executes it in isolated sandboxes with code-based verification and bounded repair, gates live actions through a fail-closed human approval step, and persists successful workflows and newly adopted capabilities for reuse. Its design prioritizes safety and reversibility — sandbox testing before adoption, scanning, human approval, rollback on failure, and fail-closed timeouts — while growing its toolset and skills over time. Built from scratch during a ten-day hackathon and still under development, Aidon demonstrates a complete goal-to-completion pipeline with memory, DAG adaptation, and human-in-the-loop decision-making, and it explicitly documents what remains as future work.

## References

- **Aidon README** (`README.md`) — project overview, hackathon context, capability summary, model stack, quickstart, and roadmap. The source of the four showcased capabilities and the experimental status statements used throughout this paper.
- **Aidon source tree** (`src/` layout, as pinned in the snapshot) — directory structure and 24 flow-critical file signatures, providing the component-level basis for the architecture description in Section 3.
- **Aidon source signatures** (pinned snapshot of `src/system/`, `src/agentic/`, `src/capabilities/`, `src/memory/`, `src/interface/`, `src/social/`) — the `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/verify.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, `src/interface/approval.py`, and many other files whose signatures were described in the pinned snapshot.
- **Aidon repository** (`https://github.com/OppaAI/Aidon`) — the full Aidon codebase referenced in the README badges and links.
- **Aidon run order and architecture documentation** (`docs/ARCHITECTURE.md`, `docs/FEATURES.md`, `docs/SECURITY.md`, `docs/USAGE.md`, `docs/ROADMAP.md`, referenced in the README) — the documented run order, feature diagrams, security boundaries, usage, and post-hackathon roadmap sections cited for the limitations in Section 5.