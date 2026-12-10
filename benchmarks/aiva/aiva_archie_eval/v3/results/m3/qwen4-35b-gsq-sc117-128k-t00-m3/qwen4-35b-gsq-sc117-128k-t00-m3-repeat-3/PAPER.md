# Aidon: A Human-Gated, Verifiable Goal-Execution Agent with Self-Extending Capabilities

## Abstract

Aidon is an experimental autonomous AI agent that takes a single goal expressed in plain natural language and carries it through research, planning, sandboxed execution, code-based verification, human approval, live execution, and learning. The system is built around a fixed pipeline: a goal is turned into a verified specification (or accepted as an attached spec sheet), grounded by web and YouTube research plus hybrid recall over past episodes and knowledge, planned as a directed acyclic graph of steps with deliverables and acceptance criteria, executed in a sandbox (Modal, Docker, subprocess, or a VM over SSH), verified by code that reads the produced artifacts, presented to a human as a single decision card that fails closed on timeout, executed live only for what was approved, and finally persisted as a reusable workflow. Aidon can also grow its own capabilities: tool plugins are drafted, sandbox-tested, statically scanned for unsafe patterns, and adopted only on human approval, while skills move through a candidate → validated → trusted lifecycle and only trusted skills enter plan prompts. A model-agnostic client layer supports a remote agentic reasoning model, a local chat model, a compact decision model for routing, and optional image, speech-to-text, and segmentation models. This paper describes the architecture and the goal-execution flow as evidenced by a pinned snapshot of the repository (commit `5ecbbdec`, 2026-11-04). The snapshot contains no benchmark numbers, accuracy figures, or latency measurements, and none are reported here.

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or how to guide an agent through the necessary intermediate steps. Aidon is built on the premise that the agent itself should work out the workflow for completing a user's goal, while using as little time and tokens as possible. The user states a goal; the agent plans, builds the capabilities it needs, and validates its work.

Three tensions recur in agent systems, and Aidon takes a position on each. First, autonomy versus consent: Aidon routes every consequential action through a human decision card before it goes live, and the card fails closed on timeout. Second, assertion versus evidence: Aidon's verifier checks deliverables by reading them, and its researcher records facts only when a source excerpt contains them. Third, repeated planning versus reuse: Aidon persists successful workflows as DAGs and adapts them to similar goals instead of replaying them blindly.

The contributions described in this paper are architectural rather than empirical:

1. A single goal-execution pipeline (mode selection → research and recall → DAG planning → sandboxed execution → code verification → human approval → live execution → learning) implemented as a composition of small modules under `src/`.
2. A verified-specification layer (`Spec`, spec sheets, interview) that turns conversational input into a structured, checkable goal record.
3. A capability-acquisition path in which tools and skills are generated, sandbox-tested, scanned, and adopted under human approval, with a lifecycle that gates which skills may influence planning.
4. A workflow library with adaptation, so that a saved DAG can be generalized, instantiated for a new goal, and composed with other DAGs.
5. A model-agnostic client abstraction that separates the agentic reasoning model from front-end chat, routing, embedding, speech, image, and segmentation models.

The system is explicitly experimental. It was written from scratch during a ten-day hackathon (October 26 – November 4, 2026), and the repository states that not all planned agentic capabilities are implemented yet.

## 2. Related Work

This section is deliberately general. The snapshot does not cite external literature, so no paper, author, or venue is attributed here.

Autonomous agents built on large language models are commonly organized around a perceive–reason–act loop, in which a model is repeatedly prompted with observations and tool results until a task is complete. Aidon's `run_react` helper and its `ToolRegistry` reflect this pattern, but the surrounding design differs in emphasis: the loop is bounded by explicit attempt and repair limits, and its output is gated by a human decision before any live side effect.

Tool-use frameworks typically expose a fixed set of tools to the model. Aidon instead treats the tool set as partly self-extending: plugins are generated, tested in the sandbox, scanned, and adopted, after which their tools become usable in the current run and in later goals. This places Aidon closer to systems that treat capability acquisition itself as an agent task.

Retrieval-augmented approaches usually ground a model in a document corpus. Aidon's memory layer is broader: it separates short-term conversational state, episodic records, and knowledge, supports promotion from episodic to long-term storage, and combines dense and sparse retrieval with retention-based ranking. Research grounding is stricter than typical retrieval: a fact is recorded only if a fetched source excerpt contains it.

Workflow-reuse approaches generally cache a plan or a script and replay it. Aidon's `adapt` module generalizes saved nodes, maps words from the old goal to the new one, rewrites arguments, and re-checks assumptions before reuse, which is closer to template instantiation than to replay.

Human-in-the-loop designs range from per-action confirmation to batch approval. Aidon uses a single decision card per consequential action, with a timeout that resolves to a non-approved outcome, and supports approval by replying `approve` or `reject` in messaging channels.

Sandboxing approaches vary from container isolation to language-level confinement. Aidon exposes a backend seam with Modal, Docker, Bubblewrap, subprocess, and SSH-to-VM options, and a `require_isolation` flag with an `isolated()` query, so that a non-isolated backend can be reported rather than silently trusted.

## 3. Method and Architecture

### 3.1 Configuration and entry points

Aidon is configured from the environment and a `.env` file under an Aidon home directory. `src/system/config.py` defines `Config` with `load(home)`, `workdir()`, `library_dir()`, `ingest_path()`, `ensure_home()`, `default_home()`, `load_dotenv()`, `_env_int`, `_env_float`, and `_tool_posture()`. Keys remain in local configuration outside the repository.

`src/system/main.py` exposes `main(argv)`, which builds a command-line parser (`cli_parser.build_parser`), can start the WebUI (`cli_webui.run_webui`), and constructs a `GoalRunner` from `agentic.loop`. The documented invocations are `python -m src.system.main goal "..."`, `./launch.sh`, `./launch.sh --cli`, and `./launch.sh goal "Plan a dinner for two"`, with the WebUI served at `http://127.0.0.1:8765/`.

`src/system/runtime.py` supplies the shared construction helpers used by both the CLI and service startup: `_make_memory`, `_LazyMemory` (a lazy proxy that defers memory construction via `__getattr__`), `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_run_workspace`, `_run_sandbox`, `_network_available`, `_cli_gate`, `_scheduled_gate`, and `_startup_style`.

### 3.2 The model client layer

`src/system/model_client.py` defines one interface with several implementations. `ModelClient` declares `chat`, `chat_stream`, and `chat_response`. `HttpModelClient` targets an OpenAI-style endpoint (`api_base`, `api_key`, `model`, `timeout`) and builds payloads and streams. `NativeModelClient` targets a native chat API (`endpoint`, `model`, `think`, `num_ctx`). `MetaModelAPIClient` targets the Meta Model API (`api_key`, `model`, `endpoint`), and `client_for_config(config)` selects a client from configuration. `FakeClient` provides a deterministic reply for testing. `ChatResponse` parses both native and OpenAI-style tool calls, estimates tokens, and builds image-bearing messages. `_KeepAlive` pools connections per origin.

In the documented setup, the agentic reasoning model is Muse Spark Open served through the Baseten API; Llama 3.2 served by local Ollama handles lightweight conversational turns; Clef 9B handles compact routing and ranking decisions such as intent routing and workflow selection; EmbeddingGemma 2 produces embeddings locally; Muse Image 1.0, Muse Voice Transcribe, and SAM are used as tools rather than as the agent. Lightweight phases may use a fast model tier.

### 3.3 Step 1 — Mode selection and the verified spec

The user's goal arrives through chat, WhatsApp, Slack, or the command line, and optionally as speech transcribed by a speech-to-text tool. Aidon then selects a mode. Plan mode is the default. Ask mode runs a guided interview that converts chat answers into a verified specification. An attached spec sheet can supply requirements directly, and Execute mode runs straight through.

`src/agentic/interview.py` implements this. `InterviewRunner` is constructed with a client, home, memory, gate, conversation id, and a maximum question count. `start_from_message` begins an interview, `ensure_template` materializes the spec-sheet template, `load_attached_spec` ingests an attached sheet, `_prefill` seeds a spec from a previous one, `_save_spec` persists it, and `_record_exchange` logs each turn. `_content_words` and `_goals_related` support the checks behind these paths, and `InterviewResult` carries the outcome.

`src/agentic/spec.py` defines the `Spec` dataclass with `to_dict`, `from_dict`, and `verify`, plus `spec_sheet`, `spec_sheet_md`, `parse_spec_sheet`, `_parse_budget`, `PLACEHOLDERS`, and `SPEC_SHEET_TEMPLATE`. Verification is a code-level check on the specification record, not a model judgement.

### 3.4 Step 2 — Research and recall

`src/agentic/research.py` implements grounding. `Researcher` is constructed with a timeout, an allowlist, grants, parallel-tool settings, a local-access flag, and a cache; `fetch(url)` retrieves a page and `research(question, urls, claims)` produces a `ResearchReport` of `Source`-backed items. `_NoRedirect` controls redirect handling. The stated rule is that facts are recorded only when a source excerpt contains them.

Recall runs over the memory layer. `src/memory/memory.py` defines `Memory` with `record`, `record_image`, `record_stm`, `record_episodic`, `remember`, `recall`, `recall_both`, `forget_search`, `forget`, `prune`, `promote_to_ltm`, `record_access`, `conversation_history`, `conversation_context`, and `record_summary`. `src/memory/stores.py` provides `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore`, selected by `make_store`, with hybrid ranking via `_hybrid_search`, `_rrf`, `_cosine`, and `retention_rank`, and keyword sparse vectors when learned sparse retrieval is not enabled. Backend selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS, then falls back to Qdrant, then plain SQLite; `AIDON_MEMORY_BACKEND` forces a choice.

`src/agentic/planning.py` connects the two: `PlanningMixin._memory_query_variants` and `_memory_context` build recall queries, and `_failure_lessons_note` injects prior failure lessons.

### 3.5 Step 3 — Planning as a DAG

`PlanningMixin._plan` produces a plan of `Step` objects with deliverables and acceptance criteria, drawn from `src/agentic/run_types.py`, which also defines `Plan`, `RunReport`, `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `SIDE_EFFECT_TOOL_WORDS`, and helpers including `plan_is_reversible`, `_critic_wanted`, `_mentions_file`, `_model_verifier_wanted`, `_resolve_count`, `_resolve_critic_mode`, and `_resolve_model_verifier_mode`. `_research_and_replan` revises the plan after research, bounded by `MAX_REPLANS`.

`src/agentic/dag.py` represents the plan as a graph. `DAGNode` and `DAG` support `snapshot`, `add`, `remove`, `modify`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, and `compute_levels`, plus `route_executor` for per-node executor selection. `dag_from_experience`, `adapt_dag`, `compose_dags`, `combine_dags`, and `_assumption_holds` support reuse and composition.

### 3.6 Step 4 — Sandboxed execution and code verification

`src/capabilities/sandbox.py` defines `Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)` with `run(command, env, input_text)`, `isolated()`, `_apply_resource_limits`, `_bwrap_argv`, and `_interpreter_exposes`, returning a `SandboxResult` whose `ok()` reports success. Backends include Modal, Docker, Bubblewrap, subprocess, and SSH to a VM.

`src/capabilities/tools.py` defines `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call(name, args)` and `names()`, plus `ToolResult`, `_confined` for path confinement, and `_calc`. `ToolDispatchMixin` in `src/agentic/tool_dispatch.py` dispatches calls and normalizes shell arguments.

`src/agentic/verify.py` performs verification by code. `verify_plan(workdir, deliverables, criteria)` checks each criterion via `check_criterion`, reading artifacts with `read_deliverable`, `_extract_pdf_text`, `_extract_office_text`, `_extract_binary_text`, and `_pdf_literal_strings`, and resolving names with `resolve_in_workdir`. Specialized checks include `_ledger_total`, `_currency_cents`, `_currency_list`, `budget_currency_criteria`, `requested_shopping_item_criteria`, and `requested_exact_content_criteria`. An optional model second opinion exists (`verifier_model.py`, `_model_verifier_wanted`) and is off by default.

`PlanRunMixin._execute_plan` in `src/agentic/plan_run.py` coordinates plan-wide validation, repair, and execution. Only failed steps are repaired, at most three attempts, with `MAX_PLAN_REPAIRS` bounding plan-level repair.

### 3.7 Step 5 — Human approval

`src/interface/approval.py` defines `ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)` and a `Decision` type. One decision card is presented before any live action, and the gate fails closed on timeout. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. Related modules in `src/interface/` — `preapproval.py`, `preapproval_gate.py`, `mode_stops.py`, and `run_control.py` — support pre-approval and run control.

### 3.8 Step 6 — Live execution

Only approved actions execute live. `DAGExecutor` in `src/agentic/dag_executor.py` runs the graph with `execute`, `execute_parallel(max_workers)`, and `resume`, using per-node checkpoints (`_checkpoint_key`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`), a DAG fingerprint (`_dag_fingerprint`), identity checks (`_ensure_identity`), `partial_results`, `_is_transient` for transient-failure classification, and `resolve_parallel_workers`. Results are verified after execution, and failure triggers rollback; `plan_is_reversible` informs whether a plan can be rolled back.

### 3.9 Step 7 — Learning and reuse

`DagStore` in `src/agentic/dag_store.py` persists workflows under the Aidon home with `list_dags`, `get`, `save`, `learn`, and `delete`, using `_goal_words`, `_goal_slug`, and `_safe_id`. `src/memory/experience.py` supplies `dag_similarity_threshold` and `goal_shape_for`.

`src/agentic/adapt.py` adapts a saved workflow to a new goal: `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, `adapt_experience`, `distinctive_words`, `_word_map`, `_replace_word`, and `_replace_in_args`. `GoalRunner` exposes `_composed_plan`, `_propose_join_step`, and `_is_image_edit_goal` for composing plans across DAGs.

`run_learn_cycle` in `src/agentic/learn_cycle.py` performs an idle self-improvement pass over the skill library, with `_keywords`, `_signature`, `_consolidate`, and a per-day cap.

### 3.10 Capability growth: tools, plugins, and skills

`src/capabilities/plugins.py` implements the acquisition path. `PluginRegistry(home)` provides `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `call`, `context_for`, and `adopt`. `preflight_plugin` prepares a `Preflight` record, `ask_plugin_approval` presents it through the approval gate, and `commit_plugin` commits an approved plugin under a registry lock (`_toolbox_lock`).

`src/capabilities/plugin_scan.py` supplies `scan_plugin`, `BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `NAME_RE`, `SECRET_RE`, `Plugin`, `ScanFinding`, `_capability_policy`, `_existing_approved_plugin`, `adoption_gate`, `load_plugin`, `plugin_is_adopted`, `plugin_tree_hash`, and `sandbox_module_paths`. A plugin is a directory with a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and in every later goal.

`src/capabilities/skill_lifecycle.py` provides `LifecycleStore(home)` with `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check`. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### 3.11 Governance, budgets, and tracing

`src/agentic/governor.py` defines `Governor(home, max_calls, max_tokens, max_learns)` with `check`, `record`, `_path`, and `_load`; it is file-based and fails closed. `src/agentic/budgets.py` and `src/memory/recall_budget.py` bound spend, `src/agentic/elapsed.py` provides `ElapsedTimer`, and `src/agentic/trace.py` records the run. `format_run_stats`, `format_duration`, and `format_elapsed` in `run_types.py` render run statistics.

### 3.12 Interfaces and surfaces

`src/interface/` exposes the WebUI (`webui.py` and its page, run, settings, messaging, workflows, studios, labs, data, capabilities, auth, HTTP, and style modules), a REPL (`repl.py`), messaging (`messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`), a v1 API (`v1.py`), MCP server and client (`mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`), triggers and scheduling (`triggers.py`, `scheduler_loop.py`, `practice.py`, `practice_schedule.py`), and delivery (`result_delivery.py`, `reply_delivery.py`, `report.py`).

### 3.13 Capability modules

`src/capabilities/` contains the concrete capability surface: search, voice and audio, image generation and Modal images, SAM segmentation, video, charts, documents, office, ebook, export, email and Gmail read, mail rules, outbox, GitHub tools, Unity and VRM checks, webcam, live, computer use and an X11 driver, Playwright MCP, uploads, RSS, install, execution, chain, cross-validation, security gate and probe with `security_rules/`, registries, and remote hub server/client. `src/social/` provides one-way publishing to Threads and Instagram plus YouTube search, metadata, and transcripts.

## 4. Evaluation

The pinned snapshot contains **no benchmark numbers, no accuracy figures, and no latency or throughput measurements**. No quantitative result is reported in this paper, and none is inferred.

What the snapshot does support is a structural and qualitative assessment.

**Pipeline completeness.** Every stage of the documented seven-step flow has a corresponding module: mode selection and spec (`interview.py`, `spec.py`), research and recall (`research.py`, `memory/memory.py`), planning (`planning.py`, `dag.py`), sandboxed execution (`sandbox.py`, `tools.py`, `tool_dispatch.py`), verification (`verify.py`), approval (`approval.py`), live execution (`plan_run.py`, `dag_executor.py`), and learning (`dag_store.py`, `adapt.py`, `learn_cycle.py`).

**Verification is by code, not by model assertion.** `verify_plan` reads deliverables from the workdir and evaluates criteria with dedicated extractors for PDF, office, and binary text, plus ledger and currency checks. A model verifier exists but is off by default.

**Bounded autonomy.** Repair is limited to failed steps with at most three attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`), replanning is bounded by `MAX_REPLANS`, and the governor enforces per-conversation caps on calls, tokens, and learns, failing closed.

**Fail-closed approval.** `ApprovalGate` takes a timeout and a policy, and the documented behaviour is that the card fails closed on timeout.

**Isolation is queryable.** `Sandbox.isolated()` and `require_isolation` allow a non-isolated backend to be reported rather than assumed safe, and `security_gate.py`, `security_probe.py`, and `security_rules/` exist as a trust-boundary layer.

**Crash-resume.** `DAGExecutor` checkpoints per node and can resume, with transient-failure classification and partial-result recovery.

**Instrumentation exists but is unreported.** `benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, `counting.py`, `elapsed.py`, and `trace.py` are present in the tree. The snapshot exposes no results from them, so no measurement is claimed.

**Demonstration status.** The README links a standalone intro deck at `demo/assets/index.html` and a three-minute demo video marked "coming soon," with a placeholder video identifier. The repository carries an experimental status badge and states that components are still being tested as features are added.

**Deployment posture.** There is no central Aidon-hosted service; the app and WebUI run on the user's own machine or server. Selecting Modal sends the configured sandbox workdir to Modal for remote execution, and integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers.

## 5. Limitations

**Incomplete implementation.** The repository states that Aidon was built during a ten-day hackathon and that not all planned agentic capabilities are implemented yet. The roadmap document distinguishes what is built, what is not built, and what is post-hackathon and neither built nor demoed.

**Procedural 3D asset generation is primitive.** Cube, sphere, and cylinder primitives exist; a request for an arbitrary crate, chair, or sword does not yet yield a usable mesh.

**No dedicated live toolset.** Individual live tools exist (YouTube, webcam), but a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet.

**Sandbox backend is a spike.** A stronger Tier-2 backend sits behind the isolation seam, with Bubblewrap remaining the default until probes indicate otherwise.

**Plan validation is not yet deterministic across files.** A canonical plan format plus a cross-file validator — so that plan, ledger, and deliverables must agree by code before approval — is listed as future work.

**Research grounding depends on fetchable sources.** Facts are recorded only when a source excerpt contains them, which bounds recall to what the allowlist and grants permit and what the network can reach.

**Optional integrations require separate configuration.** Tavily or SearXNG, the YouTube Data API, Gmail, Slack, Playwright MCP, Fish Audio, and the 3D avatar viewer each require their own local configuration or credentials.

**No reported performance.** Because the snapshot contains no measurements, claims about token savings, cost, or speed are unsupported. The README asserts that reuse "saves tokens and calls," but no figure accompanies it.

**Backend-dependent behaviour.** Memory behaviour differs across `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore`, and learned sparse retrieval is optional, with keyword vectors used when it is disabled.

## 6. Conclusion

Aidon is an experimental agent that converts a plain-language goal into a verified specification, a DAG of steps with deliverables and acceptance criteria, sandboxed execution, code-based verification, a single fail-closed human approval, live execution of only the approved work, and a persisted workflow that later goals can adapt. Its distinguishing commitments are that autonomy never outruns consent, that verification reads artifacts rather than trusting model assertions, and that capabilities can be acquired by the agent itself under human approval and a candidate → validated → trusted lifecycle. The contribution described here is architectural: a coherent pipeline, a model-agnostic client layer, a pluggable memory and sandbox stack, and a workflow library with adaptation. The snapshot offers no measurements, and the system remains under active development.

## 7. References

1. **Aidon repository.** `OppaAI/Aidon`, commit `5ecbbdec`, pinned 2026-11-04. Apache-2.0 licensed; status badge: experimental; start date October 26, 2026. Source of the README, source tree, and signature snapshot used throughout this paper.
2. **README (pinned snapshot).** Project description, the four hackathon capabilities, the seven-step goal flow, model and supporting-stack listings, layout description, quickstart commands, guide index, and the post-hackathon future-work list.
3. **`docs/FEATURES.md`** — the four hackathon capabilities and Mermaid workflow diagrams (referenced by the README; not included in the snapshot).
4. **`docs/INSTALLATION.md`** — prerequisites, setup, and launch (referenced; not included in the snapshot).
5. **`docs/CONFIGURATION.md`** — models, `.env`, and the Aidon home (referenced; not included in the snapshot).
6. **`docs/USAGE.md`** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP (referenced; not included in the snapshot).
7. **`docs/SECURITY.md`** — trust boundaries and safe operation (referenced; not included in the snapshot).
8. **`docs/ARCHITECTURE.md`** — run order, components, storage, and security boundaries (referenced; not included in the snapshot).
9. **`docs/ROADMAP.md`** — what is built, what is not built yet, and what is post-hackathon (referenced; not included in the snapshot).
10. **Source tree snapshot (`src/`, vendor and static excluded).** Grouped layout: `src/system/`, `src/memory/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, `src/social/`, plus `docker/` and `compose.yaml`.
11. **Signature snapshot (24 flow-critical files, signatures without bodies).** `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, `src/interface/approval.py`.
12. **DeepWiki documentation index for `OppaAI/Aidon`**, linked from the README.
13. **Demo assets.** `demo/assets/index.html` (standalone intro deck) and the linked three-minute demo video, marked "coming soon" with a placeholder identifier.