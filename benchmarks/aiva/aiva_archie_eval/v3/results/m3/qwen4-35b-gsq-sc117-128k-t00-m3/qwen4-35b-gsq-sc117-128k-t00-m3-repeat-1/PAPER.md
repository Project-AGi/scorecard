# Aidon: A Human-Gated, Verifiable Goal-Execution Agent with Self-Extending Capabilities

## Abstract

Aidon is an experimental autonomous agent that accepts a single goal expressed in plain natural language and carries it through planning, sandboxed execution, code-based verification, human approval, and learning. The system is built for users who want complex tasks completed without writing prompts or hand-guiding each step: the agent is expected to work out the workflow itself while keeping time and token use low.

The pipeline begins at one of several surfaces — a WebUI, WhatsApp, Slack, or the command line — and selects a mode. Plan mode is the default; Ask mode runs a guided interview that converts chat answers into a verified specification; an attached spec sheet can supply requirements directly; Execute mode runs straight through. The agent then researches (web search, YouTube) and recalls from persistent memory, plans the goal as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, and executes it in a sandbox (Modal, Docker, subprocess, or a VM over SSH). Verification is done by code, with an optional model second opinion that is off by default; only failed steps are repaired, at most three attempts. Before any live action, a single decision card is presented to the human and fails closed on timeout. Approved work is executed, verified, and rolled back on failure. Finally, the DAG and any new skills are persisted so that similar future goals can be recalled and adapted rather than replanned.

Aidon's capability set can also grow: tools and skills are drafted, sandbox-tested, statically scanned, and adopted only on human approval, after which they are usable in the current run and later runs. This paper describes the architecture and the pipeline as documented in a pinned snapshot of the repository. The snapshot contains no benchmark numbers, accuracy figures, or latency measurements, and none are reported here.

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or how to guide an AI through the necessary steps. Aidon was created to address that gap: rather than asking the user to decompose the task, the agent is asked to figure out the workflow for completing the user's goal, while using as little time and tokens as possible. The user expresses a goal in natural language; the agent plans, builds the capabilities it needs, and validates its work.

The pinned snapshot (repository `OppaAI/Aidon`, commit `5ecbbdec`, dated 2026-11-04) describes four capabilities that the project was built to showcase for the Meta Global AI Developer Hackathon, with the entire codebase written between October 26 and November 4, 2026:

1. **Human natural language and interview as source input.** Goals are understood in plain language, and the agent can interview the user to fill in missing details. Plan mode is the default; Ask mode offers a guided interview that produces a verified spec before planning. The same conversation works in chat, on WhatsApp or Slack, or on the command line.
2. **Self-extending capabilities through tool and skill creation.** Tools and skills are drafted, sandbox-tested, scanned for unsafe patterns, and adopted only on human approval. A tool plugin is a directory with a manifest and module files; once adopted, its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
3. **A human in the loop for decisions.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most three attempts). The approval card fails closed on timeout, and approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.
4. **DAG generation of workflows after successful runs.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

This paper documents the system as it appears in the snapshot: the entry surfaces, the mode and spec layer, research and recall, DAG planning, sandboxed execution and verification, the approval gate, live execution, and the learning cycle. It also states plainly what the snapshot does not establish.

## 2. Related Work

The snapshot does not cite external literature, so this section is deliberately general and describes categories of approach rather than specific papers.

- **Prompt-driven assistants.** A user writes a prompt and the model answers. Aidon differs in that the user supplies a goal, not a procedure, and the agent is responsible for producing the procedure.
- **Autonomous agent loops.** Plan–act–observe loops let a model iterate over tools until a task is complete. Aidon's `src/agentic/loop.py` exposes a `GoalRunner` whose docstring names the loop as "plan, execute in sandbox, verify, approve, learn," and `run_react(client, messages, tools)` appears alongside it. The distinguishing feature in the snapshot is not the loop itself but the approval gate and code-based verification wrapped around it.
- **Tool-augmented agents.** Agents call a fixed tool set. Aidon separates *sandbox tools* — described in `src/capabilities/tools.py` as "the only tools the loop executes directly" — from *plugin tools* contributed by adopted plugins, and adds MCP surfaces (`src/interface/mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`, and `src/capabilities/playwright_mcp.py`).
- **Workflow and graph planners.** Representing a plan as a graph with dependencies is a common idea; the snapshot's contribution here is the combination of DAG planning with a persistent DAG library (`src/agentic/dag_store.py`), adaptation of saved workflows to new goals (`src/agentic/adapt.py`, `DAG.adapt_dag`, `DAG.compose_dags`, `DAG.combine_dags`), and a similarity threshold (`dag_similarity_threshold`) used to decide when recall applies.
- **Retrieval-augmented memory.** Aidon implements hybrid retrieval over dense and sparse signals with pluggable stores (in-memory, SQLite, SQLite+FAISS, Qdrant) and an embedding model loaded locally. The README states that research facts are admitted "only if a source excerpt contains them," which is a grounding constraint rather than a retrieval trick.
- **Sandboxed code execution.** Isolation is treated as a first-class concern: `src/capabilities/sandbox.py` carries resource limits, a bubblewrap argv builder, and a `require_isolation` flag, with `isolated()` reporting whether isolation is actually in effect.
- **Human-in-the-loop control.** Approval is modelled as a gate with a decision object, a timeout, and a policy (`src/interface/approval.py`), with pre-approval variants (`preapproval.py`, `preapproval_gate.py`) and mode stops (`mode_stops.py`) in the interface layer.

No other system is described here; the snapshot concerns Aidon alone.

## 3. Method and Architecture

### 3.1 Configuration, models, and runtime construction

Aidon is configured from the environment and a `.env` file under an Aidon home directory. `src/system/config.py` defines `Config` with `load(home)`, `workdir()`, `library_dir()`, `ingest_path()`, `ensure_home()`, plus `_env_int`, `_env_float`, `_tool_posture`, `default_home`, and `load_dotenv`. The quickstart is `./setup.sh`, filling in an endpoint, key, and model name in `$AIDON_HOME/.env`, then `./launch.sh` (WebUI at `http://127.0.0.1:8765/`), `./launch.sh --cli`, or `./launch.sh goal "Plan a dinner for two"`. The equivalent invocation is `python -m src.system.main goal "..."`.

`src/system/model_client.py` provides one interface with several implementations: `ModelClient` (`chat`, `chat_stream`, `chat_response`), `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, and `FakeClient` for testing. `ChatResponse` exposes `parse_native_tool_calls`, `parse_openai_tool_calls`, `estimate_tokens`, `image_message`, and `image_file_message`.

The README describes the model stack: **Muse Spark Open** (Baseten API) is the main agentic reasoning model, used for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results, with lightweight phases able to use a fast model tier. **Llama 3.2** served by local Ollama handles front-end conversational turns. **Clef 9B**, served by Modal, handles compact routing and ranking decisions including intent routing and workflow selection. **EmbeddingGemma 2** is loaded locally through Sentence Transformers and PyTorch for embeddings. **Muse Voice Transcribe** provides speech-to-text, **Fish Audio** text-to-speech, **Muse Image 1.0** image generation as a tool rather than as the agent, and **SAM** segmentation for video editing via the Meta Model API Responses API.

`src/system/runtime.py` supplies shared construction helpers used by both CLI and service startup: `_make_memory`, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_run_workspace`, `_run_sandbox`, `_network_available`, `_cli_gate`, `_scheduled_gate`, `_startup_style`, and a `_LazyMemory` wrapper. `src/system/main.py` wires `Config`, `build_parser`, `run_webui`, `GoalRunner`, `Sandbox`, `_goal_extra_tools`, and `format_run_stats` into `main(argv)`.

### 3.2 Step 1 — Intake and mode selection

A goal arrives through one of several surfaces present in `src/interface/`: the WebUI (`webui.py` and its `webui_http`, `webui_pages`, `webui_runs`, `webui_workflows`, `webui_settings`, `webui_studios`, `webui_labs`, `webui_data`, `webui_messaging`, `webui_capabilities`, `webui_auth` modules), messaging (`messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`, `reply_delivery.py`, `result_delivery.py`), the command line (`repl.py`, `src/system/cli_parser.py`, `cli_webui.py`, `cli_inspect.py`, `cli_media.py`), a v1 API (`v1.py`, `apikeys.py`), MCP (`mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`), and scheduled or triggered entry (`triggers.py`, `scheduler_loop.py`, `run_control.py`, `surfaces.py`).

The README states that mode is chosen at this point: **Plan mode is the default**; **Ask mode** runs a guided interview that turns chat answers into a verified spec; an **attached spec sheet** can provide the requirements directly; **Execute mode** runs straight through. `GoalRunner.__init__` accepts a `mode` argument along with `question_ask`, `resume_plan`, `resume_interview`, `spec`, `research_report`, and `live_actions`, consistent with these modes.

### 3.3 Step 2 — Interview to a verified specification

In Ask mode, `src/agentic/interview.py` provides `InterviewRunner` with `start_from_message(message, ask, approve, use_memory)`, `ensure_template()`, `load_attached_spec(sheet_text, approve)`, `_prefill(spec, previous)`, `_save_spec(spec)`, `_record_exchange(role, text, exchanges)`, and `_reply(messages)`, returning an `InterviewResult`. The interview is described in its own docstring as "an interview to a verified spec, in chat, not in cards."

The specification model lives in `src/agentic/spec.py`: a `Spec` dataclass with `to_dict`, `from_dict`, and `verify`, plus `spec_sheet`, `spec_sheet_md`, `parse_spec_sheet`, `_parse_budget`, `PLACEHOLDERS`, and `SPEC_SHEET_TEMPLATE`. Verification of the spec is a code operation, not a model assertion. `_goals_related(new_goal, prev_goal)` supports relating a new goal to a previous one.

### 3.4 Step 3 — Research and recall

`src/agentic/research.py` implements grounded research: `Source`, `ResearchReport`, `Researcher` with `fetch(url)` and `research(question, urls, claims)`, constructed with a timeout, an allowlist, grants, parallel tools, a local flag, and a cache, and a `_NoRedirect` handler. The README states that research covers web search and YouTube, and that facts are admitted "only if a source excerpt contains them." Web search providers are Tavily or SearXNG; YouTube access uses the YouTube Data API, with `src/social/youtube.py`, `youtube_transcript.py`, and `youtube_upload.py` in the tree. `src/agentic/deep_research.py`, `research_agents.py`, `research_allow.py`, and `research_cache.py` appear alongside.

Recall is served by `src/memory/memory.py`. `Memory` records short-term and episodic points (`record_stm`, `record_episodic`, `record_image`, `remember`), recalls (`recall`, `recall_both`, `forget_search`), prunes and promotes (`prune`, `promote_to_ltm`, `_mark_promoted`), and builds conversation context (`conversation_history`, `conversation_context`, `record_summary`). `src/memory/stores.py` defines `Point`, `Hit`, `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore`, and `make_store`, with hybrid ranking via `_cosine`, `_rrf`, `_hybrid_search`, and `retention_rank`. The README describes automatic backend selection that preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS, then falls back to Qdrant, then plain SQLite, with `AIDON_MEMORY_BACKEND` available to force a choice. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled.

`src/agentic/planning.py` connects the two: `PlanningMixin` exposes `_memory_query_variants(query)`, `_memory_context(query)`, `_failure_lessons_note(goal)`, `_plan(...)`, and `_research_and_replan(plan, goal, spec)`. `src/memory/` also contains `experience.py`, `failure_lessons.py`, `entity_graph.py`, `kb.py`, `redaction.py`, `retention.py`, `extraction.py`, `conversations.py`, `docstore.py`, `library.py`, `model_summary.py`, `scoring.py`, `ingest.py`, `recall_budget.py`, and `memory_extras.py`.

### 3.5 Step 4 — Planning as a DAG

`PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)` produces a plan. `src/agentic/run_types.py` defines `Plan`, `Step`, `RunReport`, `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `SIDE_EFFECT_TOOL_WORDS`, and helpers `_critic_wanted`, `_mentions_file`, `_model_verifier_wanted`, `_resolve_count`, `_resolve_model_verifier_mode`, `plan_is_reversible`, `format_duration`, `format_elapsed`, and `format_run_stats`. `MAX_REPLANS` is defined in `planning.py`.

The plan is a graph, not a list. `src/agentic/dag.py` defines `DAGNode` (`to_dict`, `from_dict`) and `DAG` with `snapshot`, `add`, `remove`, `modify`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags`, plus `route_executor(node)` and path relativization helpers. `src/agentic/dag_executor.py` provides `DAGExecutor` with checkpointing (`_checkpoint_key`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`, `_dag_fingerprint`, `_ensure_identity`), `execute`, `execute_parallel(max_workers)`, `resume`, `partial_results`, and `_is_transient`. `src/agentic/dag_store.py` provides a file-based `DagStore` with `list_dags`, `get`, `save`, `learn`, and `delete`, used by the WebUI DAG editor.

Routing and ranking decisions are handled by the decision model: `src/agentic/clef_client.py`, `clef_router.py`, `clef_dag.py`, `clef_validate.py`, `clef_recovery.py`, together with `router.py` and `semantic_router.py`. `capability_triage.py` and `capability_interview.py` support capability selection, and `plan_guard.py`, `plan_execution.py`, and `plan_run.py` coordinate plan-wide execution.

### 3.6 Step 5 — Sandboxed execution

`src/capabilities/sandbox.py` defines `Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)` with `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits()`, `_bwrap_argv(command, env)`, and `_interpreter_exposes()`, returning a `SandboxResult` with `ok()`. The README lists Modal Sandbox, Docker, subprocess, and a VM over SSH as execution targets, with Bubblewrap and Docker for local execution.

`src/capabilities/tools.py` defines `Tool`, `ToolResult`, and `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call(name, args)` and `names()`, described as "the only tools the loop executes directly." `ToolDispatchMixin` in `src/agentic/tool_dispatch.py` dispatches calls, with `_normalize_shell_args`. `PlanRunMixin._execute_plan(goal, plan)` in `src/agentic/plan_run.py` coordinates plan-wide validation, repair, and execution.

### 3.7 Step 6 — Verification and repair

Verification is code-based. `src/agentic/verify.py` provides `verify_plan(workdir, deliverables, criteria)`, `check_criterion`, `read_deliverable`, `resolve_in_workdir`, text extraction for PDF, Office, and binary deliverables, ledger and currency helpers (`_ledger_total`, `_currency_cents`, `_currency_list`), and criterion builders `budget_currency_criteria`, `requested_shopping_item_criteria`, and `requested_exact_content_criteria`. The README states that verification is by code, with an optional model second opinion that is off by default; `verifier_model.py`, `_model_verifier_wanted`, and `_resolve_model_verifier_mode` implement that option, and `critic.py` with `_critic_wanted` implements the critic path.

Repair is limited to failed steps, at most three attempts, per the README, with `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` as the corresponding constants and `src/capabilities/repair.py` present in the tree.

### 3.8 Step 7 — Human approval

`src/interface/approval.py` defines `Decision` and `ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)`. The README states that there is one decision card before any live action and that the card fails closed on timeout; approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. `GoalRunner.__init__` accepts `gate`, `allowed_side_effect_tools`, and `gate_context`, and `run_types.SIDE_EFFECT_TOOL_WORDS` identifies side-effecting tools. `preapproval.py` and `preapproval_gate.py` provide pre-approval variants, and `mode_stops.py` governs mode transitions.

### 3.9 Step 8 — Live execution, verification, and rollback

After approval, only the approved actions run. The README states that live execution is verified and rolled back on failure. `plan_is_reversible` in `run_types.py` supports reversibility assessment, and `src/agentic/file_versions.py` plus the `versioned_writes` flag on `ToolRegistry` support versioned writes. `GoalRunner.run(goal, spec, research_report, live_actions)` is the entry point that carries the run through these stages.

### 3.10 Step 9 — Learning and adaptation

`DagStore.learn(goal, nodes)` persists a workflow; `DAG.dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags` support reuse. `src/agentic/adapt.py` provides `distinctive_words`, `_word_map`, `_replace_word`, `_replace_in_args`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience`, using `dag_similarity_threshold` and `goal_shape_for` from `src/memory/experience.py`. `src/agentic/learn_cycle.py` provides an idle self-improvement cycle over the skill library with `_keywords`, `_signature`, `_consolidate`, and `run_learn_cycle(home, sandbox, governor_check, max_per_day)`.

`src/agentic/governor.py` implements file-based caps that fail closed: `Governor(home, max_calls, max_tokens, max_learns)` with `check` and `record`. `src/capabilities/skill_lifecycle.py` provides `LifecycleStore` with `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check`, implementing the candidate → validated → trusted lifecycle described in the README.

### 3.11 Tool and skill acquisition (parallel flow)

`src/capabilities/plugins.py` implements the acquisition path. `preflight_plugin(source_dir)` returns a `Preflight`; `scan_plugin` and the constants `BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `NAME_RE`, `SECRET_RE`, together with `Plugin`, `ScanFinding`, `_capability_policy`, `_existing_approved_plugin`, `adoption_gate`, `plugin_tree_hash`, `sandbox_module_paths`, and `plugin_is_adopted` in `plugin_scan.py` implement the static scan. `ask_plugin_approval(gate, approve, preflight, context)` presents the human decision, and `commit_plugin` / `_commit_plugin_locked` with `_toolbox_lock` commit the plugin. `PluginRegistry` provides `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `call`, `context_for`, and `adopt`. Supporting modules include `plugin_generation.py`, `plugin_acceptance.py`, `plugin_runtime.py`, `skill_library.py`, `skill_import.py`, `skill_test_backend.py`, `acquisition_governor.py`, `capability_hub.py`, `capability_registry.py`, `capability_lookup.py`, `tool_catalog.py`, `tool_discovery.py`, `mcp_discovery.py`, and `mcp_acquisition.py`.

### 3.12 Step 10 — Reporting and finalization

`src/agentic/run_finalization.py`, `delivery_summary.py`, `run_support.py`, `trace.py`, `metrics.py`, `autonomy_metrics.py`, `counting.py`, `elapsed.py`, `checkpoint.py`, and `resume.py` support finalization, tracing, and resumption; `format_run_stats` and `RunReport` format the outcome. `src/interface/report.py`, `result_delivery.py`, and `reply_delivery.py` deliver results to the originating surface.

### 3.13 Deployment and trust boundaries

The README states that Aidon has no central Aidon-hosted service: the app and WebUI run on the user's own computer or server, and local model, memory, and sandbox options keep their data on that machine. Selecting Modal sends the configured sandbox workdir to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers. Keys remain in local Aidon configuration, outside the repository. `src/capabilities/security_gate.py`, `security_probe.py`, and `security_rules/` appear in the tree, and `docs/SECURITY.md` is listed as covering trust boundaries and safe operation.

## 4. Evaluation

The snapshot supports a capability-level description only. It contains no benchmark numbers, no accuracy figures, and no latency or throughput measurements, and none are reported here.

**What the snapshot establishes.**

| Capability | Evidence in the snapshot |
|---|---|
| Natural-language goal intake on multiple surfaces | `src/interface/webui*.py`, `whatsapp.py`, `slack_*.py`, `repl.py`, `v1.py`, `mcp_*.py`, `triggers.py`; README describes chat, WhatsApp, Slack, and CLI |
| Interview to a verified spec | `InterviewRunner`, `Spec.verify`, `parse_spec_sheet`, `SPEC_SHEET_TEMPLATE` |
| Grounded research with sources | `Researcher.research`, `Source`, `ResearchReport`; README states facts require a source excerpt |
| Hybrid memory retrieval | `Memory.recall_both`, `SQLiteFaissStore`, `QdrantStore`, `_hybrid_search`, `_rrf` |
| DAG planning with dependencies and criteria | `DAG`, `DAGNode`, `validate_strict`, `topological_order`, `to_plan_steps` |
| Sandboxed execution with resource limits | `Sandbox` with `mem_mb`, `nproc`, `fsize_mb`, `cpu_seconds`, `require_isolation`, `_bwrap_argv` |
| Code-based verification | `verify_plan`, `check_criterion`, deliverable text extraction, criterion builders |
| Human approval, fail-closed | `ApprovalGate.ask`, `Decision`, timeout and policy arguments; README states fail-closed on timeout |
| Bounded repair | `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `MAX_REPLANS`; README states at most 3 attempts |
| Workflow persistence and adaptation | `DagStore.learn`, `adapt_experience`, `DAG.adapt_dag`, `dag_similarity_threshold` |
| Tool and skill acquisition with human approval | `preflight_plugin`, `scan_plugin`, `adoption_gate`, `ask_plugin_approval`, `PluginRegistry.adopt`, `LifecycleStore` |
| Budget governance | `Governor` with `max_calls`, `max_tokens`, `max_learns`, fail-closed `check` |
| Crash-resume execution | `DAGExecutor.resume`, checkpoint helpers, `src/agentic/resume.py`, `checkpoint.py` |

**What the snapshot does not establish.** The tree lists modules named `benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, and `counting.py` under `src/agentic/`, but the pinned snapshot supplies signatures only, with no bodies and no recorded outputs. No measured result can therefore be attributed to them. The README marks the project status as *experimental*, states that the implementation is still under development with components continuing to be tested, and notes that not all planned agentic capabilities are implemented. The demo video link is marked "coming soon" with a `TODO` placeholder for the video ID, and a standalone intro deck is referenced at `demo/assets/index.html`. The README also states that the model choice is configurable and that the described model assignments reflect the configured setup rather than a fixed requirement.

## 5. Limitations

The following limitations are grounded in the snapshot.

- **Incomplete implementation.** The README states Aidon was built during a ten-day hackathon and that not all planned agentic capabilities are implemented yet.
- **No quantitative evaluation.** No benchmark numbers, accuracy figures, or speed claims appear in the snapshot.
- **3D asset generation is primitive.** Cube, sphere, and cylinder primitives exist; a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam); a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet exist.
- **Sandbox backend is a spike.** A Tier-2 backend behind the isolation seam is planned, with bubblewrap remaining the default until probes say otherwise.
- **No deterministic plan validation.** A canonical plan format plus a cross-file validator, so that plan, ledger, and deliverables must agree by code before approval, is listed as future work.
- **Bounded autonomy by design.** Repair is capped at three attempts, replanning is capped by `MAX_REPLANS`, and the governor caps calls, tokens, and learns per conversation and fails closed. These are limits on throughput as much as safety properties.
- **Approval blocks progress on timeout.** The approval card fails closed, so an unanswered decision does not proceed to live execution.
- **Model verifier is off by default.** Code verification is the default path; the model second opinion must be enabled.
- **External dependencies.** Optional integrations (Tavily or SearXNG, YouTube Data API, Gmail API, Slack API, Fish Audio, Playwright MCP, Modal) require their own local configuration or credentials when used.
- **No hosted service.** Aidon has no central Aidon-hosted service, so operation, keys, and data retention are the owner's responsibility.
- **Snapshot scope.** This paper is based on a pinned snapshot of the README, the source tree, and signatures without bodies. Behavioural claims are limited to what those documents state.

## 6. Conclusion

Aidon is an experimental agent that takes a goal in plain language and carries it through a fixed pipeline: mode selection, optional interview to a verified specification, grounded research and hybrid recall, DAG planning with deliverables and acceptance criteria, sandboxed execution with resource limits, code-based verification with bounded repair of failed steps, a single fail-closed human approval before any live action, verified live execution with rollback, and persistence of the workflow and any new skills for later recall and adaptation. Its capability set can grow through tools and skills that are drafted, sandbox-tested, statically scanned, and adopted only on human approval. The contribution documented here is the pipeline and its governance — verification by code, human consent before consequential action, and workflow reuse — rather than a measured performance result, for which the snapshot provides none.

## 7. References

1. **Aidon README** — `README.md`, repository `OppaAI/Aidon`, commit `5ecbbdec`, dated 2026-11-04. Source for the project description, the four hackathon capabilities, the seven-step pipeline, the model and supporting stack, the layout description, the quickstart, and the post-hackathon future items.
2. **Aidon source tree** — the pinned listing of `src/` (excluding `vendor/` and `static/`), covering `src/system/`, `src/memory/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, `src/social/`, `docker/`, and `compose.yaml`.
3. **Aidon core structure snapshot (v1)** — signatures without bodies for 24 flow-critical files: `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
4. **`docs/FEATURES.md`** — the four hackathon capabilities and Mermaid workflow diagrams (listed in the README; not included in the snapshot).
5. **`docs/INSTALLATION.md`** — prerequisites, setup, and launch (listed in the README; not included in the snapshot).
6. **`docs/CONFIGURATION.md`** — models, `.env`, and the Aidon home (listed in the README; not included in the snapshot).
7. **`docs/USAGE.md`** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP (listed in the README; not included in the snapshot).
8. **`docs/SECURITY.md`** — trust boundaries and safe operation (listed in the README; not included in the snapshot).
9. **`docs/ARCHITECTURE.md`** — run order, components, storage, and security boundaries (listed in the README; not included in the snapshot).
10. **`docs/ROADMAP.md`** — what is built, what is not built yet, and what is post-hackathon, not built and not demoed (listed in the README; not included in the snapshot).
11. **`LICENSE`** — Apache-2.0, as indicated by the README badge.
12. **`demo/assets/index.html`** — the standalone Aidon intro deck referenced by the README.
13. **DeepWiki documentation link** — the README points readers to Aidon documentation on DeepWiki for `OppaAI/Aidon`.