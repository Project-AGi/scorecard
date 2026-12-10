# Aidon: A Human-Approved, Verifiable Goal-Execution Agent with Self-Extending Capabilities

## Abstract

Aidon is an experimental autonomous AI agent that takes a single goal expressed in plain natural language and carries it through research, planning, sandboxed execution, code-based verification, human approval, live execution, and learning. The system is built around a fixed pipeline: a goal is either planned directly (Plan mode, the default), refined through a conversational interview into a verified specification (Ask mode), supplied as an attached spec sheet, or run straight through (Execute mode). The agent then performs source-grounded research and hybrid recall over past episodes and knowledge, constructs a plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, executes it in a sandbox (Modal, Docker, subprocess, or a VM over SSH), verifies results by code with an optional model second opinion that is off by default, repairs only failed steps under a bounded attempt budget, presents one human decision card before any live action, executes only what was approved with rollback on failure, and persists the resulting DAG and any new skills for reuse and adaptation on similar future goals. Aidon can also draft, sandbox-test, statically scan, and — on human approval — adopt new tools and plugins, and manages skills through a candidate → validated → trusted lifecycle in which only trusted skills enter plan prompts. The agentic reasoning is served by Muse Spark Open; a local Llama 3.2 model handles front-end conversation turns, and a Clef 9B decision model handles compact routing and ranking decisions. This paper describes the architecture and pipeline as documented in a pinned snapshot of the repository, and states plainly where the snapshot provides no measurements.

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or how to guide an AI through the necessary steps. Aidon is built to close that gap: the user states a goal, and the agent works out the workflow itself, using as little time and tokens as it can. The design premise stated in the repository README is that autonomy should never outrun the owner's consent, and that nothing unproven should go live.

Three properties follow from that premise and shape the whole system. First, the interface is conversational rather than programmatic: goals arrive as natural language in a WebUI, on the command line, or over WhatsApp and Slack, and a guided interview can convert loose chat answers into a verified specification. Second, work is proven before it is trusted: execution happens in a sandbox, verification is done by code against explicit acceptance criteria, and only failed steps are repaired, at most three attempts. Third, consequential actions pass a human decision card that fails closed on timeout, so silence is treated as refusal rather than as consent.

Aidon additionally grows its own capabilities. A tool plugin is a directory containing a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and in every later goal. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills are admitted into plan prompts.

This paper documents Aidon as it exists in a pinned snapshot of the repository (commit `5ecbbdec`, dated 2026-11-04), consisting of the README, the `src/` layout, and the signatures — imports, classes, and functions, without bodies — of 24 flow-critical files. The snapshot is the sole evidence used here. Where the snapshot contains no measurement, this paper says so rather than supplying a number.

## 2. Related Work

The snapshot does not cite external literature, so this section stays general and describes categories of approach rather than specific systems.

Autonomous goal-execution agents are commonly built as a loop in which a language model proposes actions, tools are invoked, and observations are fed back. Aidon's snapshot contains exactly such a loop (`run_react` in `src/agentic/loop.py`, with a `ToolRegistry` described as "the only tools the loop executes directly"), but wraps it in three structures that distinguish it from a bare tool loop: an explicit DAG representation of the plan with dependencies and acceptance criteria, a sandbox-first execution stage with code-based verification and bounded repair, and a human approval gate placed before any live action.

Retrieval-augmented designs typically retrieve passages and let the model synthesize an answer. Aidon's research stage is narrower by construction: `Researcher.research` takes a question, URLs, and claims, and the README states that facts are admitted "only if a source excerpt contains them." The `Researcher` constructor exposes an allowlist, grants, parallel-tool and local-access flags, and a cache, indicating that source admission is governed rather than open.

Memory-augmented agents usually keep a single vector store. The snapshot instead describes a pluggable memory framework: SQLite with optional FAISS CPU indexes, or Qdrant, with automatic selection that preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS, then falls back to Qdrant, then to plain SQLite, and an `AIDON_MEMORY_BACKEND` override. Retrieval is hybrid, combining dense vectors with sparse signals via reciprocal rank fusion (`_rrf`, `_hybrid_search`), with learned sparse retrieval available through FastEmbed/SPLADE and keyword vectors used when it is not enabled.

Self-extending agents generally install tools written by a model. Aidon's plugin path is gated: preflight, static scan for blocking patterns and secrets, sandbox test evidence, human approval, and a recorded tree hash, followed by a skill lifecycle in which only trusted skills reach plan prompts.

Finally, workflow-reuse systems typically cache and replay prior plans. Aidon's `src/agentic/adapt.py` and `DAG.adapt_dag` instead generalize saved nodes and instantiate them against a new goal, with a similarity threshold (`dag_similarity_threshold`) and assumption checking (`_assumption_holds`), so a recalled workflow is adapted rather than replayed blindly.

## 3. Method and Architecture

Aidon's code lives in `src/`, grouped rather than flat: `src/system/` (configuration, model client, entry point), `src/memory/` (stores, embeddings, records, entity graph, knowledge base, experience, redaction), `src/agentic/` (goal loop, DAG, adaptation, interview, validation, budgets, trace, research), `src/interface/` (WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), and `src/social/` (one-way publishing to Threads and Instagram, plus YouTube search, metadata, and transcripts). `docker/` holds the Dockerfile and an opt-in desktop launcher, and `compose.yaml` provides standard, development, desktop, and clean-home profiles. The pipeline below follows the order in which the snapshot's components are invoked.

### 3.1 Entry, configuration, and runtime construction

`src/system/main.py` exposes `main(argv)`, which builds a command-line parser (`cli_parser.build_parser`), loads configuration (`Config.load(home)`, with `load_dotenv`, `default_home`, `ensure_home`, `workdir`, `library_dir`, `ingest_path`, and a `_tool_posture` setting), and dispatches to the WebUI (`cli_webui.run_webui`) or to the goal loop (`agentic.loop.GoalRunner`). The documented entry points are `./setup.sh`, filling in an endpoint, key, and model name in `$AIDON_HOME/.env`, then `./launch.sh` (WebUI at `http://127.0.0.1:8765/`), `./launch.sh --cli`, or `./launch.sh goal "Plan a dinner for two"`; equivalently `python -m src.system.main goal "..."`.

`src/system/runtime.py` supplies the shared construction helpers used by both CLI and service startup: `_make_memory`, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_network_available`, `_run_workspace`, `_run_sandbox`, `_cli_gate`, `_scheduled_gate`, `_startup_style`, and a `_LazyMemory` wrapper that defers memory construction. The presence of `_network_available` and of `Sandbox.isolated()` / `require_isolation` indicates that the runtime determines and reports whether isolation and network access are actually available, rather than assuming them.

### 3.2 Model layer and routing

`src/system/model_client.py` defines one interface with several implementations: `ModelClient` with `chat`, `chat_stream`, and `chat_response`; `HttpModelClient` (OpenAI-style payloads, `_payload`, `_post`, `_content`, streaming); `NativeModelClient` (an Ollama-style native chat API, with `think` and `num_ctx`); `MetaModelAPIClient`; and `FakeClient`, a fixed-reply client used for testing. `ChatResponse` carries `Message` and `ToolCall` records and provides `parse_native_tool_calls`, `parse_openai_tool_calls`, `estimate_tokens`, `image_message`, and `image_file_message`. A `_KeepAlive` helper pools connections per origin.

The README assigns roles across this layer. Muse Spark Open, served from the Baseten API, is the reasoning engine: goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results; lightweight phases may use a fast model tier to keep costs down. Llama 3.2, served through local Ollama, handles the front-end chat experience. Clef 9B, served by Modal, handles compact routing and ranking decisions including intent routing and workflow selection, with a configurable model ID. Muse Image 1.0 is used as a tool, not as the agent, and only when a workflow requires an image; it is approval-gated and credit-aware. Muse Voice Transcribe provides speech-to-text only, through a transcribe tool. SAM provides segmentation for video editing via the Meta Model API Responses API. Fish Audio provides text-to-speech. Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch, produces dense embeddings for text and images. The tree contains `system/model_router.py`, `agentic/router.py`, `agentic/semantic_router.py`, and `agentic/clef_client.py`, consistent with this split of responsibilities.

### 3.3 Mode selection and the interview to a verified spec

The first pipeline step is mode selection. Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec. An attached spec sheet can supply the requirements directly, or the run can proceed straight through in Execute mode.

`src/agentic/interview.py` implements this as `InterviewRunner`, constructed with a client, home, memory, gate, conversation ID, and a maximum question count. `start_from_message` begins an interview from a user message, `ensure_template` materializes the spec sheet, `load_attached_spec` ingests an attached sheet, `_prefill` seeds a spec from a previous one, `_save_spec` persists it, and `_record_exchange` logs each turn. `_content_words` and `_goals_related` support the judgement of whether a new goal relates to a previous one. `InterviewResult` carries the outcome.

`src/agentic/spec.py` defines the `Spec` dataclass with `to_dict`, `from_dict`, and `verify`, plus `spec_sheet` and `spec_sheet_md` renderers, `parse_spec_sheet`, `_parse_budget`, and the module-level `PLACEHOLDERS` and `SPEC_SHEET_TEMPLATE`. Verification is a method on the spec itself, so the interview's product is a checked artifact rather than free text. The tree also contains `agentic/intake.py`, `agentic/intake_schema.py`, `agentic/capability_interview.py`, `agentic/capability_triage.py`, and `interface/interview_store.py`.

### 3.4 Research and recall

The second step is research and recall: web search and YouTube, plus hybrid recall over past episodes and knowledge, with facts admitted only when a source excerpt contains them.

`src/agentic/research.py` defines `Source` and `ResearchReport` (both serializable), a `_NoRedirect` handler, and a `Researcher` constructed with a timeout, an allowlist, grants, parallel-tool and local-access flags, and a cache; its `fetch` and `research` methods take a URL or a question with URLs and claims. The tree adds `agentic/research_allow.py`, `research_cache.py`, `research_agents.py`, and `deep_research.py`, and `capabilities/search.py` for the search providers (Tavily or SearXNG, per the README).

Recall runs through `src/memory/memory.py`. `Memory` is constructed with a home, an embedder, a store, and an entity graph, and exposes `record`, `record_image`, `record_stm`, `record_episodic`, `remember`, `record_access`, `recall`, `recall_both` (separate episode and knowledge limits), `forget_search`, `forget`, `prune`, `promote_to_ltm`, `_mark_promoted`, `list_points`, `iter_points`, `conversation_history`, `conversation_context`, and `record_summary`. `src/memory/stores.py` provides `Point`, `Hit`, `retention_rank`, `_cosine`, `_rrf`, and `_hybrid_search`, together with `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore`, and `make_store`. `src/memory/embedder.py` supplies `Embedder`, `HashEmbedder`, and `tokens`; `keyword_sparse_vector` and `sparse_weights` supply keyword vectors when learned sparse retrieval is not enabled. Retention is handled by `src/memory/retention.py` (`decay_score`, `is_grace_protected`, `should_prune`), with `recall_budget.py`, `redaction.py`, `extraction.py`, `entity_graph.py`, `kb.py`, `experience.py`, `failure_lessons.py`, and `scoring.py` alongside.

### 3.5 Planning as a DAG

The third step is planning: steps, deliverables, and criteria, expressed as a DAG rather than a loose list.

`src/agentic/planning.py` provides `PlanningMixin` with `_plan(goal, failure_context, spec, research_context, skill_full, triage_note)`, `_memory_context`, `_memory_query_variants`, `_failure_lessons_note`, `_research_and_replan`, and `_fallback_image_edit_plan`, together with `MAX_REPLANS` and `_SKILL_FULL_CHARS`. `src/agentic/run_types.py` defines `Plan`, `Step`, `RunReport`, `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `SIDE_EFFECT_TOOL_WORDS`, `plan_is_reversible`, and the resolution helpers `_resolve_count`, `_resolve_critic_mode`, `_resolve_model_verifier_mode`, `_critic_wanted`, `_mentions_file`, and `_model_verifier_wanted`.

`src/agentic/dag.py` defines `DAGNode` (serializable) and `DAG`, with `snapshot`, `add`, `remove`, `modify`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags`, plus `route_executor` and path relativization helpers. `GoalRunner` in `src/agentic/loop.py` carries `_propose_join_step`, `_is_image_edit_goal`, and `_composed_plan`, which use these composition operations. The tree contains `agentic/clef_dag.py`, `plan_guard.py`, `step_lines.py`, and `dag_executor.py` for the execution side.

### 3.6 Sandboxed execution

The fourth step is execution in a sandbox — Modal Sandbox, Docker, subprocess, or a VM over SSH — with verification by code and repair of only failed steps, at most three attempts.

`src/capabilities/sandbox.py` defines `SandboxResult` with `ok()`, and `Sandbox` constructed with a workdir, timeout, memory, process count, file size, CPU seconds, backend, network flag, and `require_isolation`. Its `run` method takes a command, environment, and input text; `isolated()` reports whether isolation is actually in effect; `_apply_resource_limits` and `_bwrap_argv` implement limits and the bubblewrap argument vector; `_interpreter_exposes` inspects the interpreter. The README states that bubblewrap stays the default local backend, with Modal for remote sandboxes, Docker for local execution, and SSH for an owner-operated VM.

`src/capabilities/tools.py` defines `ToolResult`, `Tool`, and `ToolRegistry` (constructed with a workdir, sandbox, `versioned_writes`, and `network_available`), with `call`, `names`, `_confined`, and `_calc`. The registry is described in the snapshot as the only set of tools the loop executes directly. `src/agentic/tool_dispatch.py` provides `ToolDispatchMixin` and `_normalize_shell_args`.

`src/agentic/dag_executor.py` provides `DAGExecutor`, constructed with a DAG, a run-node callback, state, and a run ID, with checkpoint management (`_checkpoint_key`, `_dag_fingerprint`, `_ensure_identity`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`), `partial_results`, `execute`, `execute_parallel(max_workers)`, and `resume`, plus `_is_transient` and `resolve_parallel_workers`. This is the crash-resume path.

`src/agentic/plan_run.py` provides `PlanRunMixin._execute_plan(goal, plan)`, the plan-wide validation, repair, and execution coordinator, importing `verify_plan`, `budget_currency_criteria`, `requested_exact_content_criteria`, `requested_shopping_item_criteria`, and the `Decision` type. `src/agentic/plan_execution.py` provides `PlanExecutionMixin`, and `src/capabilities/repair.py` supports repair of failed steps. The attempt bound is `MAX_ATTEMPTS` in `run_types.py`, stated in the README as at most three attempts.

### 3.7 Verification by code

Verification is code-based, with an optional model second opinion that is off by default.

`src/agentic/verify.py` implements `verify_plan(workdir, deliverables, criteria)` and `check_criterion(workdir, criterion)`, with `resolve_in_workdir` and `_relative_name` for path handling, `read_deliverable` for reading artifacts, and text extractors `_extract_pdf_text`, `_extract_office_text`, `_extract_binary_text`, and `_pdf_literal_strings` (using `zipfile` and `zlib`). It also derives criteria from the goal itself: `budget_currency_criteria`, `requested_shopping_item_criteria`, and `requested_exact_content_criteria`, with `_ledger_total`, `_currency_cents`, and `_currency_list` for monetary checks. `src/agentic/verifier_model.py` provides the optional model verifier, and `src/capabilities/cross_validate.py`, `agentic/validator.py`, `agentic/critic.py`, and `agentic/plan_guard.py` provide further checking stages.

### 3.8 Human approval

The fifth step is a single decision card before any live action, failing closed on timeout.

`src/interface/approval.py` defines `Decision` and `ApprovalGate`, constructed with a `decide` callback, a timeout, and a policy, exposing `ask(kind, title, body)`. The README states that approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. `src/system/runtime.py` supplies `_cli_gate` and `_scheduled_gate`, which construct gates for interactive and scheduled runs respectively. The tree contains `interface/preapproval.py`, `preapproval_gate.py`, and `mode_stops.py` for related gating, and `capabilities/acquisition_governor.py` for capability acquisition.

The same gate is reused for capability adoption: `src/capabilities/plugins.py` provides `preflight_plugin`, `ask_plugin_approval`, `commit_plugin`, and `_commit_plugin_locked`, and `PluginRegistry.adopt` takes a gate and an approval flag.

### 3.9 Live execution

The sixth step executes only what was approved, verifies, and rolls back on failure. `plan_is_reversible` in `run_types.py` classifies reversibility, and `versioned_writes` is threaded through `ToolRegistry` and `GoalRunner`, with `src/agentic/file_versions.py` supporting versioned file writes. `src/agentic/run_finalization.py` provides `RunFinalizationMixin`, and `src/agentic/delivery_summary.py`, `interface/result_delivery.py`, `interface/reply_delivery.py`, and `interface/report.py` handle reporting and delivery of results. `src/interface/run_control.py` and `src/agentic/resume.py` and `checkpoint.py` support run control and resumption.

### 3.10 Learning and self-extension

The seventh step persists the DAG and new skills so that the next similar goal reuses and adapts them, saving tokens and calls.

`src/agentic/dag_store.py` provides `DagStore` (constructed with a home) with `list_dags`, `get`, `save`, `learn`, `delete`, and helpers `_goal_words`, `_goal_slug`, and `_safe_id`; it is file-based and backs the WebUI DAG editor, and uses `dag_similarity_threshold` from `memory.experience`.

Adaptation is in `src/agentic/adapt.py`: `distinctive_words`, `_word_map`, `_replace_word`, `_replace_in_args`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience`, which together generalize saved nodes and re-instantiate them for a new goal. `DAG.adapt_dag`, `dag_from_experience`, `compose_dags`, and `combine_dags` operate on the stored graphs, and `_assumption_holds` checks whether a recorded assumption still holds between an old and a new goal.

Capability growth is in `src/capabilities/plugins.py` and its dependencies. `plugin_scan` supplies `BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `NAME_RE`, `SECRET_RE`, `ScanFinding`, `_capability_policy`, `_existing_approved_plugin`, `scan_plugin`, `plugin_tree_hash`, `sandbox_module_paths`, and `adoption_gate`. `PluginRegistry` provides `load_all`, `_load_all_locked`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `call`, `context_for`, and `adopt`. The tree adds `plugin_generation.py`, `plugin_runtime.py`, `plugin_acceptance.py`, `skill_library.py`, `skill_import.py`, `skill_test_backend.py`, and `tool_catalog.py` / `tool_discovery.py`.

`src/capabilities/skill_lifecycle.py` provides `LifecycleStore` with `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check`, implementing the candidate → validated → trusted lifecycle described in the README. `src/agentic/learn_cycle.py` provides `run_learn_cycle(home, sandbox, governor_check, max_per_day)` with `_keywords`, `_signature`, and `_consolidate`, an idle self-improvement pass over the skill library.

Budgets and accounting are enforced by `src/agentic/governor.py`: `Governor` is constructed with `max_calls`, `max_tokens`, and `max_learns`, and provides `check` and `record` against a per-conversation file, described in the snapshot as file-based caps that fail closed. `src/agentic/budgets.py`, `trace.py`, `metrics.py`, `counting.py`, `elapsed.py`, and `autonomy_metrics.py` provide the surrounding accounting.

### 3.11 Interfaces and deployment

The same conversation is available over multiple surfaces. `src/interface/` contains the WebUI (`webui.py` and its pages, runs, settings, messaging, workflows, studios, labs, capabilities, data, HTTP, auth, and style modules), `messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`, `repl.py`, `surfaces.py`, `phrasing.py`, `v1.py` (the v1 API), and an MCP server and client stack (`mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`). `triggers.py` and `scheduler_loop.py` provide scheduled operation, and `autonomy.py`, `practice.py`, and `practice_schedule.py` provide related scheduling.

Deployment is local-first. The README states that Aidon has no central Aidon-hosted service: the app and WebUI run on the owner's own computer or server, and local model, memory, and sandbox options keep their data on that machine. Selecting Modal sends the configured sandbox workdir to Modal for remote execution, and integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers. Keys remain in local Aidon configuration, outside the repository. Optional integrations named in the README include Tavily or SearXNG for web search, the YouTube Data API, Gmail API, and Slack API, Playwright MCP for browser automation, Three.js and three-vrm for an optional 3D avatar viewer, and FFmpeg and Pillow for video and image processing; each requires its own local configuration or credentials.

## 4. Evaluation

The snapshot supports a functional description of Aidon, not a quantitative one. This section states what the snapshot shows the system can do, and then states explicitly what it does not measure.

**What the snapshot shows.** Aidon accepts a goal in plain natural language and can operate through a WebUI, a command-line interface, WhatsApp, or Slack; voice input is supported through a transcription tool backed by Muse Voice Transcribe, and speech output through Fish Audio. It can conduct an interview that produces a spec object with a `verify` method, and can ingest an attached spec sheet. It can perform source-grounded research with an allowlist and a cache, and can recall from episodic and knowledge collections using hybrid dense-plus-sparse ranking across SQLite+FAISS, Qdrant, plain SQLite, or an in-memory store. It can represent a plan as a DAG with dependencies, deliverables, and acceptance criteria, validate it (`validate`, `validate_strict`), compute a topological order, execute it sequentially or in parallel with checkpoints and crash-resume, and repair only failed steps under a bounded attempt budget. It can execute in a sandbox with resource limits and report whether isolation is in effect. It can verify deliverables by code, including extracting text from PDF, office, and binary artifacts and checking budget, shopping-item, and exact-content criteria derived from the goal. It can present a single human decision card that fails closed on timeout, and accept approval or rejection by chat reply. It can draft, sandbox-test, statically scan, and adopt tools and plugins on human approval, and manage skills through a candidate → validated → trusted lifecycle in which only trusted skills enter plan prompts. It can persist DAGs to a file-based store and adapt them to similar goals, and can run an idle learn cycle over the skill library under a daily cap. It can enforce per-conversation caps on calls, tokens, and learns through a fail-closed governor.

**What the snapshot does not measure.** The pinned snapshot contains no benchmark numbers, no accuracy figures, no latency or throughput measurements, and no token-cost measurements. The source tree contains modules named `agentic/benchmark.py`, `agentic/eval.py`, `agentic/metrics.py`, `agentic/autonomy_metrics.py`, and `agentic/counting.py`, but the snapshot provides their names and locations only, not their contents or any results they produce. The README lists a three-minute demo video as "coming soon," so no demo output is available as evidence either. The README states that the implementation is still under development and that components continue to be tested as features are added and deployed, and that the status is experimental. Accordingly, no claim in this paper is made about how often Aidon succeeds, how fast it runs, or how many tokens it consumes; the only numeric bounds visible in the snapshot are the design limits themselves — at most three repair attempts, `MAX_PLAN_REPAIRS`, `MAX_REPLANS`, `MAX_PLUGIN_BYTES`, and the configurable `max_calls`, `max_tokens`, and `max_learns` governor caps.

**What can be assessed qualitatively.** The snapshot does support structural claims: the approval gate is fail-closed by construction; the model verifier is off by default; research facts require a containing source excerpt; plugin adoption requires preflight, scanning, sandbox test evidence, and human approval; and the memory backend selection is deterministic given configuration, with a documented fallback order. These are properties of the code's interfaces and documented behaviour, not measured outcomes.

## 5. Limitations

The limitations below are grounded in the snapshot.

**Maturity.** Aidon is marked experimental. The README states that the entire codebase was written between October 26 and November 4, 2026, during a ten-day hackathon, that it is still under active development, and that not all planned agentic capabilities are implemented yet.

**No quantitative evaluation.** As stated above, the snapshot contains no measurements, so effectiveness, cost, and speed are unestablished.

**Procedural 3D asset generation.** The README's future-work section states that cube, sphere, and cylinder primitives exist, but that a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet.

**No dedicated live toolset.** Individual live tools exist (YouTube, webcam), but a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet exist.

**Sandbox backend.** Bubblewrap remains the default local backend; a stronger Tier-2 backend behind the isolation seam is described as a spike, with bubblewrap staying default until probes say otherwise. `Sandbox.isolated()` and `require_isolation` indicate that isolation may be unavailable in a given environment and must be reported rather than assumed.

**Deterministic plan validation is not built.** The README lists, as future work, a canonical plan format plus a cross-file validator so that plan, ledger, and deliverables must agree by code before approval. Until then, that agreement is not enforced by code.

**Bounded repair.** Repair is capped at `MAX_ATTEMPTS` (three) and replanning at `MAX_REPLANS`. The snapshot provides no guarantee that a failing plan converges within these bounds.

**Verification depends on expressible criteria.** Verification is code-based against criteria; `verify.py` derives budget, shopping-item, and exact-content criteria from the goal, so goals whose success conditions fall outside those forms rely on the optional model verifier, which is off by default.

**Research is source-bounded.** `Researcher` takes an allowlist and grants, and facts are admitted only when a source excerpt contains them. `_network_available` indicates that research and network-dependent tools depend on detected connectivity.

**Memory trade-offs.** Learned sparse retrieval requires FastEmbed/SPLADE; when it is not enabled, keyword vectors are used. `HashEmbedder` exists as a fallback embedder. Retention (`decay_score`, `should_prune`, `is_grace_protected`) means stored points can be pruned over time.

**Approval can block work.** The decision card fails closed on timeout, so an unattended run does not proceed past a consequential action without a human response.

**Local configuration burden.** There is no central Aidon-hosted service, and optional integrations (Fish Audio, Gmail, Slack, Tavily or SearXNG, YouTube Data API, Playwright MCP, Three.js/three-vrm, FFmpeg, Pillow) each require their own local configuration or credentials.

**Ideas, not implementations.** The README's future section — including the Biological Simulation Layer with a fruit fly connectome — is explicitly labelled as ideas only for direction, with the full items not in the repository and only small parts of the first two existing.

## 6. Conclusion

Aidon is an experimental agent that converts a single natural-language goal into a verified, human-approved piece of work. Its contribution, as documented in the pinned snapshot, is a coherent pipeline in which mode selection and a conversational interview produce a verified specification; source-grounded research and hybrid recall supply context; a DAG of steps with dependencies, deliverables, and acceptance criteria structures the plan; sandboxed execution with code-based verification and bounded repair proves the work; a fail-closed human decision card authorizes live action; and a persisted, adaptable DAG plus a gated tool-and-skill lifecycle let the agent extend itself and reuse what it has learned. The system is deliberately conservative: the model verifier is off by default, facts require containing source excerpts, plugins require preflight, scanning, sandbox testing, and human approval, and only trusted skills enter plan prompts. The snapshot supports this architectural description but contains no measurements, and the README itself records that the project was built in ten days and that several planned capabilities remain unimplemented.

## References

1. **Aidon repository.** `OppaAI/Aidon`, Apache-2.0, status experimental, start date October 26, 2026. Pinned snapshot at commit `5ecbbdec`, dated 2026-11-04. Source of the README, the `src/` layout, and the 24-file signature snapshot used throughout this paper.
2. **README (pinned snapshot).** Project description; the four hackathon capabilities (natural-language and interview input; tool and skill creation; human-in-the-loop decision; DAG generation of workflows after successful runs); the seven-step pipeline (mode selection; research and recall; planning; sandbox; approval; live; learn); the model list (Muse Spark Open, Muse Image 1.0, Muse Voice Transcribe, SAM, Llama 3.2, Clef 9B, EmbeddingGemma 2, Fish Audio); the supporting stack (Ollama, Modal, Baseten, SQLite/FAISS/Qdrant, Tavily/SearXNG, YouTube/Gmail/Slack APIs, Playwright MCP, Three.js and three-vrm, FFmpeg, Pillow); the quickstart commands; the layout description; and the post-hackathon future-work list.
3. **`docs/FEATURES.md`** — the four hackathon capabilities and Mermaid workflow diagrams (referenced by the README; contents not included in the snapshot).
4. **`docs/INSTALLATION.md`** — prerequisites, setup, and launch (referenced by the README; contents not included in the snapshot).
5. **`docs/CONFIGURATION.md`** — models, `.env`, and the Aidon home (referenced by the README; contents not included in the snapshot).
6. **`docs/USAGE.md`** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP (referenced by the README; contents not included in the snapshot).
7. **`docs/SECURITY.md`** — trust boundaries and safe operation (referenced by the README; contents not included in the snapshot).
8. **`docs/ARCHITECTURE.md`** — run order, components, storage, and security boundaries (referenced by the README; contents not included in the snapshot).
9. **`docs/ROADMAP.md`** — what is built, what is not built yet, and what is post-hackathon, not built and not demoed (referenced by the README; contents not included in the snapshot).
10. **`LICENSE`** — Apache-2.0 (referenced by the README badge; contents not included in the snapshot).
11. **`demo/assets/index.html`** — the standalone Aidon intro deck (referenced by the README; contents not included in the snapshot). The linked three-minute demo video is listed as "coming soon."
12. **`docker/` and `compose.yaml`** — Dockerfile, build ignore rules, opt-in desktop demo launcher, and the single Docker Compose file with standard, development, desktop, and clean-home profiles (described in the README; contents not included in the snapshot).
13. **Source tree, `src/` (vendor and static excluded).** The grouped layout of `src/system/`, `src/memory/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, and `src/social/`, used in this paper for the locations of components.
14. **Signature snapshot of 24 flow-critical files** (imports, classes, functions; no bodies): `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
15. **DeepWiki documentation link** for `OppaAI/Aidon`, referenced by the README as the place to read Aidon documents (external resource; contents not included in the snapshot).