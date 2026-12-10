# Aidon: A Human-Gated, Verifiable Agent for Natural-Language Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent that accepts a goal in plain natural language and carries it through research, planning, sandboxed execution, code-based verification, human approval, live execution, and learning. The system is designed around a single premise: autonomy should never outrun its owner's consent, and no work should go live unless it has been verified. A user states a goal in chat, on WhatsApp or Slack, or on the command line. Aidon then selects a mode — Plan mode by default, Ask mode for a guided interview that produces a verified specification, or Execute mode when an attached spec sheet already supplies the requirements. It recalls prior episodes and knowledge from a hybrid vector store, performs source-backed research, and constructs a plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria. Steps execute in a sandbox (Modal, Docker, subprocess, or a VM over SSH) with resource limits; results are checked by code, with an optional model second opinion that is off by default; only failed steps are repaired, at most three attempts. A single decision card is presented before any live action and fails closed on timeout. On success, the DAG and any newly adopted skills are persisted so that similar future goals can be recalled and adapted rather than replanned. This paper describes the architecture and pipeline as evidenced by a pinned snapshot of the repository, and states plainly where the snapshot supports no measurement.

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or how to guide an agent through the necessary intermediate steps. Aidon's stated response to this problem is to let the agent itself work out the workflow for completing a user's goal, while using as little time and as few tokens as possible. The user expresses a goal in natural language; the agent plans, builds the capabilities it needs, and validates its work.

Three design commitments distinguish Aidon from a bare "prompt and loop" agent:

1. **Verifiability over assertion.** Work is verified by code against explicit acceptance criteria, not by the model's own claim of success. Research facts are admitted only when a source excerpt contains them.
2. **Human gating over silent autonomy.** Every consequential action passes through human review before it goes live, with verification and rollback on failure. The approval gate fails closed on timeout.
3. **Accumulation over repetition.** Plans are represented as DAGs, and eligible successful workflows are saved so that a similar future goal can be recalled and adapted instead of replanned from scratch.

The contribution of this paper is a faithful description of Aidon's architecture and goal-execution pipeline, drawn strictly from a pinned snapshot of the repository (commit `5ecbbdec`, dated 2026-11-04): the README, the `src/` layout, and the import-and-signature listings of 24 flow-critical files. No bodies are available in the snapshot, so the paper describes structure, declared interfaces, and documented behaviour, and explicitly marks the absence of measurements rather than supplying them.

## 2. Related Work

Aidon sits among a broad family of autonomous-agent systems that couple a language model to tools, memory, and an execution environment. Described generally and honestly, without invented citations:

- **ReAct-style tool loops.** The snapshot contains `run_react(client, messages, tools)` in `src/agentic/loop.py`, indicating a reason-then-act loop as a baseline execution path. Aidon's distinguishing claim is that this loop is wrapped by explicit planning, verification, approval, and learning stages rather than left to run unattended.
- **Planner-executor architectures.** Aidon separates planning (`planning.py`, `dag.py`) from execution (`dag_executor.py`, `plan_run.py`) and from verification (`verify.py`), so that the artifact handed to the executor is a structured graph rather than free text.
- **Retrieval-augmented agents.** Aidon uses a hybrid dense/sparse retrieval stack over SQLite+FAISS or Qdrant, with EmbeddingGemma 2 embeddings, and separates short-term, episodic, and long-term memory collections with promotion and retention rules.
- **Self-extending agents.** Aidon's plugin and skill subsystems let the agent draft, sandbox-test, scan, and adopt new tools, subject to a human approval gate and a candidate → validated → trusted lifecycle.
- **Workflow reuse.** Rather than replaying a saved workflow verbatim, Aidon's `adapt.py` generalizes nodes, instantiates templates, and adapts tools and skills to a new goal, with an assumption check (`_assumption_holds`) before reuse.

Aidon is not a fine-tuned model, not a benchmark harness, and not a multi-agent simulator; it is an orchestration layer over hosted and local models. The README names the models it uses: Muse Spark Open (Baseten API) as the main agentic reasoning model, Muse Image 1.0 for optional image generation and editing, Muse Voice Transcribe for speech-to-text, SAM for segmentation, Llama 3.2 served by local Ollama for front-end chat, Clef 9B for compact routing and ranking decisions, EmbeddingGemma 2 for embeddings, and Fish Audio for text-to-speech.

## 3. Method / Architecture

This section follows the goal from the user's utterance to completion, in order. Each step names the components visible in the snapshot.

### 3.1 Entry, configuration, and runtime construction

`src/system/main.py` exposes `main(argv)`, which builds a parser (`cli_parser.build_parser`), loads `Config` (`config.py`), and dispatches to the WebUI (`cli_webui.run_webui`) or to the goal loop. The documented invocations are `python -m src.system.main goal "..."`, `./launch.sh` (WebUI at `http://127.0.0.1:8765/`), `./launch.sh --cli`, and `./launch.sh goal "Plan a dinner for two"`.

`Config` is loaded from the environment and a `.env` file under the Aidon home (`default_home`, `load_dotenv`, `Config.load(home)`, `ensure_home`), and exposes `workdir()`, `library_dir()`, and `ingest_path()`. A `_tool_posture()` helper is present, indicating that tool permissions are configured rather than fixed.

`src/system/runtime.py` supplies the shared construction helpers used by both CLI and service startup: `_make_memory`, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_run_workspace`, `_run_sandbox`, `_network_available(execution_backend, sandbox)`, `_cli_gate`, `_scheduled_gate`, and `_startup_style`. `_LazyMemory` defers memory construction until first attribute access. `_network_available` is the point at which the agent learns whether networked tools may be used at all.

`src/system/model_client.py` defines a single model interface with several implementations: `ModelClient` (`chat`, `chat_stream`, `chat_response`), `HttpModelClient(api_base, api_key, model, timeout)`, `NativeModelClient(endpoint, model, timeout, think, num_ctx)`, `MetaModelAPIClient(api_key, model, endpoint, timeout)` with `client_for_config(config)`, and `FakeClient(reply)` for deterministic offline runs. `ChatResponse` parses both native and OpenAI-style tool calls and provides `estimate_tokens`, `image_message`, and `image_file_message`. The README notes that lightweight phases may use a fast model tier to keep costs down; the tree contains `model_router.py`, `clef_client.py`, `clef_router.py`, `clef_dag.py`, `clef_validate.py`, and `clef_recovery.py`, consistent with routing decisions being separated from agentic reasoning, though the snapshot provides no bodies.

### 3.2 Mode selection and intake

The README describes three modes. **Plan mode** is the default. **Ask mode** runs a guided interview that turns chat answers into a verified specification. **Execute mode** runs straight through, and an attached spec sheet can supply the requirements directly.

`src/agentic/interview.py` implements `InterviewRunner(client, home, memory, gate, conversation_id, max_questions)` with `start_from_message(message, ask, approve, use_memory)`, `load_attached_spec(sheet_text, approve)`, `ensure_template`, `_save_spec`, `_prefill(spec, previous)`, `_record_exchange`, and helpers `_content_words` and `_goals_related`. The interview is conducted in chat rather than in cards, and its result is an `InterviewResult`.

`src/agentic/spec.py` defines the `Spec` dataclass with `to_dict`, `from_dict`, and `verify`, plus `spec_sheet`, `spec_sheet_md`, `parse_spec_sheet`, `_parse_budget`, `PLACEHOLDERS`, and `SPEC_SHEET_TEMPLATE`. Verification of the spec is a code operation, not a model judgement: a spec is either complete against the template's placeholders or it is not.

### 3.3 Memory and recall

`src/memory/memory.py` defines `Memory(home, embedder, store, entity_graph)` with `record`, `record_image`, `record_stm`, `record_episodic`, `remember`, `record_access`, `recall`, `recall_both`, `forget_search`, `forget`, `prune`, `promote_to_ltm`, `list_points`, `iter_points`, `conversation_history`, `conversation_context`, and `record_summary`. The separation of short-term, episodic, and long-term collections, with explicit promotion and pruning, is visible in the interface.

`src/memory/stores.py` provides the storage adapters: `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore`, all implementing `upsert`, `get`, `delete`, `set_payload`, `delete_where`, `list_points`, `iter_points`, `list_filtered`, and `search`, with `make_store(home, dim)` as the factory. Ranking is hybrid: `_cosine` for dense similarity, `_rrf` for reciprocal rank fusion, `_hybrid_search` for combining dense and sparse signals, and `retention_rank` for retention-aware ordering. Keyword vectors (`keyword_sparse_vector`, `sparse_weights`) are used when learned sparse retrieval is not enabled. The README documents automatic backend selection that preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS, and falls back to Qdrant then plain SQLite, with `AIDON_MEMORY_BACKEND` available to force a choice.

Recall feeds planning through `PlanningMixin._memory_context(query)` and `_memory_query_variants(query)`.

### 3.4 Research

`src/agentic/research.py` defines `Source`, `ResearchReport`, and `Researcher(timeout_seconds, allowlist, grants, parallel_tools, allow_local, cache)` with `fetch(url)` and `research(question, urls, claims)`. The allowlist, grants, and cache are constructor parameters, so research is bounded by configuration rather than by model discretion. `_NoRedirect` controls redirect handling, and `strip_html` from `memory.kb` normalizes fetched content. The README states the governing rule plainly: facts only if a source excerpt contains them. `runtime.py` exposes `_make_web_researcher` and `make_deep_researcher`, and the tree contains `deep_research.py`, `research_agents.py`, `research_allow.py`, and `research_cache.py`. The README names Tavily or SearXNG for web search and the YouTube Data API for YouTube, with `src/social/youtube.py` and `youtube_transcript.py` present.

### 3.5 Planning

`src/agentic/planning.py` defines `PlanningMixin` with `_plan(goal, failure_context, spec, research_context, skill_full, triage_note)`, `_research_and_replan(plan, goal, spec)`, `_failure_lessons_note(goal)`, `_fallback_image_edit_plan(goal)`, and the memory-context helpers above. The plan signature makes the inputs explicit: the goal, the verified spec, research context, recalled skills, failure lessons, and a triage note. `MAX_REPLANS` bounds replanning.

`src/agentic/run_types.py` defines `Plan`, `Step`, and `RunReport`, along with `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `SIDE_EFFECT_TOOL_WORDS`, `plan_is_reversible`, `_critic_wanted`, `_model_verifier_wanted`, `_resolve_count`, `_resolve_critic_mode`, `_resolve_model_verifier_mode`, and formatting helpers (`format_duration`, `format_elapsed`, `format_run_stats`). The snapshot exposes these constants but not their values.

`src/agentic/dag.py` defines `DAGNode` and `DAG`. The `DAG` interface includes `snapshot`, `add`, `remove`, `modify`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `dag_from_experience`, `_assumption_holds`, `adapt_dag`, `compose_dags`, and `combine_dags`. `route_executor(node)` selects how a node is executed. The README states that plans are DAGs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step.

### 3.6 Sandbox execution

`src/capabilities/sandbox.py` defines `Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)` with `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits`, `_bwrap_argv`, and `_interpreter_exposes`, plus `SandboxResult.ok()`. The README names Modal Sandbox, Docker, subprocess, and a VM over SSH as execution targets, and Bubblewrap as the local isolation mechanism. `require_isolation` and `isolated()` mean that a backend which cannot isolate says so loudly rather than silently degrading.

`src/capabilities/tools.py` defines `Tool`, `ToolResult`, and `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call(name, args)` and `names()`. The module docstring states that these are the only tools the loop executes directly. `_confined(workdir, name)` confines file access to the workdir, and `_calc(expression)` evaluates arithmetic. `ToolDispatchMixin` in `src/agentic/loop.py` dispatches tool calls and normalizes shell arguments via `_normalize_shell_args`.

`src/agentic/plan_run.py` defines `PlanRunMixin._execute_plan(goal, plan)`, coordinating plan-wide validation, repair, and execution; `src/agentic/dag_executor.py` defines `DAGExecutor(dag, run_node, state, run_id)` with `execute`, `execute_parallel(max_workers)`, `resume`, `partial_results`, checkpoint get/set/clear, and `_dag_fingerprint`, plus `_is_transient` and `resolve_parallel_workers`. Checkpointing keyed on a DAG fingerprint is what makes crash-resume meaningful: a resumed run can tell whether its graph still matches the one it checkpointed against.

### 3.7 Verification

`src/agentic/verify.py` is the verifier, described in its own docstring as "evidence, not assertion." Its interface includes `resolve_in_workdir`, `read_deliverable`, `check_criterion`, `verify_plan(workdir, deliverables, criteria)`, and extractors `_extract_pdf_text`, `_extract_office_text`, and `_extract_binary_text`. It also provides criterion builders `budget_currency_criteria`, `requested_shopping_item_criteria`, and `requested_exact_content_criteria`, with `_ledger_total` and `_currency_cents` for monetary checks. Verification therefore reads the produced artifact — including PDF, office, and binary text — rather than trusting a model's report.

An optional model second opinion exists and is off by default (`_model_verifier_wanted`, `_resolve_model_verifier_mode`, and `verifier_model.py` in the tree). A critic mode is likewise configurable (`_critic_wanted`, `_resolve_critic_mode`, `critic.py`).

### 3.8 Repair

Repair is scoped to failures. The README states that only failed steps are repaired, at most three attempts, and that nothing unproven goes live. `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` bound this in `run_types.py`; `src/capabilities/repair.py` and `clef_recovery.py` appear in the tree. `PlanningMixin._plan` accepts a `failure_context`, and `_failure_lessons_note(goal)` supplies previously learned lessons into replanning, so repair is informed by memory rather than retried blindly.

### 3.9 Approval

`src/interface/approval.py` defines `Decision` and `ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)`. The README states that there is one decision card before any live action and that the card fails closed on timeout. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. `runtime.py` constructs the gate through `_cli_gate` and `_scheduled_gate`, and the tree contains `preapproval.py` and `preapproval_gate.py`, indicating that approval state is tracked before the gate is reached.

### 3.10 Live execution

`GoalRunner.run(goal, spec, research_report, live_actions)` is the entry point of the goal loop in `src/agentic/loop.py`. Its constructor makes the pipeline's dependencies explicit: `client`, `sandbox`, `gate`, `home`, `memory`, `conversation_id`, `plugins`, `execution_backend`, `budget`, `trace`, `model_verifier`, `kernel_mode`, `semantic_router`, `run_id`, `run_control`, `researcher`, `extra_tools`, `router`, `versioned_writes`, `network_available`, `guidance`, `image_paths`, `force_web`, `stream_callback`, `conversation_context`, `route_callback`, `trace_callback`, `allowed_side_effect_tools`, `gate_context`, `think_max`, `research_mode`, `deep_researcher`, `deadline_seconds`, `mode`, `question_ask`, `conversation_key`, `resume_plan`, `clef_client`, `acquisition_governor`, `resume_interview`, and `conversation_thread_id`. `SIDE_EFFECT_TOOL_WORDS` and `allowed_side_effect_tools` mark which tools count as consequential. `plan_is_reversible` determines whether rollback is available. The README states that live execution runs only what was approved, verifies it, and rolls back on failure. `RunFinalizationMixin` and `RunSupportMixin` complete the run, and `format_run_stats` reports it.

### 3.11 Learning

`src/agentic/dag_store.py` defines `DagStore(home)` with `list_dags`, `get`, `save(dag_id, goal, nodes, memory, merge, layout)`, `learn(goal, nodes)`, and `delete`, backed by files for the WebUI DAG editor. `src/agentic/adapt.py` provides `distinctive_words`, `_word_map`, `_replace_word`, `_replace_in_args`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience`, using `dag_similarity_threshold` and `goal_shape_for` from `memory.experience`. `DAG.adapt_dag`, `compose_dags`, and `combine_dags` support reuse and composition, and `GoalRunner._propose_join_step` and `_composed_plan` handle joining multiple saved graphs.

`src/agentic/learn_cycle.py` provides `run_learn_cycle(home, sandbox, governor_check, max_per_day)` with `_consolidate`, `_signature`, and `_keywords`, an idle self-improvement pass over the skill library. `src/capabilities/skill_lifecycle.py` provides `LifecycleStore(home)` with `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check(name, max_learns_per_day)`, implementing the candidate → validated → trusted lifecycle; the README states that only trusted skills enter plan prompts, and `plugins.py` exposes `_trusted_skill_stems` and `planning.py` exposes `_SKILL_FULL_CHARS`.

`src/agentic/governor.py` defines `Governor(home, max_calls, max_tokens, max_learns)` with `check(conversation_id, calls, tokens, learns)` and `record(...)`, described as file-based caps that fail closed. `budgets.py`, `trace.py`, `metrics.py`, `elapsed.py`, `checkpoint.py`, and `resume.py` appear in the tree, and `GoalRunner` accepts `budget`, `trace`, `deadline_seconds`, `resume_plan`, and `run_control`.

### 3.12 Capability growth

`src/capabilities/plugins.py` implements the tool, skill, and plugin system. `preflight_plugin(source_dir)` produces a `Preflight(ok, plugin, findings, gate_findings, approved_hash, body, message)`; `ask_plugin_approval(gate, approve, preflight, context)` routes it to the human; `commit_plugin` and `_commit_plugin_locked` adopt it under a toolbox lock. `PluginRegistry(home)` provides `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `call`, `context_for`, and `adopt`. Adoption depends on `plugin_scan`, which supplies `BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `NAME_RE`, `SECRET_RE`, `ScanFinding`, `scan_plugin`, `adoption_gate`, `plugin_tree_hash`, `plugin_is_adopted`, and `sandbox_module_paths`. The README describes a tool plugin as a directory with a manifest and module files, tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and in every later goal. `src/capabilities/plugin_generation.py`, `plugin_runtime.py`, `plugin_acceptance.py`, `skill_import.py`, `skill_library.py`, `skill_test_backend.py`, `tool_catalog.py`, `tool_discovery.py`, `capability_hub.py`, `capability_registry.py`, `acquisition_governor.py`, `mcp_discovery.py`, and `mcp_acquisition.py` appear alongside, and `src/system/goal_tool_creation.py`, `goal_tool_mcp.py`, `goal_tool_research.py`, and `goal_tool_computer.py` indicate goal-directed tool acquisition paths.

### 3.13 Surfaces

The README states that the same conversation works in chat, on WhatsApp or Slack, or on the command line. The tree contains `interface/webui.py` and its page, auth, runs, settings, messaging, workflows, and studios modules; `interface/messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`, and `reply_delivery.py`; `interface/repl.py`; `interface/v1.py` for the v1 API; `interface/mcp_server.py`, `mcp_client.py`, `mcp_http.py`, and `mcp_oauth.py`; `interface/triggers.py` and `scheduler_loop.py`; and `interface/run_control.py`. Voice input uses Muse Voice Transcribe through a transcribe tool, and speech output uses Fish Audio.

## 4. Evaluation

The snapshot supports a qualitative evaluation only. It contains no benchmark results, no accuracy figures, and no latency or cost measurements, and this paper reports none.

**What the snapshot demonstrates structurally.**

- *Multiple entry surfaces.* The README documents a WebUI on `127.0.0.1:8765`, a conversational CLI, and WhatsApp/Slack messaging, and the tree contains corresponding modules.
- *Deterministic testability.* `FakeClient(reply)` in `model_client.py` allows the loop to run against a fixed reply, which is the standard mechanism for exercising an agent pipeline without a live model.
- *Code-based verification.* `verify.py` reads deliverables from the workdir and extracts text from PDF, office, and binary formats, and builds currency, shopping-item, and exact-content criteria. Verification is therefore inspectable rather than self-reported.
- *Bounded execution.* `Sandbox` accepts `timeout_seconds`, `mem_mb`, `nproc`, `fsize_mb`, and `cpu_seconds`, exposes `isolated()`, and takes `require_isolation`; `ToolRegistry` confines file access to the workdir.
- *Fail-closed control points.* `ApprovalGate` takes a `timeout_seconds` and a `policy`; `Governor` is described as file-based caps that fail closed; `require_isolation` and `_network_available` gate capability rather than assuming it.
- *Graph integrity checks.* `DAG.validate` and `DAG.validate_strict` exist alongside `topological_order` and `to_plan_steps`, and `DAGExecutor` fingerprints the DAG for checkpoint identity.
- *Bounded autonomy.* `MAX_REPLANS`, `MAX_ATTEMPTS`, and `MAX_PLAN_REPAIRS` bound replanning and repair; `max_questions` bounds the interview; `max_per_day` and `max_learns_per_day` bound learning.

**What the snapshot does not measure.** The tree contains modules named `benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, `counting.py`, `elapsed.py`, and `trace.py`, which suggests that instrumentation exists, but the pinned snapshot provides signatures without bodies and no result artifacts. Consequently no success rate, no token count, no wall-clock figure, and no comparison against a baseline can be stated. The README likewise reports no numbers, and its demo video is marked "coming soon." The README's own status badge is *experimental*, and it states that the entire codebase was written between October 26 and November 4, 2026, with components still being tested as features are added.

**Deployment posture.** Aidon has no central Aidon-hosted service; the app and WebUI run on the user's own computer or server, and local model, memory, and sandbox options keep their data on that machine. Selecting Modal sends the configured sandbox workdir to Modal for remote execution, and integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers. Keys remain in local configuration outside the repository.

## 5. Limitations

The following limitations are grounded in the snapshot.

**Incomplete capabilities, stated by the README.** Procedural 3D game-asset generation is partial: cube, sphere, and cylinder primitives exist, but a request for an arbitrary crate, chair, or sword yields no usable mesh. A dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet exist, although individual live tools (YouTube, webcam) do. A stronger sandbox backend is a spike: a Tier-2 backend behind the isolation seam, with bubblewrap remaining the default until probes say otherwise. Deterministic plan validation is not built: the canonical plan format and cross-file validator that would make plan, ledger, and deliverables agree by code before approval are future work. The Biological Simulation Layer with a fruit fly connectome is an exploratory direction, not an implemented feature.

**Scope of autonomy.** The README states that Aidon was built during a ten-day hackathon and that not all planned agentic capabilities are implemented. The status badge is experimental.

**Verification depends on expressible criteria.** `verify_plan(workdir, deliverables, criteria)` checks criteria that have been constructed. Where a goal's success cannot be reduced to a checkable criterion, the code verifier has nothing to check, and the optional model second opinion is off by default.

**Research is source-bound.** Facts are admitted only when a source excerpt contains them. This is a deliberate constraint on hallucination, and equally a constraint on coverage: a goal whose answer is not in an allowlisted or fetched source will not be answered from research.

**Bounded repair.** Repair is limited to failed steps and to a small number of attempts, with `MAX_REPLANS` bounding replanning. A plan that fails structurally rather than locally may exhaust these bounds.

**Fail-closed means blocked.** The approval card fails closed on timeout, and the governor fails closed on its caps. Correct behaviour, but it means an unattended run can stall rather than proceed.

**Backend selection is heuristic.** Memory backend selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS, then falls back to Qdrant, then plain SQLite. `AIDON_MEMORY_BACKEND` must be set to force a choice, so behaviour can depend on prior state.

**Optional integrations require credentials.** Tavily or SearXNG, the YouTube Data API, Gmail, Slack, Playwright MCP, Fish Audio, and the 3D avatar viewer each require their own local configuration or credentials when used.

**No measurements.** As stated in Section 4, the snapshot contains no benchmark numbers, accuracy figures, or speed claims, and none are reported here.

## 6. Conclusion

Aidon is an experimental agent that converts a natural-language goal into a verified, human-approved, and reusable workflow. Its architecture separates intake and specification (`interview.py`, `spec.py`), recall (`memory.py`, `stores.py`), source-backed research (`research.py`), DAG planning (`planning.py`, `dag.py`), sandboxed execution (`sandbox.py`, `tools.py`, `dag_executor.py`), code-based verification (`verify.py`), human gating (`approval.py`), and learning (`dag_store.py`, `adapt.py`, `skill_lifecycle.py`, `learn_cycle.py`), with budgets, tracing, and run control across the whole pipeline. The design principle is that autonomy is granted only as far as verification and consent extend: work runs in a sandbox first, is checked by code, is repaired only where it failed, is approved by a human before going live, and is saved as a graph so that similar goals need not be planned again. The snapshot documents the structure and the interfaces but supplies no measurements, and the README itself marks the project experimental and incomplete. The contribution here is therefore architectural and descriptive, not empirical.

## 7. References

1. **Aidon repository.** `OppaAI/Aidon`, commit `5ecbbdec`, dated 2026-11-04. Apache-2.0 licensed; status badge *experimental*; start date October 26, 2026. Source of the pinned snapshot used throughout this paper.
2. **README.md.** Project description, the four hackathon capabilities (natural-language and interview input; tool and skill creation; human-in-the-loop decision; DAG generation of workflows), the seven-step goal pipeline, model and service stack, quickstart commands, `src/` layout, and the post-hackathon future section.
3. **docs/FEATURES.md** — the four hackathon capabilities and Mermaid workflow diagrams, referenced from the README.
4. **docs/INSTALLATION.md** — prerequisites, setup, and launch, referenced from the README.
5. **docs/CONFIGURATION.md** — models, `.env`, and the Aidon home, referenced from the README.
6. **docs/USAGE.md** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP, referenced from the README.
7. **docs/SECURITY.md** — trust boundaries and safe operation, referenced from the README.
8. **docs/ARCHITECTURE.md** — run order, components, storage, and security boundaries, referenced from the README.
9. **docs/ROADMAP.md** — what is built, what is not built yet, and what is post-hackathon and not built or not demoed, referenced from the README.
10. **Pinned source snapshot.** The `src/` tree listing (excluding `vendor/` and `static/`) and the import-and-signature listings of 24 flow-critical files: `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
11. **demo/assets/index.html** — the standalone Aidon intro deck referenced from the README; the linked three-minute demo video is marked "coming soon."
12. **DeepWiki documentation link.** The README links to Aidon documentation on DeepWiki for `OppaAI/Aidon`.