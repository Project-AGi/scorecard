# Aidon: A Human-Approved, Code-Verified Goal-Execution Agent with Adaptive DAG Workflows

## Abstract

Aidon is an experimental autonomous AI agent that takes a single goal expressed in plain natural language and carries it through research, planning, sandboxed execution, code-based verification, human approval, live execution, and learning. The system is documented as built for the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and is explicitly marked experimental.

Aidon accepts goals through a WebUI, a conversational command-line interface, WhatsApp, or Slack. Plan mode is the default; an Ask mode runs a guided interview that produces a verified specification, and an attached spec sheet or Execute mode can bypass interviewing. Before planning, Aidon performs web and YouTube research and hybrid recall over past episodes and knowledge, admitting facts only when a source excerpt contains them. Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria rather than flat lists. Work runs in a sandbox (Modal, Docker, subprocess, bubblewrap, or an SSH-targeted VM), is verified by code with an optional model second opinion that is off by default, and only failed steps are repaired, under a documented cap of three attempts. Every consequential action passes a single human decision card that fails closed on timeout. Successful workflows and new skills are persisted so that similar future goals can recall and adapt them.

This paper describes Aidon's architecture and pipeline as evidenced by a pinned source snapshot, and states plainly what the snapshot does and does not allow one to claim.

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or how to guide a model through the intermediate steps required. Aidon's stated response to that problem is to let the agent itself work out the workflow for completing a user's goal, while using as little time and as few tokens as possible. The user supplies intent in natural language; the agent plans, builds the capabilities it needs, and validates its own work.

Three design commitments distinguish Aidon from a plain chat-with-tools loop, and all three are visible in the snapshot:

1. **Verification by code, not by assertion.** The verifier module reads deliverables out of the run workdir and checks acceptance criteria programmatically — extracting text from PDFs, office documents, and binary files, summing ledger totals, and evaluating currency, shopping-item, and exact-content criteria. A model-based second opinion exists but is off by default.
2. **A human in the loop for consequential decisions.** An approval gate sits between sandboxed work and live action. The gate is constructed with a decide callback, a timeout, and a policy, and the README states that the approval card fails closed on timeout. Approvals can also be given by replying `approve` or `reject` over WhatsApp or Slack.
3. **Workflows as adaptive graphs.** Plans are DAGs with dependencies, deliverables, and acceptance criteria. Successful DAGs are stored in a file-based DAG library, can be recalled by goal similarity, and can be generalized, instantiated, and composed for new goals.

The contribution of this paper is a faithful, snapshot-grounded description of Aidon's goal-execution pipeline and an honest account of its current state. The pinned snapshot exposes imports, classes, and function signatures without bodies, plus the README and the source tree. That is enough to describe structure, control flow, and configuration surface precisely; it is not enough to report measurements. Accordingly, this paper reports no benchmark numbers, accuracy figures, or speed claims, and says so explicitly where the snapshot is silent.

## 2. Related Work

The surrounding landscape of autonomous agents is broad, and Aidon positions itself against several recognizable categories. We describe these categories generically, without citing specific papers, since the snapshot contains no bibliography.

**Prompt-driven chat assistants.** A user iteratively prompts a model and manually steers each turn. Aidon's stated motivation is to remove that steering burden: the user states a goal once, and the agent constructs the workflow. Aidon still keeps a conversational surface (WebUI, CLI, WhatsApp, Slack), but the conversation is an input channel to a planner rather than the execution mechanism itself.

**Tool-using agent loops.** A common pattern is a reason-act loop in which a model selects tools and observes results. The snapshot contains a module-level `run_react(client, messages, tools)` function in the goal-loop module, indicating that such a loop is present as a component. Aidon's primary path, however, is plan-first: a DAG is constructed, validated, and executed, with the loop serving as a fallback or inner mechanism.

**Workflow and pipeline planners.** Systems that decompose goals into ordered steps. Aidon differs in representing plans as DAGs with explicit dependencies, deliverables, and acceptance criteria, and in treating the graph as a first-class, editable, persistable artifact that can be validated, reordered, relativized to a run directory, and adapted across goals.

**Retrieval-augmented memory.** Vector stores over past interactions and knowledge. Aidon implements hybrid dense-plus-sparse retrieval with reciprocal-rank fusion, multiple store backends with automatic selection and fallback, retention-based pruning, and promotion from episodic to long-term memory. Its distinguishing constraint is evidential: the README states that recalled facts are admitted only if a source excerpt contains them.

**Sandboxed code execution.** Isolated execution of generated code. Aidon supports several backends with resource limits, an explicit `isolated()` predicate, and a `require_isolation` flag, so that a lack of isolation is reported rather than silently accepted.

**Human-in-the-loop approval.** Rather than treating approval as a chat message, Aidon centralizes it in a gate with a policy and a timeout that fails closed, and routes the same decision through multiple surfaces.

## 3. Method: The Aidon Goal-Execution Pipeline

This section follows the pipeline in execution order, from the user's goal to completion and learning.

### 3.1 Configuration and the model layer

Aidon is configured from the environment and a `.env` file under an Aidon home directory. `Config.load(home)` reads configuration; helpers include `default_home()`, `load_dotenv(path)`, `_env_int`, `_env_float`, and `_tool_posture()`. `Config` exposes `workdir()`, `library_dir()`, `ingest_path()`, and `ensure_home()`.

Model access is abstracted behind a single `ModelClient` interface with `chat`, `chat_stream`, and `chat_response`. Concrete implementations in the snapshot are `HttpModelClient` (OpenAI-style payloads, with `_payload`, `_content`, and `_stream_payload`), `NativeModelClient` (a native chat endpoint with `think` and `num_ctx` parameters, matching the documented local Ollama front end), `MetaModelAPIClient`, and `FakeClient`, a deterministic stub constructed from a canned reply. `ChatResponse` provides `parse_native_tool_calls`, `parse_openai_tool_calls`, `estimate_tokens`, `image_message`, and `image_file_message`; `Message` and `ToolCall` are the message primitives. A `_KeepAlive` class pools connections per origin. `client_for_config(config)` selects the client.

Per the README, the main agentic model is Muse Spark Open served from Baseten; Llama 3.2 through local Ollama handles lightweight conversational turns; Clef 9B handles compact routing and ranking decisions; Muse Image 1.0, Muse Voice Transcribe, and SAM are used as tools; EmbeddingGemma 2 provides embeddings. The snapshot corroborates the routing and decision-model integration through dedicated modules (`clef_client`, `clef_router`, `clef_dag`, `clef_validate`, `clef_recovery`, `semantic_router`, `router`) and the tool-shaped image, voice, and segmentation capabilities (`image_gen`, `modal_images`, `voice`, `audio`, `sam`).

### 3.2 Runtime construction and entry points

`src/system/main.py` defines `main(argv)`, which builds an argument parser via `cli_parser.build_parser`, can start the WebUI via `cli_webui.run_webui`, and otherwise constructs a `GoalRunner` from `agentic.loop`. `src/system/runtime.py` supplies the shared construction helpers: `_make_governor`, `_make_memory` (wrapped in a `_LazyMemory` proxy that defers construction until first attribute access), `_make_web_researcher`, `make_deep_researcher`, `_run_sandbox`, `_run_workspace`, `_network_available`, `_cli_gate`, `_scheduled_gate`, and `_startup_style`.

The documented entry points are `python -m src.system.main goal "..."`, `./launch.sh goal "..."`, `./launch.sh --cli`, and `./launch.sh` for the WebUI at `http://127.0.0.1:8765/`.

`GoalRunner.__init__` makes the control surface explicit. Beyond the client, sandbox, gate, home, memory, conversation identifier, plugins, execution backend, budget, trace, and run identifier, it accepts `model_verifier`, `kernel_mode`, `semantic_router`, `use_semantic_router_skip`, `run_control`, `researcher`, `deep_researcher`, `extra_tools`, `router`, `clef_client`, `acquisition_governor`, `versioned_writes`, `network_available`, `allowed_side_effect_tools`, `gate_context`, `think_max`, `research_mode`, `deadline_seconds`, `mode`, `question_ask`, `conversation_key`, `resume_plan`, `resume_interview`, `image_paths`, `force_web`, `guidance`, and streaming, routing, and trace callbacks. The presence of `resume_plan` and `resume_interview` indicates that interrupted runs and interviews can be resumed.

### 3.3 Mode selection, interview, and the verified specification

The README documents three modes. **Plan mode** is the default. **Ask mode** runs a guided interview that turns chat answers into a verified specification. **Execute mode** runs straight through. An attached spec sheet can also supply requirements directly.

`InterviewRunner` implements the interview. It is constructed with a client, home, memory, gate, conversation identifier, and a maximum question count. `start_from_message(message, ask, approve, use_memory)` begins from a user message; `ensure_template()` materializes the spec-sheet template; `load_attached_spec(sheet_text, approve)` ingests an attached sheet; `_prefill(spec, previous)` carries forward prior answers; `_save_spec(spec)` persists the result; `_record_exchange(role, text, exchanges)` logs the dialogue; and `_goals_related(new_goal, prev_goal)` plus `_content_words(text)` support deciding whether a new message continues an existing interview. The result is an `InterviewResult`.

`Spec` is the specification model. It supports `to_dict`/`from_dict`, `verify()`, `spec_sheet(spec)` and `spec_sheet_md(spec)` for rendering, `parse_spec_sheet(text)` for parsing, and `_parse_budget(text)` for budget extraction, alongside `PLACEHOLDERS` and `SPEC_SHEET_TEMPLATE`. Verification is the point: a specification is not accepted merely because it was written, but because it passes `Spec.verify()`.

### 3.4 Recall and research

Before planning, Aidon gathers context from two directions.

**Recall.** `Memory` is the memory framework. It records short-term state (`record_stm`), episodic content (`record_episodic`), free-form notes (`remember`), images with descriptions (`record_image`), and conversation summaries (`record_summary`), and recalls via `recall`, `recall_both` (separate episode and knowledge limits), and `forget_search`. It supports `promote_to_ltm` for moving episodic points into long-term memory, `record_access`, `prune`, `forget`, `conversation_history`, and `conversation_context`.

Storage is pluggable. `stores.py` defines `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore`, with `make_store(home, dim)` performing selection. The README documents the policy: an existing or configured Qdrant store is preserved, otherwise SQLite+FAISS is preferred, falling back to Qdrant and then plain SQLite, with `AIDON_MEMORY_BACKEND` available to force a backend. Retrieval is hybrid: `_hybrid_search` combines dense cosine similarity with sparse keyword vectors via `_rrf` (reciprocal-rank fusion), and `retention_rank` orders hits. `retention.py` provides `decay_score`, `is_grace_protected`, and `should_prune`. The README states that EmbeddingGemma 2 is loaded locally through Sentence Transformers and PyTorch, and that optional FastEmbed/SPLADE adds learned sparse retrieval, with keyword vectors used when it is not enabled.

**Research.** `Researcher` is constructed with a timeout, an allowlist, grants, parallel-tool settings, an `allow_local` flag, and a cache. `fetch(url)` retrieves a page (with `_NoRedirect` controlling redirects) and `research(question, urls, claims)` produces a `ResearchReport` composed of `Source` objects. The module docstring states the governing rule: "facts with sources, not model assertions," which the README restates as admitting facts only if a source excerpt contains them. `runtime._make_web_researcher` and `make_deep_researcher` construct researchers, and the tree contains `deep_research.py`, `research_agents.py`, `research_cache.py`, and `research_allow.py`. The README documents Tavily or SearXNG for web search and the YouTube Data API for YouTube, with `social/youtube.py` and `social/youtube_transcript.py` present in the tree.

### 3.5 Planning as a DAG

`PlanningMixin` supplies `_plan(goal, failure_context, spec, research_context, skill_full, triage_note)`, which composes a plan from the specification, research context, recalled memory (`_memory_context`, `_memory_query_variants`), failure lessons (`_failure_lessons_note`), and a capability-triage note. `MAX_REPLANS` bounds replanning, and `_research_and_replan(plan, goal, spec)` allows research findings to trigger replanning. `_fallback_image_edit_plan(goal)` provides a fallback for image-edit goals.

Plans are typed in `run_types.py` as `Plan` and `Step`, with `RunReport` for outcomes and constants including `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, and `SIDE_EFFECT_TOOL_WORDS`. Helper predicates `_critic_wanted`, `_model_verifier_wanted`, `_resolve_critic_mode`, `_resolve_model_verifier_mode`, and `_resolve_count` resolve optional verification stages, and `plan_is_reversible(plan)` determines whether a plan can be rolled back.

The DAG representation lives in `dag.py`. `DAGNode` serializes with `to_dict`/`from_dict`. `DAG` supports `add`, `remove`, `modify` (arguments, deliverable, dependencies), `reorder`, `snapshot`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, and `compute_levels`. `route_executor(node)` selects an executor for a node. The README describes the resulting structure as steps with dependencies, deliverables, and acceptance criteria, so that the agent knows what depends on what and what "done" means for each step.

### 3.6 Workflow reuse: adaptation and composition

`GoalRunner._composed_plan(experiences, goal)` and `_propose_join_step(goal, dags)` indicate that past experiences and stored DAGs are consulted during planning, and that a join step can be proposed when multiple DAGs are combined.

`adapt.py` implements adaptation: `distinctive_words(goal)` extracts goal-specific terms, `_word_map(old_goal, new_goal)` builds a substitution mapping, `generalize_nodes(nodes, old_goal)` abstracts a saved workflow, `instantiate_template(template, new_goal)` specializes it, `adapt_tools_skills(experience, new_goal)` adjusts tools and skills, and `adapt_experience(experience, new_goal, client)` performs the full adaptation. `DAG.adapt_dag(experience, new_goal, client)` and `_assumption_holds(assumption, old_goal, new_goal)` check whether a stored assumption still applies; `compose_dags` and `combine_dags` merge graphs.

`DagStore` persists DAGs under the Aidon home as files, with `list_dags`, `get`, `save`, `learn`, and `delete`, plus `_goal_slug`, `_safe_id`, and `_goal_words` for identification and similarity. The README states that eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### 3.7 Sandboxed execution

`Sandbox` is constructed with a workdir, timeout, memory, process, file-size, and CPU-second limits, a backend, an `allow_network` flag, and a `require_isolation` flag. `isolated()` reports whether isolation is actually in effect; `run(command, env, input_text)` executes; `_apply_resource_limits` and `_bwrap_argv` implement resource limits and the bubblewrap argument vector; `_interpreter_exposes` inspects the interpreter. `SandboxResult.ok()` reports success. The module docstring is explicit about the failure mode: run in an isolated workdir, "or say so loudly."

The README documents Modal Sandbox, Docker, subprocess, and an SSH-targeted VM as execution targets, with bubblewrap and Docker for local execution. `runtime._run_sandbox` and `_run_workspace` construct these, and `_network_available(execution_backend, sandbox)` determines whether network access is available. The tree contains `security_gate.py`, `security_probe.py`, and a `security_rules/` directory, consistent with the README's description of isolation probes gating backend choice.

`ToolRegistry` is described in the snapshot as "the only tools the loop executes directly." It is constructed with a workdir, sandbox, `versioned_writes`, and `network_available`, and exposes `call(name, args)` and `names()`. `ToolResult` and `Tool` are the result and definition types; `_confined(workdir, name)` confines file access and `_calc(expression)` evaluates arithmetic. `ToolDispatchMixin` and `_normalize_shell_args` in `agentic/tool_dispatch.py` handle dispatch, and `allowed_side_effect_tools` plus `SIDE_EFFECT_TOOL_WORDS` restrict which tools may cause side effects.

`DAGExecutor` runs a DAG with crash-resume checkpoints. It is constructed with a DAG, a run-node callback, state, and a run identifier, and maintains `_checkpoint_key`, `_dag_fingerprint`, `_ensure_identity`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, and `_clear_all_checkpoints`. `execute()` and `execute_parallel(max_workers)` run the graph, `resume()` resumes from checkpoints, `partial_results()` collects what completed, `_is_transient(exc)` classifies transient failures, and `resolve_parallel_workers(max_workers)` sizes parallelism.

### 3.8 Verification by code

`verify_plan(workdir, deliverables, criteria)` is the central check. Supporting functions read deliverables (`read_deliverable`, `resolve_in_workdir`, `_relative_name`) and extract text from PDFs (`_extract_pdf_text`, `_pdf_literal_strings`), office documents (`_extract_office_text`), and other binaries (`_extract_binary_text`). Criterion evaluation is specialized: `check_criterion` for general criteria, `budget_currency_criteria` with `_ledger_total`, `_currency_cents`, and `_currency_list` for money, `requested_shopping_item_criteria` for item lists, and `requested_exact_content_criteria` for exact content. `PlanRunMixin._execute_plan(goal, plan)` coordinates plan-wide validation, repair, and execution, and imports these verification helpers directly.

An optional model-based second opinion exists (`verifier_model.py`, `critic.py`, `validator.py`, `cross_validate.py`), resolved by `_model_verifier_wanted` and `_resolve_model_verifier_mode`; the README states it is off by default.

### 3.9 Repair of failed steps

Only failed steps are repaired, under a documented cap of three attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`). `capabilities/repair.py` implements repair, `memory/failure_lessons.py` records lessons, and `PlanningMixin._failure_lessons_note(goal)` feeds them back into subsequent planning. `clef_recovery.py` provides decision-model-assisted recovery. `checkpoint.py` and `resume.py` support resuming rather than restarting.

### 3.10 The human approval gate

`ApprovalGate` is constructed with a `decide` callback, a `timeout_seconds`, and a `policy`, and exposes `ask(kind, title, body)`, returning a `Decision`. `runtime._cli_gate(home, timeout_seconds, conversation_id)` and `_scheduled_gate(sandboxed)` construct gates for interactive and scheduled runs. The README states that one decision card precedes any live action and that the card fails closed on timeout; approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. `interface/preapproval.py`, `preapproval_gate.py`, and `mode_stops.py` implement pre-approval and mode-stop behavior.

### 3.11 Live execution, verification, and rollback

After approval, Aidon executes only what was approved, verifies the result, and rolls back on failure. `GoalRunner.run(goal, spec, research_report, live_actions)` takes the live-action list as an explicit argument, making the boundary between sandboxed and approved work visible in the signature. `plan_is_reversible` determines rollback feasibility. `capabilities/execution.py` and `capabilities/live.py` implement live execution, and `file_versions.py` together with the `versioned_writes` flag supports versioned writes. `RunFinalizationMixin` in `run_finalization.py` finalizes the run, and `delivery_summary.py`, `report.py`, `result_delivery.py`, and `reply_delivery.py` handle reporting and delivery of results.

### 3.12 Learning: DAG persistence and the skill lifecycle

Learning closes the loop. `DagStore.learn(goal, nodes)` stores successful workflows. `Memory` retains episodes and promotes durable knowledge. `LifecycleStore` in `skill_lifecycle.py` tracks per-skill state with `state(name)`, `record_success`, `record_failure`, `record_learn`, and `governor_check(name, max_learns_per_day)`, implementing the candidate → validated → trusted lifecycle described in the README, in which only trusted skills enter plan prompts.

`run_learn_cycle(home, sandbox, governor_check, max_per_day)` in `learn_cycle.py` implements an idle self-improvement cycle over the skill library, with `_signature(skill)`, `_keywords(text)`, and `_consolidate(library, skills, auto_retire, survivor_note)` for consolidation and retirement.

### 3.13 Capability acquisition: tools, plugins, and skills

Aidon can grow its own capabilities. A tool plugin is a directory containing a manifest and module files. `plugin_scan.py` provides `scan_plugin`, `load_plugin`, `plugin_tree_hash`, `plugin_is_adopted`, `adoption_gate`, and the constants `BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `NAME_RE`, and `SECRET_RE`, together with `_capability_policy` and `_existing_approved_plugin`. `plugins.py` provides `Preflight` and `preflight_plugin(source_dir)` for sandbox pre-testing, `ask_plugin_approval(gate, approve, preflight, context)` for the human decision, and `commit_plugin` / `_commit_plugin_locked` (guarded by `_toolbox_lock`) for adoption. `PluginRegistry` loads adopted plugins (`load_all`, `_load_all_locked`), exposes `tool_names`, `tool_owner`, and `skill_texts`, resolves trusted skill stems via `_trusted_skill_stems`, and dispatches through `call` and `context_for`. `adopt(...)` takes a tool posture, kernel mode, and a test-backend factory.

The README states the resulting contract: a plugin is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and in every later goal. Supporting modules include `plugin_generation.py`, `plugin_runtime.py`, `plugin_acceptance.py`, `skill_import.py`, `skill_library.py`, `skill_test_backend.py`, `tool_catalog.py`, `tool_discovery.py`, `capability_registry.py`, `capability_hub.py`, `mcp_discovery.py`, `mcp_acquisition.py`, and `acquisition_governor.py`.

### 3.14 Governance, budgets, and observability

`Governor` enforces file-based caps that fail closed. It is constructed with a home and `max_calls`, `max_tokens`, and `max_learns`, and exposes `check(conversation_id, calls, tokens, learns)` and `record(...)`. `runtime._make_governor(config, budget_key)` constructs it. `agentic/budgets.py`, `memory/recall_budget.py`, and `ElapsedTimer` in `elapsed.py` handle budgets and timing. `trace.py`, `metrics.py`, `autonomy_metrics.py`, `counting.py`, `checkpoint.py`, and `run_control.py` provide tracing, measurement, and run control; `interface/scheduler_loop.py` and `interface/triggers.py` support scheduled and triggered runs.

## 4. Evaluation

### 4.1 What the snapshot supports

The pinned snapshot consists of the README, the source tree listing, and signatures without bodies for 24 flow-critical files. It supports structural claims — which components exist, how they are wired, what their configuration surface is — and documented behavioral claims from the README. It does not contain test results, logs, or measurement tables.

The repository does ship evaluation and measurement scaffolding: `agentic/benchmark.py`, `agentic/eval.py`, `agentic/metrics.py`, `agentic/autonomy_metrics.py`, `agentic/counting.py`, `agentic/trace.py`, and `agentic/demo.py`. Because the snapshot exposes only signatures, **no numbers can be reported from these modules**. Likewise, `ModelClient`'s `FakeClient` provides a deterministic stub for driving the loop with canned replies, which is a test seam; the snapshot does not show which tests exercise it or what they assert.

### 4.2 Capability inventory

The following capabilities are documented in the README and corroborated by modules in the tree. They are stated qualitatively.

- **Natural-language and interview input.** Goals in plain language via chat, WhatsApp, Slack, or CLI; Ask-mode interview producing a verified spec; attached spec sheets; Execute mode.
- **Research and recall.** Web search and YouTube; hybrid dense/sparse recall over episodes and knowledge; facts admitted only when a source excerpt contains them.
- **DAG planning.** Steps, deliverables, and acceptance criteria as a graph with dependencies, validated and topologically ordered.
- **Sandboxed execution.** Modal Sandbox, Docker, subprocess, bubblewrap, or SSH to a VM; resource limits; explicit isolation reporting.
- **Code verification.** Deliverable reading and text extraction from PDF, office, and binary files; currency, shopping-item, and exact-content criteria; optional model second opinion, off by default.
- **Bounded repair.** Only failed steps are repaired, at most three attempts, with failure lessons fed back into planning.
- **Human approval.** One decision card before any live action, failing closed on timeout; approval by reply on WhatsApp or Slack.
- **Live execution with rollback.** Only approved actions run; results verified; rollback on failure where the plan is reversible.
- **Learning.** DAG persistence and recall; skill lifecycle from candidate to validated to trusted; idle learn cycles with consolidation and retirement.
- **Capability growth.** Plugin preflight in the sandbox, static scan for unsafe patterns and secrets, human-gated adoption, immediate availability in the current and later runs.
- **Governance.** File-based call, token, and learn caps that fail closed; budgets; tracing and metrics.

### 4.3 What is not measured

The snapshot provides no benchmark scores, no accuracy figures, no latency or throughput numbers, no token-cost measurements, and no comparison against a baseline. The README states that the implementation is under development and that components continue to be tested as features are added, and that not all planned agentic capabilities are implemented yet. The demo video is listed as "coming soon." Any quantitative claim about Aidon therefore remains unsupported by this snapshot.

## 5. Limitations

**Experimental and short-horizon.** The project was built between October 26 and November 4, 2026, is badged experimental, and the README states that not all planned agentic capabilities are implemented.

**Unbuilt or partial capabilities, per the README's own future section.** Procedural 3D game-asset generation is limited to cube, sphere, and cylinder primitives; a request for an arbitrary crate, chair, or sword yields no usable mesh. A dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet exist, although individual live tools do. A stronger sandbox backend remains a spike, with bubblewrap staying the default until probes indicate otherwise. Deterministic plan validation — a canonical plan format plus a cross-file validator ensuring that plan, ledger, and deliverables agree by code before approval — is not built. A biological simulation layer with a fruit-fly connectome is exploratory.

**Verification is bounded by what code can check.** The verifier reads files and evaluates structured criteria. Criteria that require judgment beyond text extraction, ledger arithmetic, and content matching are not covered by the code path shown; the model-based second opinion that could cover them is off by default.

**Hard caps constrain recovery.** `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` bound repair, and `MAX_REPLANS` bounds replanning. A goal that cannot be satisfied within these bounds will not be satisfied by further attempts.

**Fail-closed approval trades availability for safety.** The approval card fails closed on timeout, so an unattended or slow-responding user blocks live action rather than permitting it.

**Isolation depends on the environment.** `Sandbox.isolated()` and `require_isolation` exist precisely because isolation is not guaranteed on every host; when no isolating backend is available, the system reports this rather than silently proceeding.

**Optional integrations require external configuration.** Tavily or SearXNG, the YouTube Data API, Gmail, Slack, Fish Audio, Playwright MCP, and Modal each require their own credentials or local configuration. Selecting Modal sends the configured sandbox workdir to Modal; other integrations send the data their features require to their providers.

**No measured performance.** As stated in Section 4.3, the snapshot supports no quantitative claims.

## 6. Conclusion

Aidon is an experimental agent that converts a single natural-language goal into a verified, human-approved, and reusable workflow. Its architecture is organized around three commitments that are visible throughout the code: verification by code rather than by model assertion, a single fail-closed human decision gate before any live action, and plans represented as adaptive DAGs that can be validated, executed with checkpoints, repaired stepwise, persisted, and adapted to later goals. Capability growth is itself governed — plugins are sandbox-tested, statically scanned, and adopted only on human approval, and skills advance through a candidate → validated → trusted lifecycle before entering plan prompts.

The contribution documented here is architectural and procedural. The snapshot establishes the pipeline, its components, and its control surface in detail; it does not establish performance, and this paper accordingly reports no measurements.

## References

1. **Aidon repository.** `OppaAI/Aidon`, pinned snapshot at commit `5ecbbdec`, dated 2026-11-04. README, badges, quickstart, model and supporting-stack descriptions, source layout, and post-hackathon future section.
2. **Source tree listing.** `src/` layout excluding `vendor/` and `static/`, covering `src/agentic/`, `src/capabilities/`, `src/interface/`, `src/memory/`, `src/social/`, and `src/system/`, plus `docker/` and `compose.yaml`.
3. **Signature snapshot (v1).** Imports, classes, and function signatures without bodies for 24 flow-critical files: `src/system/main.py`, `model_client.py`, `config.py`, `runtime.py`; `src/agentic/loop.py`, `interview.py`, `spec.py`, `research.py`, `planning.py`, `dag.py`, `adapt.py`, `dag_executor.py`, `plan_run.py`, `verify.py`, `dag_store.py`, `learn_cycle.py`, `governor.py`; `src/memory/memory.py`, `stores.py`; `src/capabilities/sandbox.py`, `tools.py`, `plugins.py`, `skill_lifecycle.py`; `src/interface/approval.py`.
4. **Aidon documentation set**, referenced from the README: `docs/FEATURES.md` (the four hackathon capabilities and Mermaid workflow diagrams), `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md` (trust boundaries and safe operation), `docs/ARCHITECTURE.md` (run order, components, storage, security boundaries), and `docs/ROADMAP.md` (built, not built, post-hackathon).
5. **Launch and packaging artifacts.** `setup.sh`, `launch.sh`, `docker/Dockerfile`, and `compose.yaml` with standard, development, desktop, and clean-home profiles.
6. **Demo assets.** `demo/assets/index.html`, the standalone Aidon intro deck; the YouTube demo is listed as forthcoming.
7. **DeepWiki mirror.** The Aidon documentation mirror linked from the README.