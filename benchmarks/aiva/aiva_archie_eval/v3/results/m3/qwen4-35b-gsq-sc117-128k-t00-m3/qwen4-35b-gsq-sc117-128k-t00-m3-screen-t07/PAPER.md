# Aidon: A Human-Gated, Verifiable Goal-Execution Agent with Self-Authored Capabilities and Reusable Workflow DAGs

## Abstract

Aidon is an experimental autonomous agent that takes a goal expressed in plain natural language and carries it through planning, sandboxed execution, code-based verification, human approval, live execution, and learning. The system is documented in a pinned repository snapshot (commit `5ecbbdec`) whose README describes a seven-stage pipeline: mode selection (Plan by default, Ask for a guided interview, or Execute, with an attached spec sheet accepted as an alternative input path), research and recall over past episodes and a knowledge base, DAG-based planning with steps, deliverables, and acceptance criteria, sandboxed execution with verification and repair of only failed steps, a single human decision card before any live action, live execution limited to approved work, and persistence of the workflow graph and new skills for reuse. Capabilities grow at runtime: a tool plugin is a directory with a manifest and module files that is tested in the sandbox, scanned for unsafe patterns, and adopted only on human approval; skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts. Reasoning is served by Muse Spark Open via Baseten; a local Ollama-served Llama 3.2 handles front-end conversation, and a Clef 9B model handles routing and ranking in the described deployment. Memory uses SQLite with optional FAISS, or Qdrant, with EmbeddingGemma 2 embeddings. The snapshot provides signatures and documentation but no measurements, so this paper reports architecture and capability scope only, with no accuracy, latency, or cost figures.

## 1. Introduction

A great many people want to use AI to accomplish nontrivial tasks, and few want to first learn to write effective prompts or to steer a model through the intermediate steps a task implies. Aidon is built around the alternative: let the agent itself work out the workflow required by the user's goal, while keeping time and token use modest. The README states the motivation directly and frames the project as a submission to the Meta Global AI Developer Hackathon, written between October 26 and November 4, 2026.

Four capabilities are presented as the project's showcase:

1. **Natural language and interview as source input.** Goals arrive in plain language through chat, WhatsApp, Slack, or the command line. Plan mode is the default; Ask mode conducts a guided interview that produces a verified specification before planning; an attached spec sheet can supply requirements directly; Execute mode runs straight through.
2. **Self-authored capabilities.** The agent drafts, sandbox-tests, and adopts tools and skills that plug into its own workflows. Adoption requires human approval; skills follow a candidate → validated → trusted lifecycle, and only trusted skills appear in plan prompts.
3. **Human-in-the-loop decisions.** Consequential actions pass through human review before going live, with verification and rollback on failure. Work runs in a sandbox first and is verified by code; only failed steps are repaired, at most three attempts; the approval card fails closed on timeout; approvals may also be given by replying `approve` or `reject` in WhatsApp or Slack.
4. **DAG workflow generation and reuse.** Plans are directed acyclic graphs whose nodes carry dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.

This paper describes the architecture implied by the snapshot's README, source tree, and the signatures of its 24 flow-critical files. It reports no performance numbers, because the snapshot contains none.

## 2. Related Work

The snapshot does not cite prior systems, so the comparison below is deliberately general and describes categories of agent design rather than specific papers.

- **Conversational assistants** take turns and answer. Aidon overlaps at the intake layer — a locally served chat model handles lightweight conversational turns — but the conversational layer is not where the system's commitments live; the goal loop is.
- **Tool-calling agents** invoke a fixed tool set. Aidon's loop executes only sandbox tools directly (`capabilities/tools.py` is described as "the only tools the loop executes directly"), while plugin tools enter through a governed adoption path.
- **Code-executing agents** write and run code to satisfy a request. Aidon shares this posture and adds a resource-limited sandbox, code-based verification of deliverables, and a bounded repair loop.
- **Workflow and graph planners** compile tasks into ordered steps. Aidon represents plans as DAGs with validation, topological ordering, level computation, and crash-resume checkpoints, and treats the graph as a persistable artifact rather than a transient plan.
- **Memory-augmented agents** store and retrieve experience. Aidon separates episodic and knowledge collections, supports hybrid dense/sparse ranking with retention-based decay, and uses recalled experience to seed and adapt workflows.
- **Autonomy-level frameworks** describe how much an agent may act unattended. Aidon makes the boundary concrete and mechanical: one approval gate before live action, failing closed on timeout.

Aidon's distinguishing combination, as documented, is the coupling of runtime capability authoring with a fail-closed approval gate and code-based verification, plus workflow reuse across runs.

## 3. Method / Architecture

The pipeline below follows the order in which the snapshot places each stage.

### 3.1 Entry, configuration, and runtime construction

`src/system/main.py` exposes `main(argv)`, built on a CLI parser (`cli_parser.py`) with a WebUI path (`cli_webui.py`) and a goal-loop entry (`agentic/loop.py`). `Config` (`src/system/config.py`) is a dataclass loaded from the environment and `.env` under the Aidon home (`default_home`, `load_dotenv`, `workdir`, `library_dir`, `ingest_path`, `ensure_home`), and includes a `_tool_posture()` accessor.

`src/system/runtime.py` contains the shared construction helpers used by both the CLI and service startup: `_make_memory`, `_make_governor`, `_run_workspace`, `_run_sandbox`, `_cli_gate`, `_scheduled_gate`, `_make_web_researcher`, `make_deep_researcher`, `_network_available`, `_startup_style`, and a `_LazyMemory` wrapper that defers memory construction until first attribute access.

Model access is abstracted behind `ModelClient` in `src/system/model_client.py`, with `Message`, `ToolCall`, and `ChatResponse` types and three implementations: `HttpModelClient`, `NativeModelClient`, and `MetaModelAPIClient`, plus a `FakeClient` used for deterministic replies. The README maps these to specific providers: Muse Spark Open (Baseten) for agentic reasoning, Llama 3.2 over local Ollama for front-end chat, Clef 9B for routing and ranking, Muse Image 1.0 for image work, Muse Voice Transcribe for speech-to-text, SAM for segmentation, Fish Audio for speech output, and EmbeddingGemma 2 for embeddings.

Interfaces live in `src/interface/`: WebUI (`webui.py` and its page/HTTP/settings/runs/workflows modules), messaging (`messaging.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`, `whatsapp.py`, `reply_delivery.py`, `result_delivery.py`), a v1 API (`v1.py`), MCP client and server (`mcp_client.py`, `mcp_http.py`, `mcp_server.py`, `mcp_oauth.py`), triggers and scheduling (`triggers.py`, `scheduler_loop.py`), and run control (`run_control.py`).

### 3.2 Mode selection and intake

The README names Plan mode as the default, Ask mode for a guided interview, and Execute mode for a straight-through run; an attached spec sheet can also provide requirements.

`agentic/interview.py` implements `InterviewRunner` (`start_from_message`, `ensure_template`, `load_attached_spec`, `_prefill`, `_save_spec`, `_record_exchange`) producing an `InterviewResult`. `agentic/spec.py` defines `Spec` with `verify()`, `to_dict`/`from_dict`, `spec_sheet`, `spec_sheet_md`, `_parse_budget`, and `parse_spec_sheet`, alongside `PLACEHOLDERS` and `SPEC_SHEET_TEMPLATE`. The interview is described in its own docstring as happening "in chat, not in cards." Adjacent intake modules appear in the tree (`intake.py`, `intake_schema.py`, `capability_interview.py`, `capability_triage.py`, `interface/interview_store.py`) and are mixed into the goal runner as `CapabilityInterviewMixin`.

### 3.3 Research and recall

`agentic/research.py` defines `Source`, `ResearchReport`, and `Researcher`, whose constructor takes `timeout_seconds`, `allowlist`, `grants`, `parallel_tools`, `allow_local`, and `cache`, with `fetch(url)` and `research(question, urls, claims)`. A `_NoRedirect` handler controls redirects. The README states the constraint plainly: facts are reported only if a source excerpt contains them. Search providers are Tavily or SearXNG; YouTube search, metadata, and transcripts live in `src/social/` (`youtube.py`, `youtube_transcript.py`).

Recall is handled by `src/memory/memory.py`. `Memory` records short-term and episodic points (`record_stm`, `record_episodic`, `record`, `record_image`), supports `recall`, `recall_both` (separate episode and knowledge limits), `remember`, `forget`, `prune`, `promote_to_ltm`, `conversation_history`, `conversation_context`, and `record_summary`. `src/memory/stores.py` provides `Point`, `Hit`, and four store adapters — `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore` — with `make_store`, cosine similarity, reciprocal rank fusion (`_rrf`), and `retention_rank`. The README describes backend auto-selection that preserves a configured Qdrant store, otherwise prefers SQLite+FAISS, then Qdrant, then plain SQLite, with `AIDON_MEMORY_BACKEND` as a forced override, and optional FastEmbed/SPLADE sparse retrieval falling back to keyword vectors. `retention.py` supplies decay and pruning policy; `redaction.py` handles redaction.

### 3.4 Planning and DAG construction

`agentic/planning.py` contributes `PlanningMixin` to `GoalRunner`, with `_plan(goal, failure_context, spec, research_context, skill_full, triage_note)`, `_research_and_replan`, `_memory_query_variants`, `_memory_context`, `_failure_lessons_note`, and `_fallback_image_edit_plan`, plus `MAX_REPLANS` and `_SKILL_FULL_CHARS`.

`agentic/dag.py` defines `DAGNode` and `DAG` with `snapshot`, `add`, `remove`, `modify(node_id, args, deliverable, depends_on)`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags`, alongside `route_executor(node)` and path relativization helpers. `agentic/run_types.py` supplies the `Plan` and `Step` dataclasses, `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `SIDE_EFFECT_TOOL_WORDS`, and mode-resolution helpers (`_critic_wanted`, `_model_verifier_wanted`, `_resolve_count`, `_resolve_critic_mode`). Routing and ranking decisions are supported by `router.py`, `semantic_router.py`, `clef_router.py`, `clef_dag.py`, `clef_validate.py`, `clef_recovery.py`, and `clef_client.py`.

### 3.5 Sandboxed execution, verification, and repair

`capabilities/sandbox.py` implements `Sandbox` with `workdir`, `timeout_seconds`, `mem_mb`, `nproc`, `fsize_mb`, `cpu_seconds`, `backend`, `allow_network`, and `require_isolation`, plus `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits`, `_bwrap_argv`, `_interpreter_exposes`, and `SandboxResult.ok()`. Its docstring states the intent: "run a command in an isolated workdir, or say so loudly." The README names Modal Sandbox, Docker, subprocess, and a VM over SSH as execution targets, with Bubblewrap and Docker for local execution.

`capabilities/tools.py` implements `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call(name, args)` and `names()`, plus `ToolResult`, a workdir-confined path helper `_confined`, and `_calc`. `agentic/tool_dispatch.py` contributes `ToolDispatchMixin` and `_normalize_shell_args`.

Verification is code-based. `agentic/verify.py` exposes `verify_plan(workdir, deliverables, criteria)`, `check_criterion`, `read_deliverable`, `resolve_in_workdir`, extractors for PDF, Office, and binary text, `_ledger_total`, and criterion builders for budget currency, requested shopping items, and requested exact content. An optional model second opinion exists (`verifier_model.py`, `_model_verifier_wanted`) and is off by default per the README. `plan_run.py` contributes `PlanRunMixin._execute_plan`, which coordinates plan-wide validation, repair, and execution; `repair.py`, `plan_guard.py`, `validator.py`, `cross_validate.py`, and `checkpoint.py` appear in the tree. Repair is limited to failed steps, at most three attempts.

`agentic/dag_executor.py` implements `DAGExecutor` with checkpoint management (`_checkpoint_key`, `_dag_fingerprint`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`), `execute`, `execute_parallel(max_workers)`, `resume`, and `partial_results`, with `_is_transient` used to distinguish transient failures.

### 3.6 Human approval

`interface/approval.py` defines `Decision` and `ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)`. `runtime.py` builds the gate through `_cli_gate` and `_scheduled_gate`. The README specifies one decision card before any live action, fail-closed behavior on timeout, and approval by replying `approve` or `reject` in WhatsApp or Slack. `preapproval.py` and `preapproval_gate.py` appear in the interface layer, as do `mode_stops.py` and `run_control.py`.

### 3.7 Live execution and finalization

`plan_run.py` and `plan_execution.py` drive execution of approved work; `run_finalization.py` and `run_support.py` contribute finalization and support mixins to `GoalRunner`. `file_versions.py` supports versioned writes (the `versioned_writes` flag appears in both `ToolRegistry` and `GoalRunner`), and `plan_is_reversible` in `run_types.py` indicates reversibility is computed rather than assumed. Delivery is handled by `result_delivery.py`, `delivery_summary.py`, and `report.py`.

### 3.8 Learning and capability growth

`agentic/dag_store.py` implements a file-backed `DagStore` with `list_dags`, `get`, `save`, `learn(goal, nodes)`, and `delete`, using `dag_similarity_threshold` for recall. `agentic/adapt.py` provides `distinctive_words`, `_word_map`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience` for adapting a saved workflow to a new goal instead of replaying it.

`capabilities/plugins.py` implements `PluginRegistry` (`load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `call`, `context_for`, `adopt`) with `preflight_plugin`, `ask_plugin_approval`, and `commit_plugin`, drawing on `plugin_scan.py` (`scan_plugin`, `adoption_gate`, `BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `SECRET_RE`, `NAME_RE`, `plugin_tree_hash`, `sandbox_module_paths`). `capabilities/skill_lifecycle.py` implements `LifecycleStore` with `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check`. `agentic/learn_cycle.py` provides `run_learn_cycle(home, sandbox, governor_check, max_per_day)` with `_consolidate` for idle consolidation over the skill library.

Budget enforcement is file-based and fail-closed: `agentic/governor.py` implements `Governor(home, max_calls, max_tokens, max_learns)` with `check` and `record`. Observability modules (`trace.py`, `metrics.py`, `autonomy_metrics.py`, `budgets.py`, `counting.py`, `elapsed.py`) appear in the tree.

## 4. Evaluation

The snapshot supports a qualitative evaluation only. No benchmark numbers, accuracy figures, or latency measurements are present in the README, the tree, or the signature listing, and none are reported here.

What the snapshot does establish:

- **End-to-end goal execution across four surfaces.** The quickstart runs `./setup.sh`, `./launch.sh` (WebUI at `http://127.0.0.1:8765/`), `./launch.sh --cli`, and `./launch.sh goal "Plan a dinner for two"`; `main.py` accepts `python -m src.system.main goal "..."`. Messaging surfaces for WhatsApp and Slack exist in `src/interface/`.
- **Three intake paths.** Plan mode by default, Ask mode interview producing a verified `Spec` (`Spec.verify()`), an attached spec sheet parsed by `parse_spec_sheet`, and Execute mode.
- **Sourced research with an explicit constraint.** `Researcher` accepts an allowlist, grants, and a cache; the README states facts are used only when a source excerpt contains them.
- **Code-based verification of deliverables.** `verify_plan` checks criteria against the workdir, reading deliverables including PDF, Office, and binary text, with criterion builders for budget currency, shopping items, and exact requested content.
- **Bounded autonomy.** One approval gate before live action, failing closed on timeout; repair limited to failed steps with at most three attempts; a governor enforcing call, token, and learn caps.
- **Runtime capability authoring.** Plugin preflight, static scanning for unsafe patterns, human approval before adoption, immediate availability of adopted tools in the current run, and a candidate → validated → trusted skill lifecycle gating what enters plan prompts.
- **Workflow persistence and reuse.** `DagStore.learn` plus `adapt_experience`/`adapt_dag` for adapting saved workflows to similar goals.

Two caveats apply to this evaluation. First, the pinned snapshot contains signatures without bodies, so behavior is inferred from docstrings, names, and call structure rather than from inspected implementations. Second, the tree includes files named `benchmark.py`, `eval.py`, `metrics.py`, and `autonomy_metrics.py`, but the snapshot supplies no signatures, results, or harness details for them; therefore no quantitative claim about plan quality, success rate, or cost can be made. The README's demo section likewise lists a three-minute YouTube demo as "coming soon" and points to a standalone intro deck, so no recorded outcome is available either.

## 5. Limitations

Grounded in the snapshot:

- **Experimental and short-lived.** The repository is labeled experimental, was written in a ten-day window, and the README states that not all planned agentic capabilities are implemented yet.
- **Approval is a hard dependency.** Consequential actions require human review, and the approval card fails closed on timeout. Unattended operation is therefore bounded by consent, and a timeout blocks rather than proceeds. The tree also contains `interface/autonomy.py` and `agentic/autonomy_metrics.py`, but the snapshot gives no detail on how much autonomy can be granted.
- **Repair is bounded.** At most three attempts, with `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` constants; there is no evidence of unbounded self-repair.
- **Verification coverage is code-defined.** `verify_plan` checks criteria it is given; the model second opinion is optional and off by default, so verification is only as broad as the extracted text and the criteria builders cover.
- **Not built yet (README, post-hackathon).** Procedural 3D game-asset generation beyond cube, sphere, and cylinder primitives; a dedicated live toolset as a subsystem distinct from sandbox tools; a stronger sandbox backend behind the isolation seam, with Bubblewrap remaining the default; deterministic plan validation via a canonical plan format and cross-file validator so that plan, ledger, and deliverables must agree by code before approval; and a biological simulation layer exploring bio-inspired circuits and reinforcement learning.
- **Isolation is conditional.** `Sandbox` exposes `isolated()` and `require_isolation`, and its docstring says it will "say so loudly" — isolation is reported rather than assumed, and network access is a separate flag.
- **Memory backends are heterogeneous.** Backend selection is automatic with fallbacks, sparse retrieval requires optional FastEmbed/SPLADE, and keyword vectors are the fallback; behavior therefore varies by configuration.
- **No hosted service.** There is no central Aidon-hosted service; the app and WebUI run on the user's own machine or server, and Modal or third-party integrations receive the data their features require.
- **Prompt-engineering burden is reduced, not removed.** The interview produces a verified spec, but the user still supplies goals, answers interview questions, and approves actions.

## 6. Conclusion

Aidon is a documented, signature-level architecture for goal execution in which a natural-language goal is turned into a verified specification, researched with sources, planned as a DAG, executed in a resource-limited sandbox, checked by code, gated by a fail-closed human approval, executed live with rollback on failure, and then persisted so that similar goals reuse and adapt the workflow. Its distinctive properties, as described in the snapshot, are runtime capability authoring under human approval, a trust lifecycle that controls what enters plan prompts, and code-based verification of deliverables. The implementation is experimental, produced during a ten-day hackathon, and the snapshot provides no measurements — so the contribution here is a coherent design for human-gated, verifiable autonomy, not an evaluated performance result.

## References

1. **Aidon README** — pinned snapshot, commit `5ecbbdec`. Project description, hackathon capabilities, model and service stack, quickstart, layout, and post-hackathon roadmap items. Repository: `OppaAI/Aidon` (Apache-2.0).
2. **Aidon source tree (`src/`)** — pinned snapshot listing of `src/system/`, `src/memory/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, `src/social/`, `docker/`, and `compose.yaml`.
3. **Aidon core structure (v1 snapshot)** — signatures without bodies for the 24 flow-critical files cited in §3: `system/main.py`, `system/model_client.py`, `system/config.py`, `system/runtime.py`, `agentic/loop.py`, `agentic/interview.py`, `agentic/spec.py`, `agentic/research.py`, `agentic/planning.py`, `agentic/dag.py`, `agentic/adapt.py`, `agentic/dag_executor.py`, `agentic/plan_run.py`, `agentic/verify.py`, `agentic/dag_store.py`, `agentic/learn_cycle.py`, `agentic/governor.py`, `memory/memory.py`, `memory/stores.py`, `capabilities/sandbox.py`, `capabilities/tools.py`, `capabilities/plugins.py`, `capabilities/skill_lifecycle.py`, and `interface/approval.py`.
4. **Aidon documentation set** — `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`, referenced from the README; contents not included in the snapshot. The ROADMAP is described as distinguishing what is built, what is not built, and what is post-hackathon.
5. **Aidon DeepWiki documentation portal** — linked from the README as the location of Aidon documents.
6. **Aidon demo assets** — `demo/assets/index.html`, the standalone intro deck referenced in the README; the YouTube demo is listed as forthcoming.
7. **Provider and library documentation named in the README** — Meta Model API (Muse Spark Open, Muse Image 1.0, Muse Voice Transcribe, SAM), Baseten inference, Modal cloud compute and sandboxes, Ollama serving Llama 3.2, Clef 9B decision model, Google EmbeddingGemma 2 via Sentence Transformers and PyTorch, FAISS, Qdrant, Fish Audio, Docker and Bubblewrap, Tavily and SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, Three.js and three-vrm, FFmpeg, and Pillow. These are named as components of Aidon's stack; the snapshot does not include their internal documentation, and no external papers are cited.