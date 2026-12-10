# Aidon: A Human-in-the-Loop Autonomous Agent for Verified Goal Execution with Learned DAG Workflows

## Abstract

Aidon is an experimental, self-hosted autonomous agent that accepts a goal in plain natural language and carries it through planning, sandboxed execution, code-based verification, human approval, and learning. The goal can arrive through a WebUI, a conversational command-line interface, or messaging surfaces such as WhatsApp and Slack. Plan mode is the default; an Ask mode runs a guided interview that converts chat answers into a verified specification, an attached spec sheet can supply requirements directly, and Execute mode runs straight through. Aidon then researches with sources, recalls prior episodes and knowledge, and constructs a plan as a directed acyclic graph of steps carrying dependencies, deliverables, and acceptance criteria rather than a loose list. Work runs in a sandbox (bubblewrap, Docker, subprocess, Modal, or a VM over SSH) with resource limits, is verified by code inspecting the produced artifacts — with an optional model second opinion that is off by default — and only failed steps are repaired, at most three attempts. Every consequential live action passes a single approval card that fails closed on timeout, and approvals can be given by replying *approve* or *reject* in chat. Successful runs persist their DAG and any adopted skills so later, similar goals can be recalled and adapted. Tools and skills can be drafted, sandbox-tested, statically scanned, and adopted only on human approval. This paper describes the system as documented in a pinned snapshot of the repository; the snapshot contains no benchmark numbers, and none are reported here.

---

## 1. Introduction

Many people want to use large language models to accomplish complex tasks, but do not know how to write effective prompts or how to guide a model through the intermediate steps a task requires. The stated motivation of Aidon is to close that gap: rather than asking the user to author the workflow, the agent derives the workflow itself from a goal expressed in ordinary language, builds the capabilities it needs, and validates its own work before anything becomes live. The README frames the design target as "safe, verifiable goal execution," and the repository is explicitly scoped around four capabilities: natural-language and interview-based input; self-authored tools and skills; human-in-the-loop decision with verification and rollback; and DAG representation, saving, and adaptation of successful workflows.

Aidon is a single Python codebase, written from scratch over roughly ten days (October 26 – November 4, 2026) for the Meta Global AI Developer Hackathon, and it is labelled *experimental*. Its contributions, as evidenced in the snapshot, are:

1. **A goal-to-completion pipeline** spanning intake, optional interview-to-spec, research and recall, DAG planning, sandboxed execution, code verification, human approval, live execution, and persistence (`src/system/main.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/capabilities/sandbox.py`, `src/agentic/verify.py`, `src/interface/approval.py`, `src/agentic/dag_store.py`).
2. **A DAG-first plan representation** with explicit dependency edges, per-step deliverables, acceptance criteria, topological ordering, strict validation, level computation, and crash-resume checkpoints (`src/agentic/dag.py`, `src/agentic/dag_executor.py`).
3. **A capability-acquisition path** in which plugins are preflighted, statically scanned, and adopted only on human approval, while skills move through a candidate → validated → trusted lifecycle whose trusted members are the ones admitted into plan prompts (`src/capabilities/plugins.py`, `src/capabilities/plugin_scan.py`, `src/capabilities/skill_lifecycle.py`).
4. **A fail-closed approval gate** that mediates consequential actions, plus bounded repair, versioned writes, and rollback on failure (`src/interface/approval.py`, `src/agentic/plan_run.py`, `src/agentic/file_versions.py`).
5. **A memory and governance substrate**: hybrid dense/sparse retrieval over interchangeable vector-store backends, episodic-to-long-term promotion, and file-based caps on calls, tokens, and learn events (`src/memory/memory.py`, `src/memory/stores.py`, `src/agentic/governor.py`, `src/agentic/budgets.py`).

The paper is a description of the system as pinned at commit `5ecbbdec`, not an empirical study: the snapshot exposes signatures and documentation, not measurements.

---

## 2. Related Work

The snapshot contains no bibliography, so this section deliberately names *approach families* rather than specific papers. Aidon's own documents (`docs/FEATURES.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`) are referenced instead.

- **Prompt-driven assistants.** A conversational model answers or writes on request. Aidon differs in that the goal, not the prompt, is the unit of work, and that a plan object with deliverables and acceptance criteria sits between the request and the result.
- **Tool-loop agents.** An agent alternates between model calls and tool invocations. Aidon includes a ReAct-style helper (`run_react` in `src/agentic/loop.py`) and a tool registry that the loop calls directly (`src/capabilities/tools.py`), but the loop is layered with explicit planning, verification, and approval stages rather than a bare observe-act cycle.
- **Plan-and-execute agents.** A plan is produced and then followed. Aidon's plan is a DAG with typed edges and per-node acceptance criteria (`src/agentic/dag.py`), and its executor supports topological ordering, parallel workers, and checkpointed resume (`src/agentic/dag_executor.py`).
- **Workflow reuse and workflow synthesis.** Prior systems replay or hand-author pipelines. Aidon instead saves successful DAGs (`src/agentic/dag_store.py`), derives DAGs from stored experience (`DAG.dag_from_experience`), and adapts a saved workflow to a new goal by generalizing nodes and re-instantiating them (`src/agentic/adapt.py`), with composition helpers `compose_dags` and `combine_dags`.
- **Retrieval-augmented memory.** Aidon's memory layer is a hybrid retrieval stack: dense embeddings from a local embedding model, optional learned sparse retrieval, reciprocal-rank-fusion style blending, cosine similarity, and retention ranking, over interchangeable store adapters (in-memory, SQLite, SQLite+FAISS, Qdrant) (`src/memory/stores.py`, `src/memory/memory.py`).
- **Human-in-the-loop automation.** Approval gates are familiar from deployment pipelines. Aidon's gate is a single decision card per consequential action, with a timeout policy, a `Decision` type, and chat-native *approve*/*reject* replies (`src/interface/approval.py`, `src/interface/messaging.py`, `src/interface/slack_inbound.py`).
- **Self-extending skill libraries.** Aidon's plugin path is deliberately conservative: static scanning for blocking patterns and secrets, a size cap, a sandbox test before adoption, human approval, and a lifecycle store that records successes, failures, and learn events with a per-day governor (`src/capabilities/plugin_scan.py`, `src/capabilities/skill_lifecycle.py`, `src/agentic/learn_cycle.py`).

---

## 3. Method and Architecture

This section walks the pipeline in execution order, from the user's goal to completion. Each step names the components visible in the snapshot.

### 3.1 Entry point, configuration, and runtime assembly

`main(argv)` in `src/system/main.py` is the command-line entry point. It builds an argument parser (`src/system/cli_parser.py`), can dispatch to the WebUI (`src/system/cli_webui.py`, `./launch.sh` serving `http://127.0.0.1:8765/`), and can start a run directly (`./launch.sh goal "..."`, or `python -m src.system.main goal "..."`). Configuration is loaded by `Config.load(home)` from the environment and a `.env` file (`src/system/config.py`), with helpers for the Aidon home, workdir, library directory, ingest path, and a `_tool_posture()` selector.

`src/system/runtime.py` assembles the run: `_run_workspace` and `_run_sandbox` construct the execution environment, `_make_memory` and the lazy `_LazyMemory` wrapper defer memory construction, `_make_governor` builds the cap tracker, `_make_web_researcher` and `make_deep_researcher` build research, `_network_available` probes connectivity, and `_cli_gate` / `_scheduled_gate` build the approval gate for interactive and scheduled runs respectively. `_startup_style` applies a configured startup presentation.

### 3.2 Model routing

All model access goes through one interface, `ModelClient` (`src/system/model_client.py`), with implementations for HTTP endpoints (`HttpModelClient`), a native chat API (`NativeModelClient`, with `think` and `num_ctx` parameters), and a Meta Model API client (`MetaModelAPIClient`, with `client_for_config`). `ChatResponse` parses both native and OpenAI-style tool calls, builds image messages from text and from file paths, and estimates tokens. `FakeClient` returns a fixed reply, which makes the loop exercisable without a live model.

Routing is layered. `src/system/model_router.py` and `src/agentic/router.py` / `src/agentic/semantic_router.py` select among tiers; `src/agentic/clef_client.py` and `src/agentic/clef_router.py` talk to a compact decision model. Per the README, the deployed configuration uses Muse Spark Open (Baseten) for agentic reasoning, local Ollama serving Llama 3.2 for lightweight conversational turns, and Clef 9B served on Modal for compact routing and ranking decisions such as intent routing and workflow selection. Lightweight phases may use a fast tier to keep costs down.

### 3.3 Intake, mode selection, and interview to a verified spec

The user states a goal. Plan mode is the default. Ask mode routes to `InterviewRunner.start_from_message` (`src/agentic/interview.py`), which conducts a chat-based interview — not a card-based form — bounded by `max_questions`, recording each exchange via `_record_exchange`, prefilling from a previous specification via `_prefill`, and checking relatedness of successive goals with `_goals_related`. Its output is an `InterviewResult`.

The specification itself is a `Spec` dataclass (`src/agentic/spec.py`) with `verify()`, serialization (`to_dict`/`from_dict`), Markdown rendering (`spec_sheet`, `spec_sheet_md`), a template with placeholders (`SPEC_SHEET_TEMPLATE`, `PLACEHOLDERS`), budget parsing (`_parse_budget`), and `parse_spec_sheet(text)` for an attached spec sheet. `InterviewRunner.load_attached_spec` accepts a sheet supplied by the user; `ensure_template` and `_save_spec` persist it. Execute mode runs straight through without the interview.

### 3.4 Research and recall

Research is source-bound rather than assertion-based. `Researcher` (`src/agentic/research.py`) is constructed with a timeout, an allowlist, grants, a cache, and parallel-tool and local-access flags; `fetch` performs a controlled fetch (a `_NoRedirect` handler governs redirects) and `research(question, urls, claims)` produces a `ResearchReport` composed of `Source` records. `src/agentic/research_agents.py`, `research_allow.py`, `research_cache.py`, and `deep_research.py` provide the surrounding machinery. Per the README, research covers web search and YouTube, and *facts are admitted only when a source excerpt contains them*.

Recall runs in parallel over stored knowledge. `Memory.recall_both` (`src/memory/memory.py`) retrieves episodic and knowledge points for a query; `PlanningMixin._memory_query_variants` and `_memory_context` generate and apply query variants; `PlanningMixin._failure_lessons_note` surfaces prior failures. Retrieval is hybrid: `src/memory/stores.py` implements dense cosine search, keyword and learned sparse vectors, a reciprocal-rank-fusion blend (`_rrf`), `_hybrid_search`, and `retention_rank`, over `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore`, with `make_store` selecting a backend. Per the README, an existing or configured Qdrant store is preserved, otherwise SQLite+FAISS is preferred, falling back to Qdrant and then plain SQLite; `AIDON_MEMORY_BACKEND` forces a choice. Embeddings come from a local embedding model via Sentence Transformers, with a hash-based `HashEmbedder` available in the embedder module.

### 3.5 Planning as a DAG

`PlanningMixin._plan` (`src/agentic/planning.py`) constructs a plan from the goal together with failure context, the spec, research context, the text of trusted skills, and a triage note. The plan is represented by `Plan` and `Step` in `src/agentic/run_types.py`, alongside `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, side-effect tool word lists, and resolvers for critic, verifier, and count settings. `src/agentic/prompts.py` supplies prompt construction, and `src/agentic/plan_guard.py` guards the plan.

The graph form lives in `src/agentic/dag.py`. `DAGNode` carries a node's arguments, deliverable, and dependencies and serializes both ways. `DAG` supports `add`, `remove`, `modify`, `reorder`, `validate` and `validate_strict`, `topological_order`, `to_plan_steps`, and `compute_levels`, plus a `snapshot` for before/after comparison and `relativize` for path normalization. `route_executor(node)` assigns an execution route per node. Reuse is a first-class operation: `DAG.dag_from_experience` derives a graph from stored experience, `adapt_dag` checks whether an assumption still holds between an old and a new goal, and `compose_dags` / `combine_dags` merge graphs with an explicit join step proposed by `GoalRunner._propose_join_step`.

Adaptation is separated into `src/agentic/adapt.py`: `distinctive_words` and `_word_map` build a lexical mapping between old and new goals, `generalize_nodes` and `instantiate_template` rewrite a saved workflow, `_replace_word` / `_replace_in_args` apply the mapping, and `adapt_tools_skills` plus `adapt_experience` update the capability side of a recalled workflow. `src/agentic/clef_dag.py` provides DAG-related decision-model assistance.

### 3.6 Capability acquisition: tools, plugins, and skills

Aidon can grow its own capabilities. `src/capabilities/plugin_generation.py` drafts a plugin; `src/capabilities/plugin_scan.py` statically scans the source directory, exposing `BLOCKING_TYPES`, `NAME_RE`, `SECRET_RE`, `MAX_PLUGIN_BYTES`, `scan_plugin`, `plugin_tree_hash`, `sandbox_module_paths`, and `_capability_policy`. `src/capabilities/plugins.py` wraps this in a `Preflight` record and `preflight_plugin`, then routes through `adoption_gate` and `ask_plugin_approval` so that adoption requires a human decision; `commit_plugin` and its locked implementation install the plugin into the `PluginRegistry` with recorded test evidence. `PluginRegistry` loads persisted plugins (`load_all`, `_load_all_locked`), reports `tool_names` and `tool_owner`, exposes `skill_texts` restricted by `_trusted_skill_stems`, dispatches `call` with a per-tool `context_for`, and exposes `adopt`.

Skill promotion is tracked by `LifecycleStore` (`src/capabilities/skill_lifecycle.py`): `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check` with a per-day limit. Per the README, skills follow a candidate → validated → trusted lifecycle and only *trusted* skills enter plan prompts. Related modules in the tree include `skill_library.py`, `skill_import.py`, `skill_test_backend.py`, `tool_catalog.py`, `tool_discovery.py`, `capability_registry.py`, `capability_hub.py`, `capability_lookup.py`, `acquisition_governor.py`, and `mcp_acquisition.py` / `mcp_discovery.py` for MCP-sourced tools. `src/agentic/capability_interview.py` and `capability_triage.py` decide which capabilities a goal needs, feeding the `triage_note` consumed by `_plan`.

Dispatch during a run is handled by `ToolDispatchMixin` (`src/agentic/tool_dispatch.py`) over the sandbox `ToolRegistry` (`src/capabilities/tools.py`), which enforces workdir confinement (`_confined`) and exposes registry `call` and `names`. `src/system/goal_tools.py` and the `goal_tool_*` modules extend the tool set per goal type.

### 3.7 Sandboxed execution

`Sandbox` (`src/capabilities/sandbox.py`) runs a command in an isolated workdir with a timeout, memory, process-count, file-size, and CPU-second limits, and with `backend`, `allow_network`, and `require_isolation` parameters. `isolated()` reports whether isolation actually holds — the module docstring says the sandbox "run[s] a command in an isolated workdir, or say[s] so loudly." `_apply_resource_limits` and `_bwrap_argv` implement the bubblewrap path, and `_interpreter_exposes` inspects interpreter exposure. Results are wrapped in `SandboxResult` with an `ok()` predicate. Per the README, supported execution targets include Modal Sandbox, Docker, subprocess, and a VM over SSH; Bubblewrap is the default and a Tier-2 backend is described as a spike.

Execution is coordinated by `PlanRunMixin._execute_plan` (`src/agentic/plan_run.py`) for whole plans and by `DAGExecutor` (`src/agentic/dag_executor.py`) for graphs. The executor computes a DAG fingerprint (`_dag_fingerprint`), keys checkpoints by node id (`_checkpoint_key`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`), classifies transient failures (`_is_transient`), resolves worker counts (`resolve_parallel_workers`), and offers `execute`, `execute_parallel`, `resume`, and `partial_results`. `src/agentic/dag_executor.py` therefore supports crash-resume rather than restart-from-zero.

### 3.8 Verification by code

`src/agentic/verify.py` implements a verifier described as "evidence, not assertion." `verify_plan(workdir, deliverables, criteria)` checks each acceptance criterion via `check_criterion`, resolving names inside the workdir (`resolve_in_workdir`, `_relative_name`). Deliverables are read through `read_deliverable`, which extracts text from PDFs (`_extract_pdf_text`, `_pdf_literal_strings`), Office documents (`_extract_office_text`), and other binaries (`_extract_binary_text`). Domain-specific criteria include `budget_currency_criteria` (with `_ledger_total`, `_currency_cents`, `_currency_list`), `requested_shopping_item_criteria`, and `requested_exact_content_criteria`.

Repair is bounded and targeted: only failed steps are repaired, at most three attempts, per the README, with `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` in `src/agentic/run_types.py` and repair logic in `src/capabilities/repair.py`. `src/agentic/critic.py` and `src/agentic/verifier_model.py` provide an optional model second opinion, which the README states is off by default (`_model_verifier_wanted`, `_resolve_model_verifier_mode`, `_critic_wanted`, `_resolve_critic_mode`). `src/agentic/validator.py`, `src/capabilities/cross_validate.py`, and `src/agentic/image_guard.py` provide further checking, with `image_guard` gating image generation.

### 3.9 Human approval

`ApprovalGate` (`src/interface/approval.py`) is constructed with a decide callback, a timeout, and a policy, and exposes `ask(kind, title, body)` returning a `Decision`. Per the README, one decision card precedes any live action, the card *fails closed on timeout*, and approval can also be granted by replying `approve` or `reject` on WhatsApp or Slack. `GoalRunner.run(goal, spec, research_report, live_actions)` takes `live_actions` as an argument, so the live phase is explicitly fed by the approval outcome. Supporting modules include `preapproval.py`, `preapproval_gate.py`, `mode_stops.py`, `run_control.py`, `phrasing.py`, and surface adapters (`webui.py`, `whatsapp.py`, `slack_*`, `messaging.py`, `reply_delivery.py`).

### 3.10 Live execution, rollback, and delivery

The live phase executes only what was approved, verifies again, and rolls back on failure. Versioned writes are available through `versioned_writes` on the `ToolRegistry` and `src/agentic/file_versions.py`; `plan_is_reversible` in `src/agentic/run_types.py` determines reversibility. Side-effect tools are filtered by `SIDE_EFFECT_TOOL_WORDS` and `allowed_side_effect_tools`. Finalization is handled by `RunFinalizationMixin`, `src/agentic/run_finalization.py`, `delivery_summary.py`, `src/capabilities/outbox.py`, `src/interface/result_delivery.py`, and `src/interface/report.py`.

### 3.11 Learning and governance

Completed runs are persisted. `DagStore` (`src/agentic/dag_store.py`) is a file-based DAG library with `list_dags`, `get`, `save`, `learn`, and `delete`, using `_goal_words`, `_goal_slug`, and `_safe_id`, and consulting `dag_similarity_threshold` for recall of similar graphs. `Memory` records short-term state (`record_stm`), episodic content (`record_episodic`), images (`record_image`), and summaries (`record_summary`), and promotes episodic points to long-term memory (`promote_to_ltm`, `_mark_promoted`), with `prune`, `forget`, `forget_search`, and retention decay in `src/memory/retention.py` and `src/memory/scoring.py`. `src/memory/experience.py` stores the experience records from which DAGs are later derived, and `failure_lessons.py` retains what went wrong.

An idle self-improvement pass exists: `run_learn_cycle(home, sandbox, governor_check, max_per_day)` (`src/agentic/learn_cycle.py`) computes a skill signature, consolidates the library with automatic retirement (`_consolidate`), and is bounded per day. Governance is enforced by `Governor` (`src/agentic/governor.py`), a file-based, fail-closed tracker over `max_calls`, `max_tokens`, and `max_learns` with `check` and `record`, plus `src/agentic/budgets.py` and `src/memory/recall_budget.py` for budget accounting.

### 3.12 Observability, tracing, and resumption

Runs are instrumented throughout: `src/agentic/trace.py` and `src/interface/report.py` record traces, `src/agentic/metrics.py`, `src/agentic/counting.py`, `src/agentic/autonomy_metrics.py`, and `src/agentic/elapsed.py` (with `ElapsedTimer`) collect counters and timings, and `format_run_stats` / `format_duration` / `format_elapsed` render them. `src/agentic/checkpoint.py`, `resume.py`, and `src/interface/run_control.py` support resumption and user control of an in-flight run.

---

## 4. Evaluation

The snapshot is a pinned code and documentation view: signatures, a directory tree, and README content. **It contains no benchmark numbers, no accuracy figures, and no speed measurements.** Nothing below is quantitative.

**What the snapshot shows Aidon can do.**

- *Multi-surface intake.* A goal can be submitted through the WebUI, a conversational CLI, or messaging surfaces; `src/interface/` contains `webui.py` (with pages, runs, settings, workflows, messaging, labs, studios submodules), `repl.py`, `whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`, `messaging.py`, `v1.py` (a v1 API), and `mcp_server.py` / `mcp_client.py` / `mcp_http.py` / `mcp_oauth.py` for MCP.
- *Interview to a verified spec.* `InterviewRunner` plus `Spec.verify()` and `parse_spec_sheet` implement the interview and the attached-sheet path; `intake.py` and `intake_schema.py` support structured intake.
- *Source-bound research and hybrid recall.* `Researcher` with allowlist and cache; `Memory.recall_both` over a hybrid dense/sparse retrieval stack with four interchangeable store backends.
- *Graph-structured planning with execution machinery.* `DAG.validate_strict`, `topological_order`, `compute_levels`, `to_plan_steps`, and a `DAGExecutor` with per-node checkpoints, parallel workers, and `resume`.
- *Multiple execution backends with explicit isolation reporting.* `Sandbox` with resource limits, `isolated()`, and a bubblewrap argv path; Modal, Docker, subprocess, and SSH targets per the README.
- *Artifact-level verification.* Code-based criteria checks with PDF, Office, and binary text extraction, plus budget/currency, shopping-item, and exact-content criteria.
- *Conservative capability acquisition.* Static plugin scanning (blocking types, secret and name patterns, size cap), sandbox testing before adoption, human approval, and a skill lifecycle with per-day governor checks.
- *Fail-closed approval.* A single decision card with a timeout policy, plus chat-native approval replies.
- *Workflow reuse.* A file-based DAG library, `dag_from_experience`, `adapt_dag`, `adapt_experience`, and DAG composition.
- *Governance and instrumentation.* File-based caps on calls, tokens, and learns; budgets; trace and metrics modules.

**Testability hooks visible in the snapshot.** `FakeClient` returns a fixed reply, allowing the loop to be exercised without a live model. `src/agentic/benchmark.py`, `src/agentic/eval.py`, `src/agentic/metrics.py`, and `src/agentic/autonomy_metrics.py` exist as instrumentation modules, and `src/capabilities/skill_test_backend.py` provides a skill test backend — but the snapshot does not include their outputs, so no score, pass rate, latency, or token figure can be reported. The README likewise reports no measurements: the demo video is listed as "coming soon," while a standalone intro deck exists at `demo/assets/index.html`.

**Deployment posture.** Per the README, Aidon has no central Aidon-hosted service; the app and WebUI run on the user's own machine or server, keys stay in local configuration outside the repository, and only the configured sandbox workdir (when Modal is selected) and the data required by opted-in integrations are sent to third parties.

---

## 5. Limitations

- **No empirical results.** The snapshot contains no measurements. Claims about quality, reliability, or efficiency are therefore unquantified in this paper.
- **Immaturity.** The repository is labelled experimental, was built over roughly ten days, and the README states that "not all planned agentic capabilities are implemented yet," with components "continue to be tested."
- **No deterministic plan validation.** `docs`/`ROADMAP`-style future work lists a canonical plan format plus a cross-file validator so that plan, ledger, and deliverables must agree *by code* before approval; this is listed as not built. Today, agreement is enforced by runtime checks rather than by a pre-approval canonical validation pass.
- **Verification is criteria-based, not semantic proof.** `verify_plan` checks enumerated criteria against artifacts in a workdir. It cannot certify open-ended qualities that are not expressible as a criterion. The optional model second opinion is off by default, so the default path relies on code checks alone.
- **Bounded, not open-ended, repair.** Repair is limited to failed steps and to at most three attempts (README), with `MAX_PLAN_REPAIRS` capping replanning. The exact value of `MAX_PLAN_REPAIRS` is not visible in the snapshot.
- **Capability gaps named in the README.** Procedural 3D game-asset generation is limited to cube, sphere, and cylinder primitives — an arbitrary crate, chair, or sword produces no usable mesh yet. A dedicated live toolset exists only as individual live tools (YouTube, webcam), not as a subsystem distinct from sandbox tools.
- **Sandbox backend uncertainty.** A stronger Tier-2 isolation backend is described as a spike; Bubblewrap remains the default "until the probes say otherwise," and `Sandbox.isolated()` exists precisely because isolation may not always hold.
- **Research direction, not implementation.** The Biological Simulation Layer with a fruit-fly connectome (bio-inspired circuits, reinforcement learning with reward signals, emergent decision-making, and the long-term question of machine sentience) is listed as an idea only.
- **Configuration burden.** Several integrations require their own credentials or local configuration (web search providers, YouTube, Gmail, Slack, Playwright MCP, TTS, remote sandbox). Vector-store selection is automatic with fallbacks, but can be forced via `AIDON_MEMORY_BACKEND`.
- **Approval is a single gate.** The design presents one decision card before live action; the snapshot shows no partial or staged approval policy beyond `preapproval` modules and the gate's `policy` parameter.
- **Scope of this paper.** Only components present in the pinned snapshot are described; no capability is attributed to Aidon that the snapshot does not show.

---

## 6. Conclusion

Aidon is a compact, self-hosted agent that turns a plain-language goal into a verified result under human supervision. Its pipeline is explicit and auditable: intake through chat, CLI, or messaging; an optional interview that produces a verified specification; source-bound research and hybrid memory recall; planning as a DAG with dependencies, deliverables, and acceptance criteria; sandboxed execution with resource limits and crash-resume checkpoints; code-based verification of produced artifacts; a fail-closed approval card before any live action; live execution with rollback; and persistence of the DAG and adopted skills so that similar future goals can be recalled and adapted. Capabilities themselves are extensible in a deliberately conservative way — scanned, sandbox-tested, human-approved, and lifecycle-promoted. The system is experimental and unmeasured in the snapshot, and several planned capabilities remain unimplemented; its contribution is architectural and procedural rather than empirical.

---

## 7. References

Descriptive references to the pinned snapshot only. No external papers, authors, or DOIs are cited, because the snapshot supplies no bibliography.

[1] *Aidon README* — project overview, the four showcased capabilities, the seven-step goal flow, model and supporting-stack descriptions, layout summary, quickstart, and post-hackathon future items. Repository: `OppaAI/Aidon`. Pinned at commit `5ecbbdec` (2026-11-04).

[2] *Aidon source tree* — directory listing of `src/` (excluding `vendor/` and `static/`), grouped into `system/`, `memory/`, `agentic/`, `interface/`, `capabilities/`, and `social/`, plus `docker/` and `compose.yaml`.

[3] *Aidon core structure (v1 snapshot)* — signatures without bodies for the 24 flow-critical files, including `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.

[4] `docs/FEATURES.md` — the four hackathon capabilities and Mermaid workflow diagrams (listed in the README; contents not included in the snapshot).

[5] `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries (listed in the README; contents not included in the snapshot).

[6] `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, the v1 API, and MCP (listed in the README; contents not included in the snapshot).

[7] `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home (listed in the README; contents not included in the snapshot).

[8] `docs/INSTALLATION.md` — prerequisites, setup, and launch (listed in the README; contents not included in the snapshot).

[9] `docs/SECURITY.md` — trust boundaries and safe operation (listed in the README; contents not included in the snapshot).

[10] `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon and not built and not demoed (listed in the README; contents not included in the snapshot).

[11] `demo/assets/index.html` — the standalone Aidon intro deck referenced from the README.

[12] `LICENSE` — Apache-2.0, as indicated by the README badge.

[13] *DeepWiki* — the repository's linked documentation assistant, referenced from the README as the place to read Aidon documents.