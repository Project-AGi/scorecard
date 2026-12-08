# Aidon: A Human-Approved, Verifiable Goal-Execution Agent with Self-Extending Capabilities

## Abstract

Aidon is an experimental autonomous AI agent for safe, verifiable goal execution, built as a single Python codebase (`src/`, Python 3.12+) and run on the owner's own machine or server. A user states one goal in plain natural language — in the WebUI, on the command line, or over WhatsApp or Slack — and Aidon carries it through a fixed pipeline: mode selection, optional interview to a verified specification, research and recall, planning as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, sandboxed execution, verification by code, repair of failed steps, human approval before any live action, live execution with rollback on failure, and finally learning, in which the DAG and any new skills are persisted so that a similar future goal can be recalled and adapted rather than re-planned.

The agent's reasoning is served by Muse Spark Open (Baseten API), with optional Muse Image 1.0 for image and diagram work, Muse Voice Transcribe for speech-to-text, and SAM for segmentation; Llama 3.2 on local Ollama handles front-end conversational turns, and Clef 9B handles compact routing and ranking decisions. Memory is hybrid: EmbeddingGemma 2 embeddings over SQLite with optional FAISS, or Qdrant, with dense and sparse ranking fused. Execution runs in Modal sandboxes, Docker, Bubblewrap, subprocess, or over SSH to a VM the owner operates. Every consequential action passes a fail-closed approval gate. The snapshot reports no benchmark numbers; the contribution is architectural.

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or how to guide an AI through the necessary steps. Aidon's premise is that the agent, not the user, should work out the workflow: the user expresses a goal, and the agent plans it, builds the capabilities it needs, and validates its own work while spending as little time and as few tokens as it can.

Three problems recur in that setting, and Aidon addresses each with a mechanism rather than a claim.

**Specification.** A goal stated in one sentence is usually under-determined. Aidon therefore treats the conversation as the specification channel: Plan mode is the default, Ask mode runs a guided interview that turns chat answers into a verified spec, an attached spec sheet can supply the requirements directly, and Execute mode runs straight through. The interview is conducted in chat, not in cards (`src/agentic/interview.py`), and the resulting `Spec` is verified by code (`Spec.verify`, `src/agentic/spec.py`).

**Trust.** An agent that acts on its own assertions is hard to audit. Aidon separates *evidence* from *assertion*: work runs in a sandbox first, verification is done by code that reads the actual deliverables (`src/agentic/verify.py`), only failed steps are repaired, and a single decision card precedes any live action, failing closed on timeout (`src/interface/approval.py`).

**Repetition.** Planning the same kind of goal from scratch each time is wasteful. Aidon represents plans as DAGs, saves eligible successful workflows, and adapts them to new goals by generalizing and re-instantiating nodes (`src/agentic/adapt.py`, `src/agentic/dag.py`, `src/agentic/dag_store.py`).

The paper describes the pipeline as it appears in the pinned snapshot (commit `5ecbbdec`, 2026-11-04): the README, the `src/` tree, and the signatures of 24 flow-critical files.

## 2. Related Work

Aidon sits in a broad design space that the snapshot does not benchmark against, so the comparison here is descriptive rather than empirical.

- **Prompt-driven assistants.** A conversational assistant executes whatever the user asks, turn by turn. Aidon shares the conversational front end but adds a persistent run object: a `Plan`/`DAG` with steps, deliverables, and criteria, executed and verified as a unit.
- **Autonomous plan–act loops.** Agent loops that alternate reasoning and tool calls are common. Aidon's loop (`src/agentic/loop.py`, `GoalRunner`) is composed of explicit mixins — planning, plan execution, plan running, tool dispatch, run support, run finalization, capability interview — with bounded repair (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`) and bounded replanning (`MAX_REPLANS`), rather than an open-ended loop.
- **Tool use and self-extension.** Many agents consume a fixed tool list. Aidon's `PluginRegistry` (`src/capabilities/plugins.py`) drafts, sandbox-tests, scans, and adopts new tools and skills, with a candidate → validated → trusted lifecycle (`src/capabilities/skill_lifecycle.py`) and the rule that only trusted skills enter plan prompts.
- **Retrieval-augmented memory.** Aidon's memory (`src/memory/memory.py`, `src/memory/stores.py`) is hybrid: dense vectors from EmbeddingGemma 2, optional learned sparse retrieval (FastEmbed/SPLADE) with keyword vectors as fallback, reciprocal-rank fusion, and retention ranking with decay and pruning. Recall is split between episodic and knowledge collections (`recall_both`).
- **Human-in-the-loop control.** Approval is not a notification in Aidon; it is a gate. `ApprovalGate.ask` blocks with a timeout and a policy, and the README states the card fails closed on timeout. Approvals can also arrive as `approve`/`reject` replies on WhatsApp or Slack.
- **Workflow graphs.** Plans are DAGs with dependencies, deliverables, and acceptance criteria, executable topologically, in parallel (`DAGExecutor.execute_parallel`), and resumable from checkpoints (`DAGExecutor.resume`).

The snapshot contains no comparison to other agent systems and no head-to-head results, so none are claimed.

## 3. Method / Architecture

### 3.1 Runtime, configuration, and entry

`src/system/main.py` exposes `main(argv)`, which builds the CLI (`cli_parser.build_parser`), loads configuration (`Config.load(home)`, with `default_home`, `load_dotenv`, `ensure_home`, `_tool_posture`), and dispatches to the WebUI (`cli_webui.run_webui`, served at `http://127.0.0.1:8765/`), to conversational CLI chat, or to a goal run. `./setup.sh`, `./launch.sh`, `./launch.sh --cli`, and `./launch.sh goal "Plan a dinner for two"` are the documented entry points; `python -m src.system.main goal "..."` is equivalent.

`src/system/runtime.py` supplies the shared construction helpers used by both CLI and service startup: `_make_governor`, `_make_memory` (behind `_LazyMemory`), `_make_web_researcher`, `make_deep_researcher`, `_network_available`, `_run_workspace`, `_run_sandbox`, `_cli_gate`, `_scheduled_gate`, and `_startup_style`. `src/system/config.py` reads models, keys, and the Aidon home from the environment and `.env`; keys stay in local configuration outside the repository.

### 3.2 Model layer

`src/system/model_client.py` defines one interface, `ModelClient` (`chat`, `chat_stream`, `chat_response`), with `Message`, `ToolCall`, and `ChatResponse` (including `parse_native_tool_calls`, `parse_openai_tool_calls`, `estimate_tokens`, `image_message`, `image_file_message`). Implementations are `HttpModelClient` (OpenAI-style HTTP), `NativeModelClient` (Ollama's native chat API, with `think` and `num_ctx`), `MetaModelAPIClient`, and `FakeClient` (a fixed-reply stub, imported by `main.py`). `MetaModelAPIClient.client_for_config(config)` selects the client from configuration.

Roles are fixed by the README: Muse Spark Open (Baseten API) is the reasoning engine for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results; Muse Image 1.0 generates and edits images and diagrams as a tool, approval-gated and credit-aware; Muse Voice Transcribe does speech-to-text; SAM does segmentation for video editing; Llama 3.2 on local Ollama handles front-end chat; Clef 9B handles compact routing and ranking decisions, including intent routing and workflow selection. `src/system/model_router.py` and `src/agentic/clef_client.py`, `clef_router.py`, `clef_dag.py`, `clef_validate.py`, `clef_recovery.py` carry the routing and decision-model side, and `think_effort.py` plus the fast model tier keep lightweight phases cheap.

### 3.3 Step 1 — Intake and mode selection

The goal arrives as text (chat, WhatsApp, Slack, CLI), optionally with attachments (`uploads.py`, `whatsapp_vision.py`) and image paths (`GoalRunner.__init__` takes `image_paths`). `src/agentic/intake.py` and `intake_schema.py` normalize intake; `src/agentic/router.py` and `semantic_router.py` route intent, with `clef_router.py` for the decision model. The mode is then chosen: **Plan** (default), **Ask** (guided interview to a verified spec), or **Execute** (straight through). An attached spec sheet can supply requirements instead. `interface/mode_stops.py` and `interface/surfaces.py` govern where a run may stop on each surface.

### 3.4 Step 2 — Interview to a verified spec

`InterviewRunner` (`src/agentic/interview.py`) conducts the interview in chat: `start_from_message`, `ensure_template` (writing `SPEC_SHEET_TEMPLATE`), `_reply`, `_prefill` from a previous spec, `_record_exchange`, `_save_spec`, and `load_attached_spec`. `_goals_related` and `_content_words` decide whether a new goal continues a prior one. `Spec` (`src/agentic/spec.py`) carries `PLACEHOLDERS`, `verify()`, `spec_sheet()`/`spec_sheet_md()`, `parse_spec_sheet()`, and `_parse_budget()`; `InterviewResult` carries the outcome. `interface/interview_store.py` persists interview state, and `capability_interview.py` plus `capability_triage.py` handle capability-specific questioning and triage notes.

### 3.5 Step 3 — Research and recall

`Researcher` (`src/agentic/research.py`) fetches URLs and researches questions with an allowlist, grants, parallel tools, local access, and a cache, producing `Source` and `ResearchReport` objects. The README states the rule plainly: facts only if a source excerpt contains them. `deep_research.py`, `research_agents.py`, `research_cache.py`, and `research_allow.py` extend this; `_network_available` decides whether web access is possible at all.

In parallel, `Memory.recall_both` retrieves episodic and knowledge points for a query, and `PlanningMixin._memory_context` and `_memory_query_variants` build the memory context for planning. `planning.py` also adds `_failure_lessons_note(goal)` from `memory/failure_lessons.py`.

### 3.6 Step 4 — Planning as a DAG

`PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)` produces a `Plan` of `Step`s (`src/agentic/run_types.py`), with deliverables and acceptance criteria. `_research_and_replan` may revise the plan after research, bounded by `MAX_REPLANS`. `prompts.py` supplies the prompt templates, and `plan_guard.py` guards the plan.

The plan is a graph, not a list: `DAGNode` and `DAG` (`src/agentic/dag.py`) support `add`, `remove`, `modify`, `reorder`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `snapshot`, and `relativize`. `route_executor(node)` assigns an executor per node. `dag_from_experience` reconstructs a DAG from a stored experience; `adapt_dag`, `compose_dags`, and `combine_dags` handle adaptation and joining (`GoalRunner._propose_join_step`). `dag_executor.py` executes the graph with `execute`, `execute_parallel(max_workers)` (via `resolve_parallel_workers`), and `resume`, keyed by `_checkpoint_key` and `_dag_fingerprint` so a crashed run can pick up partial results.

### 3.7 Step 5 — Sandboxed execution

`Sandbox` (`src/capabilities/sandbox.py`) runs a command in an isolated workdir with `timeout_seconds`, `mem_mb`, `nproc`, `fsize_mb`, `cpu_seconds`, `backend`, `allow_network`, and `require_isolation`, returning a `SandboxResult` with `ok()`. `_apply_resource_limits` and `_bwrap_argv` implement Bubblewrap isolation; `isolated()` reports whether isolation is actually in force, and `_interpreter_exposes` handles interpreter exposure. The README names the backends: Modal Sandbox, Docker, subprocess, or a VM over SSH.

`ToolRegistry` (`src/capabilities/tools.py`) is described as "the only tools the loop executes directly": `call(name, args)`, `names()`, with `_confined(workdir, name)` path confinement and `_calc(expression)`. `ToolDispatchMixin` dispatches calls, normalizing shell arguments (`_normalize_shell_args`). Adopted plugins are callable through `PluginRegistry.call`, which supplies per-plugin context (`context_for`) and an approval callback.

### 3.8 Step 6 — Verification by code

`verify_plan(workdir, deliverables, criteria)` (`src/agentic/verify.py`) checks each criterion with `check_criterion`, reading real artifacts: `read_deliverable`, `_extract_pdf_text` (PDF literal strings), `_extract_office_text`, `_extract_binary_text`, `_ledger_total`, `_currency_cents`, `_currency_list`, plus `budget_currency_criteria`, `requested_shopping_item_criteria`, and `requested_exact_content_criteria`. `resolve_in_workdir` and `_relative_name` keep names inside the workdir. An optional model second opinion exists (`verifier_model.py`, `_model_verifier_wanted`, `_resolve_model_verifier_mode`) and is off by default; `critic.py` and `capabilities/cross_validate.py` provide additional review paths.

### 3.9 Step 7 — Repair of failed steps

`PlanRunMixin._execute_plan(goal, plan)` (`src/agentic/plan_run.py`) coordinates plan-wide validation, repair, and execution. Only failed steps are repaired, at most `MAX_ATTEMPTS` times (the README states three), with `MAX_PLAN_REPAIRS` bounding plan-level repairs. `capabilities/repair.py` performs repair, and `failure_context` plus `_failure_lessons_note` feed the reason for failure back into replanning.

### 3.10 Step 8 — Human approval

`ApprovalGate` (`src/interface/approval.py`) is constructed with a `decide` callable, `timeout_seconds`, and a `policy`, and exposes `ask(kind, title, body)` returning a `Decision`. The README states that every consequential action passes through human review before it goes live and that the card fails closed on timeout. `preapproval.py` and `preapproval_gate.py` handle pre-approval, `mode_stops.py` where runs may stop, and `messaging.py`/`slack_inbound.py`/`slack_inbox.py`/`slack_polling.py`/`whatsapp.py` let approvals be given by replying `approve` or `reject`. `run_control.py` and `scheduler_loop.py` manage run lifecycle and scheduled runs (`_scheduled_gate`).

### 3.11 Step 9 — Live execution, verification, rollback

Live execution runs only what was approved, verifies it, and rolls back on failure. `plan_is_reversible` (`run_types.py`) determines reversibility, `capabilities/file_versions.py` with `versioned_writes` supports versioned writes, and `RunFinalizationMixin` plus `run_finalization.py`, `delivery_summary.py`, `result_delivery.py`, and `report.py` finalize and deliver results. `SIDE_EFFECT_TOOL_WORDS` and `allowed_side_effect_tools` mark which tools count as consequential.

### 3.12 Step 10 — Learning

`DagStore` (`src/agentic/dag_store.py`) is a file-based DAG library: `list_dags`, `get`, `save`, `learn(goal, nodes)`, `delete`, with `_goal_slug`/`_safe_id` naming and `dag_similarity_threshold` for matching. `adapt.py` adapts a saved workflow instead of replaying it: `distinctive_words`, `_word_map`, `_replace_word`, `_replace_in_args`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, `adapt_experience`. `memory/experience.py` stores experiences and `dag_similarity_threshold`/`goal_shape_for` support matching.

Skills follow a lifecycle: `LifecycleStore` (`src/capabilities/skill_lifecycle.py`) records `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check(name, max_learns_per_day)`. `learn_cycle.py` runs an idle self-improvement cycle over the skill library (`run_learn_cycle`, `_consolidate`, `_signature`, `_keywords`). Plugin adoption is gated: `preflight_plugin`, `scan_plugin` (with `BLOCKING_TYPES`, `SECRET_RE`, `NAME_RE`, `MAX_PLUGIN_BYTES`), `adoption_gate`, `ask_plugin_approval`, `commit_plugin`, and `PluginRegistry.adopt`; `plugin_tree_hash` and `_existing_approved_plugin` tie approval to a specific tree. Adopted tools are usable immediately in the current run and in every later goal.

### 3.13 Cross-cutting concerns

**Budgets and governance.** `Governor` (`src/agentic/governor.py`) enforces file-based caps on `max_calls`, `max_tokens`, and `max_learns` per conversation, with `check` and `record`, failing closed. `budgets.py`, `recall_budget.py`, `acquisition_governor.py`, and `metrics.py` extend this.

**Memory.** `Memory` (`src/memory/memory.py`) records short-term, episodic, image, and knowledge points (`record_stm`, `record_episodic`, `record_image`, `remember`, `record_summary`), recalls (`recall`, `recall_both`, `forget_search`), prunes (`prune`, `retention.decay_score`, `should_prune`), and promotes episodic points to long-term memory (`promote_to_ltm`). `stores.py` provides `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore` behind `make_store`, with `_hybrid_search`, `_rrf`, `_cosine`, and `retention_rank`. `embedder.py` supplies `Embedder` and `HashEmbedder` with `keyword_sparse_vector`; `entity_graph.py`, `kb.py`, `docstore.py`, `library.py`, `extraction.py`, `redaction.py`, `retention.py`, `scoring.py`, and `conversations_db.py` support the surrounding record layer. Backend selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS, then Qdrant, then plain SQLite, with `AIDON_MEMORY_BACKEND` forcing a choice.

**Trace and instrumentation.** `trace.py`, `checkpoint.py`, `elapsed.py`, `counting.py`, `metrics.py`, `autonomy_metrics.py`, `benchmark.py`, and `eval.py` provide tracing, checkpoints, timing, counting, and measurement scaffolding.

**Surfaces.** `interface/webui*.py` serve the WebUI (auth, HTTP, pages, runs, settings, workflows, studios, labs, capabilities, data, messaging, style); `interface/v1.py` exposes a v1 API; `interface/mcp_server.py`, `mcp_client.py`, `mcp_http.py`, and `mcp_oauth.py` expose MCP; `triggers.py` and `scheduler_loop.py` handle triggers and scheduling; `repl.py` and `surfaces.py` handle interactive surfaces.

**Capabilities.** `src/capabilities/` holds execution and sandboxing, tools and plugins, search, voice and audio, GitHub and email, image generation, charts, document generation and export, Unity and VRM checks, Playwright MCP, SAM, video, webcam, live tools, remote hub, and security gates and probes (`security_gate.py`, `security_probe.py`, `security_rules/`). `src/social/` holds one-way publishing to Threads and Instagram plus YouTube search, metadata, transcripts, and upload.

## 4. Evaluation

The snapshot supports a capability-level evaluation, not a numerical one.

**What the snapshot shows Aidon can do.** It accepts a goal in natural language on four surfaces (WebUI, CLI, WhatsApp, Slack) plus a v1 API and MCP; it can run a guided interview that produces a code-verified `Spec`; it can research with sources and recall past episodes and knowledge; it can plan as a DAG with dependencies, deliverables, and acceptance criteria; it can execute in Modal, Docker, Bubblewrap, subprocess, or SSH backends with resource limits; it can verify deliverables by reading them (PDF text, office text, binary text, ledger totals, currency amounts); it can repair only failed steps within bounded attempts; it can gate live actions behind a fail-closed approval; it can roll back on failure; it can persist and adapt saved DAGs; and it can draft, sandbox-test, scan, and adopt new tools and skills under a candidate → validated → trusted lifecycle.

**What the snapshot does not show.** No benchmark numbers, accuracy figures, latency, or token counts appear in the README or in the signature snapshot. `benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, `counting.py`, and `elapsed.py` exist as modules, but their bodies are not in the snapshot, so no measurement can be reported from it. The README's own status badge is *experimental*, and the demo video is marked "coming soon" while a standalone intro deck exists at `demo/assets/index.html`. The whole codebase was written between October 26 and November 4, 2026, and the README states that not all planned agentic capabilities are implemented yet.

**Structural properties observable from the signatures.** The pipeline is bounded rather than open-ended: `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `MAX_REPLANS`, `max_questions` on the interview, `max_per_day` on the learn cycle, `max_learns_per_day` on the skill governor, and `max_calls`/`max_tokens`/`max_learns` on the Governor. Verification is evidence-based by construction: `verify_plan` takes a workdir, deliverables, and criteria, and reads artifacts rather than trusting a model's claim. Isolation is reported rather than assumed: `Sandbox.isolated()` and `require_isolation` make the isolation state explicit, and the module docstring says the sandbox will "say so loudly" when it cannot isolate.

## 5. Limitations

- **Incomplete implementation.** The README states Aidon is under active development and that not all planned agentic capabilities are implemented. `docs/ROADMAP.md` separates what is built from what is not built and not demoed.
- **Not built yet (post-hackathon).** Procedural 3D game-asset generation beyond cube, sphere, and cylinder primitives — an arbitrary crate, chair, or sword gets no usable mesh; a dedicated live toolset as a subsystem (individual live tools such as YouTube and webcam exist); a stronger Tier-2 sandbox backend behind the isolation seam, with Bubblewrap remaining the default until probes say otherwise; deterministic plan validation via a canonical plan format and a cross-file validator so plan, ledger, and deliverables must agree by code before approval; and a Biological Simulation Layer with a fruit-fly connectome, listed as an open research direction.
- **Bounded autonomy.** Consequential actions require human approval, and the approval card fails closed on timeout, so an unattended run cannot silently proceed past a gate. Repair is capped at the stated attempt limit, and only failed steps are repaired.
- **Capability gating.** Only trusted skills enter plan prompts, and plugins are adopted only after sandbox testing, scanning for unsafe patterns, and human approval — a deliberate throughput cost.
- **Model verifier off by default.** The optional model second opinion is not enabled unless requested, so verification rests on code checks.
- **No central service and per-integration setup.** Aidon has no Aidon-hosted service; the app and WebUI run on the owner's machine. Selecting Modal sends the configured sandbox workdir to Modal, and integrations such as Fish Audio, Gmail, or Slack send the data their feature requires. Tavily or SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, Three.js/three-vrm, FFmpeg, and Pillow each require their own local configuration or credentials.
- **No reported measurements.** As noted in Evaluation, the snapshot yields no numbers to evaluate against.

## 6. Conclusion

Aidon's contribution is a bounded, auditable goal-execution pipeline for a single natural-language goal: mode selection, optional interview to a verified spec, sourced research and hybrid recall, DAG planning with deliverables and acceptance criteria, sandboxed execution with resource limits, code-based verification of real artifacts, bounded repair of failed steps, a fail-closed human approval gate, live execution with rollback, and learning that persists DAGs and skills for reuse and adaptation. The design choices are consistent — evidence over assertion, approval over silent autonomy, adaptation over repetition, and local-first deployment over a hosted service. The system is experimental, built in ten days, and explicitly incomplete; the snapshot documents its architecture and capabilities, not its performance.

## References

1. **Aidon README** — `README.md`, commit `5ecbbdec` (2026-11-04). Project description, the four hackathon capabilities, model and supporting-stack listings, quickstart, layout, and the post-hackathon future section. Source for the seven-step flow, the "at most 3 attempts" repair bound, the fail-closed approval card, the trusted-skill rule, and the backend list.
2. **Aidon repository** — `OppaAI/Aidon`, Apache-2.0, status *experimental*, start date October 26, 2026. Includes `LICENSE`, `setup.sh`, `launch.sh`, `compose.yaml` (standard, development, desktop, and clean-home profiles), and `docker/` (Dockerfile, build ignore rules, opt-in desktop demo launcher).
3. **Aidon source tree** — `src/` grouped into `system/`, `memory/`, `agentic/`, `interface/`, `capabilities/`, and `social/`, with no top-level modules beyond `__init__.py`. Basis for the component inventory in §3.
4. **Aidon core structure snapshot (v1)** — signatures, imports, classes, and functions without bodies for 24 flow-critical files: `src/system/main.py`, `model_client.py`, `config.py`, `runtime.py`; `src/agentic/loop.py`, `interview.py`, `spec.py`, `research.py`, `planning.py`, `dag.py`, `adapt.py`, `dag_executor.py`, `plan_run.py`, `verify.py`, `dag_store.py`, `learn_cycle.py`, `governor.py`; `src/memory/memory.py`, `stores.py`; `src/capabilities/sandbox.py`, `tools.py`, `plugins.py`, `skill_lifecycle.py`; `src/interface/approval.py`.
5. **`docs/FEATURES.md`** — the four hackathon capabilities and Mermaid workflow diagrams.
6. **`docs/INSTALLATION.md`** — prerequisites, setup, and launch.
7. **`docs/CONFIGURATION.md`** — models, `.env`, and the Aidon home.
8. **`docs/USAGE.md`** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
9. **`docs/SECURITY.md`** — trust boundaries and safe operation.
10. **`docs/ARCHITECTURE.md`** — run order, components, storage, and security boundaries.
11. **`docs/ROADMAP.md`** — what is built, what is not built yet, and what is post-hackathon, not built, not demoed.
12. **`demo/assets/index.html`** — the standalone Aidon intro deck referenced by the README; the linked three-minute demo video is marked "coming soon".