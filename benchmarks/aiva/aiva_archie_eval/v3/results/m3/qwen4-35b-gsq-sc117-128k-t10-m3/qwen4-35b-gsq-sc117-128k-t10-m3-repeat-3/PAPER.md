# Aidon: A Human-Gated, Verifiable Agent for Natural-Language Goal Execution

## Abstract

Aidon is an experimental autonomous agent that takes a goal expressed in plain natural language and carries it through research, planning, sandboxed execution, code-based verification, human approval, live execution, and learning. The system is designed for users who can describe what they want but do not want to write prompts or orchestrate steps themselves. Aidon offers three intake modes: Plan mode (the default), Ask mode, which runs a guided interview that produces a verified specification, and Execute mode, which runs straight through; an attached spec sheet can also supply requirements directly. A goal is turned into a directed acyclic graph of steps carrying dependencies, deliverables, and acceptance criteria, so that "done" is defined per step and dependencies are explicit. Work runs in a sandbox (Modal, Docker, subprocess, or a VM over SSH) and is verified by code that reads the produced deliverables; an optional model second opinion exists but is off by default. Only failed steps are repaired, with at most three attempts. Every consequential action passes a single human decision card before it goes live, and that card fails closed on timeout. Successful runs persist their DAG and any newly adopted skills, so later similar goals can recall and adapt prior workflows rather than replan from scratch. Aidon can also draft, sandbox-test, scan, and — on human approval — adopt new tools and plugins, with skills moving through a candidate → validated → trusted lifecycle. This paper describes the architecture and pipeline as evidenced by a pinned snapshot of the repository (commit `5ecbbdec`, 2026-11-04). The snapshot contains no benchmark numbers, accuracy figures, or latency measurements, and none are reported here.

## 1. Introduction

A recurring friction in using AI for complex tasks is not intelligence but orchestration: the user must know how to phrase a request, decompose it, and steer an assistant through the intermediate steps. Aidon's stated premise is that the agent should work out the workflow itself, while spending as little time and as few tokens as possible. The user supplies a goal; the system supplies the procedure.

Three design commitments shape the whole system and are the paper's contribution as documented in the snapshot:

1. **Natural language as the only required input.** Goals arrive as chat messages, WhatsApp or Slack messages, or command-line arguments. Where details are missing, an interview fills them in and produces a verified specification rather than an assumption.
2. **Verification by code, not by assertion.** Completion is decided by inspecting deliverables in the working directory against explicit criteria, with an optional model second opinion that is off by default.
3. **Human consent as a hard gate.** A single decision card precedes any live action, fails closed on timeout, and can be answered by replying `approve` or `reject` in messaging channels. Autonomy is bounded by the owner's approval.

A fourth commitment is economic: successful workflows are stored as DAGs and reused by adaptation, and a governor enforces per-conversation caps on calls, tokens, and learnings.

The system was built during a ten-day hackathon (October 26 – November 4, 2026) and is explicitly labelled experimental. The evaluation section below is correspondingly modest.

## 2. Related Work

This section is deliberately general. The snapshot contains no bibliography, so no external papers are cited; the categories below describe families of approaches rather than specific systems.

- **Conversational assistants** accept instructions and respond turn by turn. Aidon differs in that a conversational turn is not the unit of work: it is the input to a persistent run with a plan, a ledger of steps, and a verification stage.
- **Tool-using LLM agents** interleave model calls with tool invocations. The snapshot contains a ReAct-style helper (`run_react`) and a tool registry, but the primary control structure is a plan-and-execute loop over a DAG rather than an unbounded tool loop.
- **Plan-and-execute agents** decompose a goal before acting. Aidon's decomposition is graph-shaped (dependencies, deliverables, acceptance criteria) and is editable at runtime (`DAG.add`, `remove`, `modify`, `reorder`), which distinguishes it from a flat step list.
- **Retrieval-augmented generation** supplies context from a store. Aidon's memory is hybrid: dense embeddings plus optional learned sparse retrieval, with reciprocal-rank fusion, over episodic and knowledge collections, and with a stated rule that research facts are admitted only when a source excerpt contains them.
- **Skill and tool libraries** let agents accumulate capabilities. Aidon's acquisition path is gated: preflight, static scan for blocking patterns and secrets, sandbox testing, human approval, and a candidate → validated → trusted lifecycle in which only trusted skills enter plan prompts.
- **Human-in-the-loop systems** vary from advisory to blocking. Aidon's approval gate is blocking and fail-closed.

## 3. Method and Architecture

The pipeline below follows the order in which the snapshot's components are wired.

### 3.1 Entry, configuration, and runtime construction

`src/system/main.py` exposes `main(argv)`, built on `cli_parser.build_parser` and `cli_webui.run_webui`. The documented entry points are `python -m src.system.main goal "..."`, `./launch.sh` (WebUI at `http://127.0.0.1:8765/`), `./launch.sh --cli`, and `./launch.sh goal "..."`. `src/system/config.py` defines a `Config` dataclass loaded from the environment and a `.env` file under the Aidon home (`Config.load`, `default_home`, `load_dotenv`, `ensure_home`, `_tool_posture`). `src/system/runtime.py` supplies the shared construction helpers used by both CLI and service startup: `_make_memory`, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_run_workspace`, `_run_sandbox`, `_network_available`, `_cli_gate`, `_scheduled_gate`, `_startup_style`, and a lazily initialised `_LazyMemory`. The interface layer additionally provides messaging, a v1 API, MCP server/client modules, triggers, a scheduler loop, and run control.

### 3.2 Model layer and routing

`src/system/model_client.py` defines one interface (`ModelClient.chat`, `chat_stream`, `chat_response`) with several implementations: `HttpModelClient` (OpenAI-style base URL, key, model), `NativeModelClient` (endpoint, model, `think`, `num_ctx`), `MetaModelAPIClient`, and `FakeClient` for deterministic testing. `ChatResponse` parses native and OpenAI tool-call formats and estimates tokens. Per the README, the agentic reasoning model is Muse Spark Open served through Baseten; Llama 3.2 served by local Ollama handles lightweight conversational turns; Clef 9B handles compact routing and ranking decisions such as intent routing and workflow selection; Muse Image 1.0 is used as a tool, not as the agent; Muse Voice Transcribe provides speech-to-text; SAM provides segmentation; Fish Audio provides text-to-speech; EmbeddingGemma 2 provides embeddings. Routing-related modules (`router.py`, `semantic_router.py`, `clef_router.py`, `clef_client.py`, `model_router.py`) appear in the tree; the snapshot gives signatures only, so their internal behaviour is not described here.

### 3.3 Mode selection and intake

Plan mode is the default. Ask mode runs a guided interview that converts chat answers into a verified spec. Execute mode runs straight through. An attached spec sheet can supply requirements directly. `src/agentic/interview.py` implements `InterviewRunner` with `start_from_message(message, ask, approve, use_memory)`, `load_attached_spec(sheet_text, approve)`, `_prefill(spec, previous)`, `_save_spec`, `ensure_template`, and `_record_exchange`, returning an `InterviewResult`. `_goals_related(new_goal, prev_goal)` and `_content_words(text)` support the interview's continuity checks.

### 3.4 Specification

`src/agentic/spec.py` defines `Spec` with `to_dict`, `from_dict`, and `verify`, plus `spec_sheet`, `spec_sheet_md`, `parse_spec_sheet`, and `_parse_budget`. The spec is the verified contract that the interview produces and that planning consumes; `GoalRunner.run(goal, spec, research_report, live_actions)` takes it as an argument.

### 3.5 Research and recall

`src/agentic/research.py` defines `Researcher(timeout_seconds, allowlist, grants, parallel_tools, allow_local, cache)` with `fetch(url)` and `research(question, urls, claims)`, returning a `ResearchReport` of `Source`-backed items. A `_NoRedirect` handler controls redirects. The README states that research covers web search and YouTube, that recall is hybrid over past episodes and knowledge, and that facts are admitted only if a source excerpt contains them. `src/memory/memory.py` provides `recall`, `recall_both(query, episode_limit, knowledge_limit)`, `forget_search`, `record_episodic`, `record_stm`, `record_image`, `promote_to_ltm`, `conversation_history`, `conversation_context`, and `record_summary`. `src/memory/stores.py` provides `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore` behind `make_store`, with `_cosine`, `_rrf`, `_hybrid_search`, and `retention_rank`. Backend selection prefers an existing or configured Qdrant store, otherwise SQLite+FAISS, then Qdrant, then plain SQLite; `AIDON_MEMORY_BACKEND` forces a choice.

### 3.6 Planning and DAG construction

`src/agentic/planning.py` implements `PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)`, together with `_memory_context`, `_memory_query_variants`, `_failure_lessons_note`, `_research_and_replan(plan, goal, spec)`, and `_fallback_image_edit_plan`. `MAX_REPLANS` bounds replanning. `src/agentic/dag.py` defines `DAGNode` and `DAG` with `add`, `remove`, `modify`, `reorder`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `snapshot`, `relativize`, `dag_from_experience`, `adapt_dag(experience, new_goal, client)`, `compose_dags`, and `combine_dags`. `route_executor(node)` selects an executor per node. `GoalRunner` exposes `_propose_join_step(goal, dags)` and `_composed_plan(experiences, goal)` for combining stored workflows.

### 3.7 Capability acquisition

`src/capabilities/plugins.py` implements the acquisition path: `preflight_plugin(source_dir)` produces a `Preflight` carrying findings, gate findings, and an approved hash; `scan_plugin` and `plugin_scan` supply `BLOCKING_TYPES`, `SECRET_RE`, `NAME_RE`, and `MAX_PLUGIN_BYTES`; `ask_plugin_approval(gate, approve, preflight, context)` requests human consent; `commit_plugin` records the adoption. `PluginRegistry` exposes `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `context_for`, `call`, and `adopt(source_dir, gate, approve, memory, conversation_id, tool_posture, kernel_mode, test_backend_factory)`. `src/capabilities/skill_lifecycle.py` provides `LifecycleStore` with `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check(name, max_learns_per_day)`, implementing the candidate → validated → trusted lifecycle. Per the README, adopted tools become usable immediately in the current run and in every later goal, and only trusted skills enter plan prompts.

### 3.8 Sandboxed execution

`src/capabilities/sandbox.py` defines `Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)` with `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits`, `_bwrap_argv`, and `_interpreter_exposes`, returning a `SandboxResult` with `ok()`. The README lists Modal Sandbox, Docker, subprocess, and a VM over SSH as backends, with Bubblewrap as the local isolation mechanism. `src/capabilities/tools.py` defines `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call(name, args)` and `names()`; the README describes these as the only tools the loop executes directly. `src/agentic/dag_executor.py` provides `DAGExecutor(dag, run_node, state, run_id)` with checkpoint get/set/clear keyed by node, a DAG fingerprint, `partial_results`, `execute`, `execute_parallel(max_workers)`, and `resume`, plus `_is_transient` and `resolve_parallel_workers`. `src/agentic/plan_run.py` coordinates plan-wide validation, repair, and execution via `PlanRunMixin._execute_plan(goal, plan)`, bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`. Only failed steps are repaired, at most three attempts.

### 3.9 Verification

`src/agentic/verify.py` implements verification by inspection rather than assertion: `read_deliverable`, `_extract_pdf_text`, `_extract_office_text`, `_extract_binary_text`, `resolve_in_workdir`, `check_criterion`, `verify_plan(workdir, deliverables, criteria)`, and derived criteria builders `budget_currency_criteria`, `requested_shopping_item_criteria`, and `requested_exact_content_criteria`, with `_ledger_total` and `_currency_cents` for monetary checks. An optional model second opinion (`verifier_model.py`, `_model_verifier_wanted`, `_resolve_model_verifier_mode`) and a critic mode (`_critic_wanted`, `_resolve_critic_mode`) exist but are off by default per the README.

### 3.10 Approval

`src/interface/approval.py` defines `Decision` and `ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)`. One decision card precedes any live action; it fails closed on timeout. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. `runtime._cli_gate` and `_scheduled_gate` construct gates for interactive and scheduled runs; `preapproval.py` and `preapproval_gate.py` appear in the interface layer.

### 3.11 Live execution and finalisation

Live execution runs only what was approved, verifies the result, and rolls back on failure; `plan_is_reversible` and `file_versions.py` support reversibility and versioned writes. `GoalRunner` mixes in `RunFinalizationMixin` and `RunSupportMixin`; `run_types.py` defines `RunReport` and the formatting helpers `format_run_stats`, `format_duration`, and `format_elapsed`, alongside `ElapsedTimer`.

### 3.12 Learning and governance

`src/agentic/dag_store.py` provides `DagStore(home)` with `list_dags`, `get`, `save(dag_id, goal, nodes, memory, merge, layout)`, `learn(goal, nodes)`, and `delete`. `src/agentic/adapt.py` provides `distinctive_words`, `_word_map`, `_replace_word`, `_replace_in_args`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience`, using `dag_similarity_threshold` and `goal_shape_for` from the experience store. `src/agentic/learn_cycle.py` provides `run_learn_cycle(home, sandbox, governor_check, max_per_day)` with `_consolidate` and auto-retirement. `src/agentic/governor.py` provides `Governor(home, max_calls, max_tokens, max_learns)` with `check` and `record`, described in its docstring as file-based and fail-closed.

## 4. Evaluation

The snapshot supports a qualitative evaluation only. **It contains no benchmark numbers, no accuracy figures, and no latency or cost measurements**, and none are reported here.

What the snapshot does establish:

- **Intake breadth.** Goals can be supplied through the CLI, the WebUI, WhatsApp, or Slack; Ask mode produces a verified spec via `Spec.verify`; an attached spec sheet is accepted through `load_attached_spec`.
- **Structured planning.** Plans are DAGs with dependencies, deliverables, and acceptance criteria, with `validate`/`validate_strict` and `topological_order` available, and with runtime editing operations.
- **Isolated execution.** Four documented backends (Modal, Docker, subprocess, SSH VM) behind a single `Sandbox` interface with resource limits and an `isolated()`/`require_isolation` flag.
- **Code-based verification.** Criteria are checked against files actually present in the working directory, including PDF, Office, and binary text extraction, ledger totals, currency amounts, and requested-item checks.
- **Human gating.** A single blocking approval card, fail-closed on timeout, with messaging-channel replies as an alternative input.
- **Reuse.** Stored DAGs can be recalled and adapted; `DagStore.learn` and `adapt_experience` implement the path, and the README states the intent is to save tokens and calls on similar future goals.
- **Self-extension.** Plugins are preflighted, scanned, sandbox-tested, and adopted only on human approval; skills follow a recorded lifecycle with a per-day learning governor.

The repository tree contains modules named `benchmark.py`, `eval.py`, `metrics.py`, and `autonomy_metrics.py`, but the snapshot provides no signatures or results for them, so no measurement can be attributed to them. The README notes that the three-minute demo video is "coming soon" and that an intro deck exists at `demo/assets/index.html`. The project is marked experimental and was written in ten days.

## 5. Limitations

Grounded in the snapshot:

- **Incomplete agentic coverage.** The README states that not all planned agentic capabilities are implemented yet.
- **Procedural 3D assets.** Cube, sphere, and cylinder primitives exist; an arbitrary crate, chair, or sword does not yet yield a usable mesh.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam); a dedicated live subsystem, distinct from sandbox tools, does not.
- **Sandbox backend maturity.** A stronger Tier-2 backend is a spike behind the isolation seam; Bubblewrap remains the default until probes say otherwise.
- **No deterministic plan validation.** A canonical plan format plus a cross-file validator — so that plan, ledger, and deliverables must agree by code before approval — is listed as future work, not built.
- **Verification is criteria-driven, not universal.** Verification depends on criteria that can be derived from the goal and on deliverables being readable by the extractors in `verify.py`.
- **Optional features are off by default.** The model second opinion is off by default; image generation is used only when a workflow requires it; learned sparse retrieval requires FastEmbed/SPLADE to be enabled.
- **Configuration burden.** Integrations such as Tavily or SearXNG, YouTube Data API, Gmail, Slack, Fish Audio, Playwright MCP, and Modal each require their own local configuration or credentials.
- **No hosted service.** There is no central Aidon-hosted service; the app and WebUI run on the user's own machine or server, and selecting Modal sends the configured sandbox workdir remotely.
- **Evidence limits of this paper.** The snapshot provides signatures without bodies, so statements about internal behaviour rest on docstrings, names, and the README rather than on inspected implementations.

## 6. Conclusion

Aidon is a small, human-gated agent that converts a natural-language goal into a verified DAG, executes it in a sandbox, checks completion by reading the deliverables, and asks a person to approve before anything goes live. Its distinguishing commitments are that verification is done by code rather than by model assertion, that approval fails closed, and that successful workflows are stored and adapted rather than replanned. The system is experimental, built in ten days, and explicitly incomplete; this paper reports its architecture as documented in a pinned snapshot and reports no measurements, because the snapshot contains none.

## References

1. **Aidon repository.** `OppaAI/Aidon`, Apache-2.0, status experimental, start date October 26, 2026. Pinned snapshot at commit `5ecbbdec`, dated 2026-11-04. Source of the README, the `src/` layout, and the signature snapshot used throughout this paper.
2. **README (pinned snapshot).** Project description; the four hackathon capabilities (natural-language and interview input; tool and skill creation; human-in-the-loop decision; DAG generation of workflows); the seven-step goal flow; model and supporting-stack listings; quickstart commands; `src/` grouping; post-hackathon future items.
3. **`docs/FEATURES.md`** — the four hackathon capabilities and Mermaid workflow diagrams (referenced in the README; not included in the snapshot).
4. **`docs/INSTALLATION.md`** — prerequisites, setup, and launch (referenced; not included in the snapshot).
5. **`docs/CONFIGURATION.md`** — models, `.env`, and the Aidon home (referenced; not included in the snapshot).
6. **`docs/USAGE.md`** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP (referenced; not included in the snapshot).
7. **`docs/SECURITY.md`** — trust boundaries and safe operation (referenced; not included in the snapshot).
8. **`docs/ARCHITECTURE.md`** — run order, components, storage, and security boundaries (referenced; not included in the snapshot).
9. **`docs/ROADMAP.md`** — what is built, what is not built yet, and what is post-hackathon (referenced; not included in the snapshot).
10. **Aidon source tree (`src/`, vendor and static excluded).** Grouped layout: `src/system/`, `src/memory/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, `src/social/`, plus `docker/` and `compose.yaml`. Used for the component inventory in Section 3.
11. **Aidon core structure (v1 snapshot — signatures, no bodies).** The 24 flow-critical files whose imports, classes, and function signatures are reproduced in the prompt: `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
12. **Services and models named in the README, without external citations.** Meta Model API (Muse Spark Open, Muse Image 1.0, Muse Voice Transcribe, SAM), Baseten (agentic inference), Modal (remote sandbox and Clef inference), local Ollama (Llama 3.2), Clef 9B (routing and ranking), Fish Audio (TTS), Google EmbeddingGemma 2 (embeddings), SQLite, FAISS, Qdrant, Docker, Bubblewrap, Tavily, SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, Three.js and three-vrm, FFmpeg, Pillow. These are listed as configuration targets, not as cited literature.