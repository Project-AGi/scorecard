# Aidon: A Human-in-the-Loop Agent for Safe, Verifiable Goal Execution

**Paper written from a pinned snapshot of the Aidon repository (commit `5ecbbdec`, 2026-11-04): README, `src/` tree, and signature-only listings of 24 flow-critical files.**

## Abstract

Aidon is an experimental autonomous AI agent for safe, verifiable goal execution, built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and released under Apache-2.0. A user states a goal in plain natural language — through a WebUI, WhatsApp, Slack, or the command line — and Aidon converts that goal into a verified specification, researches it, plans it as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria, executes the plan inside a sandbox, verifies the results by code, asks a human to approve consequential actions, executes only what was approved, and persists the resulting workflow for reuse. Plan mode is the default; Ask mode runs a guided interview that produces a verified spec; an attached spec sheet can supply requirements directly; Execute mode runs straight through. The agentic reasoning model is Muse Spark Open served through the Baseten API, with Llama 3.2 on local Ollama for lightweight conversational turns and Clef 9B for compact routing and ranking decisions. Memory is hybrid: EmbeddingGemma 2 embeddings over SQLite+FAISS or Qdrant, with optional learned sparse retrieval. Capabilities grow through plugin and skill adoption that is sandbox-tested, pattern-scanned, and human-approved, with a candidate → validated → trusted lifecycle. This paper describes the pipeline as it appears in the snapshot, states what the snapshot does and does not evidence, and lists limitations grounded in the repository's own roadmap.

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or how to guide an AI through the necessary steps. Aidon's stated response to that problem is to let the agent itself work out the workflow for completing the user's goal, while using as little time and tokens as possible: the user expresses a goal in natural language, and the agent plans, builds the capabilities it needs, and validates its work.

The snapshot frames this as four capabilities:

1. **Human natural language and interview as source input.** Goals are understood in plain language, and the agent can interview the user to fill in missing details, so people without programming or AI experience can drive an autonomous agent by talking to it. Plan mode is the default; Ask mode offers a guided interview that produces a verified spec before planning. The same conversation works in chat, on WhatsApp or Slack, or on the command line.
2. **Self-extension through tool and skill creation.** Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
3. **A human in the loop for decisions.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts). The approval card fails closed on timeout, and approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.
4. **DAG generation of workflows after successful runs.** Plans are DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

This paper documents the system as it exists in the pinned snapshot. Where the snapshot provides no measurement, no measurement is reported.

## 2. Related Work

The snapshot does not cite external literature, so this section is deliberately general and describes categories of approach rather than specific systems.

- **Prompt-driven assistants.** A conversational assistant executes what a well-written prompt asks for. Aidon's premise is that the prompt-writing burden is the obstacle, so the agent produces the plan itself. The two are complementary: Aidon still accepts a user-supplied spec sheet as a requirements source.
- **Autonomous tool-using loops.** The snapshot contains a `run_react(client, messages, tools)` function in `src/agentic/loop.py`, indicating a ReAct-style tool loop as one execution path. Aidon layers a plan/DAG representation, sandbox isolation, code-based verification, and a human approval gate on top of such a loop.
- **Workflow planners and graph executors.** Representing a plan as a DAG with dependencies and acceptance criteria, with topological ordering, parallel execution, and crash-resume checkpoints, is a stronger structure than a loose step list. The snapshot's `src/agentic/dag.py` and `src/agentic/dag_executor.py` implement this.
- **Retrieval-augmented memory.** Aidon's memory is hybrid dense-plus-sparse retrieval over episodic and knowledge collections, with retention ranking and promotion from episodic to long-term memory. Recall is used to inform planning, not merely to answer questions.
- **Capability acquisition.** Rather than a fixed tool set, Aidon grows its own tools and skills through a governed adoption pipeline with a trust lifecycle. Only trusted skills enter plan prompts, which bounds the influence of unproven capabilities on planning.
- **Human-in-the-loop control.** Approval is a first-class stage of the pipeline rather than an optional confirmation, and the gate fails closed on timeout — the conservative direction.

Aidon has no central Aidon-hosted service: the app and WebUI run on the user's own computer or server, and local model, memory, and sandbox options keep their data on that machine.

## 3. Method: The Goal-Execution Pipeline

The pipeline below follows the order in which the snapshot's components are wired. Component names are taken from the source tree and from the signature listings; where a signature exists but no body is available, the description is limited to what the signature and the README establish.

### 3.1 Entry surfaces and configuration

`src/system/main.py` exposes `main(argv)`, built on `cli_parser.build_parser` and `cli_webui.run_webui`. The documented entry points are `python -m src.system.main goal "..."`, `./launch.sh` (WebUI at `http://127.0.0.1:8765/`), `./launch.sh --cli` for conversational command-line chat, and `./launch.sh goal "Plan a dinner for two"`. The `src/interface/` group additionally contains modules for messaging, WhatsApp, Slack inbound/polling/inbox, a v1 API, MCP client/server/OAuth/HTTP, triggers, a scheduler loop, run control, and a set of WebUI page modules.

`src/system/config.py` defines `Config.load(home)`, `load_dotenv`, `default_home`, `_tool_posture`, and the paths `workdir()`, `library_dir()`, `ingest_path()`, plus `ensure_home()`. Configuration is loaded from the environment and `.env`; the README instructs the user to fill in endpoint, key, and model name in `$AIDON_HOME/.env`.

### 3.2 Runtime construction

`src/system/runtime.py` provides the shared construction helpers used by CLI and service startup: `_make_memory`, `_LazyMemory` (lazy memory construction), `_make_governor(config, budget_key)`, `_make_web_researcher(config, conversation_context)`, `make_deep_researcher(config)`, `_network_available(execution_backend, sandbox)`, `_run_workspace(config, run_id)`, `_run_sandbox(config, run_id)`, `_cli_gate(home, timeout_seconds, conversation_id)`, `_scheduled_gate(sandboxed)`, and `_startup_style`.

Model access is abstracted behind `ModelClient` in `src/system/model_client.py`, with `chat`, `chat_stream`, and `chat_response(messages, sampling, tools)`. Implementations are `HttpModelClient(api_base, api_key, model, timeout)`, `NativeModelClient(endpoint, model, timeout, think, num_ctx)`, and `MetaModelAPIClient(api_key, model, endpoint)`, selected by `client_for_config(config)`. `ChatResponse` parses native and OpenAI-style tool calls and can estimate tokens and build image messages. `_KeepAlive` pools connections. `FakeClient(reply)` is a deterministic test double.

Per the README, the agentic model is Muse Spark Open via the Baseten API; Llama 3.2 served by local Ollama handles lightweight conversational turns; Clef 9B handles compact routing and ranking decisions including intent routing and workflow selection, served by Modal. The tree contains `clef_client.py`, `clef_router.py`, `clef_dag.py`, `clef_validate.py`, and `clef_recovery.py` in `src/agentic/`, plus `router.py`, `semantic_router.py`, and `model_router.py`; the snapshot provides no bodies, so their internal behaviour is not established here.

### 3.3 Mode selection and intake

The README describes four intake paths: **Plan mode** (default), **Ask mode** (guided interview producing a verified spec), an **attached spec sheet** that supplies requirements, and **Execute mode** (straight through). `GoalRunner.run(goal, spec, research_report, live_actions)` accepts a spec and a research report as inputs, and its constructor takes `mode`, `question_ask`, `resume_plan`, `resume_interview`, `deadline_seconds`, `research_mode`, `think_max`, `force_web`, `image_paths`, `guidance`, `allowed_side_effect_tools`, `versioned_writes`, `network_available`, `run_control`, `trace`, `budget`, `plugins`, `execution_backend`, `memory`, `gate`, `sandbox`, `router`, `semantic_router`, `clef_client`, `acquisition_governor`, and related parameters. `src/agentic/intake.py` and `intake_schema.py` exist in the tree.

### 3.4 Interview to a verified spec

`src/agentic/interview.py` implements `InterviewRunner(client, home, memory, gate, conversation_id, max_questions)` with `start_from_message(message, ask, approve, use_memory)`, `ensure_template`, `load_attached_spec(sheet_text, approve)`, `_prefill(spec, previous)`, `_save_spec(spec)`, and `_record_exchange(role, text, exchanges)`, returning an `InterviewResult`. The interview happens in chat, not in cards.

`src/agentic/spec.py` defines the `Spec` model with `to_dict`, `from_dict`, and `verify`, plus `spec_sheet`, `spec_sheet_md`, `parse_spec_sheet`, `_parse_budget`, `PLACEHOLDERS`, and `SPEC_SHEET_TEMPLATE`. Verification of the spec is a code-level step: a spec is only accepted once `Spec.verify` passes.

### 3.5 Research and recall

`src/agentic/research.py` defines `Source`, `ResearchReport`, and `Researcher(timeout_seconds, allowlist, grants, parallel_tools, allow_local, cache)` with `fetch(url)` and `research(question, urls, claims)`. The README states the rule plainly: facts are accepted only if a source excerpt contains them, not on model assertion. `src/agentic/research_agents.py`, `research_allow.py`, `research_cache.py`, and `deep_research.py` extend this path.

Recall runs over the memory framework in `src/memory/memory.py`: `Memory(home, embedder, store, entity_graph)` with `record`, `record_image`, `record_stm`, `record_episodic`, `remember`, `recall`, `recall_both(query, episode_limit, knowledge_limit)`, `forget_search`, `forget`, `prune`, `promote_to_ltm`, `conversation_history`, `conversation_context`, and `record_summary`. `src/memory/stores.py` provides `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore`, with `make_store(home, dim)` and hybrid ranking helpers (`_cosine`, `_rrf`, `_hybrid_search`, `retention_rank`). Embeddings come from EmbeddingGemma 2 loaded locally through Sentence Transformers and PyTorch; optional FastEmbed/SPLADE adds learned sparse retrieval, and keyword vectors are used when it is not enabled. Backend selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS, then falls back to Qdrant, then plain SQLite; `AIDON_MEMORY_BACKEND` forces a choice. `src/memory/` also contains `experience.py`, `failure_lessons.py`, `kb.py`, `entity_graph.py`, `redaction.py`, `retention.py`, and `recall_budget.py`.

### 3.6 Planning as a DAG

`src/agentic/planning.py` defines `PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)`, `_research_and_replan(plan, goal, spec)`, `_memory_query_variants`, `_memory_context`, `_failure_lessons_note`, and `_fallback_image_edit_plan`, with `MAX_REPLANS` and `_SKILL_FULL_CHARS` as module constants. Only trusted skills enter plan prompts.

`src/agentic/dag.py` defines `DAGNode` (with `to_dict`/`from_dict`) and `DAG` with `snapshot`, `add`, `remove`, `modify`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `dag_from_experience`, `adapt_dag(experience, new_goal, client)`, `compose_dags`, and `combine_dags`, plus `route_executor(node)` and `_assumption_holds(assumption, old_goal, new_goal)`. `src/agentic/run_types.py` defines `Plan`, `Step`, `RunReport`, `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `SIDE_EFFECT_TOOL_WORDS`, `plan_is_reversible`, and the mode-resolution helpers `_critic_wanted`, `_model_verifier_wanted`, `_resolve_count`, `_resolve_critic_mode`, `_resolve_model_verifier_mode`. `plan_guard.py`, `planner.py`, `prompts.py`, `think_effort.py`, `capability_triage.py`, and `capability_interview.py` support this stage.

### 3.7 Sandbox execution and repair

`src/capabilities/sandbox.py` defines `Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)` with `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits()`, `_bwrap_argv(command, env)`, and `_interpreter_exposes()`, returning a `SandboxResult` with `ok()`. The README lists Modal Sandbox, Docker, subprocess, and a VM over SSH as execution targets, with Bubblewrap and Docker for local execution.

`src/capabilities/tools.py` defines `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call(name, args)` and `names()`, plus `ToolResult` and confinement helpers (`_confined`, `_calc`). The README states that these sandbox tools are the only tools the loop executes directly. `src/agentic/tool_dispatch.py` provides `ToolDispatchMixin` and `_normalize_shell_args`.

`src/agentic/dag_executor.py` defines `DAGExecutor(dag, run_node, state, run_id)` with checkpoint identity (`_dag_fingerprint`, `_ensure_identity`, `_checkpoint_key`), `execute()`, `execute_parallel(max_workers)`, `resume()`, `partial_results()`, and `_is_transient(exc)`, giving crash-resume behaviour. `src/agentic/plan_run.py` defines `PlanRunMixin._execute_plan(goal, plan)`, and `plan_execution.py` defines `PlanExecutionMixin`. Per the README, only failed steps are repaired, at most 3 attempts; `src/capabilities/repair.py` and `src/agentic/clef_recovery.py` exist in the tree.

### 3.8 Verification by code

`src/agentic/verify.py` implements verification as evidence rather than assertion: `verify_plan(workdir, deliverables, criteria)`, `check_criterion(workdir, criterion)`, `read_deliverable(path, head_chars)`, `resolve_in_workdir`, `_extract_pdf_text`, `_extract_office_text`, `_extract_binary_text`, `_ledger_total`, `_currency_cents`, `_currency_list`, `budget_currency_criteria`, `requested_shopping_item_criteria`, and `requested_exact_content_criteria`. Deliverable content is read from the workdir and parsed (PDF literal strings, office documents, binary text, zip/zlib containers) so that acceptance criteria are checked against artifacts, not against the model's claim. An optional model second opinion exists (`verifier_model.py`, `critic.py`) and is off by default per the README.

### 3.9 Human approval

`src/interface/approval.py` defines `ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)` and a `Decision` type. The README states that one decision card is presented before any live action and that the card fails closed on timeout. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. `src/interface/preapproval.py` and `preapproval_gate.py` and `src/interface/mode_stops.py` exist in the tree; `src/agentic/governor.py` provides file-based caps (`max_calls`, `max_tokens`, `max_learns`) that fail closed.

### 3.10 Live execution, rollback, and delivery

Live execution runs only what was approved, verifies the result, and rolls back on failure. `src/agentic/file_versions.py` and the `versioned_writes` flag support versioned writes; `run_finalization.py`, `delivery_summary.py`, `src/interface/result_delivery.py`, `src/interface/reply_delivery.py`, and `src/interface/report.py` handle finalization and delivery. `format_run_stats`, `format_elapsed`, and `format_run_stats`-adjacent helpers in `run_types.py` and `elapsed.py` produce run statistics.

### 3.11 Learning: DAG library, skills, and plugins

`src/agentic/dag_store.py` defines `DagStore(home)` with `list_dags`, `get`, `save(dag_id, goal, nodes, memory, merge, layout)`, `learn(goal, nodes)`, and `delete`, backed by files for the WebUI DAG editor. `src/capabilities/plugins.py` defines `PluginRegistry(home)` with `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `call`, `context_for`, and `adopt(source_dir, gate, approve, memory, conversation_id, tool_posture, kernel_mode, test_backend_factory)`, plus `Preflight`, `preflight_plugin`, `ask_plugin_approval`, `commit_plugin`, and `plugin_tree_size`. `plugin_scan.py` supplies `BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `NAME_RE`, `SECRET_RE`, `scan_plugin`, `adoption_gate`, `plugin_tree_hash`, and `_capability_policy`. `src/capabilities/skill_lifecycle.py` defines `LifecycleStore(home)` with `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check(name, max_learns_per_day)`, implementing the candidate → validated → trusted lifecycle. `src/agentic/learn_cycle.py` provides `run_learn_cycle(home, sandbox, governor_check, max_per_day)` with `_consolidate(library, skills, auto_retire, survivor_note)` for idle self-improvement over the skill library.

### 3.12 Adaptation on the next similar goal

`src/agentic/adapt.py` implements workflow adaptation rather than blind replay: `distinctive_words(goal)`, `_word_map(old_goal, new_goal)`, `_replace_word`, `_replace_in_args`, `generalize_nodes(nodes, old_goal)`, `instantiate_template(template, new_goal)`, `adapt_tools_skills(experience, new_goal)`, and `adapt_experience(experience, new_goal, client)`. `DAG.adapt_dag` uses `_assumption_holds(assumption, old_goal, new_goal)`, and `memory.experience` supplies `dag_similarity_threshold` and `goal_shape_for`. `GoalRunner._composed_plan`, `_propose_join_step`, and `DAG.compose_dags`/`combine_dags` cover combining saved workflows.

### 3.13 Cross-cutting controls

`src/agentic/budgets.py`, `governor.py`, `trace.py`, `metrics.py`, `autonomy_metrics.py`, `checkpoint.py`, `context_policy.py`, `resume.py`, `run_control.py`, and `src/memory/recall_budget.py` provide budgets, tracing, metrics, checkpoints, context policy, and resume. `src/memory/redaction.py` and `retention.py` govern what is stored and pruned.

## 4. Evaluation

The evaluation below is limited to what the snapshot itself states. **The snapshot contains no benchmark numbers, accuracy figures, latency measurements, or cost measurements, and none are reported here.** The tree contains `src/agentic/benchmark.py`, `src/agentic/eval.py`, `src/agentic/metrics.py`, and `src/agentic/autonomy_metrics.py`, but the pinned snapshot provides no signatures or bodies for these files, so no results from them can be quoted.

What the snapshot does establish:

- **Functional scope.** The README documents a working path from a natural-language goal, through mode selection, interview or spec sheet, research and recall, DAG planning, sandbox execution, code verification, human approval, live execution with rollback, and learning. The quickstart commands (`./setup.sh`, `./launch.sh`, `./launch.sh --cli`, `./launch.sh goal "..."`) and the WebUI address `http://127.0.0.1:8765/` are documented.
- **Stated control limits.** At most 3 repair attempts on failed steps; one approval card before any live action; the approval card fails closed on timeout; only trusted skills enter plan prompts; plugins are sandbox-tested, pattern-scanned, and adopted only on human approval; the governor enforces file-based caps on calls, tokens, and learns and fails closed.
- **Deterministic test affordance.** `FakeClient(reply)` in `src/system/model_client.py` is a canned-reply model client, and `Sandbox.isolated()` plus `require_isolation` allow the execution environment to report whether isolation actually holds. These are structural affordances for testing, not measurements.
- **Deployment posture.** Python 3.12+, Ubuntu 22.04, Apache-2.0, status *experimental*, start date October 26, 2026, with the entire codebase written between October 26 and November 4, 2026. There is no central Aidon-hosted service.
- **Verification design.** Verification is code-based over deliverables in the workdir, with an optional model second opinion that is off by default. This is a design property, and the snapshot does not quantify how often it agrees with or overrides the model.

**Not measured in the snapshot:** end-to-end success rate across goals, token or cost savings from workflow reuse, wall-clock run times, approval latency, repair success rate, retrieval quality, and any comparison against a baseline system. The README's claim that reuse saves "tokens and calls" is a design intent, not a reported measurement.

## 5. Limitations

Grounded in the snapshot:

- **Maturity.** The project is explicitly experimental and was built during a 10-day hackathon; the README states that not all planned agentic capabilities are implemented yet and that components continue to be tested as features are added and deployed.
- **3D asset generation.** Cube, sphere, and cylinder primitives exist, but a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam), but a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet exist.
- **Sandbox backend.** A stronger Tier-2 backend behind the isolation seam is only a spike; Bubblewrap remains the default until probes say otherwise.
- **No deterministic plan validation.** A canonical plan format plus a cross-file validator — so that plan, ledger, and deliverables must agree by code before approval — is not built.
- **Biological Simulation Layer.** The fruit-fly-connectome direction (bio-inspired circuits, reinforcement learning with reward signals, adaptive neural processes, emergent decision-making, and the long-term question of machine sentience) is stated as an idea only; small parts of the first two future items exist.
- **Human dependency.** Because the approval gate fails closed on timeout, a run that needs a live action stalls without a human decision. Autonomy is deliberately bounded by owner consent.
- **Optional integrations require their own setup.** Tavily or SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, Fish Audio, FFmpeg, Pillow, and the Three.js/three-vrm avatar viewer each require their own local configuration or credentials when used.
- **Data leaves the machine only by configuration.** Selecting Modal sends the configured sandbox workdir to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers. Keys remain in local Aidon configuration, outside the repository.
- **Undocumented internals.** The pinned snapshot provides signatures without bodies for 24 files and no bodies for the rest of the tree, so claims about internal behaviour beyond the signatures and the README cannot be verified from this snapshot.

## 6. Conclusion

Aidon is a compact, self-contained design for an agent that turns a plain-language goal into a verified, sandbox-tested, human-approved, and code-verified piece of work, and then remembers how it did it. Its contribution as documented in the snapshot is the combination of four properties in one pipeline: natural-language and interview intake with a code-verified spec; self-extension through sandbox-tested, pattern-scanned, human-approved plugins and a candidate → validated → trusted skill lifecycle; a fail-closed human approval gate before any live action, with verification and rollback; and DAG-based workflow persistence with adaptation to similar goals. The system is experimental, was built in ten days, and its own roadmap names the gaps. No performance measurements accompany the snapshot, and none are claimed here.

## References

1. **Aidon repository.** `OppaAI/Aidon`, Apache-2.0, status experimental, start date October 26, 2026. Pinned snapshot: commit `5ecbbdec`, 2026-11-04. Source of the README, the `src/` tree, and the signature listings used throughout this paper.
2. **README (pinned snapshot).** Project description, the four hackathon capabilities, the seven-step goal pipeline, model and supporting-stack listings, quickstart commands, `src/` layout, and the post-hackathon future section.
3. **`docs/FEATURES.md`** — the four hackathon capabilities and Mermaid workflow diagrams (referenced by the README; contents not included in the snapshot).
4. **`docs/INSTALLATION.md`** — prerequisites, setup, and launch (referenced; contents not included in the snapshot).
5. **`docs/CONFIGURATION.md`** — models, `.env`, and the Aidon home (referenced; contents not included in the snapshot).
6. **`docs/USAGE.md`** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP (referenced; contents not included in the snapshot).
7. **`docs/SECURITY.md`** — trust boundaries and safe operation (referenced; contents not included in the snapshot).
8. **`docs/ARCHITECTURE.md`** — run order, components, storage, and security boundaries (referenced; contents not included in the snapshot).
9. **`docs/ROADMAP.md`** — what is built, what is not built yet, and what is post-hackathon, NOT built, NOT demoed (referenced; contents not included in the snapshot).
10. **Aidon source tree (pinned snapshot).** `src/system/`, `src/memory/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, `src/social/`, `docker/`, and `compose.yaml`, with `src/` containing no top-level modules other than `__init__.py` and the groups.
11. **Aidon core structure, v1 snapshot (signatures, no bodies).** `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, `src/interface/approval.py`.
12. **`demo/assets/index.html`** — the standalone Aidon intro deck referenced by the README.
13. **Meta Global AI Developer Hackathon.** The event for which Aidon was built; the entire codebase was written between October 26 and November 4, 2026.