# Aidon: A Human-Approved, DAG-Based Architecture for Verifiable Autonomous Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent that accepts a goal in natural language and carries it through research, planning, sandboxed execution, code-based verification, human approval, and persistent learning. The system is delivered in this snapshot as a Python 3.12 application with a command-line entry point (`src/system/main.py`), a local WebUI, conversational surfaces over WhatsApp and Slack, a v1 HTTP API, and MCP server/client modules. Goals may be expressed as free text, produced through a guided interview that is compiled into a verified specification (`Spec.verify`), or supplied as an attached spec sheet. Execution plans are represented as directed acyclic graphs of steps carrying dependencies, deliverables, and acceptance criteria; the graph is validated, topologically ordered, and decomposed into plan steps. Work first runs inside a sandbox (bubblewrap, Docker, subprocess, Modal, or an SSH-targeted virtual machine) using a workdir-confined tool registry; results are checked by code that reads the produced deliverables (PDF, Office, and binary text extractors, ledger and currency criteria), with an optional model second opinion that is off by default. Only failed steps are repaired, bounded by a small attempt cap. Consequential actions pass a single human decision card that fails closed on timeout. Successful runs persist their DAG and new skills for later recall and adaptation. This paper describes the architecture and the pipeline exactly as pinned in the snapshot, and states plainly where the snapshot provides no measurements.

## 1. Introduction

A document-driven goal is cheap; a document-driven *workflow* is not. The problem Aidon targets, stated in its own README, is that many people want to use AI for complex tasks but do not want to author the prompt sequence or supervise each intermediate step. The stated design response is that the agent itself should determine the workflow, using as little time and tokens as possible, while a human retains decision authority over anything consequential.

Three properties distinguish that response from a plain chat-plus-tools loop, and all three are visible in the pinned source layout:

1. **The plan is a graph, not a list.** Plan steps carry dependencies, deliverables, and acceptance criteria (`src/agentic/dag.py`, `src/agentic/run_types.py`), which allows partial ordering, parallel execution (`DAGExecutor.execute_parallel`), targeted repair of only failing nodes, and later reuse of the same workflow shape (`DAG.dag_from_experience`, `DAG.adapt_dag`, `DAG.compose_dags`).
2. **Success is checked by code, not asserted by a model.** `src/agentic/verify.py` reads deliverables from the run workdir — extracting text from PDFs, Office documents, and arbitrary binaries — and evaluates concrete criteria, including currency arithmetic on ledgers and checks for specifically requested items or exact content.
3. **Autonomy is bounded by human approval and by budgets.** `ApprovalGate.ask` mediates live action and fails closed on timeout, while `Governor` and the budgets modules cap calls, tokens, and learns and fail closed.

The contribution of this paper is a faithful description of that architecture: the goal-execution pipeline in run order, the components at each stage, the storage and model layering behind it, and an honest account of what the snapshot does and does not establish. Aidon is explicitly labelled experimental in its README and was written during a ten-day hackathon window (October 26 – November 4, 2026).

## 2. Related Work

The surrounding field of autonomous language-model agents is broad, and this section relates Aidon to it in general terms only; the snapshot pins no citations, so none are reproduced here.

Most agent frameworks expose a loop in which a model selects tools and the harness runs them. Aidon follows that broad shape — `run_react` exists in `src/agentic/loop.py`, and `src/capabilities/tools.py` states that sandbox tools are "the only tools the loop executes directly" — but relocates the centre of gravity in two ways. First, planning output is a validated DAG rather than an ad hoc sequence of tool calls, which makes dependencies, partial failure, and reuse explicit objects. Second, the loop's notion of "done" is delegated to a code checker over produced artifacts, with a model available only as an optional second opinion.

Memory systems for agents commonly centre on vector retrieval over past interaction. Aidon keeps a retrieval layer with multiple pluggable backends (`SQLiteStore`, `SQLiteFaissStore`, `QdrantStore`, `InMemoryStore`), a local embedding model, hybrid dense/sparse ranking with reciprocal rank fusion, retention/decor related work). First, planning output is a validated DAG rather than an ad hoc sequence of tool calls, which makes dependencies, partial failure, and reuse explicit objects. Second, the loop's notion of "done" is delegated to a code checker over produced artifacts, with a model available only as an optional second opinion.

Memory systems for agents commonly centre on vector retrieval over past interaction. Aidon keeps a retrieval layer with multiple p2. **Endpoint construction.** `src/system/runtime.py` and `model_client.py` build the model client: `HttpModelClient` (OpenAI-style payloads and streams), `NativeModelClient` (a native chat endpoint with `think` and `num_ctx` parameters, used for the local Ollama front-end), and `MetaModelAPIClient` (the Meta Model API used for the agentic model and for optional image and transcription tools). `FakeClient` provides a scripted reply so the loop can be exercised without a network. `model_router.py`, `think_effort.py`, and `clef_client.py` implement routing and effort selection; the README describes lightweight phases as able to use a faster tier to keep costs down.

3. **Capability acquisition is gated twice.** A plugin is a directory with a manifest and modules. `preflight_plugin`, `scan_plugin`, and `adoption_gate` in `src/capabilities/plugins.py` (with `plugin_scan.py`) scan for blocking AST types, size caps, and secret patterns; the plugin is sandbox-tested first, adopted only on human approval, recorded in a lifecycle store (`skill_lifecycle.py`, candidate → validated → trusted), and only trusted skills enter plan prompts.

## 3. Method: The Goal-Execution Pipeline

The pipeline below follows the order in which the pinned modules are invoked, from arrival of a goal to finalization. Steps 1–3 are intake, steps 4–9 are planning, steps 10–13 are execution and approval, steps 14–15 are learning and finalization.

### 3.1 Step 1 — Entry and runtime assembly

`main.py` parses arguments (`cli_parser.build_parser`), resolves configuration (`Config.load` from the environment and a `.env` file under an Aidon home, with `_tool_posture`), and starts either the WebUI (`cli_webui.run_webui`) or the CLI. Conversely, `interface/` exposes the WebUI (numerous `webui_*` modules for pages, runs, workflows, studios, settings, capabilities, messaging, labs), messaging surfaces (`messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_polling.py`, `reply_delivery.py`), a v1 HTTP API, MCP server and client modules, triggers, a scheduler loop, a REPL, and `run_control`. Runtime helpers in `runtime.py` lazily construct memory (`_LazyMemory`, `_make_memory`), the approval gate for CLI and scheduler contexts (`_cli_gate`, `_scheduled_gate`), the budget governor, the web researcher, the deep researcher, and the workspace or sandbox (`_run_workspace`, `_run_sandbox`), and detect network availability.

### 3.2 Step 2 — Intake and mode selection

A goal arrives as free text. README-specified modes are: **Plan** (default), **Ask** (a guided interview producing a verified spec before planning), and **Execute** (straight through). An attached spec sheet can instead supply requirements directly. `intake.py` and `intake_schema.py` take the input; `router.py`, `semantic_router.py`, `clef_router.py`, and `direction.py` classify and route it; `chat_brief.py` and `capability_interview.py`/`capability_triage.py` shape the brief and decide which capabilities are relevant.

### 3.3 Step 3 — Interview and verified specification

`InterviewRunner` (`interview.py`) starts from a message, records exchanges, prefills from prior context and memory, and asks up to `max_questions`; it saves the accumulated specification via `_save_spec` and can `load_attached_spec`. The specification is a typed record (`Spec` in `spec.py`) with `verify()`, plus `spec_sheet`/`spec_sheet_md` for human-readable rendering and `parse_spec_sheet`/`_parse_budget` for parsing an attached sheet. Interview state is kept in `interface/interview_store.py`. The verified spec is then handed to the loop as `spec`.

### 3.4 Step 4 — Recall from memory

`Memory` (`memory/memory.py`) records short-term turns, episodic points, knowledge, summaries, images, and access events; `recall`, `recall_both`, and `recall_episodic` retrieve. Stores are selected by `make_store`, with automatic behaviour described in the README: an existing or configured Qdrant store is preserved, otherwise SQLite+FAISS is preferred, falling back to Qdrant and then plain SQLite; `AIDON_MEMORY_BACKEND` forces a choice. Embeddings come from a local model (`embedder.py`, `HashEmbedder` as a fallback), images can be embedded, and optional FastEmbed/SPLADE adds learned sparse retrieval with keyword vectors otherwise. Ranking in `stores.py` fuses dense and sparse results (`_rrf`, `_hybrid_search`) and applies retention ranking (`retention.py`, `decay_score`, grace protection, pruning). The entity graph, knowledge base, document store, library, and failure-lessons modules supply structured context. `_memory_query_variants` and `_memory_context` in `planning.py` build the actual query set used for planning recall.

### 3.5 Step 5 — Research with sources

`Researcher` (`research.py`) fetches allow-listed URLs (with a no-redirect handler), honours grants and a cache, and returns a `ResearchReport` of `Source`-backed claims; the README states facts are admitted only if a source excerpt contains them. `search.py` provides web search (Tavily or SearXNG), and `src/social/youtube.py` plus `youtube_transcript.py` provide YouTube search, metadata, and transcripts. `deep_research.py`, `research_agents.py`, `research_allow.py`, and `research_cache.py` implement the deeper research path created by `runtime.make_deep_researcher`. The report is passed to planning as `research_context`.

### 3.6 Step 6 — Planning into a DAG

`PlanningMixin._plan` composes the goal, failure context, verified spec, research context, trusted skill text (`_SKILL_FULL_CHARS` bounds it), and a triage note into a plan prompt via `prompts.py`, with critic, verifier, count, and mode resolution in `run_types.py`; `_fallback_image_edit_plan` supplies a default plan for image-edit goals. `_research_and_replan` may replan after research, bounded by `MAX_REPLANS`; `plan_guard.py` guards the result. The plan is a set of steps with dependencies, deliverables, and acceptance criteria (`Plan`, `Step` in `run_types.py`).

### 3.7 Step 7 — Graph construction, validation, and ordering

`DAG`装配 nodes of type `DAGNode` and exposes `add`, `remove`, `modify`, `reorder`, `validate`, `validate_strict`, `topological_order`, `compute_levels`, `snapshot`, and `to_plan_steps`. `route_executor` chooses an execution route per node, `relativize_paths` rewrites paths against the run directory, and `clef_dag.py` and `clef_validate.py` provide model-assisted DAG construction and validation in the deployed setup. `dag_store.DagStore` persists named DAGs under the Aidon home for the WebUI editor and for `learn`.

### 3.8 Step 8 — Recall and adaptation of past workflows

`DAG.dag_from_experience` reconstructs a graph from a saved episode; `adapt_experience` and `adapt_dag` rewrite it against a new goal (word maps, node generalization, template instantiation, and tool/skill adaptation in `adapt.py`), with `_assumption_holds` checking whether prior assumptions still apply and `dag_similarity_threshold` gating similarity. `GoalRunner._composed_plan` and `_propose_join_step`, with `DAG.compose_dags`/`combine_dags`, assemble multiple recalled DAGs and propose a join node when several are relevant.

### 3.9 Step 9 — Tool and skill acquisition, inline

Capability growth can occur inside a run. `plugin_generation.py`, `plugin_scan.py`, `preflight_plugin`, and `sandbox_module_paths` create a candidate plugin directory and preflight it; the plugin is executed in the sandbox for test evidence (`skill_test_backend.py`, `test_evidence` in `commit_plugin`), scanned by `security_gate.py`/`plugin_scan.py`, and adopted only through `adoption_gate`/`ask_plugin_approval` with a human `Decision`. On adoption, `PluginRegistry.commit_plugin` records it and its tools become callable immediately; the lifecycle store promotes skills candidate → validated → trusted, and only trusted skill text is admitted to plan prompts. `tool_catalog.py`, `tool_discovery.py`, `capability_registry.py`, `capability_hub.py`, and `capability_lookup.py` enumerate and resolve what is available; `mcp_discovery.py` and `mcp_acquisition.py` do the same for MCP servers.

### 3.10 Step 10 — Sandboxed execution

`Sandbox` runs a command in an isolated workdir under `timeout_seconds`, `mem_mb`, `nproc`, `fsize_mb`, and `cpu_seconds`, returning a `SandboxResult` whose `ok()` is checked; `_bwrap_argv`, `_apply_resource_limits`, `isolated()`, and `require_isolation` handle bubblewrap isolation, and backends include Docker, subprocess, Modal (`modal_workers.py`), Bubblewrap, and an SSH target VM as described in the README. `ToolRegistry` (`tools.py`) is the only surface the loop executes directly: it confines writes and reads to the workdir (`_confined`), evaluates expressions (`_calc`), honours `versioned_writes`, and dispatches plan steps through `tool_dispatch.py` and `capabilities/execution.py`. `DAGExecutor` runs the graph sequentially or in parallel (`resolve_parallel_workers`), classifies transient failures (`_is_transient`), and writes per-node checkpoints keyed with a DAG fingerprint and run identity so `resume()` can continue and `partial_results()` can be read.

### 3.11 Step 11 — Verification by code

`verify_plan(workdir, deliverables, criteria)` in `verify.py` walks each deliverable, resolving paths inside the workdir, extracting text from PDF literal strings, Office formats, and generic binaries, and evaluating criteria with `check_criterion`. Specialised checkers cover ledger totals and currency arithmetic (`_ledger_total`, `_currency_cents`, `_currency_list`, `budget_currency_criteria`), requested shopping items, and requested exact content. `cross_validate.py` cross-checks results, `validator.py` validates plan-wide invariants, and `artifact_inventory.py` enumerates produced artifacts. An optional model verifier (`verifier_model.py`) and a critic (`critic.py`) can add a second opinion; the README states the model second opinion is off by default.

### 3.12 Step 12 — Repair of failed steps

`repair.py` and `clef_recovery.py` target failed units of work only, and `PlanRunMixin._execute_plan` coordinates plan-wide validation, repair, and execution. The attempt budgets are explicit constants in the codebase (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `MAX_REPLANS`); the README quantifies the repair bound as at most three attempts. `_failure_lessons_note` injects lessons from `memory/failure_lessons.py` into subsequent planning.

### 3.13 Step 13 — Human approval, then live execution

Before any live action, `ApprovalGate.ask(kind, title, body)` presents a single decision card; `Decision` carries the outcome, and the gate fails closed on timeout. `preapproval.py` and `preapproval_gate.py` implement the pre-approval path, `mode_stops.py` stops a run at a mode boundary, and the same approval can be granted or refused by replying *approve* or *reject* in WhatsApp or Slack, or through the CLI gate. When approved, `plan_run`/`plan_execution` execute **only** what was approved, re-verify, and roll back on failure; `run_types.plan_is_reversible` and `file_versions.py` (versioned writes) support reversal. Side-effecting tools must be explicitly allowed (`allowed_side_effect_tools`, `SIDE_EFFECT_TOOL_WORDS`), and `autonomy.py` together with `goal_tools`/`_goal_*` modules governs goal-scoped tools.

### 3.14 Step 14 — Learning and consolidation

`DagStore.learn` saves the graph and its goal, `experience.py` records episodes with similarity thresholds and goal shapes, and `Memory` records and promotes points to long-term memory (`promote_to_ltm`, `record_summary`, `redaction`, `retention`). `run_learn_cycle` (`learn_cycle.py`) is an idle self-improvement pass over the skill library that consolidates, auto-retires, and respects `governor_check` per day; `LifecycleStore` tracks success, failure, and learnings per skill. Budgets are enforced by `Governor` (per-conversation caps on calls, tokens, and learns, file-based and fail-closed), by `budgets.py` and `recall_budget.py` inside the run, and by image generation being approval-gated and credit-aware.

### 3.15 Step 15 — Finalization and delivery

`run_finalization.py` closes the run; `delivery_summary.py`, `result_delivery.py`, `report.py`, and `run_report` types produce a human-readable outcome; `interface/report.py` and `webui_runs.py` surface it. Throughout, `trace.py` records a trace, `metrics.py`/`counting.py`/`elapsed.py` track usage and timing, `checkpoint.py` and `resume.py` support resumption, and `run_control.py` allows the owner to steer or stop a running job. Results are delivered back through the originating surface (`reply_delivery.py`, `messaging.py`).

## 4. Evaluation

The snapshot supports a description of *how* Aidon judges itself, but not of *how well*: no benchmark numbers, accuracy figures, or latency measurements are present in the pinned material, and none are asserted here.

What the snapshot does establish is that Aidon's evaluation mechanism is code-based and artifact-centric. `verify_plan` and `check_criterion` evaluate acceptance criteria by reading deliverables from the workdir, with dedicated extractors for PDF, Office, and binary content and dedicated checkers for budget arithmetic in ledgers, requested shopping items, and requested exact content. `cross_validate.py` and `validator.py` add independent checking, and `plan_is_reversible` plus versioned writes determine whether a step can be undone. Model-based judging is present but subordinate: `verifier_model.py` and `critic.py` supply an optional second opinion that the README states defaults to off, and `plan_guard.py` guards plan selection. Stage-specific evaluators exist as modules — `eval.py`, `benchmark.py`, `metrics.py`, `autonomy_metrics.py`, `counting.py`, `elapsed.py`, `step_lines.py` — but with no bodies pinned, their outputs cannot be characterised quantitatively from this snapshot.

Two further evaluation-relevant facts follow from the design. Capability adoption requires evidence: a plugin must pass preflight, a workdir-confined scan for blocking constructs and secrets, and a sandbox test recorded as `test_evidence`, plus a human approval, and `skill_lifecycle.py` then tracks its successes and failures over time. And the governor makes cost observable and bounded, failing closed rather than continuing when caps are exceeded.

Beyond these mechanisms, the snapshot offers no measurements. The README states only that components are "still under development, with components continue to be tested as more features are added and deployed."

## 5. Limitations

Several limitations are stated by the project itself, and several are visible in the pinned code.

- **Maturity.** The repository is badged experimental, was written across a ten-day hackathon window, and its README notes that not all planned agentic capabilities are implemented.
- **Deterministic plan validation is not finished.** The roadmap lists, as post-hackathon work, a canonical plan format plus a cross-file validator so that the plan, ledger, and deliverables must agree by code before approval. Today the pieces (`dag.py`'s `validate`/`validate_strict`, `verify.py`) exist without that cross-file enforcement contract.
- **Geometry generation is limited to primitives.** Cube, sphere, and cylinder exist; the roadmap states an arbitrary requested crate, chair, or sword gets no usable mesh.
- **No dedicated live toolset.** Individual live tools exist (`live.py`, `webcam.py`), but a live toolset as a subsystem distinct from sandbox tools is not built.
- **Sandbox isolation depends on the host.** `Sandbox` exposes `isolated()` and `require_isolation`, and `_interpreter_exposes` inspects the interpreter; a stronger Tier-2 backend behind the isolation seam is a spike, with bubblewrap remaining the default. Isolation strength is therefore backend-dependent.
- **Bounded autonomy has bounded correctness.** Repair is capped (at most three attempts), replanning is capped by `MAX_REPLANS`, and gates fail closed on timeout. A step that cannot be repaired within the cap, or a run whose approval times out, stops rather than continuing on assumption.
- **Verification is criterion-based.** Correctness is assessed against declared criteria over produced artifacts; a goal with no usable criterion in the spec falls outside what these checks can confirm.
- **Local deployment burden.** There is no central Aidon-hosted service: the user must supply endpoints and keys in a local `.env`, and optional integrations (search providers, Gmail, Slack, YouTube, Fish Audio, Playwright MCP, Unity, FM/FFmpeg-class media tools) each require their own configuration or credentials. Selecting Modal sends the configured sandbox workdir to Modal; other integrations send data to their providers.
- **Retrieval quality is configuration-dependent.** Embeddings, sparse expansion, and store choice all vary by setup, with documented fallbacks, so recall behaviour is not fixed by the code alone.

## 6. Conclusion

Aidon is a coherent attempt to tighten the loop around autonomous language-model execution: express the goal in natural language or via an interview compiled into a verified specification; research it against sources; plan it as a validated DAG with deliverables and acceptance criteria; run it in a resource-limited sandbox; decide "done" by reading the artifacts with code; repair only what failed, within a small cap; require one human approval that fails closed before anything goes live; and persist the resulting graph and any newly adopted, human-approved skills so that a similar goal is reused and adapted rather than replanned. The snapshot pins the components and their interfaces for that pipeline across an agentic layer, a memory layer with pluggable vector stores, a capability layer with gated acquisition, an interface layer spanning WebUI, messaging, API, and MCP, and a system layer with swappable model clients. It does not pin measurements, and this paper accordingly reports capability rather than performance.

## References

1. **Aidon repository.** `OppaAI/Aidon`, commit `5ecbbdec`, pinned snapshot dated 2026-11-04. Sections cited above: README ("Autonomous AI agent for safe, verifiable goal execution", hackathon capability notes, models, supporting stack, layout, future work), source tree (`src/`), and the core structure snapshot (v1, signatures only).
2. **Aidon README — project overview and capability notes.** Describes the four showcased capabilities (natural-language and interview intake, self-grown tools/skills, human decision approval, DAG generation and reuse), the model assignments (Muse Spark Open agentic reasoning via Baseten; Llama 3.2 via local Ollama for front-end chat; Muse Image 1.0; Muse Voice Transcribe; SAM; Clef 9B decision routing; EmbeddingGemma 2 embeddings; Fish Audio TTS), and the no-central-service deployment model.
3. **Aidon documentation set, referenced by the README but not pinned in this snapshot:** `docs/FEATURES.md` (capabilities and workflow diagrams), `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md` (trust boundaries), `docs/ARCHITECTURE.md` (run order, components, storage, security boundaries), and `docs/ROADMAP.md` (built vs future). Statements in this paper attributed to the roadmap derive from the README's summary of them.
4. **Aidon source tree (`TREE`).** The pinned directory layout of `src/agentic/`, `src/capabilities/`, `src/interface/`, `src/memory/`, `src/social/`, and `src/system/`, used here to establish which modules exist at each pipeline stage.
5. **Aidon core structure (`STRUCTURE`, v1 snapshot — signatures, no bodies).** The pinned imports, classes, and function signatures for 24 flow-critical files, including `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/dag_store.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
6. **Aidon demo assets.** `demo/assets/index.html` (standalone intro deck) and the placeholder YouTube link marked "coming soon" in the pinned README.
7. **Aidon license and distribution.** Repository `LICENSE` (Apache-2.0), referenced by the README badge.