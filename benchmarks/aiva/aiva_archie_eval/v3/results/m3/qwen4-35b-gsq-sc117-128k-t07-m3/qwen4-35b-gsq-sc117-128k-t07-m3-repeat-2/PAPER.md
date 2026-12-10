# Aidon: A Human-Approved, Verifiable Goal-Execution Agent with Adaptive DAG Workflows

## Abstract

Aidon is an experimental autonomous agent that accepts a goal expressed in plain language and carries it to completion through a fixed pipeline: mode selection, research and recall, planning, sandboxed execution, code-based verification, human approval, live execution, and learning. Goals may arrive through a local WebUI, a command-line interface, WhatsApp, or Slack. Plan mode is the default; Ask mode runs a guided interview that produces a verified specification, and an attached spec sheet can supply requirements directly. Plans are represented as directed acyclic graphs whose nodes carry dependencies, deliverables, and acceptance criteria, so execution order follows dependencies and each step has a checkable definition of done. Work runs first in an isolated sandbox (Modal, Docker, subprocess, bubblewrap, or an SSH-targeted VM) with resource limits, is verified by code that reads the produced artifacts, and only failed steps are repaired, within bounded attempt and replan counts. Every consequential action passes a single approval card that fails closed on timeout. Successful workflows are persisted as DAGs and skills so that later, similar goals can recall and adapt them. This paper describes the architecture and pipeline as documented in a pinned snapshot of the repository (commit `5ecbbdec`), states what the snapshot supports, and states plainly where the snapshot provides no evidence. No benchmark numbers are reported, because the snapshot contains none.

## 1. Introduction

A large class of would-be users of AI systems can describe an outcome they want but cannot reliably decompose it into prompts, tool calls, and verification steps. Aidon's stated premise, taken directly from its README, is that the agent should work out the workflow itself while using as little time and as few tokens as possible, so that a person without programming or AI experience can drive an autonomous agent by talking to it.

The README frames four capabilities as the project's contribution:

1. **Natural language and interview as source input.** Goals are understood in plain language, and a guided interview can fill in missing details. Plan mode is the default; Ask mode produces a verified spec before planning; an attached spec sheet can provide requirements; Execute mode runs straight through. The same conversation works in chat, on WhatsApp or Slack, or on the command line.
2. **Self-grown capabilities.** Tools and skills can be drafted, sandbox-tested, scanned for unsafe patterns, and adopted only on human approval. A tool plugin is a directory with a manifest and module files; adopted tools become usable in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
3. **A human in the loop for decisions.** Every consequential action passes human review before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts). The approval card fails closed on timeout; approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.
4. **DAG generation of workflows after successful runs.** Plans are DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work.

This paper documents those four capabilities and the pipeline that connects them, using only the pinned snapshot: the README, the `src/` layout, and the signatures (imports, classes, functions — no bodies) of 24 flow-critical files. Where the snapshot is silent, the paper says so rather than filling the gap.

## 2. Related Work

The snapshot does not cite external literature, so this section stays general and describes Aidon relative to broad categories of agent design rather than to specific papers.

- **Prompt-driven assistants.** A user writes the decomposition; the system executes it. Aidon inverts this: the user states a goal, and the agent produces the decomposition (a DAG) itself.
- **ReAct-style tool loops.** The snapshot contains `run_react(client, messages, tools)` in `src/agentic/loop.py`, indicating a tool-calling loop as one primitive. Aidon wraps that primitive with explicit planning, verification, approval, and persistence stages rather than treating the loop as the whole system.
- **Retrieval-augmented agents.** Aidon's memory layer is a hybrid retrieval stack (dense vectors plus sparse/keyword signals, fused by reciprocal rank fusion) over episodic and knowledge collections, with retention decay and redaction. Its research layer is explicitly source-bound: the README states that facts are returned "only if a source excerpt contains them."
- **Workflow-reuse agents.** Rather than replaying a saved workflow, Aidon's `adapt.py` generalizes saved nodes, instantiates them against a new goal, and adapts tools and skills; `dag.py` offers `adapt_dag`, `compose_dags`, and `combine_dags`.
- **Autonomy with consent.** Many agent frameworks treat approval as optional. Aidon treats a single approval card as a mandatory gate before live action, failing closed on timeout.

No comparison against other systems is made here, because the snapshot provides no such comparison.

## 3. Method / Architecture

### 3.1 Configuration, runtime construction, and entry points

`src/system/config.py` defines a `Config` dataclass loaded from the environment and a `.env` file (`load_dotenv`, `default_home`, `ensure_home`, `workdir`, `library_dir`, `ingest_path`, `_tool_posture`). `src/system/main.py` exposes `main(argv)`, which builds a CLI parser (`cli_parser.build_parser`), can start the WebUI (`cli_webui.run_webui`), and otherwise constructs a `GoalRunner` from `agentic.loop`. The README documents `./setup.sh`, `./launch.sh` (WebUI at `http://127.0.0.1:8765/`), `./launch.sh --cli`, `./launch.sh goal "..."`, and `python -m src.system.main goal "..."`.

`src/system/runtime.py` supplies the shared construction helpers used by both CLI and service startup: `_make_memory` and `_LazyMemory` (lazy memory construction), `_make_governor`, `_run_sandbox` and `_run_workspace`, `_make_web_researcher` and `make_deep_researcher`, `_network_available`, `_cli_gate` and `_scheduled_gate`, and `_startup_style`.

`src/system/model_client.py` defines one model interface with several backends: `ModelClient` (`chat`, `chat_stream`, `chat_response`), `HttpModelClient` (OpenAI-style payloads, native and OpenAI tool-call parsing, token estimation, image message helpers), `NativeModelClient` (a native chat API with `think` and `num_ctx`), `MetaModelAPIClient` with `client_for_config(config)`, and `FakeClient`, a canned-reply client. Per the README, Muse Spark Open (Baseten API) is the main agentic model, Llama 3.2 served by local Ollama handles lightweight conversational turns, and Clef 9B handles compact routing and ranking decisions including intent routing and workflow selection; the tree contains `model_router.py` and `clef_client.py`, consistent with a fast tier for lightweight phases.

### 3.2 Step 1 — Mode selection

The README states that Aidon chooses a mode. Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec. An attached spec sheet can provide the requirements, or the run can go straight through in Execute mode. The `GoalRunner` constructor carries a `mode` parameter alongside `question_ask`, `resume_plan`, and `resume_interview`, and `src/interface/mode_stops.py` exists in the tree.

### 3.3 Step 2 — Interview to a verified spec

`src/agentic/interview.py` implements `InterviewRunner` (`start_from_message`, `ensure_template`, `load_attached_spec`, `_prefill`, `_save_spec`, `_record_exchange`) returning an `InterviewResult`. `src/agentic/spec.py` defines the `Spec` model with `verify()`, `spec_sheet()`, `spec_sheet_md()`, `parse_spec_sheet()`, `_parse_budget()`, `PLACEHOLDERS`, and `SPEC_SHEET_TEMPLATE`. The interview is conducted in chat rather than in cards, per the module docstring. `src/interface/interview_store.py` persists interview state.

### 3.4 Step 3 — Research and recall

`src/agentic/research.py` defines `Source`, `ResearchReport`, and `Researcher` (`fetch`, `research(question, urls, claims)`) with a timeout, an allowlist, grants, parallel tools, an `allow_local` flag, and a cache; `_NoRedirect` controls redirect handling. `src/agentic/planning.py` exposes `_memory_context`, `_memory_query_variants`, and `_failure_lessons_note`, which supply recalled context to planning.

`src/memory/memory.py` implements `Memory` over collections with `record`, `record_image`, `record_stm`, `record_episodic`, `remember`, `recall`, `recall_both`, `forget_search`, `forget`, `prune`, `promote_to_ltm`, `conversation_history`, `conversation_context`, and `record_summary`. `src/memory/stores.py` provides `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore` behind `make_store`, with hybrid ranking (`_hybrid_search`, `_rrf`, `_cosine`, `retention_rank`). Per the README, EmbeddingGemma 2 produces dense vectors locally via Sentence Transformers and PyTorch; backend selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS, then falls back to Qdrant, then plain SQLite, and `AIDON_MEMORY_BACKEND` forces a choice. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled. `src/memory/retention.py` (`decay_score`, `should_prune`, `is_grace_protected`) governs pruning, and `src/memory/redaction.py` handles redaction.

### 3.5 Step 4 — Planning as a DAG

`src/agentic/planning.py` defines `PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)` together with `_research_and_replan` and `_fallback_image_edit_plan`, bounded by `MAX_REPLANS`. `src/agentic/run_types.py` defines `Plan`, `Step`, `RunReport`, `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `SIDE_EFFECT_TOOL_WORDS`, and helpers `_critic_wanted`, `_mentions_file`, `_model_verifier_wanted`, `_resolve_count`, `_resolve_critic_mode`, `_resolve_model_verifier_mode`, `plan_is_reversible`, and formatting helpers.

`src/agentic/dag.py` defines `DAGNode` and `DAG` with `snapshot`, `add`, `remove`, `modify`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `route_executor`, `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags`. `src/agentic/dag_executor.py` defines `DAGExecutor` with crash-resume checkpoints (`_checkpoint_key`, `_dag_fingerprint`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`), `execute`, `execute_parallel`, `resume`, and `partial_results`. `src/agentic/plan_run.py` defines `PlanRunMixin._execute_plan(goal, plan)`, the plan-wide validation, repair, and execution coordinator.

### 3.6 Step 5 — Sandboxed execution

`src/capabilities/sandbox.py` defines `Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)` with `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits`, `_bwrap_argv`, and `_interpreter_exposes`, returning a `SandboxResult` with `ok()`. The README names Modal Sandbox, Docker, subprocess, and a VM over SSH as execution targets, and Bubblewrap as the local isolation default.

`src/capabilities/tools.py` defines `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call` and `names`, plus `Tool`, `ToolResult`, `_confined`, and `_calc`; its docstring states these are "the only tools the loop executes directly." `src/agentic/tool_dispatch.py` provides `ToolDispatchMixin` and `_normalize_shell_args`.

### 3.7 Step 6 — Verification by code

`src/agentic/verify.py` implements `verify_plan(workdir, deliverables, criteria)` and `check_criterion`, with artifact readers (`read_deliverable`, `resolve_in_workdir`, `_extract_pdf_text`, `_extract_office_text`, `_extract_binary_text`, `_pdf_literal_strings`) and goal-derived criteria builders (`budget_currency_criteria`, `requested_shopping_item_criteria`, `requested_exact_content_criteria`, `_ledger_total`, `_currency_cents`, `_currency_list`). An optional model second opinion exists (`verifier_model.py`) and is off by default per the README. `src/agentic/critic.py`, `validator.py`, and `capabilities/cross_validate.py` appear in the tree.

### 3.8 Step 7 — Repair of failed steps

Repair is limited to failed steps, with at most 3 attempts (`MAX_ATTEMPTS`) and bounded plan repairs (`MAX_PLAN_REPAIRS`). `src/capabilities/repair.py`, `agentic/clef_recovery.py`, and `agentic/resume.py` appear in the tree; `DAGExecutor.resume` supports resuming from checkpoints.

### 3.9 Step 8 — Human approval

`src/interface/approval.py` defines `ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)` and a `Decision` type. The README states that one decision card precedes any live action, that the card fails closed on timeout, and that approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. `src/interface/preapproval.py` and `preapproval_gate.py` appear in the tree.

### 3.10 Step 9 — Live execution

Live execution runs only what was approved, verifies the result, and rolls back on failure. `src/agentic/file_versions.py` and the `versioned_writes` flag on `ToolRegistry` support versioned writes; `run_types.plan_is_reversible` and `SIDE_EFFECT_TOOL_WORDS` mark side-effecting tools; `GoalRunner` accepts `allowed_side_effect_tools`. `src/agentic/run_finalization.py`, `run_support.py`, `artifact_inventory.py`, `delivery_summary.py`, and `interface/result_delivery.py` / `reply_delivery.py` handle completion and delivery.

### 3.11 Step 10 — Learning and reuse

`src/agentic/dag_store.py` defines `DagStore` (`list_dags`, `get`, `save`, `learn`, `delete`) as a file-based DAG library used by the WebUI DAG editor. `src/agentic/adapt.py` provides `distinctive_words`, `_word_map`, `_replace_word`, `_replace_in_args`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience`, using `dag_similarity_threshold` and `goal_shape_for` from `memory/experience.py`. `src/agentic/learn_cycle.py` provides `run_learn_cycle(home, sandbox, governor_check, max_per_day)` with `_consolidate` and auto-retirement.

`src/capabilities/plugins.py` implements the tool/plugin side: `preflight_plugin`, `scan_plugin`, `adoption_gate`, `ask_plugin_approval`, `commit_plugin`, `PluginRegistry` (`load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `call`, `context_for`, `adopt`), and scan constants (`BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `NAME_RE`, `SECRET_RE`, `ScanFinding`, `plugin_tree_hash`). `src/capabilities/skill_lifecycle.py` implements `LifecycleStore` (`state`, `record_success`, `record_failure`, `record_learn`, `governor_check`) for the candidate → validated → trusted lifecycle.

### 3.12 Cross-cutting governance

`src/agentic/governor.py` defines `Governor(home, max_calls, max_tokens, max_learns)` with per-conversation `check` and `record`, failing closed. `src/agentic/budgets.py`, `memory/recall_budget.py`, `agentic/metrics.py`, `agentic/counting.py`, `agentic/elapsed.py`, `agentic/trace.py`, `agentic/checkpoint.py`, and `agentic/autonomy_metrics.py` appear in the tree.

### 3.13 Surfaces

`src/interface/` provides the WebUI (`webui.py` plus `webui_http`, `webui_auth`, `webui_pages`, `webui_runs`, `webui_settings`, `webui_workflows`, `webui_studios`, `webui_labs`, `webui_data`, `webui_messaging`, `webui_capabilities`, `webui_style`, `webui_settings_page`), messaging (`messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`), a v1 API (`v1.py`), MCP server and client (`mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`), triggers and a scheduler (`triggers.py`, `scheduler_loop.py`), a REPL (`repl.py`), and run control (`run_control.py`). `src/social/` provides one-way publishing to Threads and Instagram plus YouTube search, metadata, and transcripts.

## 4. Evaluation

The evaluation below is limited to what the pinned snapshot states. **The snapshot contains no measurements**, so no accuracy figures, success rates, latency numbers, token counts, or cost figures are reported anywhere in this paper.

**What the snapshot documents as present.**

- Four input surfaces: WebUI, CLI, WhatsApp, and Slack, with the same conversation usable across them.
- Three modes (Plan, Ask, Execute) plus spec-sheet attachment, with a `Spec.verify()` path and a Markdown spec sheet template.
- Source-bound research with an allowlist, cache, and redirect control, and hybrid recall over episodic and knowledge collections with three selectable vector backends and automatic fallback ordering.
- DAG planning with strict validation, topological ordering, level computation, and a crash-resumable executor supporting sequential and parallel execution.
- Sandboxed execution with explicit resource limits (memory, processes, file size, CPU seconds), an isolation flag, and a `require_isolation` option.
- Code-based verification that reads produced artifacts, including PDF, Office, and binary text extraction, plus goal-derived budget, shopping-item, and exact-content criteria.
- A single approval gate that fails closed on timeout, with approval by chat reply on WhatsApp or Slack.
- Bounded repair (at most 3 attempts) and bounded replanning.
- A plugin pipeline (preflight, scan, human approval, commit) and a skill lifecycle with only trusted skills entering plan prompts.
- DAG persistence, similarity-based recall, and adaptation of saved workflows to new goals.
- A `FakeClient` model backend, which supports deterministic, canned-reply runs.

**What the snapshot names but does not quantify.** The tree contains `agentic/benchmark.py`, `agentic/eval.py`, `agentic/metrics.py`, `agentic/autonomy_metrics.py`, `agentic/counting.py`, `agentic/elapsed.py`, and `agentic/trace.py`. These indicate that measurement and tracing facilities exist, but the pinned snapshot provides no results from them. Any statement about how well Aidon performs would therefore be unsupported.

**Project status as stated.** The README marks the project experimental, states that all code was written from scratch during a ten-day hackathon (October 26 – November 4, 2026), and states that not all planned agentic capabilities are implemented. The demo video link is a placeholder ("coming soon"), and the standalone intro deck is referenced at `demo/assets/index.html`.

## 5. Limitations

Grounded in the snapshot:

- **Incomplete capability set.** The README states Aidon is under active development and that not all planned agentic capabilities are implemented yet.
- **No arbitrary 3D mesh generation.** Cube, sphere, and cylinder primitives exist; a request for an arbitrary crate, chair, or sword gets no usable mesh yet.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam); a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet exist.
- **Sandbox backend is a spike, not a settled choice.** A Tier-2 backend is proposed behind the isolation seam, with bubblewrap remaining the default until probes say otherwise.
- **No deterministic plan validation.** A canonical plan format plus a cross-file validator — so that plan, ledger, and deliverables must agree by code before approval — is listed as future work, not built.
- **The biological simulation layer is an idea only**, including the fruit-fly connectome direction and the long-term question of emergent machine sentience.
- **Bounded autonomy.** Repair is capped at 3 attempts and replanning at `MAX_REPLANS`; the governor caps calls, tokens, and learns per conversation and fails closed.
- **Fail-closed approval.** A timeout on the approval card blocks the action rather than proceeding, so an unreachable approver stalls the run.
- **Optional features are off by default.** The model verifier is off by default; learned sparse retrieval, image generation, voice, and several integrations (Tavily or SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, Fish Audio) require their own local configuration or credentials.
- **No hosted service.** There is no central Aidon-hosted service; the app and WebUI run on the user's own machine or server, and selecting Modal sends the configured sandbox workdir to Modal for remote execution.
- **Evidence limits of this paper.** The snapshot supplies signatures without bodies, so behavioral claims here rest on docstrings, the README, and the module layout rather than on inspected implementations.

## 6. Conclusion

Aidon is a small, experimental agent whose contribution is a pipeline rather than a model: plain-language goal in, verified and human-approved work out, with the workflow itself represented as a DAG that can be saved, recalled, and adapted. Its distinctive commitments are that nothing unproven goes live (sandbox first, verified by code, only failed steps repaired), that a single fail-closed approval card gates every consequential action, and that successful runs become reusable workflows and trusted skills. The snapshot documents these mechanisms in code and in the README; it documents no measurements, and this paper reports none.

## 7. References

1. **Aidon repository.** `OppaAI/Aidon`, pinned snapshot at commit `5ecbbdec` (2026-11-04). Apache-2.0 licensed; status: experimental; start date October 26, 2026. Source of the README, the `src/` layout, and the 24 signature files summarized here.
2. **README (pinned snapshot).** Project description, the four hackathon capabilities, the seven-step goal flow, model and supporting-stack listings, quickstart commands, `src/` layout description, and the post-hackathon future section.
3. **`docs/FEATURES.md`** — the four hackathon capabilities and Mermaid workflow diagrams (referenced by the README; not included in the snapshot).
4. **`docs/INSTALLATION.md`** — prerequisites, setup, and launch (referenced; not included).
5. **`docs/CONFIGURATION.md`** — models, `.env`, and the Aidon home (referenced; not included).
6. **`docs/USAGE.md`** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP (referenced; not included).
7. **`docs/SECURITY.md`** — trust boundaries and safe operation (referenced; not included).
8. **`docs/ARCHITECTURE.md`** — run order, components, storage, and security boundaries (referenced; not included).
9. **`docs/ROADMAP.md`** — what is built, what is not built yet, and what is post-hackathon (referenced; not included).
10. **Source tree (pinned snapshot).** `src/system/`, `src/memory/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, `src/social/`, `docker/`, and `compose.yaml`, with `src/` containing no top-level modules beyond `__init__.py` and the groups.
11. **Signature snapshot (pinned snapshot).** Imports, classes, and function signatures — no bodies — for 24 flow-critical files: `system/main.py`, `system/model_client.py`, `system/config.py`, `system/runtime.py`, `agentic/loop.py`, `agentic/interview.py`, `agentic/spec.py`, `agentic/research.py`, `agentic/planning.py`, `agentic/dag.py`, `agentic/adapt.py`, `agentic/dag_executor.py`, `agentic/plan_run.py`, `agentic/verify.py`, `agentic/dag_store.py`, `agentic/learn_cycle.py`, `agentic/governor.py`, `memory/memory.py`, `memory/stores.py`, `capabilities/sandbox.py`, `capabilities/tools.py`, `capabilities/plugins.py`, `capabilities/skill_lifecycle.py`, and `interface/approval.py`.
12. **`demo/assets/index.html`** — the standalone Aidon intro deck referenced by the README.
13. **DeepWiki documentation link** — `deepwiki.com/OppaAI/Aidon`, referenced by the README as the place to read Aidon documents.