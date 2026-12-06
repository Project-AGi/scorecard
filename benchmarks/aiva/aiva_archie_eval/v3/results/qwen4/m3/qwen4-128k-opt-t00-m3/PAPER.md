# Aidon: A Human-Approved, Verifiable Goal-Execution Agent with Self-Extending Tools and Learned Workflow Graphs

*Paper compiled from a pinned snapshot of the Aidon repository (OppaAI/Aidon, commit `5ecbbdec`, snapshot date 2026-11-04). All claims below are grounded in that snapshot: the README, the `src/` tree listing, and the signature-only listing of 24 flow-critical files. Where the snapshot provides no evidence, this paper says so rather than filling the gap.*

---

## Abstract

Aidon is an experimental, self-hosted autonomous agent that takes a single goal in plain natural language and carries it through research, planning, sandboxed execution, code-based verification, human approval, live execution, and learning. The user states a goal in chat, on WhatsApp or Slack, or on the command line. Aidon selects a mode — Plan mode by default, Ask mode for a guided interview that produces a verified specification, an attached spec sheet, or a straight-through Execute mode — then researches with web and YouTube sources and recalls prior episodes and knowledge from a hybrid vector store. Plans are represented as directed acyclic graphs of steps carrying dependencies, deliverables, and acceptance criteria. Work runs in an isolated sandbox (Modal, Docker, subprocess, or a VM over SSH), is verified by code that reads the produced artifacts, and only failed steps are repaired, within bounded attempt counts. Every consequential action passes a human approval gate that fails closed on timeout; approved work then runs live with verification and rollback on failure. Successful workflows are persisted as DAGs and can be recalled and adapted to similar goals, and tools and skills are drafted, sandbox-tested, statically scanned, and adopted only on human approval, following a candidate → validated → trusted lifecycle. This paper describes the architecture and pipeline as evidenced by the snapshot, states what the snapshot does and does not allow us to evaluate, and lists limitations. The snapshot contains no benchmark numbers, accuracy figures, or latency measurements, and none are reported here.

---

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or how to guide a model through the intermediate steps a task requires. Aidon's stated response to that problem is to let the agent itself work out the workflow for completing a user's goal, while spending as little time and as few tokens as it can. The user supplies intent, not procedure.

Three difficulties follow from that framing, and each is visible in Aidon's design.

First, **intent is under-specified**. A goal like "plan a dinner for two" omits constraints that only the user knows. Aidon addresses this with an interview path that turns chat answers into a *verified specification* (`src/agentic/interview.py`, `src/agentic/spec.py`), where `Spec.verify()` and a placeholder set (`PLACEHOLDERS`, `SPEC_SHEET_TEMPLATE`) make incompleteness explicit rather than leaving the planner to guess.

Second, **an agent that acts must be checked**. Aidon separates *producing* an artifact from *proving* it exists and satisfies its acceptance criteria. Verification is code-based: `src/agentic/verify.py` reads deliverables out of the run workdir, extracts text from PDF, Office, and binary formats, and evaluates criteria, including specialized checks for currency ledgers, requested shopping items, and requested exact content. A model-based second opinion exists (`verifier_model.py`) but is off by default.

Third, **autonomy must not outrun consent**. Aidon places a human approval gate (`src/interface/approval.py`) in front of live action, with a fail-closed policy on timeout, and confines unproven work to a sandbox with resource limits (`src/capabilities/sandbox.py`).

A fourth property distinguishes Aidon from a one-shot agent: it **accumulates**. Successful plans are stored as DAGs (`dag_store.py`, `dag.py`), can be adapted rather than replayed (`adapt.py`), and new tools and skills move through a governed lifecycle (`plugins.py`, `skill_lifecycle.py`, `learn_cycle.py`) before they may appear in plan prompts.

This paper's contribution is a faithful, end-to-end description of that pipeline as it appears in the snapshot, together with an explicit account of what can and cannot be evaluated from a signature-only view of the code.

---

## 2. Related Work

The snapshot contains no citations to external literature, and this paper does not invent any. It therefore relates Aidon to *categories* of approach rather than to specific published systems.

- **Prompt-only assistants.** A conversational model answers or drafts, and the human assembles the procedure. Aidon differs by producing an explicit plan object (`Plan`, `Step` in `run_types.py`) and a DAG with dependencies and acceptance criteria, and by executing that plan in a sandbox rather than only describing it.
- **Tool-calling agents with fixed toolsets.** A model selects among a pre-declared set of tools. Aidon's `ToolRegistry` (`capabilities/tools.py`) is described in its own docstring as "the only tools the loop executes directly," but the toolset is not fixed: `PluginRegistry.adopt` and the plugin/skill subsystems allow new tools to be drafted, tested, scanned, and adopted at runtime, subject to human approval.
- **Fully autonomous executors.** An agent plans and acts without a per-action human decision point. Aidon inserts an approval gate before live action and gates side-effecting tools by name (`SIDE_EFFECT_TOOL_WORDS`, `allowed_side_effect_tools`), so autonomy is bounded by consent.
- **Retrieval-augmented generation over a document corpus.** Aidon's memory layer (`memory/memory.py`, `memory/stores.py`) is a hybrid dense/sparse retriever over episodic and knowledge collections with retention decay and redaction, used to inform planning (`planning._memory_context`) rather than to answer directly. Its research path is explicitly source-bound: `Researcher.research(question, urls, claims)` returns `Source`-backed `ResearchReport` objects, and the README states that facts are recorded "only if a source excerpt contains them."
- **Workflow learning / procedure induction.** Aidon's `DagStore.learn`, `DAG.adapt_dag`, `adapt_experience`, `generalize_nodes`, and `instantiate_template` correspond to storing a successful procedure and adapting it to a new goal, with a similarity threshold (`dag_similarity_threshold`) gating recall.

Aidon is best read as a *governance-first* point in this design space: the interesting claim is not a new planner but the combination of sandbox-first execution, code-based verification, fail-closed approval, and governed capability growth.

---

## 3. Method / Architecture

The pipeline below is ordered as the flow appears in the snapshot, from the user's goal to completion. Module names are given as they appear in the tree listing; behavior statements are limited to what docstrings, signatures, and the README support.

### 3.0 Entry, configuration, and runtime construction

`src/system/main.py:main(argv)` is the command-line entry point. It builds a parser (`cli_parser.build_parser`), can hand off to the WebUI (`cli_webui.run_webui`), and otherwise constructs a `GoalRunner` (`agentic.loop`) and calls it. The README gives three equivalent invocations: `python -m src.system.main goal "..."`, `./launch.sh goal "..."`, and `./launch.sh --cli`.

Configuration is loaded by `Config.load(home)` from the environment and a `.env` file (`load_dotenv`, `default_home`, `ensure_home`), with derived paths `workdir()`, `library_dir()`, and `ingest_path()`, and a tool posture flag (`_tool_posture`).

`src/system/runtime.py` supplies the shared construction helpers used by both CLI and service startup: `_make_memory` and `_LazyMemory` (memory is constructed lazily), `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_run_sandbox` and `_run_workspace`, `_network_available`, `_cli_gate` and `_scheduled_gate` (approval gates for interactive versus scheduled runs), and `_startup_style`.

### 3.1 Model layer

`src/system/model_client.py` defines one interface, `ModelClient`, with `chat`, `chat_stream`, and `chat_response(messages, sampling, tools)`, over `Message`, `ToolCall`, and `ChatResponse`. Three concrete clients implement it:

- `HttpModelClient(api_base, api_key, model, timeout)` — an OpenAI-style HTTP endpoint, with `_payload`, `_content`, and a streaming payload path.
- `NativeModelClient(endpoint, model, timeout, think, num_ctx)` — a native chat API, with tool-call parsing available on `ChatResponse` in both native and OpenAI forms (`parse_native_tool_calls`, `parse_openai_tool_calls`).
- `MetaModelAPIClient(api_key, model, endpoint, timeout)` — the Meta Model API client.

`client_for_config(config)` selects among them, and `FakeClient(reply)` provides a deterministic stub. `ChatResponse` also carries `estimate_tokens`, `image_message`, and `image_file_message`, which feed budget accounting and image-bearing turns.

Per the README, the configured stack is: Muse Spark Open (Baseten API) as the main agentic model; Llama 3.2 via local Ollama for lightweight conversational turns; Clef 9B (Modal-hosted) for compact routing and ranking decisions; Muse Image 1.0 as an optional tool; Muse Voice Transcribe for speech-to-text; SAM for segmentation; EmbeddingGemma 2 loaded locally for embeddings; and Fish Audio for text-to-speech. Model IDs and endpoints are configurable.

### 3.2 Mode selection and intake

The README states that Plan mode is the default, that Ask mode runs a guided interview producing a verified spec, that an attached spec sheet can supply requirements directly, and that Execute mode runs straight through. `GoalRunner.__init__` exposes the corresponding knobs — `mode`, `question_ask`, `resume_plan`, `resume_interview`, `spec`-bearing `run(goal, spec, research_report, live_actions)` — alongside `execution_backend`, `budget`, `trace`, `model_verifier`, `kernel_mode`, `semantic_router`, `router`, `researcher`, `deep_researcher`, `research_mode`, `force_web`, `deadline_seconds`, `think_max`, `versioned_writes`, `network_available`, `allowed_side_effect_tools`, `run_control`, `acquisition_governor`, `clef_client`, and callback hooks (`stream_callback`, `route_callback`, `trace_callback`). Intake is further supported by `intake.py`, `intake_schema.py`, `chat_brief.py`, and `direction.py`.

### 3.3 Interview and specification (Ask mode)

`InterviewRunner` (`agentic/interview.py`) is described as "interview to a verified spec, in chat, not in cards." Its surface is `start_from_message(message, ask, approve, use_memory)`, `ensure_template()`, `load_attached_spec(sheet_text, approve)`, `_prefill(spec, previous)`, `_save_spec(spec)`, `_record_exchange(role, text, exchanges)`, and `_reply(messages)`, returning an `InterviewResult`. It is bounded by `max_questions`. `_goals_related(new_goal, prev_goal)` distinguishes a continuation from a new goal.

The specification model lives in `agentic/spec.py`: `Spec` with `to_dict`/`from_dict`, `verify()`, `spec_sheet(spec)`, `spec_sheet_md(spec)`, `parse_spec_sheet(text)`, and `_parse_budget(text)`. The interview module imports `PLACEHOLDERS`, `SPEC_SHEET_TEMPLATE`, and the parser, so a spec is a structured object that can be rendered as Markdown, attached by the user, parsed back, and verified.

### 3.4 Research and recall

Research is source-bound. `agentic/research.py` defines `Researcher(timeout_seconds, allowlist, grants, parallel_tools, allow_local, cache)` with `fetch(url)` and `research(question, urls, claims)`, returning `ResearchReport` objects built from `Source` records. A `_NoRedirect` handler blocks redirects, and page text is cleaned via `memory.kb.strip_html`. Supporting modules are `deep_research.py`, `research_agents.py`, `research_allow.py`, and `research_cache.py`; `runtime.make_deep_researcher` and `_make_web_researcher` construct them.

Recall runs over Aidon's memory. `PlanningMixin._memory_context(query)` and `_memory_query_variants(query)` build the query, `Memory.recall_both(query, episode_limit, knowledge_limit)` retrieves across episodic and knowledge collections, and `recall_budget.py` bounds the cost. The README states the rule plainly: facts only if a source excerpt contains them.

### 3.5 Planning and DAG construction

`PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)` produces a plan; `_research_and_replan(plan, goal, spec)` allows research to trigger replanning, bounded by `MAX_REPLANS`; `_failure_lessons_note(goal)` injects prior failure lessons; `_fallback_image_edit_plan(goal)` supplies a fallback for image-edit goals. `Plan` and `Step` come from `run_types.py`, together with `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `SIDE_EFFECT_TOOL_WORDS`, `plan_is_reversible`, and the resolvers `_resolve_count`, `_resolve_critic_mode`, `_resolve_model_verifier_mode`, `_critic_wanted`, `_model_verifier_wanted`, `_mentions_file`.

Plans are DAGs, not loose lists. `agentic/dag.py` defines `DAGNode` (with `to_dict`/`from_dict`) and `DAG` with `add`, `remove`, `modify`, `reorder`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `snapshot`, `relativize`, `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags`, plus `route_executor(node)` and `relativize_paths(dag_dict, run_dir)`. `GoalRunner._composed_plan(experiences, goal)` and `_propose_join_step(goal, dags)` handle composing several recalled DAGs.

Execution of a DAG is `DAGExecutor(dag, run_node, state, run_id)` with `execute()`, `execute_parallel(max_workers)`, `resume()`, `partial_results()`, checkpoint helpers (`_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`), a `_dag_fingerprint`, `_ensure_identity`, and `_is_transient(exc)` for classifying transient failures; `resolve_parallel_workers(max_workers)` sizes parallelism. The docstring describes it as a "DAG executor with crash-resume checkpoints."

### 3.6 Sandbox execution and tool dispatch

`capabilities/sandbox.py` defines `Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)` with `run(command, env, input_text)` returning a `SandboxResult` (with `ok()`), plus `isolated()`, `_apply_resource_limits()`, `_bwrap_argv(command, env)`, and `_interpreter_exposes()`. Its docstring — "run a command in an isolated workdir, or say so loudly" — indicates that the object reports its isolation status rather than assuming it. The README lists Modal Sandbox, Docker, subprocess, and SSH-to-a-VM as backends, with bubblewrap as the default local isolation per the roadmap note.

`capabilities/tools.py` defines `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call(name, args)` and `names()`, a `ToolResult`, path confinement via `_confined(workdir, name)`, and a `_calc(expression)` helper. Dispatch from the loop is `ToolDispatchMixin` in `agentic/tool_dispatch.py`, with `_normalize_shell_args`. `loop.run_react(client, messages, tools)` is the ReAct-style function present in the same module.

### 3.7 Verification

`agentic/verify.py` is the evidence layer: "evidence, not assertion." `verify_plan(workdir, deliverables, criteria)` is the entry point, with `check_criterion(workdir, criterion)` per criterion and `read_deliverable(path, head_chars)` to read artifacts. Text extraction is implemented for PDF (`_extract_pdf_text`, `_pdf_literal_strings`), Office documents (`_extract_office_text`), and other binaries (`_extract_binary_text`), with `resolve_in_workdir` and `_relative_name` keeping paths inside the run directory. Specialized criteria builders include `budget_currency_criteria` (with `_ledger_total`, `_currency_cents`, `_currency_list`), `requested_shopping_item_criteria`, and `requested_exact_content_criteria`. A model-based second opinion is available through `verifier_model.py` but is off by default; `critic.py` provides a separate critic path selected by `_resolve_critic_mode`.

### 3.8 Repair

Repair is scoped to failures. `PlanRunMixin._execute_plan(goal, plan)` coordinates plan-wide validation, repair, and execution, importing `verify_plan` and the criterion builders and consulting `Decision` from the approval gate. Bounds are `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` in `run_types.py`, and `MAX_REPLANS` in `planning.py`. Supporting modules are `capabilities/repair.py`, `agentic/clef_recovery.py`, `memory/failure_lessons.py`, and `validator.py` / `plan_guard.py`.

### 3.9 Approval

`interface/approval.py` defines `ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)` and a `Decision` type. The README states that there is one decision card before any live action and that the card fails closed on timeout; approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. Related gates and controls include `preapproval.py`, `preapproval_gate.py`, `mode_stops.py`, `run_control.py`, and the gate constructors `_cli_gate` and `_scheduled_gate` in `runtime.py`.

### 3.10 Live execution and rollback

Only approved work goes live. `GoalRunner.run(goal, spec, research_report, live_actions)` takes the live-action list; `SIDE_EFFECT_TOOL_WORDS` and `allowed_side_effect_tools` identify and permit side-effecting tools; `plan_is_reversible` informs how failure is handled; and the README states that live execution verifies and rolls back on failure. Finalization is `RunFinalizationMixin` (`run_finalization.py`) with `delivery_summary.py`, `report.py`, and `result_delivery.py` / `reply_delivery.py` for returning results to the originating surface.

### 3.11 Learning

Three learning paths are present.

**Workflow learning.** `DagStore(home)` (`dag_store.py`) provides `list_dags`, `get`, `save(dag_id, goal, nodes, memory, merge, layout)`, `learn(goal, nodes)`, and `delete`, backed by files under the Aidon home and gated by `dag_similarity_threshold`. `DAG.dag_from_experience` and `DAG.adapt_dag(experience, new_goal, client)` recall and adapt.

**Adaptation.** `agentic/adapt.py` implements `distinctive_words`, `_word_map`, `_replace_word`, `_replace_in_args`, `generalize_nodes(nodes, old_goal)`, `instantiate_template(template, new_goal)`, `adapt_tools_skills(experience, new_goal)`, and `adapt_experience(experience, new_goal, client)` — generalizing a saved workflow to a template and re-instantiating it for the new goal rather than replaying it blindly.

**Capability learning.** `capabilities/plugins.py` implements preflight and adoption: `preflight_plugin(source_dir)` returns a `Preflight(ok, plugin, findings, gate_findings, approved_hash, body, message)`; `scan_plugin` and `plugin_scan` supply `BLOCKING_TYPES`, `SECRET_RE`, `NAME_RE`, `MAX_PLUGIN_BYTES`, `ScanFinding`, `_capability_policy`, `plugin_tree_hash`, and `sandbox_module_paths`; `ask_plugin_approval(gate, approve, preflight, context)` and `adoption_gate` route the decision to a human; `commit_plugin` / `_commit_plugin_locked` commit under a toolbox lock. `PluginRegistry(home)` then exposes `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `context_for`, `call`, and `adopt(...)`. `skill_lifecycle.LifecycleStore` tracks per-skill state with `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check(name, max_learns_per_day)`; the README describes the candidate → validated → trusted lifecycle and states that only trusted skills enter plan prompts. `learn_cycle.run_learn_cycle(home, sandbox, governor_check, max_per_day)` is an idle self-improvement pass with `_consolidate`, `_signature`, and `_keywords`.

### 3.12 Governance, budgets, and tracing

`agentic/governor.py` defines `Governor(home, max_calls, max_tokens, max_learns)` with `check(conversation_id, calls, tokens, learns)` and `record(...)`, described as "file-based caps, fail closed." `budgets.py`, `recall_budget.py`, `think_effort.py`, and `ChatResponse.estimate_tokens` supply the accounting inputs. Instrumentation modules present in the tree are `trace.py`, `metrics.py`, `autonomy_metrics.py`, `counting.py`, `elapsed.py` (with `ElapsedTimer`), and `checkpoint.py`.

### 3.13 Memory

`memory/memory.py` defines `Memory(home, embedder, store, entity_graph)` with `record`, `record_image`, `record_stm`, `record_episodic`, `remember`, `record_access`, `recall`, `recall_both`, `forget_search`, `forget`, `prune`, `promote_to_ltm`, `_mark_promoted`, `list_points`, `iter_points`, `conversation_history`, `conversation_context`, and `record_summary`. `memory/stores.py` provides four adapters behind one interface — `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore` — plus `make_store(home, dim)`, `retention_rank`, `_hybrid_search`, `_rrf` (reciprocal-rank fusion), `_cosine`, and sparse helpers `keyword_sparse_vector` / `sparse_weights`. The README describes automatic backend selection that preserves a configured Qdrant store, otherwise prefers SQLite+FAISS, then falls back to Qdrant, then plain SQLite, with `AIDON_MEMORY_BACKEND` to force a choice, and optional FastEmbed/SPLADE learned sparse retrieval with keyword vectors when disabled. Supporting modules cover `embedder.py` (`Embedder`, `HashEmbedder`, `tokens`), `entity_graph.py`, `kb.py`, `experience.py`, `redaction.py`, `retention.py` (`decay_score`, `is_grace_protected`, `should_prune`), `scoring.py`, `extraction.py`, `ingest.py`, `docstore.py`, `library.py`, `conversations.py`, `conversations_db.py`, and `model_summary.py`.

### 3.14 Interfaces

`interface/` exposes the same runner through several surfaces: a WebUI (`webui.py` and the `webui_*` family for HTTP, auth, pages, runs, settings, workflows, studios, labs, capabilities, data, messaging, style), messaging (`messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`), a conversational REPL (`repl.py`), a v1 HTTP API (`v1.py`), an MCP server and client (`mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`), triggers and a scheduler (`triggers.py`, `scheduler_loop.py`, `practice.py`, `practice_schedule.py`), and shared surface/phrasing helpers (`surfaces.py`, `phrasing.py`, `interview_store.py`, `autonomy.py`, `apikeys.py`).

### 3.15 Capabilities and social

`capabilities/` holds the capability catalog: search, voice and audio, image generation (`image_gen.py`, `modal_images.py`), charts, documents and office formats, ebook and full export, GitHub, Gmail (read and send, with `mail_rules.py` and `outbox.py`), Unity and VRM checking, SAM segmentation, video, webcam, Playwright MCP, computer use and an X11 driver, RSS, uploads, live tools, missions, chains, tool catalogs and discovery, a capability hub/lookup/registry, MCP acquisition and discovery, a remote hub and server, and security gating (`security_gate.py`, `security_probe.py`, `security_rules/`). `social/` provides one-way publishing to Threads and Instagram plus YouTube search, metadata, transcripts, and upload.

### 3.16 Pipeline summary

| # | Stage | Principal modules |
|---|-------|-------------------|
| 1 | Entry and configuration | `system/main.py`, `system/config.py`, `system/runtime.py` |
| 2 | Model selection | `system/model_client.py` |
| 3 | Mode selection and intake | `agentic/loop.py`, `intake.py`, `chat_brief.py` |
| 4 | Interview → verified spec | `agentic/interview.py`, `agentic/spec.py` |
| 5 | Research and recall | `agentic/research.py`, `deep_research.py`, `memory/memory.py` |
| 6 | Plan and DAG construction | `agentic/planning.py`, `dag.py`, `run_types.py` |
| 7 | Sandboxed execution | `capabilities/sandbox.py`, `tools.py`, `tool_dispatch.py`, `dag_executor.py` |
| 8 | Verification | `agentic/verify.py`, `verifier_model.py`, `critic.py` |
| 9 | Repair of failed steps | `plan_run.py`, `capabilities/repair.py`, `clef_recovery.py` |
| 10 | Human approval | `interface/approval.py`, `preapproval_gate.py`, `run_control.py` |
| 11 | Live execution and rollback | `plan_execution.py`, `run_finalization.py` |
| 12 | Learning | `dag_store.py`, `adapt.py`, `capabilities/plugins.py`, `skill_lifecycle.py`, `learn_cycle.py` |
| — | Cross-cutting governance | `governor.py`, `budgets.py`, `trace.py`, `metrics.py` |

---

## 4. Evaluation

This section states what the snapshot supports and what it does not.

**No measurements are available.** The snapshot provides signatures without bodies, and no results, logs, benchmark outputs, accuracy figures, or latency numbers appear anywhere in it. Two modules are named `benchmark.py` and `eval.py`, and several are named for instrumentation (`metrics.py`, `autonomy_metrics.py`, `counting.py`, `elapsed.py`, `trace.py`), but with no bodies and no outputs in the snapshot we cannot report what they compute or what any run produced. **No benchmark numbers, accuracy figures, or speed claims are made in this paper.** The README likewise describes the project as experimental and as built during a ten-day hackathon (October 26 – November 4, 2026), with components still being tested. The demo section links a local intro deck (`demo/assets/index.html`) and a YouTube video marked "coming soon," so no demo artifact is verifiable from the snapshot either.

**What the snapshot does establish, structurally:**

- *Four execution backends* are named in the README (Modal Sandbox, Docker, subprocess, SSH to a VM), and `Sandbox` exposes resource-limit parameters (`mem_mb`, `nproc`, `fsize_mb`, `cpu_seconds`, `timeout_seconds`), an `allow_network` flag, a `require_isolation` flag, and an `isolated()` status query.
- *Verification is code-based and artifact-aware.* `verify.py` implements text extraction for PDF, Office, and binary files, path confinement to the workdir, and three specialized criterion families (currency ledgers, shopping items, exact requested content). A model verifier exists but is off by default.
- *Bounded repair.* `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, and `MAX_REPLANS` are named constants, and the README states that only failed steps are repaired, at most 3 attempts.
- *Fail-closed approval.* `ApprovalGate` takes a `timeout_seconds` and a `policy`; the README states the card fails closed on timeout and that approvals can arrive as `approve`/`reject` replies over WhatsApp or Slack.
- *Crash-resume.* `DAGExecutor` maintains per-node checkpoints keyed by node id with a DAG fingerprint, and exposes `resume()` and `partial_results()`.
- *Hybrid retrieval with selectable backends.* Four store adapters and an RRF-based hybrid search are present, with documented automatic selection and an override variable.
- *Governed capability growth.* Plugin adoption requires preflight, scanning against blocking types and secret patterns, and a human approval decision; skills move through a lifecycle store with per-day learn caps.
- *Governance caps.* `Governor` enforces per-conversation caps on calls, tokens, and learns, and fails closed.

**What cannot be evaluated from the snapshot:** end-to-end success rates, plan quality, verification precision or recall, token or time savings from DAG reuse, plugin adoption yield, sandbox escape resistance, or any comparison against another agent. The README's own claim that reuse "saves tokens and calls" is a design intent, not a measured result in this snapshot.

---

## 5. Limitations

Grounded in the snapshot:

1. **Maturity.** The repository is badged experimental, was written in ten days, and the README states that not all planned agentic capabilities are implemented yet.
2. **Explicitly unbuilt roadmap items.** The README lists as future work: procedural 3D game-asset generation beyond cube, sphere, and cylinder primitives; a dedicated live toolset as a subsystem distinct from sandbox tools; a stronger Tier-2 sandbox backend (a spike, with bubblewrap remaining default until probes say otherwise); deterministic plan validation via a canonical plan format and a cross-file validator so that plan, ledger, and deliverables must agree by code before approval; and a biological simulation layer with a fruit-fly connectome, framed as an open research question.
3. **Isolation is conditional, not absolute.** `Sandbox` accepts `require_isolation` and exposes `isolated()`, and its docstring says it will "say so loudly" — implying that non-isolated execution is a possible state that must be surfaced rather than prevented. Network access is separately gated by `allow_network` and `_network_available`.
4. **Verification depends on what code can read.** `verify.py` extracts text from PDF, Office, and binary formats; criteria that require semantics beyond extracted text or file presence are not evidenced. The model second opinion is off by default, and the cross-file plan/ledger/deliverable validator is listed as not built.
5. **Bounded recovery.** Repair stops at `MAX_ATTEMPTS` / `MAX_PLAN_REPAIRS`, and replanning at `MAX_REPLANS`; there is no evidence of unbounded or human-mediated repair loops beyond the approval path.
6. **Research is source-bound and allowlisted.** `Researcher` takes an allowlist, grants, and a cache, and blocks redirects; the README states facts are recorded only if a source excerpt contains them. Goals whose evidence is not on the reachable web will not be researchable.
7. **Memory is bounded and decaying.** `retention.py` implements decay and pruning with grace protection, and `redaction.py` exists; long-horizon fidelity is therefore a policy outcome, not a guarantee.
8. **Self-hosted and configuration-heavy.** There is no Aidon-hosted service; the user supplies endpoints and keys in `$AIDON_HOME/.env`, and integrations (Fish Audio, Gmail, Slack, Tavily or SearXNG, YouTube Data API, Playwright MCP, FFmpeg, Pillow) require their own credentials and local configuration.
9. **Publishing is one-way.** `social/` is described as one-way publishing to Threads and Instagram; inbound engagement is handled through messaging surfaces, not through the social modules.
10. **Evidence limits of this paper.** The snapshot contains signatures without bodies. Statements about behavior rest on docstrings, names, and the README; the implementation may differ in detail.

---

## 6. Conclusion

Aidon is a self-hosted agent that converts a single natural-language goal into a governed execution pipeline: mode selection, an optional interview that yields a verified specification, source-bound research and hybrid memory recall, DAG-based planning with dependencies and acceptance criteria, sandboxed execution with resource limits, code-based verification of the produced artifacts, bounded repair of failed steps, a fail-closed human approval gate, live execution with rollback, and persistence of successful workflows as adaptable DAGs alongside a governed candidate → validated → trusted skill lifecycle. Its distinguishing property, as evidenced by the snapshot, is not a novel planner but the deliberate placement of checks — isolation, evidence, consent, and caps — between an agent's intent and its effects. The snapshot supports a structural description of that design; it supports no quantitative evaluation, and none is offered.

---

## References

The snapshot contains no external citations. The references below are descriptive pointers to the snapshot and its own documents.

1. **Aidon repository.** OppaAI/Aidon, pinned snapshot at commit `5ecbbdec`, snapshot date 2026-11-04. Licensed Apache-2.0. Source tree under `src/` grouped as `system/`, `memory/`, `agentic/`, `interface/`, `capabilities/`, and `social/`, with `docker/` and `compose.yaml` at the root.
2. **README (repository root).** Project description, the four showcased capabilities (natural-language and interview input; self-grown tools and skills; human-in-the-loop approval; DAG generation of workflows after successful runs), the seven-step flow (mode, research and recall, plan, sandbox, approve, live, learn), the model and supporting-stack listing, quickstart commands, the guides index, the layout description, and the post-hackathon future-work list.
3. **`docs/FEATURES.md`** — the four hackathon capabilities and Mermaid workflow diagrams (referenced by the README; contents not included in the snapshot).
4. **`docs/INSTALLATION.md`** — prerequisites, setup, and launch (referenced; not included).
5. **`docs/CONFIGURATION.md`** — models, `.env`, and the Aidon home (referenced; not included).
6. **`docs/USAGE.md`** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP (referenced; not included).
7. **`docs/SECURITY.md`** — trust boundaries and safe operation (referenced; not included).
8. **`docs/ARCHITECTURE.md`** — run order, components, storage, and security boundaries (referenced; not included).
9. **`docs/ROADMAP.md`** — what is built, what is not built yet, and what is post-hackathon and not built or not demoed (referenced; not included).
10. **TREE listing** — the `src/` directory listing excluding `vendor/` and `static/`, used in this paper for module names and grouping.
11. **STRUCTURE snapshot (v1)** — signatures without bodies for 24 flow-critical files: `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
12. **`demo/assets/index.html`** — the standalone Aidon intro deck referenced by the README; the linked YouTube demo is marked "coming soon" in the snapshot.
13. **DeepWiki documentation link** — the README points readers to Aidon's DeepWiki page for generated documentation; not part of the pinned snapshot.