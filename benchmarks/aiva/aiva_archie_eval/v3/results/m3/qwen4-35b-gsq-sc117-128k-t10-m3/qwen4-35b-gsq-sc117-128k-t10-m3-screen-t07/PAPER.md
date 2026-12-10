# Aidon: A Human-Approved, Verifiable Agent for Natural-Language Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent that accepts a goal in plain natural language and carries it through planning, sandboxed execution, code-based verification, human approval, and learning, without the user writing prompts or step-by-step instructions. The system was built during a ten-day hackathon and is Apache-2.0 licensed. Its central design commitment is that autonomy never outruns the owner's consent: consequential work runs in a sandbox first, is judged by code rather than by the model's own assertion, passes through a single human decision card before any live action, fails closed on approval timeout, and rolls back on failure.

Aidon's execution path is a fixed pipeline. A goal is received from a chat front end, WhatsApp, Slack, or the command line; it is turned into a verified specification through a default planning path, a guided interview, or an attached spec sheet; memory and cited research supply context; a plan is constructed as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria; steps execute in a sandboxed backend; verification reads the produced artifacts; failed steps are repaired at most three attempts; one approval card gates the live action; and the completed DAG plus any newly adopted skills are persisted so similar future goals can be recalled and adapted rather than replanned.

Capability growth is also gated. Tool plugins are drafted, sandbox-tested, statically scanned, and adopted only on human approval; skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

This paper describes the system, its architecture, and its limits, based solely on a pinned snapshot of the repository. The snapshot contains no measured results, so no performance figures are reported.

## 1. Introduction

A large class of users want to use AI agents to complete multi-step tasks but do not know how to write effective prompts or how to sequence the steps an agent would need. Aidon's stated response is to move that burden from the user to the agent: the user states a goal, and the agent determines the workflow, builds the capabilities it lacks, and validates its own output. The README frames the objective as accomplishing the goal "while utilizing as little time and tokens as possible," which is why the design leans on cheap model tiers for lightweight phases, on caching, on recall of past episodes, and on reuse of previously successful workflows.

The snapshot presents four capabilities as the system's focus:

1. **Natural language and interview as source input.** Goals are expressed in plain language, and a guided interview can fill in missing details. Plan mode is the default; Ask mode conducts an interview that produces a verified specification; an attached spec sheet can supply requirements directly; Execute mode runs straight through. The same conversation works in chat, WhatsApp, Slack, or on the command line.
2. **Self-extension through tools and skills.** Aidon can draft a tool plugin — a directory containing a manifest and module files — test it in the sandbox, scan it for unsafe patterns, and adopt it only on human approval. Adopted tools are immediately usable in the current run and in later goals. Skills follow a candidate → validated → trusted lifecycle.
3. **A human in the loop for decisions.** Every consequential action passes through human review before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired, at most three attempts. The approval card fails closed on timeout, and approvals can be given by replying `approve` or `reject` on WhatsApp or Slack.
4. **DAG representation and workflow reuse.** Plans are directed acyclic graphs whose nodes carry dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.

The contributions claimed here are architectural rather than empirical: a single pipeline that combines natural-language intake, cited research, DAG planning, sandboxed execution, code verification, a fail-closed approval gate, and reuse-oriented learning, with capability acquisition itself gated by human approval.

## 2. Related Work

This section is deliberately general and describes categories of systems rather than specific papers; the snapshot does not cite prior literature, and no external citations are asserted.

**Conversational assistants with tool calling.** The common pattern is a language model that selects tools per turn inside a reasoning loop. Aidon contains such a loop (`run_react` in `src/agentic/loop.py`) and a normalized tool-call surface (`ToolCall`, `ToolRegistry`), and it treats plugin tools as the extension mechanism. What distinguishes Aidon, per the README, is that the model is not the final authority on success: verification is done by code over artifacts.

**Plan-and-execute pipelines.** A separate planning stage produces a list of steps that an executor runs. Aidon differs in representation: the plan is a DAG with dependencies, deliverables, and acceptance criteria, executed in topological order with levels, and validated structurally (`DAG.validate`, `validate_strict`). The snapshot also lists deterministic cross-file plan validation — a canonical plan format plus a validator that forces plan, ledger, and deliverables to agree by code before approval — as *not yet built*.

**Retrieval-augmented agents.** Memory-augmented agents typically store embeddings and retrieve similar text. Aidon implements a hybrid stack: dense embeddings from a local embedding model, optional learned sparse retrieval, dense/sparse fusion with reciprocal rank fusion, and retention-aware ranking, over interchangeable stores. Its stated research policy is stricter than generic retrieval: facts are admitted "only if a source excerpt contains them," with an allowlist and cache in the researcher.

**Human-in-the-loop agents.** Approval prompts are common; fail-closed approval, where a timeout resolves to not-approved, and message-surface approval (`approve`/`reject` replies) are the aspects the snapshot emphasizes.

**Workflow libraries and skill learning.** Agents that accumulate reusable procedures resemble Aidon's DAG store and skill lifecycle. The distinguishing feature in the snapshot is the explicit trust ladder (candidate → validated → trusted) that controls which skills may influence planning.

**Governed budgets.** Aidon adds a file-based governor with per-conversation caps on calls, tokens, and learns, which fails closed, alongside budget accounting in the specification and run statistics.

Aidon is not described in the snapshot as a multi-agent framework, a fine-tuned model, or a benchmark suite; the `swarm`, `benchmark`, and `eval` modules exist in the tree, but their contents are not part of the signature snapshot, so no claim is made about their behavior.

## 3. Method and Architecture

The pipeline below follows the order in which the snapshot documents it. Components are named as they appear in the source tree and signatures.

### 3.1 Entry points and runtime construction

`src/system/main.py` exposes `main(argv)`, built on `cli_parser.build_parser` and `cli_webui.run_webui`. The README documents three entry modes: the WebUI at `http://127.0.0.1:8765/`, a conversational CLI (`./launch.sh --cli`), and a direct goal (`./launch.sh goal "Plan a dinner for two"`, equivalently `python -m src.system.main goal "..."`). Configuration is loaded by `Config.load(home)` from the environment and `.env` (`load_dotenv`, `default_home`, `ensure_home`), with derived paths for the run workdir, library directory, and ingest path, and a `_tool_posture` setting.

`src/system/runtime.py` supplies shared construction helpers used by both CLI and service startup: `_make_memory`, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_run_workspace`, `_run_sandbox`, `_network_available`, `_cli_gate`, `_scheduled_gate`, `_startup_style`, and the `_LazyMemory` wrapper that defers memory construction. `GoalRunner` is assembled from these with an explicit dependency set: client, sandbox, approval gate, memory, plugin registry, execution backend, budget, trace, model verifier, semantic router, run control, researcher, deep researcher, extra tools, router, Clef client, acquisition governor, versioned-writes flag, network-availability flag, guidance, image paths, deadline, mode, resume plan, and conversation identifiers.

### 3.2 Model layer

`src/system/model_client.py` defines one interface (`ModelClient.chat`, `chat_stream`, `chat_response`) implemented by `HttpModelClient`, `NativeModelClient` (an Ollama-style native chat API with `think` and `num_ctx`), and `FakeClient` for deterministic replies. `MetaModelAPIClient.client_for_config(config)` selects the client from configuration. `ChatResponse` normalizes native and OpenAI-style tool calls, estimates tokens, and builds image-bearing messages. Per the README, Llama 3.2 served locally through Ollama handles front-end conversational turns, Muse Spark Open (via Baseten) is the agentic reasoning engine for goal understanding, interviewing, plan and DAG construction, recall and adaptation of past workflows, repair of failed steps, and verification, Clef 9B handles compact routing and ranking decisions, and image, transcription, and segmentation are separate tool-level models rather than the agent itself.

### 3.3 Intake, mode selection, and the verified specification

The first pipeline step is choosing a mode. Plan mode is the default. Ask mode runs `InterviewRunner.start_from_message(message, ask, approve, use_memory)` with a bound on question count (`max_questions`), producing an `InterviewResult`; the interview is conducted in chat rather than in cards (`_reply`, `_record_exchange`, `_content_words`, `_goals_related`). `ensure_template` writes the spec-sheet template, `_save_spec` persists the result, and `load_attached_spec(sheet_text, approve)` allows an attached sheet to supply requirements directly. `_prefill(spec, previous)` carries over details from a prior goal.

The specification is a `Spec` dataclass (`src/agentic/spec.py`) with `to_dict`/`from_dict`, a `verify()` method, rendering via `spec_sheet` and `spec_sheet_md`, budget parsing via `_parse_budget`, and `parse_spec_sheet` for Markdown sheets containing placeholders (`PLACEHOLDERS`). Verification of the spec is the gate that makes the interview output machine-checkable before planning begins.

### 3.4 Recall and research

`src/memory/memory.py` implements `Memory` over an embedder and a store, with an entity graph. It records short-term turns (`record_stm`), episodic content (`record_episodic`), images (`record_image`), free-form memory (`remember`), and conversation summaries (`record_summary`); it recalls via `recall` and `recall_both(query, episode_limit, knowledge_limit)`; exposes `conversation_history`, `conversation_context`, and `forget_search`; and supports `prune`, `forget`, `record_access`, and promotion of episodic points into long-term memory (`promote_to_ltm`).

`src/memory/stores.py` provides interchangeable adapters — `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore` — behind a common interface, with `make_store` performing backend selection and `retention_rank` for decay-aware ordering. Search is hybrid: `_cosine` for dense similarity, `keyword_sparse_vector`/`sparse_weights` for keyword vectors, `_rrf` for fusion, and `_hybrid_search` to combine them. The README states the selection order: an existing or configured Qdrant store is preserved, otherwise SQLite+FAISS is preferred, falling back to Qdrant and then plain SQLite, with `AIDON_MEMORY_BACKEND` able to force a backend. Embeddings come from a local embedding model loaded through Sentence Transformers and PyTorch, with `HashEmbedder` available as a non-embedding path.

Research is separate from memory and is source-bound. `src/agentic/research.py` defines `Researcher(timeout_seconds, allowlist, grants, parallel_tools, allow_local, cache)` with `fetch(url)` and `research(question, urls, claims)`, returning `Source` and `ResearchReport` objects. A `_NoRedirect` handler constrains redirects, and HTML is stripped via `memory.kb.strip_html`. `PlanningMixin._research_and_replan(plan, goal, spec)` allows research findings to trigger replanning, bounded by `MAX_REPLANS`.

### 3.5 Planning as a DAG

`PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)` constructs the plan, drawing on `_memory_context` and `_memory_query_variants` for recalled context, `_failure_lessons_note` for prior failure lessons, and `skill_full` for skill text, capped by `_SKILL_FULL_CHARS`. Skill text originates in `PluginRegistry.skill_texts()`, filtered by `_trusted_skill_stems()`, which implements the rule that only trusted skills enter plan prompts. `GoalRunner._composed_plan` and `_propose_join_step` support combining stored DAGs, and `_fallback_image_edit_plan` / `_is_image_edit_goal` handle image-editing goals; image generation is approval-gated and credit-aware, and `image_guard` exists in the agentic group.

The plan is represented in `src/agentic/dag.py` as `DAGNode` and `DAG`. Nodes serialize (`to_dict`/`from_dict`); the DAG supports `snapshot`, `add`, `remove`, `modify`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, and `compute_levels`; `route_executor(node)` assigns an execution route per node; and `validate_strict` provides the structural check. Paths can be relativized to a run directory (`relativize_paths`).

### 3.6 Sandboxed execution

Execution runs inside `src/capabilities/sandbox.py`'s `Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)`. `isolated()` reports whether isolation is actually in effect, `_apply_resource_limits` enforces memory, process, file-size, and CPU-second limits, `_bwrap_argv` builds the bubblewrap invocation, and `_interpreter_exposes` accounts for interpreter exposure; `run(command, env, input_text)` returns a `SandboxResult` with `ok()`. The README documents Modal Sandbox, Docker, subprocess, and a VM over SSH as backends, with bubblewrap as the local isolation default.

The only tools the loop executes directly are those in `src/capabilities/tools.py`: `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call(name, args)` and `names()`, path confinement via `_confined(workdir, name)`, and a `_calc` expression evaluator. `SIDE_EFFECT_TOOL_WORDS` and `allowed_side_effect_tools` mark which tools may have external effects.

### 3.7 Verification by code

`src/agentic/verify.py` implements verification over produced artifacts rather than over model claims. `verify_plan(workdir, deliverables, criteria)` evaluates each criterion via `check_criterion`, reading deliverables with `read_deliverable`, which extracts text from PDFs (`_pdf_literal_strings`, `_extract_pdf_text`), office documents (`_extract_office_text`), and binary formats (`_extract_binary_text`), using `zipfile` and `zlib` where needed. Criteria can be derived from the goal itself: `budget_currency_criteria` (with `_ledger_total` and `_currency_cents`), `requested_shopping_item_criteria`, and `requested_exact_content_criteria`. `plan_run.PlanRunMixin._execute_plan(goal, plan)` coordinates plan-wide validation and repair using these helpers together with the approval `Decision`.

An optional model second opinion exists (`verifier_model`, `_model_verifier_wanted`, `_resolve_model_verifier_mode`) and a critic mode (`_critic_wanted`, `_resolve_critic_mode`), but the README states the model verifier is off by default.

### 3.8 Repair of failed steps

When verification fails, only the failed steps are repaired, at most `MAX_ATTEMPTS` times per step and `MAX_PLAN_REPAIRS` plan-level repairs (`src/agentic/run_types.py`). Failure context is fed back into `_plan`, and `failure_lessons` in the memory group persists lessons. `capabilities/repair.py` appears in the tree; its internals are not in the signature snapshot.

### 3.9 Approval: one decision card, fail closed

`src/interface/approval.py` defines `ApprovalGate(decide, timeout_seconds, policy)` with a single `ask(kind, title, body)` method returning a `Decision`. One decision card is presented before any live action. On timeout the gate fails closed, i.e. the action is not approved. Approvals can also be issued by replying `approve` or `reject` on WhatsApp or Slack. Related interface modules — `preapproval`, `preapproval_gate`, `mode_stops`, `autonomy`, and `run_control` — appear in the tree but are not part of the signature snapshot.

### 3.10 Live execution and rollback

After approval, only the approved actions run live, are verified, and are rolled back on failure (`plan_is_reversible` in `run_types` determines reversibility). Live execution is where the sandbox's tentative results become externally visible.

### 3.11 DAG execution, checkpoints, and parallelism

`src/agentic/dag_executor.py` executes a DAG with crash-resume support. `DAGExecutor(dag, run_node, state, run_id)` maintains a DAG fingerprint (`_dag_fingerprint`, `_ensure_identity`) and per-node checkpoints keyed by node id (`_checkpoint_key`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`), exposes `partial_results()`, and provides `execute()`, `execute_parallel(max_workers)` with `resolve_parallel_workers`, and `resume()`. `_is_transient` distinguishes transient failures from durable ones.

### 3.12 Learning: DAGs, skills, and consolidation

Successful runs are persisted. `DagStore` (`src/agentic/dag_store.py`) is a file-based library supporting `list_dags`, `get`, `save(dag_id, goal, nodes, memory, merge, layout)`, `learn(goal, nodes)`, and `delete`, with goal slugging and safe identifiers.

Reuse is adaptive rather than replay. `DAG.dag_from_experience` reconstructs a DAG from stored experience; `DAG.adapt_dag(experience, new_goal, client)` and `_assumption_holds(assumption, old_goal, new_goal)` test whether stored assumptions still hold; `DAG.compose_dags` and `combine_dags` merge multiple DAGs with a join node. `src/agentic/adapt.py` performs lexical adaptation: `distinctive_words`, `_word_map`, `_replace_word`, `_replace_in_args`, `generalize_nodes`, `instantiate_template`, and `adapt_tools_skills`, with similarity thresholds and goal-shape matching from `memory.experience`.

Idle improvement over the skill library is handled by `learn_cycle.run_learn_cycle(home, sandbox, governor_check, max_per_day)`, which computes signatures and keywords and can consolidate and auto-retire skills. `skill_lifecycle.LifecycleStore` records successes, failures, and learns per skill, exposes `state(name)`, and enforces `governor_check(name, max_learns_per_day)`.

Budgets are enforced by `governor.Governor(home, max_calls, max_tokens, max_learns)`, which stores per-conversation caps on disk and provides `check` and `record`, failing closed.

### 3.13 Capability acquisition as a gated subsystem

Tool plugins are directories with a manifest and module files. `plugin_scan` provides `scan_plugin`, `plugin_tree_hash`, `sandbox_module_paths`, `BLOCKING_TYPES`, `SECRET_RE`, `NAME_RE`, `MAX_PLUGIN_BYTES`, and `adoption_gate`; `plugins.preflight_plugin` assembles a `Preflight` from scan findings and the adoption gate; `ask_plugin_approval` presents the request through the approval gate; and `commit_plugin` installs the plugin only after approval, with a registry lock (`_toolbox_lock`). `PluginRegistry.load_all`, `tool_names`, `tool_owner`, `skill_texts`, `call(name, args, ctx, context_factory, sandbox, attachments, approval_callback, execution_backend)`, `context_for`, and `adopt(source_dir, gate, approve, memory, conversation_id, tool_posture, kernel_mode, test_backend_factory)` complete the lifecycle. Per the README, adopted tools are usable immediately in the current run and in every later goal, and skills only influence planning once trusted.

### 3.14 Finalization and accounting

Completion is handled by `run_finalization`, `delivery_summary`, `report`, `result_delivery`, and `reply_delivery` in the interface and agentic groups, with `format_run_stats`, `format_elapsed`, and `ElapsedTimer` providing usage and elapsed-time reporting, and `trace` recording the run.

### 3.15 Deployment shape

The README states there is no central Aidon-hosted service: the app and WebUI run on the user's own machine or server, keys stay in local configuration outside the repository, and data leaves the machine only for selected features — the sandbox workdir to Modal for remote execution, and the data required by integrations such as Fish Audio, Gmail, or Slack to their providers.

## 4. Evaluation

The snapshot contains **no benchmarks, no accuracy figures, and no latency or cost measurements**. Nothing in the provided README, source tree, or signatures reports a measured success rate, a comparison against another agent, or a token budget that was actually achieved. The evaluation below is therefore a description of what the snapshot substantiates.

**Substantiated by code and configuration.**
- A single model interface with three real backends and a fake backend for deterministic replies.
- Four interchangeable memory stores with hybrid dense/sparse search and retention ranking, plus backend auto-selection with documented fallback order.
- A sandbox with explicit resource limits, an isolation report (`isolated()`), and a require-isolation flag, so isolation can be asserted rather than assumed.
- Verification that reads real artifact content — PDF text, office text, binary text — and can derive budget, shopping-item, and exact-content criteria from the goal.
- A fail-closed approval gate with a single entry point.
- Checkpointed, resumable, parallel DAG execution.
- File-based budget caps on calls, tokens, and learns, failing closed.
- A plugin pipeline whose adoption requires preflight findings, a scan, and an approval decision.

**Substantiated only by documentation.**
- The mode selection behavior (Plan default, Ask interview, attached spec sheet, Execute).
- The "at most 3 repair attempts" bound and the "facts only if a source excerpt contains them" research rule.
- The claim that reuse of saved workflows reduces repeated planning work "saving tokens and calls" — a design intent, not a measurement.
- The claim that a fast model tier keeps costs down for lightweight phases.
- The claim that the front-end local chat model keeps expensive agentic calls focused on planning and tool work.

**Not measured, and stated as such.**
- End-to-end success rate across goal types.
- Wall-clock or token cost per run.
- The effect of DAG reuse on cost.
- The effect of the optional model verifier on verification quality (it is off by default).
- Any comparison to other agent systems; none is presented in the snapshot.

The README is explicit about maturity: the project is marked experimental, was written from scratch over ten days, and is "still under development, with components continue to be tested as more features are added and deployed." A benchmark module (`agentic/benchmark.py`) and evaluation module (`agentic/eval.py`) exist in the tree, but their signatures are not in the snapshot, so no results can be attributed to them.

## 5. Limitations

**Unmeasured quality.** No numbers are reported for correctness, completeness, or cost. Claims about efficiency are directional.

**Incomplete implementation.** The README states that not all planned agentic capabilities are implemented. The "Future — post-hackathon" section lists items that are ideas only, and notes that only small parts of the first two exist:
- Procedural 3D game-asset generation: cube, sphere, and cylinder primitives exist, but an arbitrary crate, chair, or sword yields no usable mesh.
- A dedicated live toolset as a subsystem: individual live tools exist (YouTube, webcam), but the subsystem does not.
- A stronger sandbox backend: a Tier-2 backend behind the isolation seam is a spike, with bubblewrap remaining the default until probes say otherwise.
- Deterministic plan validation: a canonical plan format plus a cross-file validator that forces plan, ledger, and deliverables to agree by code before approval is not built. Until it exists, agreement between plan and artifacts is checked by the verifier rather than enforced structurally at plan time.
- A biological simulation layer with a fruit-fly connectome, including bio-inspired circuits, reinforcement learning with reward signals, adaptive neural processes, emergent decision-making, and the long-term question of whether machine sentience could emerge.

**Verification depends on readable artifacts.** `verify` extracts text from PDF, office, and binary formats; criteria are therefore strongest where deliverables are text- or ledger-shaped. The snapshot does not show verification for arbitrary media quality.

**Approval is the single human checkpoint.** One decision card gates live action, and it fails closed on timeout. This is a deliberate conservatism, but it means throughput is bounded by human responsiveness, and the snapshot does not describe partial or staged approvals beyond the preapproval modules present in the tree.

**Repair is bounded.** At most three attempts per failed step and a bounded number of plan repairs mean persistently failing goals end without success rather than escalating.

**Reuse is lexical and assumption-based.** Adaptation operates on distinctive words, word maps, and assumption tests over stored goals; a semantically similar but structurally different goal may not adapt cleanly, and the snapshot reports no measurement of adaptation quality.

**Optional integrations require separate configuration.** Web search (Tavily or SearXNG), YouTube, Gmail, Slack, Playwright MCP, and speech output each need their own credentials or local setup; the system is not functional end-to-end out of the box for those features.

**Configuration burden.** The quickstart requires the user to fill in an endpoint, key, and model name in `$AIDON_HOME/.env` after `setup.sh`.

## 6. Conclusion

Aidon is a small, experimental system that makes one architectural bet: an agent may plan and act autonomously, but it may not declare itself finished, and it may not touch the outside world without a human decision. The pipeline is deliberately linear — intake and mode selection, a verified specification, cited research and hybrid memory recall, DAG planning, sandboxed execution, code verification over real artifacts, bounded repair of only failed steps, a fail-closed approval card, live execution with rollback, and persistence of the DAG and skills for later adaptation. Capability growth uses the same discipline: plugins are sandbox-tested, statically scanned, and adopted only on approval; skills must reach trusted status before they may influence planning; budgets on calls, tokens, and learns fail closed.

The contribution is the design and its implementation shape, not a measured result. The snapshot reports no benchmark numbers, and the repository's own documentation states that the work is incomplete and still being tested.

## 7. References

Descriptive references to the pinned snapshot (commit `5ecbbdec`, 2026-11-04) and its documents. No external papers, authors, or DOIs are cited, because the snapshot cites none.

1. **README.md, Aidon repository (OppaAI/Aidon).** Project description, capability list, four hackathon capabilities, model and supporting-stack descriptions, quickstart, guides index, source layout, and the post-hackathon future section. Source of the seven-step execution summary, the at-most-three repair bound, the fail-closed approval rule, the trusted-skill rule, and the statement that no central Aidon-hosted service exists.
2. **Source tree (`src/`, vendor and static excluded).** Directory listing establishing the module groups `system`, `agentic`, `interface`, `capabilities`, `memory`, and `social`, plus `docker/` and `compose.yaml`. Used to name components and to distinguish modules that exist from modules whose behavior is documented.
3. **Signature snapshot (imports, classes, functions — no bodies), 24 flow-critical files.** `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, `src/interface/approval.py`. Used for the architecture description in Section 3.
4. **`docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`.** Referenced by the README as the guides for the four capabilities and workflow diagrams, prerequisites and launch, models and `.env`, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP, trust boundaries, run order and components, and the built/not-built split. Contents are not included in the snapshot; only their titles and README descriptions are used here.
5. **Badges and metadata in the README.** License Apache-2.0, status experimental, start date October 26, 2026, Python 3.12+, Ubuntu 22.04, and the named model and service providers (Baseten, Modal, Ollama, Fish Audio), used for the deployment and maturity statements.
6. **Demo assets.** `demo/assets/index.html`, described in the README as a standalone intro deck, and a YouTube demo link marked "coming soon," indicating the demo video is not yet available.