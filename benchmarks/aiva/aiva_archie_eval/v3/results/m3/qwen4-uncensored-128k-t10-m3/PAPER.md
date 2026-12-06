# Aidon: Human-Gated Goal Execution with Adaptive DAGs, Code-Borne Verification, and Growable Capabilities

**PAPER.md — for commit `5ecbbdec`, snapshot dated 2026-11-04**

---

## Abstract

Aidon is an experimental, self-hosted autonomous agent for safe, verifiable goal execution, written from scratch over a ten-day window (26 October – 4 November 2026) for the Meta Global AI Developer Hackathon. A user states a goal in plain language — in a web client, over WhatsApp or Slack, or on the command line — and Aidon drives the goal to completion without the user writing a prompt chain or a workflow. The system selects an intake mode (Plan, Ask-interview, attached spec sheet, or straight-through Execute), can interview the user until a verified specification is produced, and performs grounded research in which a claim is admitted only when a fetched source excerpt contains it. The goal is compiled into a directed acyclic graph of steps carrying dependencies, deliverables, and acceptance criteria. That graph executes first inside an isolated workdir, is verified by reading the produced artifacts and checking criteria in code, and repairs only the failed steps under a bounded attempt budget. A single approval decision card is presented before any live action and fails closed on timeout; approved work is then executed, re-verified, and rolled back on failure. Ledger modules bound calls, tokens, and learning events. Memory (SQLite + FAISS, with Qdrant and plain SQLite fallbacks) plus a file-based DAG library let eligible successful workflows be recalled, generalized, and adapted to new goals over time. Plugins and skills are drafted, sandbox-tested, statically scanned, adopted only on human approval, and move through a candidate → validated → trusted lifecycle, with only trusted skills reaching plan prompts. This paper describes the architecture, the pipeline, and what the snapshot does and does not establish, including its evaluation gaps.

---

## 1. Introduction

### 1.1 The problem

The README states Aidon's motivating problem plainly: many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. The proposed resolution is inversion — let the agent work out the workflow for completing its user's goal, while using as little time and tokens as possible. The user supplies intent in natural language; the agent supplies structure, capability, and evidence.

Inverting the division of labour creates three distinct problems, each of which the README surfaces as a capability rather than as an aside:

1. **Specification.** A natural-language goal is underdetermined. Either the agent guesses, or it asks. Guessing produces plausible-but-wrong work; unbounded interviewing produces friction. Aidon's answer is a mode choice with a verified artifact at the end of it.
2. **Capability.** A one-goal agent is a script. Aidon's answer is a tool/skill/plugin subsystem through which the agent drafts new capability for itself, tested and adopted under human consent, so that a capability obtained once is available in the current run and in every later goal.
3. **Trust.** An autonomous agent that writes files, calls APIs, and publishes output can do damage. Aidon's answer is a layered gate: sandbox before live, code-borne verification, bounded repair, a fail-closed human decision card before any consequential action, ledger caps, and rollback — "so the agent's autonomy never outruns its owner's consent."

A fourth problem is economic: repeated planning work. Aidon's answer is to persist the DAG alongside new skills and reuse and adapt it for similar goals, which the README describes as saving tokens and calls.

### 1.2 Contributions

As described by the snapshot, Aidon contributes:

- **A mode-aware intake front end** (`src/agentic/interview.py`, `src/agentic/spec.py`) in which the interview is conducted *in chat, not in cards*, and terminates in a `Spec` that has been verified against a template with placeholder slots.
- **Evidence-gated research** (`src/agentic/research.py`): a `Researcher` constrained by allowlists, redirect guards, grants, and a cache, producing `ResearchReport` objects of `Source`-backed facts — "facts with sources, not model assertions."
- **An adaptive DAG representation** (`src/agentic/dag.py`, `dag_executor.py`, `dag_store.py`, `adapt.py`) that is editable, topologically ordered, validated in two strictness levels, checkpointed with crash-resume, saved to a file library, and *adapted by task rather than replayed blindly*.
- **A verifier that reads artifacts** (`src/agentic/verify.py`) rather than trusting a model's report, including format-specific text extraction (PDF, office documents, binary), numeric currency arithmetic against ledgers, and requested-content budget checks.
- **A human-gated execution discipline** (`src/interface/approval.py`, `src/agentic/governor.py`, `src/capabilities/skill_lifecycle.py`) with a single approval card per consequential action, fail-closed on timeout, per-conversation file-based caps, and skill lifecycle states.
- **A model-agnostic client layer** (`src/system/model_client.py`) with four interchangeable clients behind one interface, including a `FakeClient` for deterministic testing.

### 1.3 Self-assessment

The README and its badges label the project honestly: *experimental*, under active development, built in ten days, "with components continuing to be tested as more features are added and deployed," and explicitly — "not all planned agentic capabilities are implemented yet." The snapshot pins the repository and its structure but reports **no benchmark numbers, no accuracy figures, and no latency or cost measurements**. Section 5 accordingly separates *what the code exhibits* from *what has been measured*, and states the measurement gaps rather than filling them.

### 1.4 Paper map

Section 2 places Aidon against general approaches to autonomous agents. Section 3 walks the goal-execution pipeline from utterance to completion. Section 4 covers memory, safety, and governance. Section 5 evaluates. Section 6 gives limitations. Section 7 concludes.

---

## 2. Related Work

The survey here is deliberately general: the snapshot cites no literature, and this paper invents none.

**Prompt-driven tool loops.** The dominant pattern is a single conversational model plus a tool registry, iterating until the model declares the task done. Aidon keeps this loop — `run_react(client, messages, tools)` is a top-level function in the goal loop, and `ToolRegistry` is documented as "the only tools the loop executes directly" — but wraps it in structure: a plan artifact, a graph, a verification pass, an approval gate, and a ledger. Tool use is confined to the sandbox tier.

**Single-shot planning.** Plan-then-execute systems emit a plan and follow it. Aidon's plan is a DAG rather than a list, with per-node deliverables and acceptance criteria, and it supports node-level edits (`modify`, `reorder`), composition (`compose_dags`, `combine_dags`, `_propose_join_step`), and budget-aware replanning (`_research_and_replan`, plausibly under `MAX_REPLANS` and `MAX_PLAN_REPAIRS` constants, whose values are not visible in the structure snapshot).

**Self-extending agents.** Agents that write their own tools typically do so and then trust them. Aidon interposes a pipeline: preflight, sandbox test, static scan (`plugin_scan` with blocking finding types, size caps, a plugin name pattern, and a secret pattern), and adoption under `ask_plugin_approval`. Skills progress candidate → validated → trusted, and only trusted skills enter plan prompts.

**Hybrid retrieval-augmented memory.** Standard dense-vector RAG plus optional sparse fast Retrieval and SPLADE keyword vectors, fused by reciprocal rank fusion (`_rrf`) and cleaned by retention/decay scoring (`decay_score`, `is_grace_protected`, `should_prune`). What distinguishes Aidon is the injection discipline: plan-time recall is filtered so facts enter "only if a source excerpt contains them."

**Workflow induction and reuse.** After successful runs, Aidon asks whether the workflow is worth keeping. `DAG.from_experience`, `dag_similarity_threshold`, `goal_shape_for`, and `adapt_dag` implement recall-then-adapt rather than replay: word-level generalization maps the old goal onto the new one (`distinctive_words`, `_word_map`, `_replace_in_args`), assumption retention is checked (`_assumption_holds`), and tools/skills are re-adapted (`adapt_tools_skills`).

**Self-management and oversight.** Human-in-the-loop agent frameworks generally present approval as a notification. Aidon treats the gate as a blocking, policy-carrying object (`ApprovalGate(decide, timeout_seconds, policy)`) that fails closed, replicable across surfaces, with `preapproval_gate` and scheduler gates suggesting a uniform gate abstraction. Ledger governance (`Governor.check`, `record`) makes call, token, and learn budgets persistent and file-based rather than in-process.

**Hosting posture.** The snapshot emphasizes self-hosting: no central Aidon-hosted service, the app and WebUI run on the owner's machine or server, keys stay in local configuration outside the repository, and Modal is used only when selected.

The general research direction listed as future work — a biological simulation layer exploring bio-inspired circuits, reinforcement signals, and emergent decision-making — is flagged in the README as direction only, not built.

---

## 3. Method: the Goal-Execution Pipeline

This section follows one goal from utterance to completion. Module paths are from the pinned tree; signature-level detail is from the structure snapshot.

### 3.1 Entry, configuration, and runtime assembly

`src/system/main.py` is the command line. `main(argv)` builds a parser via `cli_parser.build_parser`, may hand off to `cli_webui.run_webui`, and otherwise drives `agentic.loop.GoalRunner`. Three shell entry points are documented: `./setup.sh` (followed by filling endpoint, key, and model name into `$AIDON_HOME/.env`), `./launch.sh` for the WebUI at `http://127.0.0.1:8765/`, `./launch.sh --cli` for conversational command-line chat, and `./launch.sh goal "..."`. `python -m src.system.main goal "..."` is equivalent. `docker/` and `compose.yaml` provide container images with standard, development, desktop, and clean-home profiles.

`Config.load(home)` reads the environment and `.env` into a dataclass, exposing `workdir()`, `library_dir()`, `ingest_path()`, `ensure_home()`, plus `_env_int`/`_env_float` scalars and a `_tool_posture()` posture value. `default_home()` and `load_dotenv(path)` close out configuration.

`src/system/runtime.py` assembles the rest, and is shared by CLI and service startup:

| Helper | Role |
|---|---|
| `_make_memory(config)` / `_LazyMemory` | Memory framework, constructed lazily on first attribute use |
| `_cli_gate(home, timeout_seconds, conversation_id)` | Approval gate bound to a conversation |
| `_scheduled_gate(sandboxed)` | Gate for scheduler-initiated runs |
| `_make_governor(config, budget_key)` | Ledger governor |
| `_make_web_researcher(config, conversation_context)` / `make_deep_researcher(config)` | Research subagents |
| `_run_workspace(config, run_id)` / `_run_sandbox(config, run_id)` | Execution target selection |
| `_network_available(execution_backend, sandbox)` | Network availability probe for the chosen backend |
| `_startup_style(kind, text)` | Startup presentation |

### 3.2 Surfaces and the conversation channel

`src/interface/` holds WebUI (with auth, settings pages, runs, workflows, labs, studios, capabilities, and data submodules), `repl.py` for command-line chat, `messaging.py` with `whatsapp.py`, `slack_inbound.py`/`slack_inbox.py`/`slack_polling.py`, `v1.py` for the versioned API, an MCP server and client with OAuth, `triggers.py` and `scheduler_loop.py`, `run_control.py`, `report.py`, `result_delivery.py`, `reply_delivery.py`, `phrasing.py`, `preapproval.py`/`preapproval_gate.py`, `mode_stops.py`, `surfaces.py`, and `factory_page.py`. The same conversation is therefore addressable from chat, WhatsApp, Slack, or the CLI, and `approve`/`reject` replies are accepted from WhatsApp or Slack, with incoming text re-entering conversation and memory.

### 3.3 Model layer: one interface, many models

`ModelClient` defines `chat`, `chat_stream`, and `chat_response(messages, sampling, tools)`. Four implementations sit behind it:

- **`HttpModelClient(api_base, api_key, model, timeout)`** — the remote agentic route (Muse Spark Open on Baseten), with `_payload`, `_content`, and `_stream_payload`.
- **`NativeModelClient(endpoint, model, timeout, think, num_ctx)`** — the native chat API with thinking-effort and context knobs, in the family the README attributes to local Ollama (Llama 3.2) for front-end conversational turns.
- **`MetaModelAPIClient(api_key, model, endpoint, timeout)`** — with `client_for_config(config)` as a factory, covering Meta's Model API used for optional image generation and transcription, and SAM for video segmentation.
- **`FakeClient(reply)`** — returns a fixed reply; the deterministic test double that makes the loop exercisable without any endpoint.

Shared machinery includes `Message`, `ToolCall`, `ChatResponse`, connection pooling via `_KeepAlive` (per-origin connection reuse with explicit `drop`), tool-call parsing in both native and OpenAI shapes (`parse_native_tool_calls`, `parse_openai_tool_calls`), and `estimate_tokens` for ledger accounting. `image_message` and `image_file_message` carry multimodal turns.

Routing are handled by modules named `router.py`, `semantic_router.py`, `clef_router.py`, and `clef_client.py` — consistent with the README's description of Clef 9B (Modal-served) as handling compact routing and ranking decisions such as intent routing and workflow selection. The structure snapshot exposes their signatures' names only, so behaviour is described here at the level the README states.

### 3.4 Intake: modes and the interview-to-spec path

`GoalRunner.run(goal, spec, research_report, live_actions)` accepts an already-parsed spec, so mode selection happens upstream. Four modes are documented:

- **Plan** (default) — plan and execute directly from the goal.
- **Ask** — a guided interview that turns chat answers into a verified spec.
- **Attached spec sheet** — requirements supplied by the user; `InterviewRunner.load_attached_spec(sheet_text, approve)` parses it.
- **Execute** — run straight through.

`InterviewRunner(client, home, memory, gate, conversation_id, max_questions)` conducts the interview. `start_from_message(message, ask, approve, use_memory)` seeds it; `ensure_template()` materializes the spec sheet template; `_prefill(spec, previous)` and `_goals_related(new_goal, prev_goal)` carry forward context from related prior goals; exchanges accumulate through `_record_exchange(role, text, exchanges)` and are answered through `_reply(messages)`; the result is stored by `_save_spec(spec)`. The interview is explicitly conversational — its docstring reads "in chat, not in cards."

`src/agentic/spec.py` defines `Spec` with `verify()` (the "verified spec"), `to_dict`/`from_dict`, rendering as `spec_sheet` / `spec_sheet_md`, a `PLACEHOLDERS` table and a `SPEC_SHEET_TEMPLATE`, `parse_spec_sheet(text)` for round-tripping a sheet back into a `Spec`, and `_parse_budget(text)` so that budget expressed in prose becomes a numeric bound. `interview_store.py` and `pattern_storage`-adjacent modules persist interview state; `capability_interview.py` and `capability_triage.py` show up in the goal-loop imports as *capability* triage, feeding a `triage_note` into planning, which suggests their role without the snapshot showing it.

### 3.5 Recall before plan

The memory framework is constructed lazily and consulted before planning. `PlanningMixin._memory_context(query)` does the work, using `_memory_query_variants(query)` to broaden the query. Recall reaches memory through `Memory.recall(collection, query, limit, graph)` and `Memory.recall_both(query, episode_limit, knowledge_limit)`; `conversation_context(conversation_id, max_exchanges)` and `conversation_history` supply threaded context; `graph` connects recall to `entity_graph.py`.

### 3.6 Grounded research

`Researcher(timeout_seconds, allowlist, grants, parallel_tools, allow_local, cache)` performs web research, exposing `fetch(url)` and `research(question, urls, claims)` and returning `ResearchReport` objects composed of `Source` records (`to_dict` serializable). `_NoRedirect.inspect_redirect` is a redirect guard; `memory.kb.strip_html` normalizes fetched HTML; `research_cache.py` supports `research_cache`, and `deep_research.py` / `research_agents.py` back `make_deep_researcher`. The rule that distinguishes Aidon's research from prose generation is stated in the README: facts enter "only if a source excerpt contains them." Research is invoked over quality of `force_web`, `web_research`, and `research_mode` (a `GoalRunner` argument), and `planning.PlanningMixin._research_and_replan(plan, goal, spec)` can replan when research changes the shape of the goal. YouTube search, metadata, and transcripts live in `src/social/youtube.py`, `youtube_transcript.py`, and `youtube_upload.py`.

### 3.7 Plan construction

`PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triang_note)` — precisely, `_plan(goal, failure_context, spec, research_context, skill_full, triage_note)` — composes the plan from all the preamble above, subject to a `_SKILL_FULL_CHARS` budget on the skill text injected into the prompt, so only the skills admitted to plan prompts (trusted ones) consume context. `_failure_lessons_note(goal)` injects prior failure lessons from `memory/failure_lessons.py`. Specialized plan families are visible: `_fallback_image_edit_plan(goal)` and `_is_image_edit_goal(goal)` guard the image-editing path, where generation is approval-gated and credit-aware (`image_guard.py`, `modal_images.py`).

### 3.8 DAG representation and editing

A plan is not a list; it is a `DAG`. `DAGNode` carries identity, args, deliverable, and dependencies and serializes with `to_dict`/`from_dict`. The `DAG` class offers:

- `validate()` and `validate_strict()` — two validation levels;
- `topological_order()` and `compute_levels(items)` — ordering and parallelism levels;
- `to_plan_steps()` — projection into the `Plan`/`Step` shape used by the runner;
- `snapshot()` and mutation verbs: `add(node)`, `remove(node_id)`, `modify(node_id, args, deliverable, depends_on)`, `reorder(node_id, before_id)`;
- `relativize(run_dir)` and module-level `relativize_paths(dag_dict, run_dir)` — paths rewritten relative to the run directory so a DAG stays portable across workdirs;
- `route_executor(node)` — per-node routing of where a node runs (its location in `dag.py`'s import graph makes this the executor-seam decision function);
- `compose_dags(dags)` and `combine_dags(dags, join)` — joining sibling DAGs, paired in the runner by `_propose_join_step(goal, dags)`.

`DagStore(home)` (`dag_store.py`) is a file-based DAG library "for the WebUI DAG editor" with `list_dags`, `get`, `save(dag_id, goal, nodes, memory, merge, layout)`, `learn(goal, nodes)`, and `delete`, plus `_goal_slug`/`_safe_id` for id hygiene and `dag_similarity_threshold` for near-duplicate guarding. `DagStore.learn` is the mechanism behind post-run workflow capture.

### 3.9 Sandbox execution

`Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)` runs a command in an isolated workdir and returns `SandboxResult` (`ok()`). Limits are applied by `_apply_resource_limits()`; the bwrap path is built by `_bwrap_argv(command, env)`; `isolated()` reports whether isolation is actually in force, and `_interpreter_exposes()` checks whether an interpreter leaks it — matching the module docstring's insistence that a non-isolated sandbox "say so loudly" rather than fail silently. `require_isolation` lets a profile demand isolation. Documented backends are **Modal Sandbox, Docker, subprocess, bubblewrap, and SSH to a VM the owner operates**; the README describes a spike for a stronger Tier-2 backend behind the isolation seam, with bubblewrap staying the default "until the probes say otherwise," and `security_probe.py` implements the probing side.

`ToolRegistry(workdir, sandbox, versioned_writes, network_available)` is "the only tools the loop executes directly," exposing `call(name, args)` and `names()`. Structural checks include `_confined(workdir, name)` — confinement of a tool's target path within the workdir — and `_calc(expression)`. `versioned_writes` makes file writes versioned (`file_versions.py`), and `network_available` gates network-capable tools.

### 3.10 DAG execution and crash-resume

`DAGExecutor(dag, run_node, state, run_id)` executes the graph. Checkpoints are keyed per node (`_checkpoint_key(node_id)`) and gated by a DAG fingerprint (`_dag_fingerprint()`) and an identity check (`_ensure_identity()`), so stale checkpoints from a different graph shape cannot be resumed. `execute()` runs serially, `execute_parallel(max_workers)` runs by levels via `resolve_parallel_workers(max_workers)`, and `resume()` reattaches after a crash using `_get_checkpoint`/`_set_checkpoint`/`_clear_checkpoint`/`_clear_all_checkpoints`; `partial_results()` returns what completed. `_is_transient(exc)` distinguishes retryable failures from real ones.

### 3.11 Verification: evidence, not assertion

`src/agentic/verify.py` is the core trust claim. `verify_plan(workdir, deliverables, criteria)` takes the plan's deliverables and acceptance criteria and checks them against the actual files, with `resolve_in_workdir(workdir, name)` and `check_criterion(workdir, criterion)` as primitives and `read_deliverable(path, head_chars)` for inspecting outputs. Content is extracted per format — `_extract_pdf_text` with `_pdf_literal_strings` for PDFs, `_extract_office_text` for office documents, `_extract_binary_text` for opaque binaries, using `zipfile` and `zlib` — so verification does not depend on a model's claim about what it produced.

Domain criteria are automated:

- `budget_currency_criteria(goal, deliverables, workdir)` uses `_ledger_total`, `_currency_cents`, and `_currency_list` (`Decimal`-based) to check money/quantity assertions against ledger artifacts — an arithmetic check, not a prose check;
- `requested_shopping_item_criteria(goal, deliverables, workdir)` checks requested items against a deliverable;
- `requested_exact_content_criteria(goal, deliverables)` checks specifically requested content.

An **optional model second opinion** exists (`verifier_model.py`, `_model_verifier_wanted`, `_resolve_model_verifier_mode`; a `critic.py`/`_critic_wanted`/`_resolve_critic_mode` path), and the README states plainly that it is **off by default**. `cross_validate.py` in `src/capabilities/` supports cross-checking.

### 3.12 Repair, and the attempt bounds

Failed steps are repaired, not the whole plan. `PlanRunMixin._execute_plan(goal, plan)` coordinates plan-wide validation, repair, and execution; `capabilities/repair.py` performs step repair; `clef_recovery.py` and `clef_validate.py` appear on the decision-model side. The README fixes three bounds in prose and structure: **work runs in the sandbox first; verification is by code; only failed steps are repaired, at most 3 attempts**. The corresponding constants are `run_types.MAX_ATTEMPTS` and `run_types.MAX_PLAN_REPAIRS`, with `planning.MAX_REPLANS` governing replanning; their numeric values sit in module bodies and are not visible in the structure snapshot, so the value 3 is cited from the README and the constants are named without asserting their values. `plan_is_reversible(plan)` determines whether rollback is safe, and `file_versions.py`, `checkpoint.py`, and `run_types.Step` supply the versioning that makes repair and rollback possible.

### 3.13 The approval gate

`ApprovalGate(decide, timeout_seconds, policy)` with a `Decision` type is the human decision point: `ask(kind, title, body)` blocks (a `threading` primitive is imported) until a decision arrives or `timeout_seconds` elapses, and **fails closed on timeout** — no decision is treated as approval-with-nothing. Gates are per-conversation (`_cli_gate`), per-schedule (`_scheduled_gate`), and parameterizable by `policy`; `GoalRunner` carries a `gate` plus `gate_context` and an `allowed_side_effect_tools` list, and `run_types.SIDE_EFFECT_TOOL_WORDS` supplies the words that mark a tool as side-effecting. `preapproval.py`/`preapproval_gate.py` precede it, and `approval_callback` is threaded into `PluginRegistry.call`, meaning **plugin invocation can itself request approval**. Approvals may be given by replying `approve` or `reject` on WhatsApp or Slack, and through the WebUI (`webui_runs.py`) or `v1.py`. README's formulation: "one decision card before any live action."

### 3.14 Live execution, re-verification, rollback

Live execution runs only what was approved, re-verifies, and rolls back on failure. `run_types.plan_is_reversible`, `file_versions.py`, `capabilities/repair.py`, and the `live.py`/`execution.py` capability modules carry this path, with `live_actions` threaded through `GoalRunner.run(...)`. The README's live tool examples are YouTube and webcam (`webcam.py`).

### 3.15 Learning: persisting the graph and the skills

`RunFinalizationMixin` closes the run, and `src/agentic/dag_store.py`/`dag_store.save`/`learn` persist eligible successful workflows, with `memory/experience.py` and `DAG.dag_from_experience` supplying the recall side. `RunReport` and `format_run_stats`/`format_run_stats` produce the run's statistics, and `delivery_summary.py`, `run_finalization.py`, `report.py`, `task_lines`/`step_lines.py`, and `tracing`/`trace.py` surface the result to the user.

`DAG.adapt_dag(experience, new_goal, client)` then adapts rather than replays, with the token-level machinery in `src/agentic/adapt.py`: `goal_shape_for` and `dag_similarity_threshold` decide similarity; `generalize_nodes(nodes, old_goal)` abstracts specific values out; `instantiate_template(template, new_goal)` re-instantiates; `adapt_tools_skills(experience, new_goal)` re-points tools and skills; `_word_map`, `_replace_word`, `_replace_in_args` do word-level substitution using `distinctive_words`; and `_assumption_holds(assumption, old_goal, new_goal)` drops or keeps node assumptions. `GoalRunner._composed_plan(experiences, goal)` and `_propose_join_step(goal, dags)` consume the recall pool, and swarms of tools appear in `swarm.py`, `research_agents.py`, and `modal_workers.py`.

### 3.16 Capability growth: plugins and skills

`PluginRegistry(home)` (`src/capabilities/plugins.py`) owns the tool/skill/plugin system, and a plugin is a directory containing a manifest and module files. The adoption path is:

1. **Preflight** — `preflight_plugin(source_dir)` runs `scan_plugin` over the tree and produces a `Preflight(ok, plugin, findings, gate_findings, approved_hash, body, message)` where each `ScanFinding` is one of a set of `BLOCKING_TYPES` governed by `NAME_RE` (a name pattern), `SECRET_RE` (a secret pattern), and `MAX_PLUGIN_BYTES` (a size cap), interpreted through `_capability_policy`.
2. **Sandbox test** — approved plugins are tested first, via `sandbox_module_paths` and the `skill_test_backend.py`/`plugin_generation.py` backends, with the agent drafting candidate plugins.
3. **Human approval** — `ask_plugin_approval(gate, approve, preflight, context)` presents the card.
4. **Commit** — `commit_plugin(registry, source_dir, preflight, memory, conversation_id, test_evidence)` under a `_toolbox_lock`, recording in memory so the plugin's tools are usable in the current run and in every later goal. `plugin_is_adopted` and `_existing_approved_plugin` with `adoption_gate` re-verify adoption against the recorded `plugin_tree_hash` — a re-adoption guard against post-approval drift.

`PluginRegistry.load_all()` loads plugins from home at startup; `tool_names()` and `tool_owner(name)` attribute tools; `skill_texts()` plus `_trusted_skill_stems()` selects the trusted skills injected into plan prompts; `call(name, args, ctx, context_factory, sandbox, attachments, approval_callback, execution_backend)` dispatches plugin tools; `context_for(name, home, sandbox, network_available)` builds per-plugin contexts; and `adopt(...)` runs the full path with `tool_posture`, `kernel_mode`, and `test_backend_factory`. Generation and acquisition helper modules sit in `src/system/` (`goal_tool_creation.py`, `goal_tool_research.py`, `goal_tool_mcp.py`, `goal_tool_computer.py`, `goal_tools._goal_extra_tools`) and in `src/capabilities/` (`toolbox`-side `tools.py`, `extra_tools.py`, `skill_import.py`, `skill_library.py`, `mcp_acquisition.py`, `mcp_discovery.py`, `registry.py`, `registry_db.py`, `tool_catalog.py`, `tool_discovery.py`, `chain.py`, `install.py`, `capability_hub.py`, `capability_registry.py`, `capability_lookup.py`, `acquisition_governor.py`).

`LifecycleStore(home)` (`src/capabilities/skill_lifecycle.py`) stores the skill state machine with `state(name)`, `record_success(name)`, `record_failure(name)`, `record_learn(name)`, and `governor_check(name, max_learns_per_day)`; the README names the states **candidate → validated → trusted**. `SecurityGate`/`security_rules/` and `security_probe.py` cover the security-gate side; `_normalize_shell_args` (in `ToolDispatchMixin`) normalizes shell invocations before dispatch.

`run_learn_cycle(home, sandbox, governor_check, max_per_day)` (`learn_cycle.py`) is an *idle* self-improvement cycle over the skill library: it derives `_signature(skill)` and `_keywords(text)`, consolidates with `_consolidate(library, skills, auto_retire, survivor_note)` — which can auto-retire skills and leave a note for survivors — under a per-day cap.

### 3.17 Memory substrate

`Memory(home, embedder, store, entity_graph)` writes and reads points across `COLLECTIONS` from `memory/stores.py`. Writes: `remember(text)`, `record`, `record_with_vector`, `record_image(collection, image_path, description, payload)` (with the embedder handling image text), `record_stm(role, text, attachments, conversation_id)` for short-term conversation, and `record_episodic(...)` for episodes. Reads: `recall`, `recall_both`, `forget_search`, `conversation_history`, `conversation_context`, plus `list_points`/`iter_points` for inspection. Lifecycle: `record_access(point_id)` for retention ranking, `promote_to_ltm(episodic_point, kind)` with `_mark_promoted` for episodic→long-term promotion, `prune(collection)` and `forget` under retention scoring (`decay_score`, `grace_protected`, `should_prune`, `now_iso`), and `record_summary` for summarized conversation history.

`make_store(home, dim)` (`stores.make_store`) selects the backend. Four adapters share one interface — `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore` — with hybrid search implemented as cosine similarity (`_cosine`) fused with sparse/keyword retrieval by reciprocal rank fusion (`_rrf`, `_hybrid_search`) and ranked by `retention_rank(hits, limit)`. `SQLiteFaissStore` maintains FAISS indexes per collection with `_make_index`, `_normalized`, `_rebuild_index`, `_sparse_from_text`, and atexit-safe client cleanup. Selection follows the README: a configured or existing Qdrant store is preserved, otherwise SQLite+FAISS is preferred, falling back to Qdrant and then plain SQLite; `AIDON_MEMORY_BACKEND` forces a choice. Embeddings come from `EmbeddingGemma 2` loaded locally through Sentence Transformers and PyTorch, with `HashEmbedder` as a fallback and `keyword_sparse_vector`/`sparse_weights` providing keyword vectors when learned sparse retrieval (FastEmbed/SPLADE) is not enabled. Neighbouring memory modules are `kb.py` (knowledge base and `strip_html`), `docstore.py`, `library.py`, `conversations.py`/`conversations_db.py`, `explain`-adjacent `extraction.py`, `model_summary.py`, `redaction.py`, `scoring.py`, `ingest.py`, and `memory/extras`/`memory_extras.py`.

### 3.18 Governance, budgeting, tracing, and run control

`Governor(home, max_calls, max_tokens, max_learns)` is file-based and **fails closed**, keyed by `conversation_id`: `check(conversation_id, calls, tokens, learns)` before spending and `record(...)` afterwards. Per-conversation counters persist across process restarts, which is what makes caps meaningful over time. `Budgets`/`budgets.py` and `unsigned_callback`-style budget keys (`_make_governor(config, budget_key)`) plus `recall_budget.py` govern spend at the recall and research layers; `counting.py` and `metrics.py`/`autonomy_metrics.py` supply counters; `trace.py` supplies run traces (`trace_callback`), `elapsed.py` an `ElapsedTimer` with `format_duration`/`format_elapsed`, and `question_dates.py`/`deadline_seconds` deadline handling. Run control (`run_control`, `run_control.py`, `resume.py`, `direction.py`, `run_support.py`, `run_types.py`, `artifact_inventory.py`, `export_full.py`) covers resumption, artifact inventory, and export. `governance` also appears on the capability side through `acquisition_governor.py` and `skill_lifecycle.governor_check`, and the capability-acquisition paths accept the same governor object.

### 3.19 End-to-end trace

A single complete pipeline: **surface** (WebUI/CLI/WhatsApp/Slack/MCP/v1) → **config + runtime assembly** → **model client** → **mode selection** → **interview → `Spec.verify()`** → **memory recall + grounded research** → **`_plan(...)`** → **`DAG`** (validate → topological order → levels) → **sandbox execution** through `ToolRegistry` with confinement and resource limits → **checkpointed execution/resume** → **`verify_plan`** with criteria checks and optional model second opinion → **bounded repair of failed steps (≤3 attempts)** → **`ApprovalGate.ask(...)`**, fail-closed → **live execution of approved actions, re-verification, rollback if reversible** → **`DagStore.learn` + plugin/skill commit + lifecycle updates** → **report/delivery and stats** → **next similar goal recalled via `dag_from_experience` and `adapt_dag`.**

---

## 4. Supporting Capabilities and Front-End Scope

The tree documents a broad capability surface beyond the core pipeline. Following the README and the tree, these are grouped:

**Media and documents.** `video.py`, `office.py`, `documents.py`, `docgen.py`, `ebook.py`, `export_full.py`, `charts.py`, `image_gen.py`, `modal_images.py`, `uploads.py`, `audio.py`, `vrm_check.py`, `unity.py` — with FFmpeg and Pillow supporting video and image processing, and Three.js/three-vrm powering an optional 3D avatar viewer.

**Connectors.** `search.py` (Tavily or SearXNG), `email.py`, `gmail.py`, `gmail_read.py`, `mail_rules.py`, `github_tools.py`, `outbox.py`, `rss.py`, `whatsapp_vision.py`, `webchat.py`, `social.py` (one-way publishing to Threads and Instagram) — each requiring its own local configuration or credentials when used.

**Browser and computer use.** `playwright_mcp.py` (Playwright MCP for browser automation), `computer_use.py`, `x11_driver.py` — with `goal_tool_computer.py`, `goal_tool_mcp.py`, and `goal_tool_research.py` on the system side.

**Voice.** Inbound speech-to-text via Muse Voice Transcribe through a transcribe tool; outbound text-to-speech via Fish Audio.

**Segmentation.** SAM via the Meta Model API Responses API, for video editing.

**Interfaces and MCP.** `v1.py` (v1 API), `mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`, `triggers.py`, `scheduler_loop.py`, `practice.py`, `practice_schedule.py`, `factory_page.py`, `apikeys.py`, `phrasing.py`.

**Remote hub.** `remote_hub.py`/`remote_hub_server.py` and `modal_workers.py` provide remote coordination and worker fan-out; `_LazyMemory`, `_run_workspace`, and `_run_sandbox` are the local/remote seam.

**Hosting and privacy.** The README is explicit: Aidon has no central Aidon-hosted service; run the app and WebUI on your own machine or server; local model, memory, and sandbox options keep their data on that machine. Selecting Modal sends the configured sandbox workdir to Modal for remote execution, and integrated providers (Fish Audio, Gmail, Slack, and Baseten several ways) receive the data their feature requires. Keys live in local configuration, outside the repository.

---

## 5. Evaluation

The snapshot pins code, structure, and documentation. It contains **no benchmark suite, no measured accuracy, no pass-rate, no latency, and no cost figures** — only facilities for producing measurements and, in two places, module names that suggest benchmarks exist in the tree. This section therefore reports what is *demonstrable from the snapshot* and marks the gaps explicitly.

### 5.1 What the snapshot demonstrates

**Mode diversity at intake.** Four documented intake paths (Plan, Ask-interview, attached spec sheet, Execute), with `Spec.verify()` providing a checkable definition of a well-formed goal and `parse_spec_sheet` closing the loop from a rendered sheet back to a `Spec`. The conversational interview is a real code path (`InterviewRunner`, `max_questions`-bounded, with prefill from related prior goals) rather than a prompt.

**Surface equivalence.** `GoalRunner` takes a `conversation_id` and `conversation_thread_id`, builds conversation-scoped memory and gates, and is reachable from WebUI, REPL, WhatsApp, Slack, MCP, and v1. Approvals are accepted on WhatsApp and Slack, so the human gate is not surface-bound.

**Deterministic testability without a model.** `FakeClient(reply)` implements the `ModelClient` interface and `main.py` imports it directly, which is the single most consequential evaluation asset in the snapshot: the goal loop, tool dispatch, verification, and approval paths can be exercised with a fixed reply and no endpoint. Add to this `Intake`/`intake_schema.py` argument checks, `run_types` resolvers, and repo-internal `eval.py`.

**Verifier rigor, qualitatively.** Verification is implemented against artifacts rather than against model prose: per-format text extraction (PDF literal strings, office documents, opaque binaries), `Decimal` currency arithmetic on ledger totals, item-level and exact-content criteria checks, and workdir-relative path resolution. This is a strong structural claim independent of any numbers: the verifier does not need the agent to say the work succeeded.

**Safety properties stated as code.** Fail-closed approval (`ApprovalGate` policy + timeout), fail-closed ledger caps (`Governor`), loud non-isolation (`Sandbox.isolated`, `_interpreter_exposes`, `require_isolation`), path confinement (`ToolRegistry._confined`), side-effect classification (`SIDE_EFFECT_TOOL_WORDS`, `allowed_side_effect_tools`), plugin scanning with blocking finding types, secret and name patterns, size caps, tree-hash re-verification (`plugin_tree_hash`, `adoption_gate`, `_existing_approved_plugin`), and rightsizing writes (`versioned_writes`, `file_versions`).

**Resume and idempotence hygiene.** Per-node checkpoints guarded by a DAG fingerprint and identity check, transient-error classification, `partial_results`, and `resume` — a concrete answer to the crash-mid-run failure mode.

**Bounded autonomy.** Three bounded quantities appear in prose and constants: repair attempts (≤3, README), plan replans (`MAX_REPLANS`), plan repairs (`MAX_PLAN_REPAIRS`), plus per-conversation call/token/learn caps and per-day learn caps (`governor_check`, `max_per_day`).

### 5.2 Facilities that would support measurement

The tree contains `src/agentic/benchmark.py`, `src/agentic/eval.py`, `metrics.py`, `autonomy_metrics.py`, `cross_validate.py`, `chain.py`, `trust`-adjacent `counting.py`, `trace.py`, plus the honesty-oriented `report.py`, `delivery_summary.py`, and `demo.py`. `benchmark.py` and `eval.py` are file names in the pinned tree; **their contents are not in the structure snapshot, and no results from them are reported here.** The same applies to `format_run_stats`/`format_elapsed`, which format statistics whose values would come from a run.

### 5.3 Stated gaps

- **No benchmark numbers or accuracy figures anywhere in the README.** The four capabilities are described qualitatively; the security work is described by trust boundary, not by attack results.
- **No latency, throughput, or token-cost measurements.** Cost is treated as a design constraint ("using as little time and tokens as possible," `_SKILL_FULL_CHARS`, fast-model tiers for lightweight phases, recall budgets) rather than a measured outcome.
- **No comparative baseline.** Nothing in the snapshot compares Aidon to another agent framework.
- **Documentation is partial by commit.** The demo video link still carries a `TODO: replace YOUR_VIDEO_ID` comment, and the published feature/architecture/security/roadmap guides (`docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`) are named in the tree but their contents are not part of the pinned snapshot; this paper describes them from the README's own summaries.
- **Constant values are not pinned.** `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `MAX_REPLANS`, `_SKILL_FULL_CHARS`, `COLLECTIONS`, and `BLOCKING_TYPES` all live in module bodies, so the structure snapshot names them without exposing values.
- **Note on this paper's own figures.** The "24 flow-critical files" and the file-group counts in Section 3 are counts of the pinned snapshot's listings; they are inventory counts, not performance results.

---

## 6. Limitations

### 6.1 Stated in the snapshot (direct quotes)

The README is unusually candid:

- *"Aidon is still under active development — it was built during this 10-day hackathon, and not all planned agentic capabilities are implemented yet."*
- *"All code in this repo was written from scratch during the [hackathon]… components continue to be tested as more features are added and deployed."*
- The badge set marks status **experimental**.
- The future-work list is explicitly "ideas only… for direction": *"Procedural 3D game-asset generation. Cube, sphere, and cylinder primitives exist; a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet."*
- *"A dedicated live toolset… distinct from sandbox tools, does not yet exist."*
- *"A Tier-2 backend behind the isolation seam, with bubblewrap staying default until the probes say otherwise."*
- *"Deterministic plan validation. A canonical plan format plus a cross-file validator, so plan, ledger, and deliverables must agree by code before approval."*
- The biological simulation layer (bio-inspired circuits, reinforcement learning with reward signals, adaptive neural processes, emergent decision-making, and as a long-term open question whether any form of machine sentience could emerge) is direction, not built.

### 6.2 Architectural limits visible in the signatures

**Verification depends on extraction quality.** `verify_plan` inspects files. `_extract_pdf_text`, `_extract_office_text`, and `_extract_binary_text` are heuristics; a criterion whose content cannot be extracted can still fail. Format coverage is finite, and the `zipfile`/`zlib` imports bound what office extraction can reach.

**Human approval is the throughput ceiling.** Every consequential action waits on a human. This is the design, but it is also a limit: the system's rate is bounded by the reviewer's rate, and the fail-closed default means a reviewer who does not respond costs a run rather than a token.

**Three bounded variables, not a convergence proof.** Repair is bounded at 3 attempts with separate replan and plan-repair bounds and no visible convergence criterion. A stubborn step exhausts its budget and fails rather than proving anything about why.

**Optional model verification is off by default.** When it is off, verification is code-only, which is stronger against confident prose but weaker against criteria whose semantics are not codable.

**Story-level capability inventory.** Several capabilities are README-documented but appear in the structure snapshot only as file paths (`unity.py`, `webcam.py`, `live.py`, `rss.py`, `ebook.py`, `vrm_check.py`, `x11_driver.py`, `computer_use.py`, `goal_tool_*`), so their behaviour is not pinned at signature level in this snapshot.

**Adaptation is lexical before it is semantic.** `word_map` with word-level substitution handles surface change between goals well; `_assumption_holds` catches obvious semantic drift. Neither category is a guarantee for arbitrary re-tasking.

**Governance is file-local.** Caps are per-conversation and file-based. There is no central service and no distributed enforcement, so caps bound one Aidon home, not a fleet.

**Optional integrations multiply the trust surface.** Each of Tavily/SearXNG, YouTube Data, Gmail, Slack, Playwright MCP, Fish Audio, and Modal sends its feature's data to its provider. The README's privacy posture is coherent for a self-hosted deployment but is per-feature, not global.

**Anchoring to a specific decade-independent stack.** Clef 9B, Muse Spark Open, Muse Image 1.0, Muse Voice Transcribe, SAM, EmbeddingGemma 2, Llama 3.2, and Fish Audio are deployment-time choices with configurable IDs; the structure snapshot pins the seams (`MetaModelAPIClient.client_for_config`, `NativeModelClient`, `HttpModelClient`, `semantic_router`) more firmly than the identity of the model behind each.

### 6.3 Scope limits

**Single-user, single-owner.** Approvals, keys, memory, and DAG library are per-owner and per-home. There is no multi-tenant model in the snapshot.

**Not yet a distributed system.** Modal workers and the remote hub exist, but the README's hosting claim is deliberately local-first.

**Research is retrieval-bound, not reasoning-bound.** Facts enter only when a source excerpt contains them, which suppresses hallucinated citations and also suppresses any synthesis not present in a fetched page. The price of that rigor is a lower ceiling on ambitious research output.

---

## 7. Conclusion

Aidon's contribution is not a new model and not a new planner; it is a **seduction of trust into structure**. The snapshot describes an agent that takes one underdetermined natural-language goal, turns it into a verified specification, grounds it in sources whose excerpts actually contain the claimed facts, compiles it into a topologically ordered, editable, checkpointed DAG, runs it in an isolated workdir with confined tools and resource caps, verifies the work by reading the artifacts it produced, repairs only the steps that failed under a hard attempt bound, asks one blocking human question before any live action, fails closed if that question goes unanswered, executes and re-verifies what was approved with rollback where the plan is reversible, and then writes the graph and the new skills back down so the next similar goal is recalled and adapted rather than planned again.

Layered on top is a capability subsystem that lets the agent grow itself under consent: preflight, sandbox test, static scan, human approval, and a candidate → validated → trusted lifecycle in which only trusted skills reach plan prompts — with an idle consolidation cycle and an auto-retire path so the library does not grow without bound.

The snapshot's most honest feature is its accounting: experimental status, ten days of authorship, declared unbuilt items, a verifier whose second opinion is off by default, and a future-work section that says *not built, not demoed*. No benchmark numbers are measured, and this paper reports none. The defensible claim is the one the structure supports — that safe, verifiable, self-extending goal execution can be assembled from a flat set of primitives: a spec, a graph, an isolated workdir, an artifact-level verifier, a blocking gate, a ledger, a store, and a lifecycle.

---

## References

All references are descriptive pointers to the pinned snapshot, its documents, and the Aidon repository. No external literature, authors, or DOIs are cited.

1. **Aidon README.** `README.md` — project statement; "Autonomous AI agent for safe, verifiable goal execution"; Meta Global AI Developer Hackathon framing; the four showcased capabilities (natural language and interview intake, self-grown tools/skills, human-in-the-loop decisions, DAG generation after successful runs); the seven-step pipeline (mode, research and recall, plan, sandbox, approve, live, learn); Badges and hosting/privacy notes; quickstart; guide index; model section; supporting stack; `src/` layout; post-hackathon future items. Used throughout, especially §1.1, §2, §3.1–§3.19, §5.3, §6.1.

2. **Aidon source tree (`TREE`).** Pinned listing of `src/` excluding vendor and static assets — `src/system/`, `src/memory/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, `src/social/`, plus `docker/` and `compose.yaml`, with group counts and module inventory. Used for §3 module paths, §4 capability grouping, and §5.2/§6.2 observations that a component exists in the tree though its behaviour is not pinned at signature level.

3. **Aidon core structure (`STRUCTURE`, v1 snapshot).** Imports, classes, and function signatures — no bodies — for 24 flow-critical files: `src/system/{main,model_client,config,runtime}.py`; `src/agentic/{loop,interview,spec,research,planning,dag,adapt,dag_executor,plan_run,verify,dag_store,learn_cycle,governor}.py`; `src/memory/{memory,stores}.py`; `src/capabilities/{sandbox,tools,plugins,skill_lifecycle}.py`; `src/interface/approval.py`. Module docstrings quoted in §3 are from this snapshot's headers. Used for §3.1, §3.3, §3.5, §3.7–§3.18, §5, §6.2.

4. **Pinned repository snapshot.** Aidon repository (`OppaAI/Aidon`, Apache-2.0), commit `5ecbbdec`, start date 26 October 2026, pinned 4 November 2026 — the artifact from which references 1–3 are drawn.

5. **Aidon guide set (cited by README; contents not in this snapshot).** `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, with the DeepWiki mirror linked from the README. Referenced in §3 as the documentation surface for the described subsystems and flagged as unpinned in §5.3.

6. **Model-configured services named in the snapshot (descriptive).** Model/client seams and providers described by the README rather than by external literature: Muse Spark Open via Baseten (`MetaModelAPIClient`, `HttpModelClient`), Muse Image 1.0, Muse Voice Transcribe, SAM via the Meta Model API Responses API, Llama 3.2 via local Ollama (`NativeModelClient`, `NativeModelClient` thinking and context knobs), Clef 9B on Modal (`clef_client`, `clef_router`, `clef_dag`, `clef_validate`, `clef_recovery`), EmbeddingGemma 2 via Sentence Transformers/PyTorch (`Embedder`, `HashEmbedder`), Fish Audio TTS, and execution hosts Modal Sandbox, Docker, bubblewrap, subprocess, and SSH (`Sandbox`, `_run_sandbox`, `_run_workspace`). See §3.3, §3.9, §3.17, §4.

7. **Vector and search backends named in the snapshot (descriptive).** `memory/stores.py` adapters (`InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore`, `make_store`) and `make_store` selection order, with optional learned sparse retrieval and keyword-vector fallback (`keyword_sparse_vector`, `sparse_weights`), `memory/embedder.py`, and search integrations `src/capabilities/search.py`. See §3.17.

8. **Internal artifacts referenced without independent verification.** `src/agentic/benchmark.py`, `src/agentic/eval.py`, `src/agentic/metrics.py`, `src/agentic/autonomy_metrics.py`, `src/agentic/trace.py`, and `src/system/runtime.py` helpers, as inventory names in the tree; `docs/DEMO` assets and the demo-video slot with its outstanding `TODO` marker. No results are reported from any of them; see §5.2 and §5.3.