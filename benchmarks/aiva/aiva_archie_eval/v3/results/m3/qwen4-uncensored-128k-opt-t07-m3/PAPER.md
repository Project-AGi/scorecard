# Aidon: Safe, Verifiable Goal Execution by an Autonomous Agent with Human Approval, Code-Based Verification, and Learned Workflows

## Abstract

Aidon is an experimental autonomous AI agent that takes a single goal in plain natural language and carries it to completion. It was written from scratch over ten days for the Meta Global AI Developer Hackathon and is described here from a pinned snapshot of the codebase (commit `5ecbbdec`, 2026-11-04): the README, the `src/` layout, and the signatures of 24 flow-critical modules. Aidon's pipeline runs in a fixed order. A goal arrives through a WebUI, a conversational command line, WhatsApp or Slack, a v1 API, an MCP surface, or a trigger. The user's mode selects among Plan (default), Ask (a guided interview that produces a *verified spec*), an attached spec sheet, or straight-through execution. A researcher with an allowlist and redirect-restricted fetch collects sourced facts, and hybrid retrieval over episodic and knowledge memory supplies prior context. A planner emits a plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria; saved DAGs can be recalled and adapted to similar goals. Execution happens in a sandbox (Modal, Docker, subprocess, bubblewrap, or an SSH target) through a tool registry, with crash-resume checkpoints. Verification is by code over the produced deliverables; a model verifier is optional and off by default. Only failed steps are repaired, at most three attempts. One human decision card gates any live action and fails closed on timeout. Finally, the DAG, new skills, and memory points are persisted so the next similar goal reuses and adapts. The snapshot contains no benchmark results; we report capabilities and design properties, and note where measurement is absent.

---

## 1. Introduction

Most people who want an AI system to accomplish a complex task are good at stating the task and poor at specifying the procedure. Prompting well means decomposing the goal, naming the right tools, ordering the work, and judging whether the output is actually correct. Aidon's stated motivation, in the README, is exactly this gap: "many people want to use AI to accomplish complex tasks but don't know how to write effective prompts or guide an AI through the necessary steps. So I say, why not let AI itself figure out the workflow on how to complete its user's goal, while utilizing as little time and tokens as possible."

Three design commitments follow from that framing, and each is visible in the snapshot.

First, **the user states a goal, not a program.** Intake is conversational. `src/agentic/interview.py` describes itself as an "interview to a verified spec, in chat, not in cards," and `src/agentic/spec.py` carries a `Spec` dataclass with a `verify()` method, a Markdown spec-sheet template, and a parser for attached spec sheets. The interview is bounded (`max_questions`) and can be prefilled from a previous exchange.

Second, **the plan is a graph, and the graph is the unit of learning.** `src/agentic/dag.py` ("Adaptive DAG: Aidon edits its own workflow, by task, not by tool list") provides node add/remove/modify/reorder, strict and non-strict validation, topological ordering, level computation, conversion to plan steps, and functions for adapting, composing, and combining DAGs. `src/agentic/dag_store.py` persists them by goal slug for a WebUI editor.

Third, **nothing unproven goes live.** Work runs in a sandbox first, is verified by code over the deliverables that were actually produced, and only failed steps are repaired within a bounded attempt budget. A human approval gate (`src/interface/approval.py`, "the human decides before any live action") sits in front of consequential actions and fails closed on timeout. A file-based governor (`src/agentic/governor.py`, "fail closed") caps calls, tokens, and learns per conversation.

This paper describes Aidon as it appears in the snapshot: the pipeline, the components that implement each stage, the model and infrastructure stack, what the snapshot lets us claim, and where it is limited. It is a systems description, not an empirical study — the snapshot contains no measurements, and we say so in §6 rather than supplying numbers.

---

## 2. Related Work

We keep this section deliberately general and categorical. The snapshot pins Aidon's own code, not a bibliography, so we describe families of approaches rather than citing specific systems.

**Conversational assistants with a fixed tool loop.** The most common arrangement: a chat model, a list of tools, and a ReAct-style loop that calls tools until it answers. Aidon's snapshot contains a `run_react(client, messages, tools)` helper and a `ToolDispatchMixin`, so the primitive exists — but the default path is not a bare loop. The goal is first turned into a spec, then into a plan with deliverables and acceptance criteria, and execution is coordinated step-wise.

**Plan-then-execute agent frameworks.** Systems that decompose a request into steps and then execute them, often against a capability registry. Aidon shares the decomposition, but the plan's structure is a DAG with explicit dependencies and per-step acceptance criteria, and the plan is re-entered, repaired, and re-verified rather than merely consumed once (`MAX_PLAN_REPAIRS`, `_research_and_replan`, `plan_is_reversible`).

**Code-executing agents in sandboxes.** Agents that write and run code in an isolated environment. Aidon's `Sandbox` is a command runner with resource limits, an isolation flag, and a loud report of whether isolation is actually in effect (`isolated()`, `require_isolation`, `_bwrap_argv`, `_apply_resource_limits`), and backends range from local subprocess and bubblewrap to Docker and remote Modal, with SSH to a VM the owner operates.

**Retrieval-augmented and episodic memory.** Vector stores over past text. Aidon's memory layer is explicitly hybrid: dense vectors plus optional learned sparse retrieval, reciprocal rank fusion, cosine ranking, retention decay with grace protection, promotion from episodic to long-term, and an entity graph. The README states a grounding rule — facts are admitted "only if a source excerpt contains them."

**Workflow and graph orchestration.** DAG runtimes for reproducible pipelines. Aidon's DAGs are not static pipelines: they are edited by the agent (`modify`, `reorder`, `remove`), adapted from a saved exemplar to a new goal (`adapt_dag`, `_assumption_holds`, lexical generalization and instantiation in `adapt.py`), composed and joined (`compose_dags`, `combine_dags`, `_propose_join_step`), and executed with checkpointed crash-resume.

**Human-in-the-loop gating and capability acquisition.** Approval prompts, policy checks, and plugin trust. Aidon combines a single decision card per consequential action with a plugin pipeline that preflights a directory, scans it for unsafe patterns (blocking AST types, secret-shaped strings, name and size limits, tree hashing), runs it in the sandbox first, and adopts it only on human approval; skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

**Self-improving skill libraries.** Idle consolidation over a skill store. Aidon's `run_learn_cycle` consolidates the library under a governor check and a per-day cap.

Aidon's position among these is therefore not any single component but their ordering: interview → spec → research and recall → DAG plan → sandbox → code verification → bounded repair → human approval → live execution with rollback → learning.

---

## 3. Method and Architecture

### 3.1 Startup and configuration

`src/system/main.py` exposes `main(argv)`, driven by `build_parser` from `cli_parser.py`, and can dispatch to `run_webui`. `Config` is a dataclass loaded from the environment and `$AIDON_HOME/.env` via `load_dotenv`, with `Config.load(home)`, `workdir()`, `library_dir()`, `ingest_path()`, `ensure_home()`, and helpers `_env_int`, `_env_float`, `_tool_posture`, `default_home`. `src/system/runtime.py` holds the construction helpers shared by CLI and service startup: `_make_memory` behind a `_LazyMemory` proxy, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_network_available(execution_backend, sandbox)`, `_run_workspace`, `_run_sandbox`, `_startup_style`, and two approval gates — `_cli_gate` (with `timeout_seconds` and `conversation_id`) and `_scheduled_gate(sandboxed)`.

`src/system/model_client.py` defines one interface over many models: `chat`, `chat_stream`, and `chat_response(messages, sampling, tools)`. Implementations are `HttpModelClient` (OpenAI-compatible, with native and OpenAI tool-call parsing), `NativeModelClient` (Ollama native chat), `MetaModelAPIClient`, and `FakeClient` (a fixed reply, for deterministic paths). Connections are pooled by origin in `_KeepAlive`. Auxiliary types include `Message`, `ToolCall`, `ChatResponse`, `estimate_tokens`, `image_message`, and `image_file_message`. Per the README, Muse Spark Open (Baseten) is the main agentic model, Muse Image 1.0 and Muse Voice Transcribe are Meta API tools, SAM handles segmentation for video editing, Clef 9B (served on Modal) handles compact routing and ranking, Llama 3.2 through local Ollama handles lightweight conversational turns, and EmbeddingGemma 2 produces embeddings locally.

### 3.2 Stage 1 — Intake and mode selection

A goal arrives as text from one of several surfaces listed in `src/interface/`: the WebUI (`webui.py` and its many page/data/settings/run/workflow modules), the REPL and phrasing helpers, messaging (`messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_polling.py`, `reply_delivery.py`, `result_delivery.py`), the v1 HTTP API (`v1.py`), an MCP server and client pair (`mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`), and triggers and the scheduler (`triggers.py`, `scheduler_loop.py`). `GoalRunner.__init__` takes the surface-neutral arguments that these produce: `mode`, `question_ask`, `conversation_id`, `conversation_key`, `conversation_thread_id`, `gate`, `gate_context`, `budget`, `trace`, `plugins`, `execution_backend`, `researcher`, `extra_tools`, `router`, `clef_client`, `acquisition_governor`, `deadline_seconds`, `image_paths`, and resume fields `resume_plan` and `resume_interview`.

Mode selection is one of:

- **Plan mode (default).** Proceed from goal to plan.
- **Ask mode.** `InterviewRunner` conducts a bounded interview (`max_questions`) and saves a spec. It can start from a message (`start_from_message`), ensure a template exists, prefill from a previous spec, record each exchange, and `_save_spec`. `_goals_related(new_goal, prev_goal)` and `_content_words(text)` guard against re-interviewing a goal that is already covered.
- **Attached spec sheet.** `Spec.parse_spec_sheet(text)` and `InterviewRunner.load_attached_spec(sheet_text, approve)` accept a filled-in sheet as the requirements.
- **Execute mode.** Run straight through.

The spec itself is a dataclass with `verify()`, `to_dict`/`from_dict`, a `spec_sheet`/`spec_sheet_md` renderer over `SPEC_SHEET_TEMPLATE` and `PLACEHOLDERS`, and `_parse_budget` for budget parsing. Verification of the spec is thus a code-level check, distinct from later verification of deliverables.

### 3.3 Stage 2 — Research and recall

`src/agentic/research.py` is described as "real research: facts with sources, not model assertions." `Researcher(timeout_seconds, allowlist, grants, parallel_tools, allow_local, cache)` exposes `fetch(url)` and `research(question, urls, claims)`, returning `ResearchReport` objects built from `Source` records (each with `to_dict`). A `_NoRedirect` handler intercepts redirects, and HTML is stripped via `memory.kb.strip_html`. `src/system/runtime.py` builds a web researcher from config and conversation context, and a separate `make_deep_researcher`; `agentic/` also contains `deep_research.py`, `research_agents.py`, `research_allow.py`, `research_cache.py`, and `question_dates.py`.

Recall runs in parallel through `Memory.recall_both(query, episode_limit, knowledge_limit)`. `PlanningMixin._memory_query_variants(query)` generates query variants, `_memory_context(query)` assembles the context, and `_failure_lessons_note(goal)` adds prior failure lessons. The README's grounding rule applies here: recalled facts count only when a source excerpt contains them.

### 3.4 Stage 3 — Planning as a DAG

`PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)` produces a `Plan` of `Step` objects, each carrying a deliverable and acceptance criteria. `run_types.py` supplies `Plan`, `Step`, `RunReport`, `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, and the resolution helpers `_resolve_count`, `_resolve_critic_mode`, `_resolve_model_verifier_mode`, plus `_critic_wanted`, `_mentions_file`, `_model_verifier_wanted`, and `plan_is_reversible`. `MAX_REPLANS` bounds research-driven replanning, and `_SKILL_FULL_CHARS` bounds how much skill text is injected.

The DAG layer sits alongside. `DAGNode` and `DAG` provide `add`, `remove`, `modify(node_id, args, deliverable, depends_on)`, `reorder`, `snapshot`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, and `compute_levels`. `route_executor(node)` selects an executor per node; `relativize_paths(dag_dict, run_dir)` makes stored paths portable. Recall and adaptation use `dag_from_experience`, `adapt_dag(experience, new_goal, client)` with an assumption check (`_assumption_holds(assumption, old_goal, new_goal)`), and `compose_dags`/`combine_dags(dags, join)`. `GoalRunner._composed_plan(experiences, goal)` and `_propose_join_step(goal, dags)` handle the multi-DAG case; `_is_image_edit_goal(goal)` and `_fallback_image_edit_plan(goal)` provide a heuristic image-edit path.

Lexical adaptation lives in `adapt.py`: `distinctive_words`, `_word_map(old_goal, new_goal)`, `_replace_word`, `_replace_in_args`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience(experience, new_goal, client)`. Similarity gating uses `memory.experience.dag_similarity_threshold` and `goal_shape_for`. `DagStore` persists DAGs by `_goal_slug` with `_safe_id`, and offers `list`, `get`, `save`, `learn(goal, nodes)`, and `delete`.

### 3.5 Stage 4 — Sandbox execution

`Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)` runs a command with `run(command, env, input_text)`, returning a `SandboxResult` with `ok()`. `_apply_resource_limits` and `_bwrap_argv` implement bubblewrap confinement, `isolated()` reports whether isolation is genuinely in force, and `_interpreter_exposes` inspects the interpreter. Backends per the README: Modal Sandbox, Docker, subprocess, and a VM over SSH.

`ToolRegistry(workdir, sandbox, versioned_writes, network_available)` is "the only tools the loop executes directly": `call(name, args)`, `names()`, `ToolResult`, plus `_confined(workdir, name)` for path confinement and `_calc(expression)`. `ToolDispatchMixin` and `_normalize_shell_args` normalize incoming arguments, and `SIDE_EFFECT_TOOL_WORDS` together with `allowed_side_effect_tools` classify which tools are consequential. `agentic/tool_dispatch.py`, `capabilities/execution.py`, `chain.py`, and `extra_tools.py` extend dispatch; `system/goal_tools.py` and its `goal_tool_research`, `goal_tool_creation`, `goal_tool_mcp`, and `goal_tool_computer` modules supply the goal-scoped extras.

`DAGExecutor(dag, run_node, state, run_id)` executes the graph with crash-resume: `_dag_fingerprint` and `_checkpoint_key` identify state, `_get_checkpoint`/`_set_checkpoint`/`_clear_checkpoint`/`_clear_all_checkpoints` persist per-node results, `partial_results()` recovers what finished, `execute()` runs sequentially, `execute_parallel(max_workers)` fans out (with `resolve_parallel_workers`), `resume()` continues, and `_is_transient(exc)` distinguishes transient failures.

### 3.6 Stage 5 — Verification by code

`verify.py` is "verifier: evidence, not assertion." `verify_plan(workdir, deliverables, criteria)` runs `check_criterion(workdir, criterion)` over each criterion. Deliverables are read by `read_deliverable(path, head_chars)` with format-aware extractors — `_extract_pdf_text` (using `_pdf_literal_strings`, `zlib`), `_extract_office_text`, `_extract_binary_text` — resolved through `resolve_in_workdir` and `_relative_name`. Domain checkers include `budget_currency_criteria` (with `_ledger_total`, `_currency_cents`, `_currency_list`), `requested_shopping_item_criteria`, and `requested_exact_content_criteria`. `PlanRunMixin._execute_plan(goal, plan)` coordinates plan-wide validation, repair, and execution, importing exactly these checkers.

A model second opinion is optional. `_model_verifier_wanted` and `_resolve_model_verifier_mode` gate `agentic/verifier_model.py`; per the README, the model verifier is off by default. `critic.py` and `_critic_wanted` provide a separate optional critic pass. `cross_validate.py`, `plan_guard.py`, `image_guard.py`, and `validator.py` add further guarding.

### 3.7 Stage 6 — Repair of failed steps

Only failed steps are repaired, within `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` (three attempts for step repair per the README). `capabilities/repair.py` implements repair; `_failure_lessons_note` injects prior lessons; `_research_and_replan(plan, goal, spec)` replans when research changes the picture, bounded by `MAX_REPLANS`. `agentic/clef_recovery.py` and `checkpoint.py` participate in recovery paths.

### 3.8 Stage 7 — Human approval

`ApprovalGate(decide, timeout_seconds, policy).ask(kind, title, body)` returns a `Decision`. There is one decision card before any live action, and it fails closed on timeout — no decision means no live action. `interface/preapproval.py` and `preapproval_gate.py` handle up-front approval, `mode_stops.py` stops for mode transitions, and `run_control.py` supports run-level control. Per the README, approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

### 3.9 Stage 8 — Live execution, verification, rollback

Live execution runs "only what was approved," verifies, and rolls back on failure. `plan_is_reversible` and `capabilities/file_versions.py` (with `agentic/file_versions.py`) support versioned writes and reversal; `versioned_writes` is threaded through `GoalRunner` and `ToolRegistry`. `run_finalization.py`, `delivery_summary.py`, `artifact_inventory.py`, `result_delivery.py`, and `report.py` assemble the outcome; `RunReport` and `format_run_stats`/`format_duration`/`format_elapsed` render it.

### 3.10 Stage 9 — Learning

`DagStore.learn(goal, nodes)` saves the successful workflow. Skills move through `LifecycleStore` (`state`, `record_success`, `record_failure`, `record_learn`, `governor_check(name, max_learns_per_day)`), alongside `skill_library.py`, `skill_import.py`, and `skill_test_backend.py`. `run_learn_cycle(home, sandbox, governor_check, max_per_day)` is an idle consolidation pass over the library with `_consolidate(library, skills, auto_retire, survivor_note)`, `_keywords`, and `_signature`.

Memory records the run: `Memory.record`, `record_image`, `record_stm`, `record_episodic`, `remember`, `record_access`, `promote_to_ltm`, `record_summary`, and `forget`/`prune` with `retention.decay_score`, `is_grace_protected`, and `should_prune`. `Governor(home, max_calls, max_tokens, max_learns)` enforces file-based caps through `check` and `record`, failing closed.

### 3.11 Tool and skill acquisition

A tool plugin is a directory with a manifest and module files. `plugin_scan.py` supplies `scan_plugin`, `adoption_gate`, `plugin_tree_hash`, `sandbox_module_paths`, `BLOCKING_TYPES`, `SECRET_RE`, `NAME_RE`, `MAX_PLUGIN_BYTES`, and `ScanFinding`. `plugins.py` provides `preflight_plugin(source_dir)` returning a `Preflight(ok, plugin, findings, gate_findings, approved_hash, body, message)`, `ask_plugin_approval(gate, approve, preflight, context)` for the human decision, `commit_plugin` under a toolbox lock (`_toolbox_lock`), and `PluginRegistry` with `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `context_for`, `adopt`, and `call`. Adopted tools are usable immediately in the current run and every later goal. Only trusted skills enter plan prompts. `acquisition_governor.py`, `mcp_discovery.py`, `mcp_acquisition.py`, `tool_catalog.py`, `tool_discovery.py`, `capability_hub.py`, `capability_lookup.py`, and `capability_registry.py` extend the acquisition surface; `security_gate.py`, `security_probe.py`, and `security_rules/` hold the security layer.

### 3.12 Memory substrate

`Memory(home, embedder, store, entity_graph)` sits over store adapters in `stores.py`: `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore`, selected by `make_store` with the fallback order described in the README (existing/configured Qdrant, else SQLite+FAISS, else Qdrant, else plain SQLite; `AIDON_MEMORY_BACKEND` forces a choice). Retrieval is hybrid: `_cosine`, `_rrf` for reciprocal rank fusion, `_hybrid_search`, `retention_rank`, and `Hit` results; keyword vectors are used when FastEmbed/SPLADE is not enabled. `Point` carries the stored data; `Embedder` and `HashEmbedder` produce vectors.

### 3.13 Pipeline summary

```
goal (WebUI | CLI | WhatsApp | Slack | v1 API | MCP | trigger)
  → Config.load($AIDON_HOME/.env) → runtime helpers (memory, governor, gate, researcher, sandbox)
  → mode: Plan | Ask (InterviewRunner) | attached spec sheet | Execute
  → Spec.verify()
  → Researcher.research + Memory.recall_both   (sourced facts; excerpt-grounded)
  → PlanningMixin._plan → Plan(Step: deliverable, criteria) / DAG (validate, topological_order)
  → recall: DagStore + adapt_dag / compose_dags
  → DAGExecutor (checkpoints, parallel, resume) over ToolRegistry → Sandbox
  → verify_plan over deliverables (code); optional model verifier / critic
  → repair failed steps only (≤ MAX_ATTEMPTS / MAX_PLAN_REPAIRS); replan if needed
  → ApprovalGate.ask → Decision  (one card, fail-closed on timeout)
  → live execution of approved actions → verify → rollback on failure
  → learn: DagStore.learn, LifecycleStore, Memory.record*, Governor.record
  → RunReport / format_run_stats
```

---

## 4. Evaluation

The snapshot supports a capability inventory and a set of design properties. It contains **no benchmark results, no accuracy figures, and no latency or cost measurements**: `agentic/benchmark.py`, `agentic/eval.py`, `agentic/metrics.py`, `agentic/autonomy_metrics.py`, and `agentic/counting.py` appear in the tree listing but with no bodies and no accompanying results, and the README's demo video is marked "coming soon." We therefore report what is present and mark the gaps.

### 4.1 Capability inventory (from the snapshot)

| Capability | Evidence in the snapshot |
|---|---|
| Natural-language goal intake from four-plus surfaces | `webui.py`, `repl.py`, `messaging.py`, `whatsapp.py`, `slack_*`, `v1.py`, `mcp_server.py`, `triggers.py`, `scheduler_loop.py` |
| Guided interview producing a verified spec | `InterviewRunner.start_from_message`, `ensure_template`, `_save_spec`, `Spec.verify()` |
| Attached spec sheet as requirements | `Spec.parse_spec_sheet`, `load_attached_spec` |
| Sourced research with allowlist and redirect control | `Researcher(allowlist, grants, parallel_tools, allow_local, cache)`, `_NoRedirect`, `Source`, `ResearchReport` |
| Hybrid memory recall | `Memory.recall_both`, `_hybrid_search`, `_rrf`, `_cosine`, four store adapters |
| DAG planning with dependencies and criteria | `DAG.validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `DAGNode.to_dict/from_dict` |
| Workflow recall and adaptation | `dag_from_experience`, `adapt_dag`, `_assumption_holds`, `adapt_experience`, `dag_similarity_threshold` |
| DAG composition | `compose_dags`, `combine_dags`, `_propose_join_step`, `_composed_plan` |
| Crash-resumable graph execution | `DAGExecutor.checkpoint*`, `partial_results`, `resume`, `execute_parallel` |
| Multiple execution backends | `Sandbox(backend, allow_network, require_isolation)`, `_bwrap_argv`, Modal/Docker/SSH paths in README |
| Code verification of deliverables | `verify_plan`, `check_criterion`, PDF/office/binary text extractors |
| Domain-specific criteria checkers | `budget_currency_criteria`, `requested_exact_content_criteria`, `requested_shopping_item_criteria` |
| Bounded repair and replanning | `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `MAX_REPLANS`, `repair.py`, `_failure_lessons_note` |
| Human approval, fail-closed | `ApprovalGate.ask`, `Decision`, `_cli_gate`, `_scheduled_gate`, `preapproval_gate.py` |
| Capability acquisition with scanning and approval | `preflight_plugin`, `scan_plugin`, `adoption_gate`, `ask_plugin_approval`, `commit_plugin`, `plugin_tree_hash` |
| Skill lifecycle and consolidation | `LifecycleStore.state/record_*/governor_check`, `run_learn_cycle`, `_consolidate` |
| Budget enforcement | `Governor(max_calls, max_tokens, max_learns)`, `check`, `record` |
| Deterministic non-model paths | `FakeClient`, `_cli_gate`, `_scheduled_gate` |

### 4.2 Design properties the snapshot supports

**Verification is code, by default.** The verifier imports `zlib`, `zipfile`, and `Decimal`, and reads deliverables out of the workdir; a model verifier exists but is resolved through `_resolve_model_verifier_mode` and is off by default per the README. This is a stronger claim than "the model checks its own work," and it is checkable in the code.

**Isolation is reported, not assumed.** `Sandbox.isolated()` and `require_isolation`, together with the module docstring "run a command in an isolated workdir, or say so loudly," mean a backend that fails to confine is visible rather than silent.

**Timeouts and caps fail closed.** The approval gate takes a `timeout_seconds` and a `policy`; the governor is described as "file-based caps, fail closed"; the learn cycle takes a `governor_check` and `max_per_day`.

**Adaptation is gated on similarity.** `dag_similarity_threshold` and `goal_shape_for` gate reuse, and `_assumption_holds` compares old and new goals before an adapted DAG is trusted.

**Deterministic seams exist for testing.** `FakeClient` returns a fixed reply; `_cli_gate` and `_scheduled_gate` construct gates without an interactive human. These are affordances for reproducible runs, but the snapshot contains no test results, so we claim only that the seams are present.

### 4.3 What is not measured

Concretely, the snapshot gives no numbers for: token or call cost per goal; wall-clock duration; plan quality or repair rate; verification precision or recall; recall quality across memory backends; plugin adoption success rate; or the benefit of DAG reuse over fresh planning. The README asserts that reuse saves "tokens and calls," and that lightweight phases can use a fast model tier "to keep costs down," but these are design intentions, and no measurement accompanies them in the snapshot.

---

## 5. Limitations

**Experimental status and a ten-day build.** The README carries an `experimental` status badge, states that the codebase was written between October 26 and November 4, 2026, and notes that "not all planned agentic capabilities are implemented yet." The ROADMAP is described as what is built, what is not built, and what is "post-hackathon, NOT built, NOT demoed."

**Explicitly unbuilt items.** The README's future section lists: procedural 3D game-asset generation (only cube, sphere, and cylinder primitives exist — "a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet"); a dedicated live toolset as a subsystem distinct from sandbox tools (individual live tools such as YouTube and webcam exist); a stronger sandbox backend as a spike (a Tier-2 backend behind the isolation seam, with bubblewrap staying default "until the probes say otherwise"); deterministic plan validation (a canonical plan format plus a cross-file validator so that plan, ledger, and deliverables must agree by code before approval — not yet); and a biological simulation layer with a fruit-fly connectome, described as direction and a long-term open research question.

**Verification is criterion-shaped.** Code verification operates on deliverables in the workdir against criteria, using text extraction and a small set of domain checkers (currency ledgers, exact requested content, shopping items). A criterion that no extractor can read is not verified. The optional model verifier is off by default, and the cross-file plan/ledger/deliverables validator is listed as unbuilt.

**Bounded repair.** Repair is capped at three attempts and replanning at `MAX_REPLANS`; a step that keeps failing is not guaranteed to converge.

**Approval is a single gate.** One decision card precedes live action and fails closed on timeout. Fail-closed means a timeout blocks progress as well as unsafe actions — safe, but not always productive.

**Adaptation is partly lexical.** `adapt.py` centers on distinctive words, a word map, and substitution into node text and args, with model-assisted paths (`adapt_dag(experience, new_goal, client)`, `adapt_experience`) and an assumption check on top. Adaptation quality depends on goal shape and similarity thresholds.

**Optional retrieval components.** Learned sparse retrieval requires FastEmbed/SPLADE; without it, keyword vectors are used. Embedding backends and vector stores differ in capability, and the fallback chain (Qdrant → SQLite+FAISS → plain SQLite) means the deployed configuration determines retrieval behavior.

**Isolation depends on the backend.** Bubblewrap is the default local confinement mechanism; Modal, Docker, and SSH backends each carry their own trust boundary, and `_network_available(execution_backend, sandbox)` shows that network reachability is backend-dependent.

**Local, self-hosted deployment.** "Aidon has no central Aidon-hosted service." Selecting Modal sends the configured sandbox workdir to Modal, and integrations such as Fish Audio, Gmail, or Slack send their required data to their providers. Keys live in local configuration outside the repository.

**Heuristic branches.** `_is_image_edit_goal` and `_fallback_image_edit_plan` are heuristic paths for a specific goal class.

**No reported measurements.** As stated in §4.3, the snapshot contains no benchmark results.

---

## 6. Conclusion

Aidon is a complete, if experimental, ordering of familiar agent parts into a goal-execution pipeline whose organizing principle is that nothing goes live unproven. A goal stated in plain language becomes a verified spec through an interview or a spec sheet; sourced research and excerpt-grounded recall supply context; a planner emits a DAG of steps with dependencies, deliverables, and acceptance criteria; the graph executes in a sandbox with checkpoints and bounded, step-local repair; a code verifier reads the actual deliverables; one human decision card, failing closed on timeout, gates live action; and the DAG, skills, and memory are persisted so the next similar goal adapts rather than replans from scratch. The snapshot's contribution is architectural: a verified-spec intake, a DAG that is both the execution unit and the learning unit, verification by code with an optional model opinion, an acquisition path from plugin directory to adopted tool under human approval, and fail-closed budgets throughout. What it does not yet contain is measurement — the evaluation harnesses are present in the tree, the results are not, and the honest summary of Aidon at this commit is a well-structured system whose claims are structural rather than empirical.

---

## References

1. **Aidon repository README**, `OppaAI/Aidon`, commit `5ecbbdec`, 2026-11-04. Pinned snapshot document: project description, the four hackathon capabilities, the seven-step goal pipeline, quickstart, model and supporting-stack listings, `src/` layout, and the post-hackathon future section. Cited throughout as the primary source for stated capabilities, model roles, backends, and the grounding and approval rules.
2. **Aidon source tree listing** (`src/`, vendor and static excluded). Pinned snapshot document enumerating the five groups — `agentic/`, `capabilities/`, `interface/`, `memory/`, `social/`, `system/` — plus `docker/` and `compose.yaml`. Used in §2, §3, and §4 to establish which modules exist; module names alone are treated as evidence of presence, not of behavior.
3. **Aidon core structure snapshot (v1)**: imports, classes, and function signatures with no bodies for 24 flow-critical modules — `system/{main,model_client,config,runtime}.py`, `agentic/{loop,interview,spec,research,planning,dag,adapt,dag_executor,plan_run,verify,dag_store,learn_cycle,governor}.py`, `memory/{memory,stores}.py`, `capabilities/{sandbox,tools,plugins,skill_lifecycle}.py`, and `interface/approval.py`. Cited for all behavioral claims in §3 and for the design properties in §4.2.
4. **`docs/FEATURES.md`** — the four hackathon capabilities and Mermaid workflow diagrams. Referenced by [1]; not included in the snapshot.
5. **`docs/ARCHITECTURE.md`** — run order, components, storage, and security boundaries. Referenced by [1]; not included in the snapshot.
6. **`docs/USAGE.md`** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP. Referenced by [1]; not included in the snapshot.
7. **`docs/CONFIGURATION.md`**, **`docs/INSTALLATION.md`** — models, `.env`, the Aidon home; prerequisites, setup, and launch. Referenced by [1]; not included in the snapshot.
8. **`docs/SECURITY.md`** — trust boundaries and safe operation. Referenced by [1]; not included in the snapshot.
9. **`docs/ROADMAP.md`** — what is built, what is not built yet, and what is post-hackathon. Referenced by [1]; relied on indirectly through the future section of [1] in §5.
10. **`demo/assets/index.html`** — the standalone Aidon intro deck; the 3-minute YouTube demo is listed as "coming soon" in [1]. Cited in §4.3 regarding the absence of reported results.
11. **Aidon DeepWiki documentation** (`deepwiki.com/OppaAI/Aidon`), linked from [1]. Cited as a documentation surface only.
12. **`src/system/main.py`, `src/system/config.py`, `src/system/runtime.py`, `src/system/model_client.py`** — entry point, configuration, runtime construction, and the model client interface. In [2] and [3].
13. **`src/agentic/`** — goal loop, planning, DAG, adaptation, DAG store and executor, plan execution, verification, research, interview, spec, governor, learn cycle, and the remaining modules listed in [2]. In [2] and [3].
14. **`src/memory/`** — memory framework, store adapters, embeddings, retention, redaction, entity graph, KB, experience, and extraction. In [2] and [3].
15. **`src/capabilities/`** — sandbox, tools, plugins and scanning, skill lifecycle, and the capability modules listed in [2]. In [2] and [3].
16. **`src/interface/`** — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval and preapproval, run control, and report delivery. In [2] and [3].