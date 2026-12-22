# Aidon: A Safe, Verifiable Autonomous Agent for Natural-Language Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent that accepts a user's goal in plain natural language—via chat, WhatsApp, Slack, or the command line—and executes it through a structured pipeline of planning, sandboxed execution, code-based verification, human approval, live execution, and learning. The agent represents plans as directed acyclic graphs (DAGs) of steps with explicit dependencies, deliverables, and acceptance criteria, rather than as flat instruction lists. Execution occurs first in an isolated sandbox (Modal, Docker, Bubblewrap, or a remote VM over SSH), where each step is verified by code against its acceptance criteria; only failed steps are repaired, bounded to at most three attempts. Before any consequential live action, a fail-closed approval gate requires explicit human consent, which can be given through the same messaging channels. Successful workflows are persisted as DAGs and new skills, enabling recall and adaptation for similar future goals. The agent can also grow its own capabilities by drafting, sandbox-testing, scanning, and—upon human approval—adopting new tool plugins and skills that follow a candidate-to-trusted lifecycle. Memory is maintained through a hybrid dense-and-sparse vector store (SQLite+FAISS or Qdrant) with EmbeddingGemma 2 embeddings, supporting episodic recall, knowledge-base retrieval, and experience-based workflow adaptation. The primary reasoning engine is Muse Spark Open (via the Baseten API), supplemented by a local Llama 3.2 front-end for lightweight conversation, a Clef 9B decision model for routing, and optional Muse Image and Muse Voice Transcribe for multimodal input. All code was written from scratch during a ten-day hackathon (October 26–November 4, 2026); the system is explicitly experimental, and not all planned capabilities are implemented.

## 1. Introduction

A persistent barrier to the practical use of large language models (LLMs) for complex, multi-step tasks is the gap between a user's intent and the precise, structured prompt or workflow required to realize it. Most users lack the experience to decompose a goal into ordered sub-tasks, specify acceptance criteria, select appropriate tools, and manage the execution and verification of each step. Existing agent frameworks often require the user to supply a detailed plan or to interact through a developer-oriented interface, limiting accessibility to non-technical users.

Aidon addresses this gap by letting the agent itself discover the workflow. The user supplies a goal in natural language; the agent interviews the user (if needed) to fill in missing details, researches the relevant domain, constructs a DAG plan with explicit dependencies and acceptance criteria, executes the plan in an isolated sandbox, verifies each step by code, presents a single approval card to the user before any live action, executes only what was approved, and persists the successful workflow for future reuse. The design philosophy is "safe by construction": nothing unproven goes live, autonomy is bounded by human consent, and verification is evidence-based rather than assertion-based.

The contributions of this paper are: (1) a description of Aidon's end-to-end goal-execution pipeline, from natural-language intake through DAG planning, sandboxed execution, code-based verification, human approval, live execution, and learning; (2) an account of the agent's self-growing capability mechanism, in which new tools and skills are drafted, sandbox-tested, security-scanned, and adopted only upon human approval; (3) a description of the hybrid memory and workflow-recall system that enables adaptation of past successful DAGs to new goals; and (4) an honest assessment of the system's current capabilities and limitations, grounded in the pinned codebase snapshot.

## 2. Related Work

Aidon belongs to the broader family of autonomous agent systems that combine LLM-based reasoning with tool use, planning, and memory. We situate it relative to general approaches without citing specific papers.

**LLM-based agents and tool use.** A large body of work explores using LLMs to select and invoke external tools (web search, code execution, file manipulation) in a loop. Aidon shares this general pattern but distinguishes itself by requiring that all tool execution first occur in an isolated sandbox and be verified by code before any live effect, and by gating all consequential actions behind an explicit human approval step.

**Planning and workflow representation.** Some agent systems represent plans as linear sequences of steps or as free-form text. Aidon uses a DAG representation with explicit node dependencies, deliverables, and acceptance criteria, and provides topological ordering, parallel execution of independent nodes, and crash-resume checkpoints. The DAG is also the unit of persistence and recall: successful workflows are stored and can be adapted to new goals through word-level generalization and model-assisted instantiation.

**Memory and retrieval-augmented agents.** Many agent systems maintain a vector store of past interactions or knowledge. Aidon's memory framework combines dense embeddings (EmbeddingGemma 2) with optional sparse retrieval (FastEmbed/SPLADE or keyword vectors) in a hybrid ranking scheme (reciprocal rank fusion), stored in SQLite+FAISS or Qdrant. It distinguishes episodic memory (conversation history), knowledge-base entries, and experience records (successful DAGs with associated skills), and applies retention-based pruning.

**Human-in-the-loop and safety.** Several agent frameworks include confirmation steps for high-risk actions. Aidon's approval gate is fail-closed: if the user does not respond within a timeout, the action is denied. The gate is integrated into the same messaging channels (WhatsApp, Slack, WebUI, CLI) through which the user interacts with the agent, lowering the friction of consent.

**Self-modifying agents.** The idea of an agent that writes and adopts its own tools or skills has been explored in various forms. Aidon implements a concrete lifecycle: a plugin is a directory with a manifest and module files; it is sandbox-tested, scanned for unsafe patterns (blocking AST node types, secret patterns, size limits), and adopted only after human approval. Skills follow a candidate → validated → trusted progression, and only trusted skills are injected into plan prompts.

We note that Aidon is an experimental system built in ten days; it does not claim to subsume or outperform any prior system. The related-work discussion above is intended to place Aidon's design choices in context, not to assert a specific technical delta over any named prior work.

## 3. Method and Architecture

This section describes Aidon's goal-execution pipeline in the order it runs, from the user's initial goal to completion and learning. The description is grounded in the pinned snapshot of the codebase (commit 5ecbbdec, 2026-11-04).

### 3.1 System Overview and Entry Points

Aidon has no central hosted service. The user runs the application on their own machine or server. Entry points include:

- **WebUI** at `http://127.0.0.1:8765/`, launched via `./launch.sh`.
- **Command-line interface** via `./launch.sh --cli` or `python -m src.system.main goal "..."`.
- **Messaging surfaces**: WhatsApp and Slack, through the `src/interface/` messaging and Slack modules.

The entry point is `src/system/main.py`, which parses CLI arguments, loads configuration from `src/system/config.py` (environment variables and a `.env` file under the Aidon home directory), constructs the model client, sandbox, memory, governor, and other runtime components via helpers in `src/system/runtime.py`, and dispatches to the `GoalRunner` in `src/agentic/loop.py`.

### 3.2 Model and Infrastructure Stack

Aidon uses a multi-model architecture:

- **Primary agentic reasoning**: Muse Spark Open, served through the Baseten API. This model handles goal understanding, interviewing, plan and DAG construction, workflow recall and adaptation, step repair, and result verification. A `MetaModelAPIClient` in `src/system/model_client.py` provides the HTTP interface.
- **Front-end chat**: Llama 3.2, served locally through Ollama, handles lightweight conversational turns to keep expensive Muse Spark calls focused on agentic work.
- **Decision routing**: Clef 9B, served via Modal, handles compact routing and ranking decisions including intent routing and workflow selection. The `ClefClient` and related modules in `src/agentic/` (clef_client.py, clef_router.py, clef_dag.py, clef_validate.py, clef_recovery.py) implement this layer.
- **Image generation**: Muse Image 1.0, used as a tool (not as the agent) for workflows that require image generation or editing, through the same API endpoint as the chat model.
- **Speech-to-text**: Muse Voice Transcribe, via a transcribe tool.
- **Text-to-speech**: Fish Audio.
- **Segmentation**: SAM, via the Meta Model API Responses API, for video editing.
- **Embeddings**: Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch.
- **Sandbox and compute**: Modal (remote sandbox and Clef inference), Docker, Bubblewrap (local), or a VM over SSH.
- **Search**: Tavily or SearXNG for web search; YouTube Data API for video search and transcripts.
- **Browser automation**: Playwright MCP.
- **Other integrations**: Gmail API, Slack API, GitHub tools, FFmpeg, Pillow, Three.js/three-vrm for an optional 3D avatar viewer.

The `ModelClient` interface in `src/system/model_client.py` abstracts over these backends, with concrete implementations `HttpModelClient`, `NativeModelClient`, and `MetaModelAPIClient`, all exposing `chat`, `chat_stream`, and `chat_response` methods.

### 3.3 Step 1: Intake and Mode Selection

The user provides a goal in natural language. The system supports three modes:

- **Plan mode** (default): The agent proceeds directly to research and planning.
- **Ask mode**: A guided interview (`src/agentic/interview.py`, `InterviewRunner`) asks the user clarifying questions in chat to fill in missing details, producing a verified specification (`Spec` in `src/agentic/spec.py`). The spec is a structured dataclass with fields for the goal, constraints, budget, deliverables, and acceptance criteria. The user can also attach a spec sheet (a Markdown document) that is parsed by `parse_spec_sheet`.
- **Execute mode**: The agent runs straight through without the interview phase.

The `CapabilityInterviewMixin` in `src/agentic/capability_interview.py` and the `capability_triage.py` module support the interview flow. The `intake.py` and `intake_schema.py` modules handle initial goal parsing.

### 3.4 Step 2: Research and Recall

Before planning, the agent gathers context:

- **Web research**: The `Researcher` class in `src/agentic/research.py` performs real research by fetching URLs (with redirect blocking via `_NoRedirect`), extracting text, and producing a `ResearchReport` with `Source` entries. The `deep_research.py` and `research_agents.py` modules extend this with multi-agent research. The `research_cache.py` module caches results. The `research_allow.py` module enforces an allowlist of permitted sources.
- **Memory recall**: The `Memory` class in `src/memory/memory.py` supports `recall` and `recall_both` (episodic + knowledge) queries. The `PlanningMixin._memory_context` method in `src/agentic/planning.py` queries memory with variants of the goal to retrieve relevant past episodes and knowledge. The `experience.py` module in `src/memory/` stores successful DAGs and associated skills for workflow recall.
- **Failure lessons**: The `failure_lessons.py` module in `src/memory/` records past failures so the planner can avoid repeating them. The `PlanningMixin._failure_lessons_note` method injects these into the planning context.

The research and recall results are passed as context to the planning phase.

### 3.5 Step 3: Planning and DAG Construction

The `PlanningMixin._plan` method in `src/agentic/planning.py` constructs a plan using the primary model (Muse Spark Open). The plan is represented as a `Plan` (defined in `src/agentic/run_types.py`) containing a list of `Step` objects, each with a description, expected deliverable, acceptance criteria, and dependencies.

The plan is also represented as a `DAG` (in `src/agentic/dag.py`), a collection of `DAGNode` objects with explicit `depends_on` edges. The DAG supports:

- **Topological ordering** (`topological_order`) to determine execution order.
- **Level computation** (`compute_levels`) to identify nodes that can execute in parallel.
- **Validation** (`validate`, `validate_strict`) to check structural consistency.
- **Adaptation** (`adapt_dag`, `compose_dags`, `combine_dags`) to modify a saved workflow for a new goal.
- **Conversion to plan steps** (`to_plan_steps`) for the execution loop.

If the initial plan is insufficient, the `_research_and_replan` method triggers additional research and a revised plan, bounded by `MAX_REPLANS`.

The `planner.py` and `plan_guard.py` modules provide additional planning logic and guardrails. The `direction.py` module helps the agent maintain focus on the user's goal. The `think_effort.py` module controls the reasoning depth (think effort) for model calls.

### 3.6 Step 4: Sandbox Execution

Execution occurs in an isolated environment. The `Sandbox` class in `src/capabilities/sandbox.py` runs commands in a confined workdir with resource limits (memory, CPU, file size, CPU seconds) and optional network isolation. Supported backends include:

- **Modal**: Remote sandbox execution.
- **Docker**: Containerized local execution.
- **Bubblewrap (bwrap)**: Lightweight Linux namespace isolation (default for local).
- **Subprocess**: Direct subprocess execution (least isolated).
- **SSH**: Execution on a remote VM the user already operates.

The `Sandbox.run` method executes a command, captures stdout/stderr, and returns a `SandboxResult` with an `ok` property. The `_apply_resource_limits` method enforces the configured limits. The `_bwrap_argv` method constructs the Bubblewrap invocation.

The `DAGExecutor` in `src/agentic/dag_executor.py` orchestrates execution of DAG nodes, supporting:

- **Sequential execution** (`execute`): Nodes run in topological order.
- **Parallel execution** (`execute_parallel`): Independent nodes at the same level run concurrently, bounded by `max_workers`.
- **Crash-resume checkpoints** (`resume`, `_get_checkpoint`, `_set_checkpoint`): Each node's result is checkpointed by a hash key, so a crashed run can resume from the last completed node.
- **Transient error detection** (`_is_transient`): Transient failures are distinguished from permanent ones.

The `PlanRunMixin._execute_plan` method in `src/agentic/plan_run.py` coordinates plan-wide execution, repair, and verification.

### 3.7 Step 5: Verification by Code

After sandbox execution, each step's deliverables are verified by code, not by model assertion. The `verify.py` module in `src/agentic/` provides:

- `verify_plan(workdir, deliverables, criteria)`: Checks that all acceptance criteria are met.
- `check_criterion(workdir, criterion)`: Evaluates a single criterion against the workdir contents.
- `read_deliverable(path, head_chars)`: Reads a deliverable file (supporting PDF, Office documents, and binary formats via `_extract_pdf_text`, `_extract_office_text`, `_extract_binary_text`).
- `budget_currency_criteria`, `requested_shopping_item_criteria`, `requested_exact_content_criteria`: Domain-specific verification checks.

An optional model-based second opinion (`verifier_model.py`, `critic.py`) can be invoked, but it is off by default. The `_model_verifier_wanted` and `_critic_wanted` functions in `run_types.py` determine whether these are enabled.

Only failed steps are repaired, and repair is bounded to at most `MAX_ATTEMPTS` (3) attempts. The `repair.py` module in `src/capabilities/` and the `clef_recovery.py` module in `src/agentic/` support the repair loop.

### 3.8 Step 6: Human Approval

Before any live (non-sandbox) action, the `ApprovalGate` in `src/interface/approval.py` presents a decision card to the user. The gate is **fail-closed**: if the user does not respond within `timeout_seconds`, the decision defaults to denial. The `Decision` dataclass represents the user's choice (approve or reject).

The approval can be given through any connected surface: replying "approve" or "reject" on WhatsApp or Slack, clicking in the WebUI, or responding in the CLI. The `preapproval.py` and `preapproval_gate.py` modules in `src/interface/` support pre-approval of specific tool categories. The `mode_stops.py` module allows the user to halt execution at specific mode boundaries.

The `governor.py` module in `src/agentic/` enforces file-based caps on the number of model calls, tokens consumed, and learning operations per conversation, providing an additional safety bound.

### 3.9 Step 7: Live Execution

Only actions that passed sandbox verification and received human approval are executed live. The `live.py` module in `src/capabilities/` handles live execution. The `execution.py` module provides the execution backend abstraction. If a live action fails, a rollback is attempted. The `plan_is_reversible` function in `run_types.py` determines whether a plan step can be rolled back.

The `run_finalization.py` module in `src/agentic/` handles the finalization of a run, including producing a `RunReport` with statistics (formatted by `format_run_stats`).

### 3.10 Step 8: Learning and Persistence

After a successful run, the agent persists its work:

- **DAG storage**: The `DagStore` in `src/agentic/dag_store.py` saves the successful DAG (nodes, goal, layout) to a file-based library under the Aidon home. The `learn` method records a new DAG; `list_dags` and `get` support recall.
- **Experience and skills**: The `learn_cycle.py` module runs an idle self-improvement cycle over the skill library, consolidating and retiring skills. The `skill_lifecycle.py` module in `src/capabilities/` tracks each skill's state (candidate, validated, trusted) and enforces a governor on learning frequency.
- **Memory recording**: The `Memory.record_episodic` and `Memory.remember` methods store the conversation and key facts. The `experience.py` module in `src/memory/` stores the DAG and associated skills for future recall.
- **Failure lessons**: Failed steps and their causes are recorded in `failure_lessons.py` to inform future planning.

For future similar goals, the `adapt.py` module in `src/agentic/` adapts a saved workflow: `distinctive_words` identifies goal-specific terms, `_word_map` builds a mapping from old to new goal terms, `generalize_nodes` abstracts the saved DAG, and `instantiate_template` re-instantiates it for the new goal. The `adapt_experience` function combines these steps with a model call for semantic adaptation.

### 3.11 Self-Growing Capabilities: Tools, Skills, and Plugins

Aidon can draft, test, and adopt new tools and skills:

- **Plugin generation**: `plugin_generation.py` in `src/capabilities/` drafts a new plugin (a directory with a manifest and module files).
- **Sandbox testing**: The new plugin is tested in the sandbox before adoption.
- **Security scanning**: `plugin_scan.py` scans the plugin source for unsafe patterns (blocking AST node types via `BLOCKING_TYPES`, secret patterns via `SECRET_RE`, size limits via `MAX_PLUGIN_BYTES`). The `scan_plugin` function produces `ScanFinding` entries.
- **Human approval**: `ask_plugin_approval` in `src/capabilities/plugins.py` presents the preflight results to the user via the approval gate. Adoption occurs only on explicit approval.
- **Adoption**: `commit_plugin` registers the plugin in the `PluginRegistry`, making its tools available immediately in the current run and in all future runs.
- **Skill lifecycle**: Skills follow a candidate → validated → trusted progression. Only trusted skills (identified by `_trusted_skill_stems`) are included in plan prompts. The `skill_library.py` and `skill_import.py` modules manage the skill collection.

The `capability_hub.py`, `capability_registry.py`, and `capability_lookup.py` modules in `src/capabilities/` provide the registry and lookup infrastructure. The `tool_catalog.py` and `tool_discovery.py` modules manage the tool catalog. The `mcp_acquisition.py` and `mcp_discovery.py` modules support MCP (Model Context Protocol) tool discovery and acquisition.

### 3.12 Memory Architecture

The memory system is implemented in `src/memory/`:

- **Embeddings**: The `Embedder` in `embedder.py` uses EmbeddingGemma 2 (loaded via Sentence Transformers and PyTorch) to produce dense vectors. A `HashEmbedder` provides a fallback. The `keyword_sparse_vector` function in `stores.py` produces sparse keyword vectors.
- **Storage backends**: `SQLiteFaissStore` (SQLite for metadata + FAISS CPU for dense vectors), `QdrantStore` (Qdrant server), `SQLiteStore` (plain SQLite), and `InMemoryStore` (for testing). The `make_store` factory in `stores.py` selects the backend based on configuration (`AIDON_MEMORY_BACKEND`), preserving an existing Qdrant store, otherwise preferring SQLite+FAISS, then Qdrant, then plain SQLite.
- **Hybrid search**: The `_hybrid_search` function in `stores.py` combines dense and sparse rankings using reciprocal rank fusion (`_rrf`). Optional FastEmbed/SPLADE adds learned sparse retrieval.
- **Collections**: The `COLLECTIONS` constant in `stores.py` defines the memory collections (episodic, knowledge, experience, etc.).
- **Retention and pruning**: The `retention.py` module implements decay scoring and grace-period protection. The `Memory.prune` method removes low-relevance points.
- **Entity graph**: `entity_graph.py` maintains a graph of entities and their relationships for structured recall.
- **Redaction**: `redaction.py` removes sensitive data from stored memories.
- **Conversation history**: `conversations.py` and `conversations_db.py` maintain per-conversation history.

### 3.13 Interface and Surfaces

The `src/interface/` directory provides:

- **WebUI**: A full web interface (`webui.py` and associated modules) with pages for runs, workflows, settings, messaging, labs, studios, and capabilities.
- **Messaging**: WhatsApp (`whatsapp.py`) and Slack (`slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`) for conversational interaction.
- **v1 API**: A REST API (`v1.py`) for programmatic access.
- **MCP server**: `mcp_server.py`, `mcp_http.py`, `mcp_oauth.py` for Model Context Protocol integration.
- **Triggers and scheduler**: `triggers.py` and `scheduler_loop.py` for event-driven and scheduled execution.
- **Run control**: `run_control.py` for starting, stopping, and monitoring runs.
- **Approval**: `approval.py` for the human-in-the-loop gate.
- **REPL**: `repl.py` for interactive command-line use.

### 3.14 Security and Safety Boundaries

The `docs/SECURITY.md` document (referenced in the README) describes trust boundaries. Key safety mechanisms visible in the snapshot include:

- **Sandbox isolation**: All execution occurs in an isolated environment with resource limits.
- **Fail-closed approval**: The approval gate denies by default on timeout.
- **Plugin scanning**: New plugins are scanned for unsafe patterns before adoption.
- **Governor caps**: File-based limits on calls, tokens, and learning operations.
- **Network control**: The sandbox can be configured to deny network access; the `network_available` flag is propagated through the execution context.
- **Side-effect tool gating**: The `SIDE_EFFECT_TOOL_WORDS` list in `run_types.py` and the `allowed_side_effect_tools` parameter in `GoalRunner` restrict which tools can have side effects.
- **Image guard**: `image_guard.py` in `src/agentic/` provides safety checks for image generation.
- **Security gate and probe**: `security_gate.py` and `security_probe.py` in `src/capabilities/` provide additional security checks.

## 4. Evaluation

This section describes what Aidon can do, grounded strictly in the pinned snapshot. We do not report benchmark numbers, accuracy figures, or speed claims, because the snapshot contains no such measurements. The system is explicitly labeled "experimental" in its README, and the authors state that "not all planned agentic capabilities are implemented yet."

### 4.1 Capabilities Present in the Snapshot

Based on the code structure and the README, the following capabilities are implemented:

- **Natural-language goal intake** in Plan, Ask, and Execute modes, via WebUI, CLI, WhatsApp, and Slack.
- **Guided interview** to produce a verified specification, with support for attached spec sheets.
- **Web research** with source attribution, redirect blocking, and caching.
- **DAG-based planning** with explicit dependencies, deliverables, and acceptance criteria.
- **Sandboxed execution** in Modal, Docker, Bubblewrap, subprocess, or SSH backends, with resource limits.
- **Code-based verification** of deliverables against acceptance criteria, including PDF, Office document, and binary file inspection.
- **Bounded repair** of failed steps (at most 3 attempts).
- **Fail-closed human approval** before live actions, with multi-channel consent.
- **Live execution** with rollback on failure.
- **DAG persistence and recall** for workflow reuse.
- **Workflow adaptation** to new goals via word-level generalization and model-assisted instantiation.
- **Plugin drafting, sandbox testing, security scanning, and human-approved adoption**.
- **Skill lifecycle management** (candidate → validated → trusted).
- **Hybrid dense-and-sparse memory** with episodic, knowledge, and experience collections.
- **Multi-model inference** (Muse Spark Open, Llama 3.2, Clef 9B, EmbeddingGemma 2, Muse Image, Muse Voice Transcribe, SAM, Fish Audio).
- **Parallel DAG execution** with crash-resume checkpoints.
- **Governor-enforced caps** on model calls, tokens, and learning operations.
- **MCP integration** for tool discovery and browser automation (Playwright MCP).
- **Social publishing** (Threads, Instagram) and YouTube search/upload.

### 4.2 What the Snapshot Does Not Measure

The snapshot provides no quantitative evaluation: no task-completion rates, no comparison against baselines, no latency or token-cost measurements, no user-study results, and no reliability statistics. The `benchmark.py` and `eval.py` modules exist in `src/agentic/`, but their contents are not included in the signature snapshot, and no results are reported in the README or documentation references. The `autonomy_metrics.py` and `metrics.py` modules suggest that metric collection is implemented, but no measured values are provided.

We therefore limit our evaluation to a qualitative description of the implemented pipeline and explicitly note the absence of quantitative evidence.

## 5. Limitations

The following limitations are grounded in the snapshot:

- **Experimental status**: The README explicitly states the project is "experimental" and that "not all planned agentic capabilities are implemented yet." The entire codebase was written in ten days.
- **Unimplemented future items**: The README lists five post-hackathon items that are "ideas only" and "not in this repository" (or only partially present): procedural 3D game-asset generation beyond primitives, a dedicated live toolset subsystem, a stronger sandbox backend (Tier-2), deterministic plan validation with a canonical plan format and cross-file validator, and a biological simulation layer.
- **No quantitative evaluation**: As noted in Section 4, the snapshot contains no benchmark results, accuracy figures, or performance measurements.
- **Single-repo, single-author origin**: The system was built by one developer during a hackathon. The code is described as "still under development, with components continue to be tested."
- **Model dependency**: The primary reasoning depends on the Muse Spark Open API (Baseten). If that service is unavailable, the agent's core planning and verification capabilities are impaired. The local Llama 3.2 front-end handles only lightweight conversational turns.
- **Sandbox backend variability**: The isolation guarantees differ across backends (Modal, Docker, Bubblewrap, subprocess, SSH). The subprocess backend offers the least isolation. The README notes that a "stronger sandbox backend" is a future item.
- **Approval friction**: The fail-closed approval gate, while a safety feature, introduces a mandatory human interaction point for every consequential action, which limits fully autonomous operation.
- **Memory backend complexity**: The automatic selection logic (preserving Qdrant, preferring SQLite+FAISS, falling back to Qdrant, then plain SQLite) introduces configuration complexity, and the optional FastEmbed/SPLADE sparse retrieval adds another dependency.
- **No central service**: The absence of a hosted service means the user is responsible for all infrastructure (model endpoints, sandbox hosting, memory storage, messaging integrations), which raises the barrier to entry.

## 6. Conclusion

Aidon is an experimental autonomous agent that bridges the gap between a user's natural-language goal and its structured, verified execution. Its core contribution is a safe-by-construction pipeline: DAG-based planning with explicit acceptance criteria, sandboxed execution with code-based verification, fail-closed human approval before any live action, and learning through DAG persistence and workflow adaptation. The agent can grow its own capabilities through a governed plugin and skill lifecycle that requires sandbox testing, security scanning, and human approval. A hybrid memory system supports recall of past episodes, knowledge, and successful workflows. The multi-model architecture separates expensive agentic reasoning (Muse Spark Open) from lightweight conversation (Llama 3.2), routing decisions (Clef 9B), and multimodal input (Muse Image, Muse Voice Transcribe).

The system is explicitly experimental, built in ten days, and lacks quantitative evaluation. Several planned capabilities remain unimplemented. Nevertheless, the snapshot demonstrates a coherent architecture in which safety, verifiability, and human consent are structural properties of the pipeline rather than afterthoughts, and in which the agent's autonomy is bounded by its owner's consent at every consequential step.

## 7. References

The following references describe the pinned snapshot and its accompanying documents. No external citations to specific papers, authors, or DOIs are included, in accordance with the constraint to avoid invented references.

1. **Aidon README** (pinned snapshot, commit 5ecbbdec, 2026-11-04). Project description, hackathon context, four showcased capabilities, model and infrastructure stack, quickstart instructions, layout, and future roadmap. Available in the repository at `OppaAI/Aidon`.

2. **Aidon source tree** (`src/` layout, pinned snapshot). Directory structure and file listing for `src/agentic/`, `src/capabilities/`, `src/interface/`, `src/memory/`, `src/social/`, and `src/system/`.

3. **Aidon core structure (v1 snapshot)**. Signatures (imports, classes, functions, no bodies) of 24 flow-critical files, including `main.py`, `model_client.py`, `config.py`, `runtime.py`, `loop.py`, `interview.py`, `spec.py`, `research.py`, `planning.py`, `dag.py`, `adapt.py`, `dag_executor.py`, `plan_run.py`, `verify.py`, `dag_store.py`, `learn_cycle.py`, `governor.py`, `memory.py`, `stores.py`, `sandbox.py`, `tools.py`, `plugins.py`, `skill_lifecycle.py`, and `approval.py`.

4. **Aidon documentation references** (listed in the README, not included in the snapshot): `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`. These are referenced by the README but their contents are not part of the pinned snapshot.

5. **Aidon repository**: `https://github.com/OppaAI/Aidon`. Apache-2.0 licensed. Status: experimental. Start date: October 26, 2026.