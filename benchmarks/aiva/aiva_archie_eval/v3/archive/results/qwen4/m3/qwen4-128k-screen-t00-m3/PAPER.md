# Aidon: A Human-Approved, Sandbox-First Architecture for Verifiable Natural-Language Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent that accepts a goal in plain natural language and carries it through research, planning, sandboxed execution, code-based verification, human approval, and learning. The system is designed around a single premise: autonomy should never outrun its owner's consent, and no work should go live before it has been proven in isolation. A user states a goal in the WebUI, in chat, on WhatsApp or Slack, or on the command line. Aidon then selects a mode — Plan (default), Ask (a guided interview that produces a verified specification), or Execute — and, when needed, interviews the user to fill in missing details. It gathers evidence from web search and YouTube and recalls past episodes and knowledge through a hybrid dense/sparse memory store, admitting facts only when a source excerpt contains them. It constructs a plan as a directed acyclic graph whose nodes carry dependencies, deliverables, and acceptance criteria, executes it in a sandbox (Modal, Docker, bubblewrap, subprocess, or a VM over SSH), verifies deliverables by reading them with code, and repairs only failed steps under a bounded attempt budget. Consequential actions pass a single human decision card that fails closed on timeout. After a successful run, the DAG and any newly adopted tools or skills are persisted so that similar future goals can be recalled and adapted rather than re-planned. This paper describes the architecture and pipeline as observed in a pinned source snapshot, and states plainly what the snapshot does and does not allow one to claim.

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or how to guide a model through the intermediate steps a task requires. Aidon's stated response to that gap is to let the agent itself work out the workflow for completing a user's goal, while spending as little time and as few tokens as it can. The user supplies intent; the system supplies procedure.

Three problems make this hard, and Aidon takes a position on each.

The first is *specification*. A goal stated in natural language is usually under-determined. Aidon's answer is an interview: a conversational loop that asks for the missing details and writes them into a specification object that is verified before planning begins, rather than a form or a card. The same conversation is available in chat, on WhatsApp or Slack, or on the command line, so a user without programming experience can drive the agent by talking to it.

The second is *trust*. An agent that writes files, sends messages, or calls external services can do damage. Aidon's answer is a strict ordering: work happens in a sandbox first, verification is performed by code that reads the actual deliverable, only failed steps are repaired, and every consequential action passes a human approval gate that fails closed if no decision arrives.

The third is *repetition*. Planning the same kind of task from scratch each time wastes tokens and calls. Aidon's answer is to represent plans as DAGs, persist the ones that succeeded, and adapt them to new goals instead of replaying them blindly.

The contribution of this paper is a description of how these pieces fit together in one codebase, in execution order, together with an honest account of what the current snapshot supports. Aidon was written from scratch during a ten-day hackathon (October 26 – November 4, 2026) and is explicitly marked experimental.

## 2. Related Work

We keep this section general and deliberately avoid attributing Aidon to any specific external system, since the snapshot does not position it against named prior work.

Aidon belongs to the broad family of *tool-using language-model agents*: a model is given a goal, exposed to a set of tools, and iterated until the goal is satisfied or a budget is exhausted. The snapshot contains a minimal instance of this pattern in `run_react(client, messages, tools)` in `src/agentic/loop.py`, which is the plainest form of the loop and is not the main path.

A second family is *plan-then-execute*, in which a plan is produced up front and then carried out. Aidon sits here, but with two departures from the loose-list formulation: the plan is a DAG with explicit dependencies and per-step acceptance criteria, and repair is scoped to failed steps rather than restarting the whole plan.

A third family is *capability-acquiring agents*, which write their own tools. Aidon's version of this is heavily gated: a plugin is a directory with a manifest and module files, it is tested in the sandbox before adoption, it is scanned for unsafe patterns, and it is adopted only on human approval. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills are allowed into plan prompts.

A fourth family is *retrieval-augmented agents*, which ground generation in retrieved documents. Aidon's memory layer is hybrid (dense vectors plus sparse keyword or learned-sparse vectors, fused by reciprocal rank fusion) and its research layer is source-bound: a claim is admitted only if a fetched excerpt contains it.

What distinguishes Aidon, within this landscape, is not any single component but the *ordering and the gates*: sandbox before live, code verification before approval, human approval before side effects, and fail-closed defaults throughout.

## 3. Method: Architecture and Goal-Execution Pipeline

This section walks the pipeline in the order a goal travels through the system, from the user's message to a completed run.

### 3.1 Entry, configuration, and runtime construction

A run begins at `src/system/main.py:main(argv)`, which builds its argument surface from `cli_parser.build_parser` and dispatches either to the WebUI (`cli_webui.run_webui`) or to the command-line path. The command line is also reachable as `python -m src.system.main goal "..."` or `./launch.sh goal "..."`; the WebUI is served at `http://127.0.0.1:8765/`.

Configuration is loaded by `config.Config.load(home)` from the environment and a `.env` file (`load_dotenv`, `default_home`, `ensure_home`), with derived paths for the work directory, the capability library, and the ingest path, plus a tool-posture setting (`_tool_posture`). Keys stay in the local Aidon configuration, outside the repository.

`src/system/runtime.py` assembles the shared objects that both the CLI and the service need: `_make_memory` (wrapped in `_LazyMemory` so memory is constructed on first use), `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_run_workspace` and `_run_sandbox` for execution backends, `_network_available` to decide whether network access is present, and the approval gates `_cli_gate` and `_scheduled_gate`. `_startup_style` handles startup presentation.

### 3.2 Model access

All model traffic goes through one interface, `system/model_client.ModelClient`, exposing `chat`, `chat_stream`, and `chat_response(messages, sampling, tools)`. Three implementations sit behind it: `HttpModelClient` (an OpenAI-style HTTP endpoint, with `_payload`, `_content`, and `parse_openai_tool_calls`), `NativeModelClient` (a native chat API with `think` and `num_ctx` controls), and `MetaModelAPIClient`. `client_for_config(config)` selects among them. `FakeClient` provides a deterministic stub for testing. Message and response types (`Message`, `ToolCall`, `ChatResponse`) carry tool-call parsing, token estimation (`estimate_tokens`), and image-bearing messages (`image_message`, `image_file_message`).

In the configured deployment, Muse Spark Open (via the Baseten API) is the agentic reasoning engine — goal understanding, interviewing, plan and DAG construction, recall and adaptation of past workflows, repair of failed steps, and verification. Llama 3.2, served locally through Ollama, handles lightweight front-end conversational turns, which keeps the more expensive agentic calls focused on planning and tool work. Clef 9B, served on Modal, handles compact routing and ranking decisions including intent routing and workflow selection; the corresponding client is `agentic/clef_client.py`, with `clef_router.py`, `clef_dag.py`, `clef_validate.py`, `clef_recovery.py`, and `semantic_router.py` alongside a non-Clef `router.py`. Lightweight phases may use a fast model tier to control cost.

### 3.3 Mode selection

Aidon chooses a mode before doing anything else. **Plan mode** is the default. **Ask mode** runs a guided interview that turns chat answers into a verified specification before planning. An **attached spec sheet** can supply the requirements directly. **Execute mode** runs straight through. The mode is threaded through the runner as a parameter and interacts with `interface/mode_stops.py` and `interface/run_control.py`.

### 3.4 Interview and specification

`agentic/interview.InterviewRunner` conducts the interview in chat rather than in cards. `start_from_message(message, ask, approve, use_memory)` begins a session; `_reply(messages)` produces the next question; `_record_exchange` logs the dialogue; `_prefill(spec, previous)` carries forward what is already known; `_save_spec` persists the result. `ensure_template` writes a spec-sheet template, and `load_attached_spec(sheet_text, approve)` ingests a user-supplied sheet. `_goals_related(new_goal, prev_goal)` and `_content_words(text)` support the decision of whether a new message continues the current thread.

The specification itself is `agentic/spec.Spec`, a dataclass with `to_dict`/`from_dict`, a `verify()` method, and rendering through `spec_sheet` and `spec_sheet_md`. `parse_spec_sheet(text)` and `_parse_budget(text)` handle inbound sheets and budget lines, with `PLACEHOLDERS` and `SPEC_SHEET_TEMPLATE` defining the shape. `InterviewResult` carries the outcome. Interview state is held in `interface/interview_store.py`, and `agentic/capability_interview.py` supplies a `CapabilityInterviewMixin` to the runner.

### 3.5 Research and recall

Evidence gathering is source-bound. `agentic/research.Researcher` is constructed with a timeout, an allowlist, grants, parallel-tool and local-access flags, and a cache; `fetch(url)` retrieves a page and `research(question, urls, claims)` produces a `ResearchReport` of `Source`-backed items. A `_NoRedirect` handler controls redirect behaviour, and `memory.kb.strip_html` reduces fetched pages to text. The stated rule is that facts are admitted only if a source excerpt contains them — the module's own framing is "facts with sources, not model assertions." `deep_research.py`, `research_agents.py`, `research_allow.py`, and `research_cache.py` extend this path, and `runtime.make_deep_researcher` constructs it.

Recall runs over Aidon's own memory. `memory/memory.Memory` records short-term turns (`record_stm`), episodic content (`record_episodic`), images (`record_image`), and summaries (`record_summary`), and retrieves through `recall`, `recall_both(query, episode_limit, knowledge_limit)`, and `forget_search`. Promotion from episodic to long-term memory is explicit (`promote_to_ltm`, `_mark_promoted`), as are forgetting and pruning (`forget`, `prune`, with `retention.decay_score`, `should_prune`, and `is_grace_protected`).

Storage is pluggable. `memory/stores.make_store` selects among `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore`, all sharing a common interface (`upsert`, `get`, `delete`, `set_payload`, `delete_where`, `list_points`, `iter_points`, `list_filtered`, `search`). Selection is automatic: an existing or configured Qdrant store is preserved, otherwise SQLite+FAISS is preferred, falling back to Qdrant and then plain SQLite; `AIDON_MEMORY_BACKEND` forces a choice. Retrieval is hybrid — `_hybrid_search` combines cosine similarity over dense vectors with sparse keyword vectors (`keyword_sparse_vector`, `sparse_weights`), fused by reciprocal rank fusion (`_rrf`), with `retention_rank` applying retention weighting. Embeddings come from `memory/embedder.Embedder` (Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch), with `HashEmbedder` as a fallback. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled. Surrounding memory modules include `entity_graph`, `kb`, `experience`, `failure_lessons`, `extraction`, `ingest`, `docstore`, `library`, `redaction`, `scoring`, `recall_budget`, `context_policy`, and `conversations_db`.

### 3.6 Planning as a DAG

`agentic/planning.PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)` builds the plan, drawing on `_memory_query_variants` and `_memory_context` for recall, `_failure_lessons_note` for prior failure guidance, and a triage note from `capability_triage.py`. `_research_and_replan(plan, goal, spec)` allows research to trigger replanning, bounded by `MAX_REPLANS`; `_fallback_image_edit_plan` covers a specific image-editing case. `prompts.py` holds prompt construction, `think_effort.py` and `direction.py` shape reasoning effort, and `plan_guard.py` guards the plan.

The plan is a DAG. `agentic/dag.DAGNode` and `DAG` provide `validate` and `validate_strict`, `topological_order`, `compute_levels`, `to_plan_steps`, `snapshot`, and mutation operations (`add`, `remove`, `modify`, `reorder`), plus `relativize` for path handling. Nodes carry dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. `route_executor(node)` assigns an executor per node. `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags` connect the DAG to previously saved workflows, and `_propose_join_step` in the runner proposes a join when several DAGs are combined.

Plan-level types live in `agentic/run_types.py`: `Plan`, `Step`, `RunReport`, the bounds `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`, `SIDE_EFFECT_TOOL_WORDS`, and the resolvers `_resolve_count`, `_resolve_critic_mode`, `_resolve_model_verifier_mode`, together with predicates `_critic_wanted`, `_mentions_file`, `_model_verifier_wanted`, and `plan_is_reversible`.

### 3.7 Sandboxed execution

Execution happens in `capabilities/sandbox.Sandbox`, constructed with a work directory, timeout, and resource limits (`mem_mb`, `nproc`, `fsize_mb`, `cpu_seconds`), plus `backend`, `allow_network`, and `require_isolation`. `isolated()` reports whether real isolation is in force; `run(command, env, input_text)` executes and returns a `SandboxResult` with an `ok()` predicate. `_apply_resource_limits` and `_bwrap_argv` implement the bubblewrap path, and `_interpreter_exposes` inspects the interpreter environment. Backends include Modal Sandbox, Docker, bubblewrap, plain subprocess, and a VM over SSH.

Inside the sandbox, `capabilities/tools.ToolRegistry(workdir, sandbox, versioned_writes, network_available)` is the only tool surface the loop executes directly. It exposes `call(name, args)` and `names()`, with `Tool` and `ToolResult` types, `_confined` for path confinement, and `_calc` for arithmetic. `agentic/tool_dispatch.ToolDispatchMixin` and `_normalize_shell_args` route calls, and `plan_execution.PlanExecutionMixin` drives plan-wide execution.

When the plan is a DAG, `agentic/dag_executor.DAGExecutor` runs it. It maintains crash-resume checkpoints keyed per node (`_checkpoint_key`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`), fingerprints the DAG (`_dag_fingerprint`, `_ensure_identity`) so checkpoints cannot be silently reused against a different graph, and offers `execute`, `execute_parallel(max_workers)` (with `resolve_parallel_workers`), `resume`, and `partial_results`. `_is_transient` distinguishes transient failures from real ones.

### 3.8 Verification by code

Verification reads the artifacts. `agentic/verify.verify_plan(workdir, deliverables, criteria)` checks each deliverable against its criteria using `check_criterion`, with `read_deliverable` and text extractors for PDF (`_extract_pdf_text`, `_pdf_literal_strings`), office documents (`_extract_office_text`), and binary content (`_extract_binary_text`). Path handling goes through `resolve_in_workdir` and `_relative_name`. Domain-specific checkers include `budget_currency_criteria` (with `_ledger_total`, `_currency_cents`, `_currency_list`), `requested_shopping_item_criteria`, and `requested_exact_content_criteria`. The framing is evidence, not assertion.

An optional model second opinion exists but is off by default (`verifier_model.py`, `_model_verifier_wanted`). Supporting modules include `validator.py`, `critic.py`, `cross_validate.py`, `artifact_inventory.py`, `counting.py`, `file_versions.py`, and `checkpoint.py`.

### 3.9 Repair of failed steps

Only failed steps are repaired, and only up to a bound: `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` in `run_types.py`, with `MAX_REPLANS` in `planning.py`. `capabilities/repair.py` performs repair, `clef_recovery.py` supports recovery routing, and `_failure_lessons_note` feeds prior failure lessons back into planning. `plan_run.PlanRunMixin._execute_plan(goal, plan)` coordinates validation, repair, and execution across the plan.

### 3.10 Human approval

`interface/approval.ApprovalGate(decide, timeout_seconds, policy)` presents a single decision card via `ask(kind, title, body)` and returns a `Decision`. The gate is fail-closed on timeout: no decision means no action. `_cli_gate` and `_scheduled_gate` in `runtime.py` construct gates for interactive and scheduled runs respectively. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack, through `interface/whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, and `slack_polling.py`. `preapproval.py` and `preapproval_gate.py` handle pre-approval, and `run_control.py` governs run lifecycle.

### 3.11 Live execution

Only what was approved goes live. `GoalRunner.run(goal, spec, research_report, live_actions)` takes the approved live actions explicitly, and `SIDE_EFFECT_TOOL_WORDS` in `run_types.py` marks tools with side effects. Live-side capability modules include `capabilities/live.py`, `outbox.py`, `email.py`, `gmail.py`, `github_tools.py`, `computer_use.py`, `webcam.py`, and `x11_driver.py`, alongside one-way social publishing in `social/social.py` (Threads and Instagram) and `social/youtube_upload.py`. `plan_is_reversible` informs whether a plan can be rolled back, and the README states that live execution verifies and rolls back on failure.

### 3.12 Learning and capability growth

After a successful run, the DAG is persisted. `agentic/dag_store.DagStore` provides `save`, `learn`, `list_dags`, `get`, and `delete`, with `_goal_slug`, `_goal_words`, and `_safe_id` for identification, and consults `memory.experience.dag_similarity_threshold` when matching a new goal to a stored workflow.

Adaptation is not blind replay. `agentic/adapt.py` offers `distinctive_words`, `_word_map`, `_replace_word`, `_replace_in_args`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience`, using `goal_shape_for` and `dag_similarity_threshold` from `memory/experience.py`. `DAG.adapt_dag` and `DAG._assumption_holds` decide whether a stored assumption still holds for the new goal.

New capabilities are acquired under gates. `capabilities/plugins.PluginRegistry` loads adopted plugins (`load_all`, `_load_all_locked`), exposes `tool_names`, `tool_owner`, `skill_texts`, and `_trusted_skill_stems`, and dispatches through `call(name, args, ctx, context_factory, sandbox, attachments, approval_callback, execution_backend)` with `context_for` supplying per-plugin context. Adoption runs through `preflight_plugin(source_dir)` → `ask_plugin_approval(gate, approve, preflight, context)` → `commit_plugin(...)`, with `plugin_scan.scan_plugin` producing `ScanFinding`s against `BLOCKING_TYPES`, `NAME_RE`, `SECRET_RE`, and `MAX_PLUGIN_BYTES`, and `adoption_gate` plus `plugin_tree_hash` binding approval to a specific tree. A plugin's tools become usable immediately in the current run and in every later goal.

Skills follow a lifecycle recorded in `capabilities/skill_lifecycle.LifecycleStore` (`state`, `record_success`, `record_failure`, `record_learn`, `governor_check`): candidate → validated → trusted, with only trusted skills entering plan prompts. Supporting modules include `plugin_generation.py`, `plugin_runtime.py`, `plugin_acceptance.py`, `skill_import.py`, `skill_library.py`, `skill_test_backend.py`, `acquisition_governor.py`, `mcp_discovery.py`, and `mcp_acquisition.py`.

An idle self-improvement pass exists in `agentic/learn_cycle.run_learn_cycle(home, sandbox, governor_check, max_per_day)`, which consolidates the skill library (`_consolidate`, `_signature`, `_keywords`) under a daily cap.

### 3.13 Budgets, tracing, and finalization

Cost and activity are bounded by `agentic/governor.Governor(home, max_calls, max_tokens, max_learns)`, which keeps per-conversation state on disk (`_path`, `_load`) and exposes `check` and `record`; the design is described as file-based and fail-closed. `budgets.py`, `recall_budget.py`, and `context_policy.py` bound recall and context. `trace.py`, `metrics.py`, `autonomy_metrics.py`, `counting.py`, and `elapsed.ElapsedTimer` record what happened. `run_finalization.RunFinalizationMixin`, `delivery_summary.py`, `report.py`, and `result_delivery.py` produce the outcome, and `resume.py` plus `checkpoint.py` support resuming. `format_run_stats`, `format_duration`, and `format_elapsed` render the summary.

### 3.14 Surfaces

The same goal loop is reachable from several surfaces: the WebUI (`interface/webui*.py`, including runs, workflows, studios, labs, settings, and auth), messaging (`messaging.py`, WhatsApp, Slack), a v1 HTTP API (`v1.py`), an MCP server and client (`mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`), triggers and a scheduler (`triggers.py`, `scheduler_loop.py`, `practice.py`, `practice_schedule.py`), and the REPL (`repl.py`). `surfaces.py` and `phrasing.py` abstract over them.

## 4. Evaluation

We report only what the pinned snapshot supports. **The snapshot contains no benchmark numbers, no accuracy figures, and no speed or cost measurements, and none are reported here.** The README marks the project experimental, states that it was built during a ten-day hackathon, and notes that components continue to be tested as features are added; the demo video is listed as "coming soon."

What can be stated is a capability inventory and a set of structural properties that are directly visible in the code.

**Capabilities present in the snapshot.** Natural-language goal intake over four surfaces (WebUI, chat, WhatsApp/Slack, CLI); a guided interview producing a verified specification; source-bound research with web search (Tavily or SearXNG) and YouTube; hybrid dense/sparse recall over episodic and knowledge memory with three selectable backends; DAG planning with dependencies, deliverables, and acceptance criteria; sandboxed execution across Modal, Docker, bubblewrap, subprocess, and SSH; code-based verification with PDF, office, and binary text extraction plus budget, shopping-item, and exact-content checkers; bounded repair of failed steps; a fail-closed human approval gate; live execution of approved actions only; DAG persistence and adaptation; and gated tool and skill acquisition. Capability modules for search, voice, audio, image generation, charts, documents, office files, e-books, export, Unity, SAM segmentation, video, Playwright MCP, RSS, uploads, GitHub, email, webcam, and computer use appear in `src/capabilities/`.

**Structural properties observable from signatures.** Isolation is explicit and queryable (`Sandbox.isolated()`, `require_isolation`); resource limits are parameters rather than assumptions; the approval gate takes a timeout and a policy and is documented as fail-closed; the governor is file-based and fail-closed; DAG checkpoints are fingerprinted to the graph they belong to; plugin adoption is bound to a tree hash and gated on scan findings plus human approval; and memory backend selection has a defined fallback order.

**Test scaffolding.** `model_client.FakeClient` provides a deterministic model stub, and the tree contains `agentic/benchmark.py`, `agentic/eval.py`, `agentic/metrics.py`, `agentic/autonomy_metrics.py`, `agentic/counting.py`, `agentic/trace.py`, `capabilities/security_probe.py`, and `agentic/vrm_check.py`. The snapshot supplies signatures only, without bodies, so we cannot describe what these modules measure or report any result they produce.

**Deployment posture.** There is no central Aidon-hosted service; the app and WebUI run on the user's own machine or server, and local model, memory, and sandbox options keep their data there. Selecting Modal sends the configured sandbox workdir to Modal for remote execution, and integrations such as Fish Audio, Gmail, or Slack send the data their feature requires to those providers. Keys remain in local configuration outside the repository.

## 5. Limitations

The limitations below are grounded in the snapshot itself.

**Incomplete implementation.** The README states that not all planned agentic capabilities are implemented, and the roadmap document is described as separating what is built from what is not built, not demoed, and post-hackathon.

**No deterministic plan validation yet.** The snapshot lists as future work a canonical plan format plus a cross-file validator so that plan, ledger, and deliverables must agree by code before approval. Today, `DAG.validate` and `validate_strict` exist, but the cross-artifact agreement check is not built.

**Limited procedural 3D generation.** Cube, sphere, and cylinder primitives exist; a request for an arbitrary crate, chair, or sword does not yet yield a usable mesh.

**No dedicated live toolset.** Individual live tools exist (YouTube, webcam), but a dedicated live toolset as a subsystem distinct from sandbox tools does not.

**Sandbox backend strength is provisional.** A stronger Tier-2 backend is described as a spike behind the isolation seam, with bubblewrap remaining the default until probes indicate otherwise. This implies the current default is not yet settled by measurement.

**Verification is criterion-based.** `verify_plan` checks declared deliverables against declared criteria using text extraction and domain-specific checkers. It verifies what was asked for in the terms the plan recorded; it does not establish that the deliverable is good in any broader sense.

**Model verification is optional and off by default.** A model second opinion exists but is not enabled in the default configuration, so the default verification path is code-only.

**Bounded, not unbounded, autonomy.** Repair is capped at `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`, and replanning at `MAX_REPLANS`. A goal that cannot be satisfied within these bounds will not be satisfied.

**Human dependency.** The approval gate fails closed. If no decision arrives, the action does not happen. This is a deliberate safety property, but it means unattended completion of consequential actions is not available by design.

**Integration dependencies.** Web search, YouTube, Gmail, Slack, Fish Audio, Playwright MCP, and the 3D avatar viewer each require their own local configuration or credentials, and are optional.

**No published measurements.** As stated in the evaluation section, the snapshot provides no benchmark, accuracy, latency, or cost figures.

## 6. Conclusion

Aidon is a single codebase that takes a goal in plain language and carries it through interview, research, DAG planning, sandboxed execution, code-based verification, human approval, live execution, and learning. Its distinguishing choice is not any one component but the ordering of its stages and the gates between them: nothing goes live before it has been proven in isolation, nothing is verified by assertion alone, and nothing consequential happens without a human decision that fails closed when it does not arrive. Plans are stored as DAGs and adapted rather than replayed, and new tools and skills are acquired only after sandbox testing, scanning, and approval. The system is experimental, was built in ten days, and has published measurements for none of its claims; what the snapshot does support is a coherent, gated architecture for goal execution in which autonomy is bounded by the consent of its owner.

## References

1. **Aidon repository.** OppaAI/Aidon, commit `5ecbbdec`, pinned snapshot dated 2026-11-04. Apache-2.0 licensed; status experimental; start date October 26, 2026. Source of all structural claims in this paper.

2. **Aidon README.** Project overview, the four showcased capabilities (natural-language and interview input; self-generated tools and skills; human-in-the-loop approval; DAG generation and reuse), the seven-step execution summary, quickstart, model and supporting-stack listings, `src/` layout, and the post-hackathon future-work list.

3. **Aidon source tree (`src/`).** Grouped layout: `src/system/` (config, model client, entry point), `src/memory/` (stores, embeddings, records, entity graph, KB, experience, redaction), `src/agentic/` (goal loop, DAG, adapt, interview, validation, budgets, trace, research), `src/interface/` (WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), `src/capabilities/` (sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video), and `src/social/` (one-way publishing, YouTube). Plus `docker/` and `compose.yaml`.

4. **Aidon core structure snapshot (v1).** Signatures without bodies for 24 flow-critical files: `src/system/main.py`, `model_client.py`, `config.py`, `runtime.py`; `src/agentic/loop.py`, `interview.py`, `spec.py`, `research.py`, `planning.py`, `dag.py`, `adapt.py`, `dag_executor.py`, `plan_run.py`, `verify.py`, `dag_store.py`, `learn_cycle.py`, `governor.py`; `src/memory/memory.py`, `stores.py`; `src/capabilities/sandbox.py`, `tools.py`, `plugins.py`, `skill_lifecycle.py`; `src/interface/approval.py`.

5. **Aidon documentation set (referenced by the README, not included in the snapshot).** `docs/FEATURES.md` (capabilities and workflow diagrams), `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md` (trust boundaries and safe operation), `docs/ARCHITECTURE.md` (run order, components, storage, security boundaries), and `docs/ROADMAP.md` (built, not built, post-hackathon).

6. **Aidon demo assets.** Standalone intro deck at `demo/assets/index.html`; a three-minute video demo is listed as forthcoming and was not available at snapshot time.

7. **External services and models named by the snapshot (descriptive only).** Muse Spark Open (agentic reasoning, Baseten API), Muse Image 1.0 (optional image generation and editing), Muse Voice Transcribe (speech-to-text), SAM (segmentation), Llama 3.2 via local Ollama (front-end chat), Clef 9B on Modal (routing and ranking), EmbeddingGemma 2 (embeddings), Fish Audio (text-to-speech), Modal (sandbox and inference hosting), Docker and bubblewrap (local isolation), Qdrant and FAISS (vector storage), Tavily or SearXNG (web search), and the YouTube Data, Gmail, and Slack APIs. These are named as configured dependencies; this paper makes no claim about their internal behaviour.