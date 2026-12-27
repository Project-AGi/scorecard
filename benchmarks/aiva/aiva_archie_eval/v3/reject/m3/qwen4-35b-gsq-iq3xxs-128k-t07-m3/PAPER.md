# Aidon: A Human-Approved, DAG-Based Architecture for Verifiable Autonomous Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent that takes a single goal expressed in plain language and carries it through planning, sandboxed execution, code-based verification, human approval, live execution, and learning. The whole codebase was written from scratch during a ten-day hackathon (October 26 – November 4, 2026) and is organised into grouped Python packages under `src/`: `system`, `memory`, `agentic`, `interface`, `capabilities`, and `social`.

A goal arrives through a WebUI, a conversational command-line chat, WhatsApp, or Slack. The user's mode is chosen explicitly: Plan mode is the default; Ask mode runs an interview that turns chat answers into a verified specification; an attached spec sheet can supply the requirements directly; Execute mode runs straight through. Aidon then researches (web search and YouTube) and recalls past episodes and knowledge, keeping facts only when a source excerpt contains them. It builds a plan as a directed acyclic graph whose steps carry dependencies, deliverables, and acceptance criteria, executes it in an isolated sandbox (Modal, Docker, subprocess, or a VM over SSH), verifies results by code with an optional model second opinion that is off by default, and repairs only failed steps within a bounded number of attempts. One approval decision card precedes any live action and fails closed on timeout; live execution runs only what was approved, verifies, and rolls back on failure. Completed workflows are persisted as DAGs and new tools and skills enter a candidate → validated → trusted lifecycle, so later similar goals reuse and adapt prior work.

The snapshot contains no measurements, so this paper describes behaviour and structure only.

## 1. Introduction

Aidon addresses a problem stated plainly in its README: many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. The response is to let the agent itself work out the workflow for a user's goal, while using as little time and as few tokens as possible. The user states a goal; the agent plans, builds the capabilities it needs, and validates its own work.

The stated design commitment is that autonomy never outruns the owner's consent. Three properties make this concrete in the snapshot. First, nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired, at most three attempts. Second, every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Third, capability growth is gated: a tool plugin is a directory with a manifest and module files that is tested in the sandbox, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and in every later goal.

The paper documents the system as pinned in a snapshot of commit `5ecbbdec`: the README, the `src/` layout, and the signatures (imports, classes, functions — no bodies) of 24 flow-critical files. It contributes (i) an ordered description of the goal-to-completion pipeline, (ii) a component map grounded in the source tree and signatures, and (iii) an honest account of what the snapshot does and does not establish, including what is not measured and what is not yet built.

## 2. Related Work

The snapshot offers no citations to external literature, so the comparison here is general and deliberately kept to categories rather than named systems.

Agents built around a single reasoning loop over a tool registry are the closest structural relative: Aidon's `src/agentic/loop.py` exposes a `run_react(client, messages, tools)` function alongside a `GoalRunner` class assembled from mixins, which is the shape of a loop-plus-tools agent. What distinguishes Aidon in this snapshot is not the loop but the constraints around it: a typed plan expressed as a DAG, code-based verification of deliverables, a fail-closed human approval gate, and a bounded repair policy.

Retrieval-augmented designs are represented by Aidon's memory layer rather than by an external framework: dense embeddings from a local embedding model, optional learned sparse retrieval, reciprocal-rank-fusion hybrid ranking, and pluggable stores (SQLite, SQLite+FAISS, Qdrant, in-memory). The distinguishing choice is evidential: research facts are admitted only when a fetched source excerpt contains them, and recall is hybrid over past episodes and knowledge.

Self-improving agents that write their own tools appear in Aidon as a governed subsystem rather than an open-ended one: plugins are preflighted and scanned, adopted through a gate, and skills move through candidate → validated → trusted states, with only trusted skills entering plan prompts and a governor capping learns per day.

Workflow-reuse agents correspond to Aidon's DAG library: eligible successful workflows are saved, scored for similarity against a new goal, and adapted by word mapping and template instantiation rather than replayed blindly.

Finally, deployment posture differs from hosted-agent designs: Aidon has no central Aidon-hosted service. The app and WebUI run on the user's own machine or server, and local model, memory, and sandbox options keep data there.

## 3. Method / Architecture

### 3.1 Entry point, configuration, and runtime construction

The command line is `src/system/main.py::main(argv)`, which imports `build_parser` from `cli_parser`, `run_webui` from `cli_webui`, `GoalRunner` and `format_run_stats` from `agentic.loop`, `Sandbox` from `capabilities.sandbox`, `_goal_extra_tools` from `goal_tools`, and a `FakeClient` for deterministic replies. The documented invocations are `python -m src.system.main goal "..."`, `./launch.sh goal "..."`, `./launch.sh` for the WebUI at `http://127.0.0.1:8765/`, and `./launch.sh --cli` for conversational command-line chat.

`src/system/config.py` defines `Config` with `load(home)`, `workdir()`, `library_dir()`, `ingest_path()`, and `ensure_home()`, plus `default_home()`, `load_dotenv()`, `_env_int`, `_env_float`, and `_tool_posture()`. Configuration is loaded from the environment and `.env` under the Aidon home; keys stay in local configuration, outside the repository.

`src/system/runtime.py` holds construction helpers shared by CLI and service startup: `_make_memory`, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_run_workspace`, `_run_sandbox`, `_network_available(execution_backend, sandbox)`, `_cli_gate`, `_scheduled_gate`, and `_startup_style`. Memory is constructed lazily through `_LazyMemory`, whose `__getattr__` defers real construction until first use — a construction-time cost control rather than a behavioural claim.

`src/system/model_client.py` presents one interface over many backends: `ModelClient.chat`, `chat_stream`, and `chat_response`; `HttpModelClient(api_base, api_key, model, timeout)`; `NativeModelClient(endpoint, model, timeout, think, num_ctx)`; `MetaModelAPIClient(api_key, model, endpoint, timeout)` with `client_for_config(config)`; and `FakeClient(reply)` for tests. `ChatResponse` carries `parse_native_tool_calls`, `parse_openai_tool_calls`, `estimate_tokens`, `image_message`, and `image_file_message`, so tool-call dialects and image-bearing messages are handled at the client layer. `_KeepAlive` pools connections per origin. Per the README, Muse Spark Open served from Baseten is the main agentic model; Llama 3.2 through local Ollama handles front-end chat turns; Clef 9B handles compact routing and ranking decisions such as intent routing and workflow selection; EmbeddingGemma 2 runs locally through Sentence Transformers and PyTorch.

### 3.2 Step 1 — mode selection and intake

The README enumerates four modes. Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec. An attached spec sheet can supply the requirements directly. Execute mode runs straight through.

`src/agentic/interview.py` implements the interview: `InterviewRunner(client, home, memory, gate, conversation_id, max_questions)` with `start_from_message(message, ask, approve, use_memory)`, `load_attached_spec(sheet_text, approve)`, `_prefill(spec, previous)`, `_save_spec`, `_record_exchange`, `ensure_template`, and `_goals_related`. Questions are asked in chat rather than in cards, and the runner records exchanges into memory.

`src/agentic/spec.py` defines the verified artifact: `Spec` with `to_dict`, `from_dict`, and `verify`, plus `spec_sheet`, `spec_sheet_md`, `parse_spec_sheet`, `_parse_budget`, and module-level `PLACEHOLDERS` and `SPEC_SHEET_TEMPLATE`. Verification is a method on the spec itself, so an interview result is checked before planning proceeds.

### 3.3 Step 2 — research and recall

`src/agentic/research.py` provides `Source`, `ResearchReport`, and `Researcher(timeout_seconds, allowlist, grants, parallel_tools, allow_local, cache)` with `fetch(url)` and `research(question, urls, claims)`. A `_NoRedirect` handler controls redirects, and HTML is stripped via `memory.kb.strip_html`. The README states the evidential rule: facts only if a source excerpt contains them.

Recall is hybrid. `src/memory/memory.py` defines `Memory` with `record`, `record_image`, `record_stm`, `record_episodic`, `remember`, `recall`, `recall_both`, `forget_search`, `forget`, `prune`, `promote_to_ltm`, `conversation_history`, `conversation_context`, and `record_summary`. `src/memory/stores.py` defines `Point`, `Hit`, `_cosine`, `_rrf` (reciprocal-rank fusion), `_hybrid_search`, and `retention_rank`, with adapters `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore`, and `make_store`. Backend selection is automatic: an existing or configured Qdrant store is preserved, otherwise SQLite+FAISS is preferred, falling back to Qdrant and then plain SQLite; `AIDON_MEMORY_BACKEND` forces a choice. Optional FastEmbed/SPLADE supplies learned sparse vectors, with keyword vectors used when it is disabled. `src/memory/retention.py` (`decay_score`, `is_grace_protected`, `should_prune`) governs forgetting.

### 3.4 Step 3 — planning as a DAG

`src/agentic/planning.py` mixes planning into the runner: `PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)`, `_research_and_replan(plan, goal, spec)`, `_memory_context(query)`, `_memory_query_variants(query)`, `_failure_lessons_note(goal)`, and `_fallback_image_edit_plan(goal)`, with `MAX_REPLANS` and `_SKILL_FULL_CHARS` bounding replanning and skill-prompt inclusion.

`src/agentic/dag.py` defines the plan representation. `DAGNode` serialises with `to_dict`/`from_dict`; `DAG` supports `add`, `remove`, `modify`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `snapshot`, plus `dag_from_experience`, `adapt_dag`, `compose_dags`, `combine_dags`, and `_assumption_holds(assumption, old_goal, new_goal)`. `route_executor(node)` assigns a node to an executor, and `relativize_paths` keeps paths portable across run directories. Steps carry dependencies, deliverables, and acceptance criteria, so "done" is defined per step.

### 3.5 Step 4 — sandboxed execution, verification, and repair

`src/capabilities/sandbox.py` defines `Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)` with `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits`, `_bwrap_argv`, and `_interpreter_exposes`, returning a `SandboxResult` with `ok()`. The README names Modal Sandbox, Docker, subprocess, and a VM over SSH as execution targets; Bubblewrap is the local default per the roadmap note.

`src/capabilities/tools.py` holds the tools the loop executes directly: `Tool`, `ToolResult`, and `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call(name, args)` and `names()`, plus `_confined(workdir, name)` for path confinement and `_calc(expression)`.

`src/agentic/verify.py` is the evidence layer: `read_deliverable`, `check_criterion`, `_extract_pdf_text`, `_extract_office_text`, `_extract_binary_text`, `_pdf_literal_strings`, `_ledger_total`, `_currency_cents`, `_currency_list`, and criterion builders `budget_currency_criteria`, `requested_shopping_item_criteria`, and `requested_exact_content_criteria`, aggregated by `verify_plan(workdir, deliverables, criteria)`. Verification is by code; the README notes an optional model second opinion, off by default.

`src/agentic/plan_run.py` coordinates plan-wide work through `PlanRunMixin._execute_plan(goal, plan)`, importing the verifier criteria and `Decision`. `src/agentic/run_types.py` defines `Plan`, `Step`, `RunReport`, `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `SIDE_EFFECT_TOOL_WORDS`, `plan_is_reversible`, and the resolvers `_resolve_count`, `_resolve_critic_mode`, `_critic_wanted`, `_mentions_file`, `_model_verifier_wanted`. Only failed steps are repaired, within at most three attempts. `src/agentic/dag_executor.py` adds crash-resume: `DAGExecutor` with `_checkpoint_key`, `_dag_fingerprint`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`, `partial_results`, `execute`, `execute_parallel(max_workers)`, `resume`, and `resolve_parallel_workers`.

### 3.6 Step 5 — human approval

`src/interface/approval.py` defines `Decision` and `ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)`. One decision card precedes any live action, and the card fails closed on timeout. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. `src/system/runtime.py` builds gates through `_cli_gate` and `_scheduled_gate`.

### 3.7 Step 6 — live execution, verification, and rollback

Live execution runs only what was approved, then verifies and rolls back on failure. `plan_is_reversible` in `run_types.py` classifies whether a plan can be undone, and `GoalRunner.run(goal, spec, research_report, live_actions)` takes the approved live actions as an argument, so the live phase is driven by approved content rather than by the full plan. `GoalRunner._backend_name()` records which backend was used, and `format_run_stats` renders run statistics.

### 3.8 Step 7 — learning, recall, and adaptation

`src/agentic/dag_store.py` provides `DagStore(home)` with `list_dags`, `get`, `save(dag_id, goal, nodes, memory, merge, layout)`, `learn(goal, nodes)`, `delete`, plus `_goal_words`, `_goal_slug`, and `_safe_id`, using `dag_similarity_threshold` from `memory.experience`.

`src/agentic/adapt.py` adapts a saved workflow instead of replaying it: `distinctive_words(goal)`, `_word_map(old_goal, new_goal)`, `_replace_word`, `_replace_in_args`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience`, informed by `goal_shape_for`.

`src/capabilities/plugins.py` implements capability growth. `preflight_plugin(source_dir)` produces a `Preflight(ok, plugin, findings, gate_findings, approved_hash, body, message)`; `scan_plugin` yields `ScanFinding`s under `BLOCKING_TYPES`, `NAME_RE`, `SECRET_RE`, `MAX_PLUGIN_BYTES`, and `_capability_policy`; `adoption_gate` and `ask_plugin_approval` route the decision through the gate; `commit_plugin` and `_commit_plugin_locked` finalise adoption; `plugin_tree_hash`, `plugin_tree_size`, and `sandbox_module_paths` support test-before-adopt. `PluginRegistry(home)` then exposes `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `context_for`, `call`, and `adopt`.

`src/capabilities/skill_lifecycle.py` tracks the lifecycle: `LifecycleStore(home)` with `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check(max_learns_per_day)`. `src/agentic/learn_cycle.py` runs idle self-improvement over the library via `run_learn_cycle(home, sandbox, governor_check, max_per_day)` and `_consolidate(library, skills, auto_retire, survivor_note)`.

`src/agentic/governor.py` supplies file-based caps that fail closed: `Governor(home, max_calls, max_tokens, max_learns)` with `check(conversation_id, calls, tokens, learns)` and `record(...)`, keyed per conversation.

### 3.9 Cross-cutting components

`GoalRunner.__init__` shows the wiring surface: client, sandbox, gate, home, memory, conversation identifiers, plugins, execution backend, budget, trace, model verifier, kernel mode, semantic router, run control, researcher, extra tools, router, versioned writes, network availability, guidance, image paths, stream and route callbacks, allowed side-effect tools, think budget, research mode, deep researcher, deadline, mode, resume plan, Clef client, acquisition governor, and resume interview. The class is composed from `CapabilityInterviewMixin`, `PlanExecutionMixin`, `PlanRunMixin`, `ToolDispatchMixin`, `RunFinalizationMixin`, `RunSupportMixin`, and `PlanningMixin`.

Budgets, traces, and metrics are separate modules (`agentic/budgets.py`, `trace.py`, `metrics.py`, `elapsed.py`, `counting.py`, `autonomy_metrics.py`, `checkpoint.py`, `file_versions.py`). Interfaces span `interface/webui*.py`, `messaging.py`, `slack_*`, `whatsapp.py`, `repl.py`, `v1.py`, `mcp_server.py`, `triggers.py`, `scheduler_loop.py`, `run_control.py`, `preapproval*.py`, and `mode_stops.py`. Capabilities include `capability_hub.py`, `capability_registry.py`, `capability_lookup.py`, `acquisition_governor.py`, `security_gate.py`, `security_probe.py`, `remote_hub*.py`, `search.py`, `voice.py`, `audio.py`, `image_gen.py`, `charts.py`, `video.py`, `sam.py`, `unity.py`, `playwright_mcp.py`, `x11_driver.py`, `webcam.py`, `live.py`, `github_tools.py`, `gmail*.py`, `email.py`, `office.py`, `docgen.py`, `ebook.py`, and `upload*.py`. Social code is one-way publishing plus YouTube search, metadata, and transcripts (`social/social.py`, `youtube.py`, `youtube_transcript.py`, `youtube_upload.py`). Packaging is `docker/` and a single `compose.yaml` with standard, development, desktop, and clean-home profiles.

## 4. Evaluation

The snapshot contains no measurements: no accuracy figures, no latency numbers, no token counts, no comparative baselines. The tree includes `agentic/benchmark.py`, `agentic/eval.py`, `agentic/metrics.py`, and `agentic/autonomy_metrics.py`, but the pinned snapshot provides signatures only and no results, so no quantitative claim can be made here.

What the snapshot does establish, structurally:

- **Four input modes** are documented and each maps to code: default Plan, Ask interview (`InterviewRunner`), attached spec sheet (`load_attached_spec`, `parse_spec_sheet`), and straight-through Execute.
- **Four execution backends** are documented (Modal Sandbox, Docker, subprocess, VM over SSH), with a `Sandbox` object parameterised by backend, resource limits, and `require_isolation`.
- **Code-based verification** covers deliverable reading for plain text, PDF, office documents, and binary text, plus ledger totals, currency arithmetic, budget criteria, shopping-item criteria, and exact-content criteria, aggregated by `verify_plan`.
- **Bounded repair**: at most three attempts, with `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` as named constants; `MAX_REPLANS` bounds research replanning.
- **Fail-closed approval**: one card before any live action, timeout resolves against proceeding, with approve/reject replies on WhatsApp or Slack.
- **DAG operations**: validation (both lenient and strict), topological ordering, level computation, node modification and reordering, composition, combination, and executor routing.
- **Crash-resume**: per-node checkpoints keyed by node identity and DAG fingerprint, partial result recovery, and parallel execution with a worker resolver.
- **Capability adoption**: preflight, scan, gate, commit, tree hashing, and a candidate → validated → trusted skill lifecycle with only trusted skills entering plan prompts.
- **Memory**: four store adapters, hybrid dense+sparse ranking with reciprocal-rank fusion, retention decay with grace protection, episodic-to-long-term promotion, and conversation context assembly.
- **Governance**: per-conversation caps on calls, tokens, and learns, failing closed; a separate daily learn cap per skill.

Deployment evaluation is qualitative: there is no central Aidon-hosted service, and local model, memory, and sandbox options keep data on the user's machine, while Modal, Fish Audio, Gmail, and Slack each send the data their feature requires.

## 5. Limitations

- **Experimental and short-horizon.** The status badge reads "experimental"; the entire codebase was written between October 26 and November 4, 2026; the README states Aidon is still under active development and that not all planned agentic capabilities are implemented.
- **No measurements in the snapshot.** Benchmark, evaluation, and metrics modules exist, but the snapshot exposes no numbers, so cost, latency, and success rates are unestablished here.
- **Model verification is opt-in and off by default**, so verification rests on code unless the user enables a second opinion.
- **Bounded repair.** At most three attempts per failed step, and a bounded number of research replans, mean difficult steps can end unrepaired.
- **Fail-closed approval trades availability for safety.** A timeout on the decision card blocks the live action rather than proceeding.
- **3D assets are primitive-only.** Cube, sphere, and cylinder primitives exist; a request for an arbitrary crate, chair, or sword yields no usable mesh yet.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam); a live toolset as a subsystem distinct from sandbox tools does not.
- **Sandbox backend undecided at Tier 2.** A stronger backend is a spike behind the isolation seam, with Bubblewrap remaining default until probes say otherwise.
- **Plan validation is not yet deterministic.** A canonical plan format and a cross-file validator, so that plan, ledger, and deliverables must agree by code before approval, are listed as unbuilt.
- **Backend-dependent memory capability.** FAISS indexes are optional, sparse retrieval is optional, and the store falls back across SQLite+FAISS, Qdrant, and plain SQLite, so retrieval quality depends on configuration.
- **Integration-dependent features.** Tavily or SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, and Three.js/three-vrm each require their own local configuration or credentials.
- **Incomplete demo artefacts.** The README's demo video link is a placeholder with a TODO for the real video ID, and the intro deck is a local HTML asset.
- **Snapshot depth.** Because the pinned snapshot contains signatures without bodies, behavioural claims are limited to what the README states and what the signatures imply.

## 6. Conclusion

Aidon is a compact, governed agent architecture: a natural-language goal enters through chat, messaging, or CLI; a mode decides whether an interview produces a verified spec; research and hybrid recall supply grounded context; a DAG of steps with dependencies, deliverables, and acceptance criteria is executed in an isolated sandbox and verified by code; a fail-closed approval card gates the live action; live execution runs only approved work, verifies, and rolls back; and completed DAGs plus newly adopted tools and skills make the next similar goal cheaper. The contribution of the snapshot is a coherent separation of concerns — intake, planning, execution, verification, approval, and learning as distinct modules with explicit gates between them — together with an honest record of what is unbuilt. Because the system was produced in ten days and no measurements accompany it, the defensible claim is architectural, not empirical.

## References

1. **Aidon README** — `README.md` at commit `5ecbbdec` (pinned snapshot, 2026-11-04). Source for the four hackathon capabilities, the seven-step flow, model and service assignments, quickstart commands, layout description, and the post-hackathon future list. Repository: `OppaAI/Aidon`, Apache-2.0, status experimental, start date October 26, 2026.
2. **Aidon source tree** — `src/` listing (vendor and static excluded). Establishes the six packages `agentic/`, `capabilities/`, `interface/`, `memory/`, `social/`, `system/`, plus `docker/` and `compose.yaml`, and the module inventory cited in §3.9.
3. **Aidon core structure (v1 snapshot)** — signatures without bodies for 24 flow-critical files: `system/main.py`, `system/model_client.py`, `system/config.py`, `system/runtime.py`, `agentic/loop.py`, `agentic/interview.py`, `agentic/spec.py`, `agentic/research.py`, `agentic/planning.py`, `agentic/dag.py`, `agentic/adapt.py`, `agentic/dag_executor.py`, `agentic/plan_run.py`, `agentic/verify.py`, `agentic/dag_store.py`, `agentic/learn_cycle.py`, `agentic/governor.py`, `memory/memory.py`, `memory/stores.py`, `capabilities/sandbox.py`, `capabilities/tools.py`, `capabilities/plugins.py`, `capabilities/skill_lifecycle.py`, `interface/approval.py`.
4. **`docs/FEATURES.md`** — the four hackathon capabilities and Mermaid workflow diagrams. Listed in the README; contents not included in the pinned snapshot.
5. **`docs/INSTALLATION.md`** — prerequisites, setup, and launch. Listed in the README; contents not included in the pinned snapshot.
6. **`docs/CONFIGURATION.md`** — models, `.env`, and the Aidon home. Listed in the README; contents not included in the pinned snapshot.
7. **`docs/USAGE.md`** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP. Listed in the README; contents not included in the pinned snapshot.
8. **`docs/SECURITY.md`** — trust boundaries and safe operation. Listed in the README; contents not included in the pinned snapshot.
9. **`docs/ARCHITECTURE.md`** — run order, components, storage, and security boundaries. Listed in the README; contents not included in the pinned snapshot.
10. **`docs/ROADMAP.md`** — what is built, what is not built yet, and what is post-hackathon and neither built nor demoed. Listed in the README; contents not included in the pinned snapshot.
11. **`LICENSE`** — Apache-2.0, as indicated by the README badge.
12. **`demo/assets/index.html`** — the standalone Aidon intro deck, referenced by the README as a local asset.
13. **`docker/` and `compose.yaml`** — Dockerfile, build ignore rules, opt-in desktop demo launcher, and the single Compose file with standard, development, desktop, and clean-home profiles, as described in the README layout section.
14. **DeepWiki documentation link** — the README points readers to Aidon documentation on DeepWiki for `OppaAI/Aidon`.