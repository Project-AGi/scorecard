# Aidon: Safe, Verifiable Goal Execution for a Natural-Language Autonomous Agent

## Abstract

Aidon is an experimental autonomous agent that accepts a goal in plain natural language and carries it through planning, sandboxed execution, code-based verification, human approval, live execution, and learning. The system is built for users who do not write prompts: a goal typed in chat, on WhatsApp, on Slack, or on the command line may be turned into a verified specification by a guided interview, or passed straight through for execution. Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria rather than as flat lists of instructions. Work runs first in a sandbox (Modal, Docker, subprocess, bubblewrap, or a VM over SSH) with resource limits and an explicit isolation report; results are checked by code that inspects deliverables, budgets, and itemized content, with an optional model second opinion that is off by default. Only failed steps are repaired, under explicit attempt and plan-repair caps. Every consequential live action passes a single human decision card that fails closed on timeout. Successful workflows are persisted as DAGs and can be recalled, generalized, and adapted to new goals; tools and skills are drafted, sandbox-tested, statically scanned, adopted only on human approval, and follow a candidate → validated → trusted lifecycle, with only trusted skills entering plan prompts. A small model set is used in tiers: a local front-end chat model, a remote agentic reasoning model, a compact decision model for routing, and optional image, transcription, segmentation, and speech-output services. The pinned snapshot contains no recorded measurements; this paper therefore reports architecture and observable design properties only.

## 1. Introduction

Many people want an AI system to accomplish non-trivial tasks, but lack the vocabulary or the patience to decompose those tasks into prompts and steps. Aidon's stated premise is that the decomposition should be done by the agent itself, under two constraints: the human keeps decision authority over consequential actions, and nothing the agent claims to have done counts as done unless code can show it.

Three problems frame the design. First, **specification gap**: goals arrive vague, so the agent must elicit missing details rather than guess silently. Second, **capability gap**: real tasks need capabilities the agent does not ship, so the agent must build and adopt new tools and skills without silently widening its own authority. Third, **verification gap**: an agent that asserts success is not an agent that succeeded, so acceptance must be checked against artifacts, budgets, and file contents, with reproducible evidence.

Aidon's contribution, as observable in the pinned snapshot (commit `5ecbbdec`, dated 2026-11-04), is an end-to-end pipeline in which these three concerns are separate, ordered stages rather than implicit behavior: mode selection and specification, research and recall, DAG planning, sandboxed execution, human approval, live execution with verification and rollback, and learning. The repository also groups these stages into fixed source areas (`src/system`, `src/agentic`, `src/memory`, `src/capabilities`, `src/interface`, `src/social`), which is itself part of the contribution: the flow is inspectable.

The whole implementation was written between October 26 and November 4, 2026, for the Meta Global AI Developer Hackathon, and is labeled experimental.

## 2. Related Work

The snapshot describes Aidon against a general landscape of autonomous agents rather than against a specific prior system. In broad terms, agent frameworks typically expose a tool-calling loop over a fixed toolset chosen by the developer; Aidon instead treats the toolset and the skill set as objects the agent may extend at run time, under an adoption gate and a lifecycle. Plan-heavy agents author plans as ordered lists or trees; Aidon's plans are DAGs with explicit dependencies, deliverables, and acceptance criteria, and the DAG is the unit that is stored, recalled, and adapted. Verification-heavy agents commonly rely on a model grading its own output; Aidon pairs code-based checks with an *optional* model second opinion that the snapshot reports as disabled by default, which inverts the usual priority. Human-in-the-loop agents often gate dangerous actions individually; Aidon consolidates consequential actions into one decision card that fails closed. Memory-augmented agents typically recall by similarity; Aidon's research stage additionally requires that a fact be present in a source excerpt before it is treated as a fact.

The snapshot cites no external papers, benchmarks, or prior-agent comparisons, and none are invented here. The closest documented referents are Aidon's own documents and the vendor services it configures.

## 3. Method and Architecture

The pipeline below follows the run order stated in the README and the module layout in the source tree. Names in code style refer to files present in the snapshot.

### 3.1 Entry, configuration, and runtime construction

`src/system/main.py:main(argv)` builds the command line via `cli_parser.build_parser`, may hand off to the WebUI (`cli_webui.run_webui`), or start the goal loop (`agentic.loop.GoalRunner`). Configuration is loaded from the environment and a `.env` file under an Aidon home (`system/config.py:Config.load`, `default_home`, `ensure_home`, `workdir`, `library_dir`, `ingest_path`, `_tool_posture`). Model selection is a single interface with several implementations (`system/model_client.py`): `ModelClient` over `HttpModelClient` (OpenAI-style, with streaming and tool-call parsing for native and OpenAI formats), `NativeModelClient` (Ollama-style chat endpoint), `MetaModelAPIClient`, and a `FakeClient` that returns a fixed reply. `system/runtime.py` wires the rest: `_make_memory` behind a `_LazyMemory` proxy, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_network_available`, `_run_workspace`, `_run_sandbox`, and the gate constructors `_cli_gate` (interactive) and `_scheduled_gate`.

Model tiers, per the README: an agentic reasoning model (Muse Spark Open, served through Baseten) for goal understanding, interviewing, plan and DAG construction, workflow recall and adaptation, repair of failed steps, and verification; a local front-end chat model (Llama 3.2 over Ollama) for lightweight conversational turns; a compact decision model (Clef 9B) for routing and ranking, including intent routing and workflow selection; and optional services for image generation/editing, speech-to-text, segmentation, and text-to-speech.

### 3.2 Mode selection, intake, and specification

A goal enters in **Plan mode** (default), **Ask mode** (a guided interview that produces a verified spec before planning), or **Execute mode**. An attached spec sheet can supply requirements directly.

Intake is modeled by `agentic/intake.py` and `intake_schema.py`. Ask mode uses `agentic/interview.py:InterviewRunner`, which can start from a free-form message (`start_from_message`), write out a spec-sheet template (`ensure_template`, `SPEC_SHEET_TEMPLATE` from `spec.py`), consume an attached sheet (`load_attached_spec`), prefill from a prior specification (`_prefill`), record exchanges for the conversation log (`_record_exchange`), and save (`_save_spec`). `agentic/spec.py` defines `Spec` with `verify()`, plus `parse_spec_sheet`, `spec_sheet`, `spec_sheet_md`, and `PLACEHOLDERS`; `_parse_budget` normalizes budget text. Related modules in the snapshot include `chat_brief.py`, `capability_interview.py`, `interview_store.py`, and `question_dates.py`.

### 3.3 Routing, recall, and research

Intent routing is handled by `agentic/router.py`, `semantic_router.py`, and the Clef-backed `clef_router.py`/`clef_client.py`, with `direction.py` and `capability_triage.py` contributing triage.

Memory (`memory/memory.py:Memory`) records short-term turns (`record_stm`), episodic content (`record_episodic`), knowledge points (`record`), image-derived memory (`record_image`), and conversation summaries (`record_summary`), and recalls via `recall`, `recall_both`, `forget_search`, `conversation_history`, and `conversation_context`. Storage is pluggable (`memory/stores.py`): `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore`, selected by `make_store`. Ranking is hybrid — cosine similarity over dense vectors, fused with sparse rankings via reciprocal-rank fusion (`_rrf`, `_hybrid_search`), with retention ordering (`retention_rank`, `retention.decay_score`, `should_prune`, `is_grace_protected`). Embeddings use `memory/embedder.py`; the documented embedding model (EmbeddingGemma 2) runs locally through Sentence Transformers and PyTorch, with hash/keyword fallbacks. Redaction (`redaction.py`), retention (`retention.py`), the knowledge base (`kb.py`), the entity graph (`entity_graph.py`), failure lessons (`failure_lessons.py`), and experience records (`experience.py`) surround the store.

Research is evidence-bounded: `agentic/research.py:Researcher` is constructed with a timeout, an allowlist, grants, allow-listed local access, a cache, and parallel tool support; `research(question, urls, claims)` produces `Source` and `ResearchReport` objects. `_NoRedirect` controls following redirects. The README states the rule that facts are reported only when a source excerpt contains them. Adjacent modules are `deep_research.py`, `research_agents.py`, `research_allow.py`, `research_cache.py`, and `capabilities/search.py`; YouTube search, metadata, and transcripts live in `src/social/`.

### 3.4 Capability acquisition

A missing capability can be acquired rather than avoided. `system/goal_tools.py` and its variants (`goal_tool_creation.py`, `goal_tool_computer.py`, `goal_tool_mcp.py`, `goal_tool_research.py`) place acquisition near the goal; `capabilities/tool_discovery.py`, `tool_catalog.py`, `capability_lookup.py`, `capability_hub.py`, and `capability_registry.py` describe what exists.

A plugin is a directory containing a manifest plus module files. `capabilities/plugin_scan.py` defines the scan vocabulary (`BLOCKING_TYPES`, `RE`-based `NAME_RE` and `SECRET_RE`, `MAX_PLUGIN_BYTES`, `ScanFinding`), and `scan_plugin`, `plugin_tree_hash`, `plugin_is_adopted`, and `sandbox_module_paths` operate on it. `capabilities/plugins.py` then runs `preflight_plugin`, asks a human through `ask_plugin_approval(gate, approve, preflight, context)`, and commits under a registry lock (`commit_plugin`, `_commit_plugin_locked`, `_toolbox_lock`). `PluginRegistry.adopt` accepts a source directory together with a tool-posture setting, kernel mode, and a test-backend factory; `plugin_runtime.py` and `plugin_acceptance.py` cover execution and acceptance criteria; `mcp_discovery.py` and `mcp_acquisition.py` cover MCP-based capability discovery. `plugin_tree_size` bounds what can be adopted.

Skills follow a lifecycle tracked by `capabilities/skill_lifecycle.py` (`LifecycleStore` with `state`, `record_success`, `record_failure`, `record_learn`, `governor_check`) over `skill_library.py`, `skill_import.py`, and `skill_test_backend.py`. Candidate skills are tested before promotion, and per the README only *trusted* skills are placed into plan prompts. `capabilities/acquisition_governor.py`, `security_gate.py`, and `security_probe.py` implement the surrounding gates. A newly adopted tool is reported usable in the current run and in later runs.

### 3.5 Planning and DAG construction

`agentic/planning.py:PlanningMixin._plan` composes a plan from a goal, failure context, spec, research context, full skill text, and a triage note; `_memory_context` and `_memory_query_variants` retrieve prior episodes and knowledge; `_failure_lessons_note` injects what previously went wrong. A special-case `_fallback_image_edit_plan` and an `_is_image_edit_goal` check exist for image-editing goals, and `GoalRunner` offers `_composed_plan` and `_propose_join_step`.

The plan object is a DAG (`agentic/dag.py`): `DAGNode` with `to_dict`/`from_dict`, and `DAG` with `snapshot`, `add`, `remove`, `modify`, `reorder`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, and `relativize`. Steps carry dependencies, deliverables, and acceptance criteria. `context_policy.py`, `think_effort.py`, `prompts.py`, `plan_guard.py`, and `clef_dag.py` shape how the plan is produced and guarded. `MAX_REPLANS` bounds replanning in `planning.py`.

### 3.6 Sandboxed execution

`capabilities/sandbox.py:Sandbox` runs a command in an isolated workdir with configured `timeout_seconds`, `mem_mb`, `nproc`, `fsize_mb`, and `cpu_seconds`, an explicit `backend`, an `allow_network` flag, and `require_isolation`. `SandboxResult.ok()` reports the outcome; `isolated()` reports whether isolation was actually obtained, and `_apply_resource_limits` and `_bwrap_argv` implement the bubblewrap path; `_interpreter_exposes` probes what the interpreter exposes. Backends named in the snapshot include Modal Sandbox, Docker, subprocess, bubblewrap, and an SSH target VM; `modal_workers.py`, `remote_hub.py`, `remote_hub_server.py`, and `x11_driver.py` support remote and interactive execution.

Execution is coordinated by `agentic/plan_run.py:PlanRunMixin._execute_plan`, `plan_execution.py`, and `dag_executor.py:DAGExecutor`, which checkpoints per node (`_checkpoint_key`, `_get_checkpoint`, `_set_checkpoint`, `_clear_all_checkpoints`), fingerprints the DAG for identity (`_dag_fingerprint`, `_ensure_identity`), supports sequential `execute`, `execute_parallel` with `resolve_parallel_workers`, and `resume` from partial results with `_is_transient` distinguishing retryable failures. `tool_dispatch.py` dispatches tool calls inside the loop, with `_normalize_shell_args`; `capabilities/tools.py:ToolRegistry` exposes the sandbox tools that the loop executes directly, with path confinement (`_confined`) and a calculator (`_calc`). `capabilities/tools.py` is described in its own docstring as containing the only tools the loop executes directly.

### 3.7 Verification, repair, approval, and live execution

Verification is code-first (`agentic/verify.py`): `verify_plan(workdir, deliverables, criteria)` and `check_criterion` evaluate acceptance criteria; `read_deliverable` plus `_extract_pdf_text`, `_extract_office_text`, and `_extract_binary_text` read artifact contents (with `zipfile`/`zlib` for packaged formats); `_ledger_total`, `_currency_cents`, and `_currency_list` check monetary totals; `budget_currency_criteria`, `requested_shopping_item_criteria`, and `requested_exact_content_criteria` derive goal-specific criteria. `verifier_model.py`, `validator.py`, `critic.py`, and `cross_validate.py` provide the optional second opinion and cross-checking, with `_model_verifier_wanted` and `_critic_wanted` deciding whether the optional path is used.

Failure handling is targeted: only failed steps are repaired (`capabilities/repair.py`, `agentic/clef_recovery.py`), bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` defined in `agentic/run_types.py`, matching the documented policy of at most three attempts.

Approval is a single gate (`interface/approval.py:ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)` and a `Decision` type), constructed by `_cli_gate` for interactive runs and `_scheduled_gate` for scheduled ones. `preapproval.py`, `preapproval_gate.py`, and `mode_stops.py` place the gate before consequential actions. The gate fails closed on timeout. The same decision can be made by replying *approve* or *reject* over messaging (`messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`, `reply_delivery.py`). Cost and call caps are enforced file-based and fail closed by `agentic/governor.py:Governor(check, record)`, with `budgets.py` and `recall_budget.py` bounding spend.

Only approved steps go live (`capabilities/live.py`, `outbox.py`, `src/social/social.py`, `youtube_upload.py`, `email.py`, `gmail.py`, `mail_rules.py`), with verification after and rollback on failure; `file_versions.py` and `checkpoint.py`/`resume.py` back recovery, and `interfaces/run_control.py`-adjacent `interface/run_control.py` coordinates an in-flight run. Observability comes from `agentic/trace.py`, `metrics.py`, `autonomy_metrics.py`, `elapsed.py`, `counting.py`, and `artifact_inventory.py`.

### 3.8 Learning

`run_finalization.py:RunFinalizationMixin` closes a run, with `delivery_summary.py`, `result_delivery.py`, and `report.py` producing output. Eligible successful workflows are saved as DAGs (`agentic/dag_store.py:DagStore.save` and `.learn` over `_goal_words`, `_goal_slug`, `_safe_id`), and `experience.py` provides `dag_similarity_threshold` and `goal_shape_for` for matching. Recall and reuse then proceed through `adapt.py` (`generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, `adapt_experience` with word maps and `_replace_word`/`_replace_in_args` substitutions) and `dag.py` (`adapt_dag`, `compose_dags`, `combine_dags`, `_assumption_holds`). An idle cycle over the skill library (`learn_cycle.py`, with `_signature`, `_consolidate`, auto-retirement, and `max_per_day`) plus `LifecycleStore` bookkeeping keeps the adopted capability set from growing without bound.

### 3.9 Surfaces

Interactions are supported from a WebUI (`interface/webui*.py`), a command-line REPL (`repl.py`), messaging (`messaging.py`, `whatsapp.py`, Slack modules), a versioned HTTP API (`interface/v1.py`, `apikeys.py`), and MCP (`mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`, `capabilities/playwright_mcp.py`). Scheduled or triggered initiation uses `triggers.py` and `scheduler_loop.py`. There is no central Aidon-hosted service: the app and WebUI run on the owner's own machine or server, with keys kept in local configuration outside the repository.

## 4. Evaluation

The snapshot supports a qualitative evaluation only, and this paper reports no numbers.

**What the snapshot shows.** The pipeline from goal to completion exists as implemented modules for every stage described above: intake and spec verification (`spec.Spec.verify`), evidence-bounded research (`Researcher`, `Source`, `ResearchReport`), DAG construction with strict validation (`DAG.validate_strict`, `topological_order`), sandboxed execution with resource limits and an isolation report (`Sandbox`, `SandboxResult.ok`, `isolated`), crash-resume execution (`DAGExecutor.resume`), code-based acceptance checks over real artifact contents (`verify_plan`, ledger and currency helpers, PDF/office/binary text extraction), a single fail-closed approval gate, capped repair, and persistence of successful workflows (`DagStore.learn`, `adapt_experience`). The tool and skill path is gated in code: static scanning (`scan_plugin` with blocking types, name and secret patterns, size limits), preflight and human approval before commit, and a lifecycle store with per-day learning caps. Cost and call governance is enforced file-based and fails closed (`Governor`). Determinism primitives exist for testing: `FakeClient` accepts a fixed reply, and `ModelClient` exposes distinct transports, so a run can be driven without a live model. Evaluation and measurement scaffolding is present as modules — `benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, `practice.py`, `trace.py` — along with a sandbox-backed skill test backend and a `security_probe.py`.

**What the snapshot does not show.** The pinned repository was provided as signatures without bodies and without recorded outputs, so:

- no accuracy, success-rate, or completion-rate figure can be reported;
- no latency, throughput, token-count, or cost measurement can be reported, even though `elapsed.py`, `counting.py`, `metrics.py`, and `budgets.py` exist to produce such figures;
- no comparison against any alternative agent is documented;
- no rollout or field study is described;
- the demo video is listed as "coming soon" with an unfilled placeholder identifier, and the demo deck is an asset rather than a measurement;
- the `verify_plan` code path is present, but no report of how often code checks and the optional model check agree or disagree is included.

Where a claim below would need a number, no number is offered.

**Structural properties that can be checked without measurement.** Fail-closed behavior is a design invariant in two places (the approval gate and the governor), path confinement and resource limits are constructor arguments rather than defaults of convenience, and network access is an explicit flag with a `_network_available` probe feeding tool registration.

## 5. Limitations

Grounded in the README and the source tree:

- **Procedural 3D assets are incomplete.** Cube, sphere, and cylinder primitives exist; an arbitrary requested mesh (crate, chair, sword) does not yet.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam); a live subsystem distinct from sandbox tools does not.
- **Sandbox isolation is not uniformly strong.** The isolation seam is real and reported, but bubblewrap remains the default until probes justify a stronger "Tier-2" backend, which is only a spike. `require_isolation` and `Sandbox.isolated()` mean a run can proceed with degraded isolation, and that degradation is reported rather than hidden — but it must be acted on by the reader.
- **Plan validation is not fully deterministic.** A canonical plan format with a cross-file validator that forces plan, ledger, and deliverables to agree by code is listed as future work; agreement is therefore not yet enforced at the type level.
- **Verification is code-first but bounded.** Code checks cover text-bearing artifacts, budgets, and itemized content; the model second opinion is optional and off by default, so semantic quality of non-artifact outcomes rests largely on code-visible evidence.
- **Capability growth requires a human.** Plugins are adopted only on approval, and skills only reach *trusted* state after validation; autonomous growth is intentionally slower than the agent's speed of thought, and a rejected adoption stalls a goal that depended on it.
- **Fail-closed gating can block progress.** On approval timeout, nothing goes live; a runaway decision loop or an unreachable approval surface stops the run rather than proceeding.
- **Front-end quality depends on a small local model.** Conversational turns are served by Llama 3.2 over Ollama, so elicitation quality at the chat layer is bounded by a lightweight model, while heavier reasoning is remote.
- **Backend selection is preference-ordered, not negotiated.** Memory backends are chosen automatically with fallbacks (existing/configured Qdrant, then SQLite+FAISS, then plain SQLite, else overridden by `AIDON_MEMORY_BACKEND`), so behavior can differ between deployments with identical configuration files.
- **Verification of results depends on artifact presence.** `/verify.py` criteria assume deliverables exist on disk in the workdir; goals whose outcome is not a file (a conversation, a posted message, a decision) are checked by less tangible means.
- **Maturity.** The repository is labeled experimental, was written over roughly ten days, and its own note states that not all planned agentic capabilities are implemented and that components continue to be tested.

## 6. Conclusion

Aidon is an end-to-end run structure for natural-language goal execution in which specification, capability acquisition, planning, sandboxed execution, human approval, verification, and learning are separate, inspectable stages. Its distinctive commitments are that plans are DAGs with dependencies, deliverables, and acceptance criteria; that acceptance is decided by code over artifacts rather than by model assertion; that consequential actions pass one human gate that fails closed; and that acquired tools and skills enter a scan-test-approve-lifecycle path before they influence planning. The pinned snapshot supports these structural claims. It does not support quantitative ones: no accuracy, speed, or cost figures accompany it, and this paper reports none.

## References

1. **Aidon README** — pinned snapshot, repository `OppaAI/Aidon`, commit `5ecbbdec`, dated 2026-11-04; status *experimental*, license Apache-2.0, start date October 26, 2026.
2. **Source tree (`src/`)** — `system/` (config, model client, entry point), `agentic/` (goal loop, DAG, adapt, research, verification, budgets, trace), `interface/` (WebUI, messaging, v1 API, MCP, triggers, approval, run control), `capabilities/` (sandbox and execution, plugins and skills, search, voice, media), `memory/` (stores, embedder, experience, retention, redaction), `social/` (publishing, YouTube).
3. **`docs/FEATURES.md`** — the four hackathon capabilities and workflow diagrams.
4. **`docs/INSTALLATION.md`** — prerequisites, setup, launch.
5. **`docs/CONFIGURATION.md`** — models, `.env`, and the Aidon home.
6. **`docs/USAGE.md`** — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, MCP.
7. **`docs/SECURITY.md`** — trust boundaries and safe operation.
8. **`docs/ARCHITECTURE.md`** — run order, components, storage, security boundaries.
9. **`docs/ROADMAP.md`** — built, not built yet, and post-hackathon items.
10. **`LICENSE`** — Apache-2.0.
11. **`demo/assets/index.html`** — standalone intro deck; the YouTube demo is listed as forthcoming.
12. **DeepWiki index** — documentation Q&A entry point for the repository.
13. **Configured model and service set (as documented in the README)** — Muse Spark Open via Baseten (agentic reasoning), Muse Image 1.0 (images), Muse Voice Transcribe (speech-to-text), SAM (segmentation), Fish Audio (text-to-speech), Llama 3.2 over Ollama (front-end chat), Clef 9B on Modal (routing and ranking), EmbeddingGemma 2 locally embedded; infrastructure: Modal, Docker, bubblewrap, SSH; optional integrations: Tavily or SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, FFmpeg, Pillow.