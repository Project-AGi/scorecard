# Aidon: A Human-Approved, Verifiable Goal-Execution Agent with Self-Extending Capabilities

## Abstract

Aidon is an experimental autonomous AI agent that takes a single goal expressed in plain natural language and carries it through to completion under human supervision. The system is designed around one premise: most people who want AI to do complex work cannot write effective prompts or sequence the steps themselves, so the agent should derive the workflow itself while spending as little time and as few tokens as possible. Aidon accepts goals through a WebUI, a command-line interface, WhatsApp, or Slack; it can run in a default Plan mode, in an Ask mode that interviews the user until a verified specification exists, or directly in Execute mode when an attached spec sheet already supplies the requirements. The resulting pipeline researches and recalls prior episodes and knowledge, constructs a plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, executes it inside a sandbox (Modal, Docker, subprocess, bubblewrap, or a remote VM over SSH), verifies outcomes by code rather than by model assertion, repairs only the failed steps within a bounded attempt budget, presents a single human decision card before any live action, executes only what was approved with rollback on failure, and persists the workflow graph and any newly adopted skills so that similar future goals can be recalled and adapted rather than re-planned. Capabilities grow through a plugin and skill system in which drafted tools are sandbox-tested, statically scanned, and adopted only on human approval, after which skills move through a candidate → validated → trusted lifecycle. This paper describes the architecture and the goal-execution flow as evidenced by a pinned snapshot of the repository, and states plainly what the snapshot does and does not establish.

## 1. Introduction

Aidon addresses a practical gap between what people want from AI and what they can currently operate. The README states the motivation directly: many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps, so the project lets the AI work out the workflow for its user's goal while using as little time and as few tokens as possible.

The stated contribution is a single system that combines four capabilities, presented in the README as the project's hackathon showcase:

1. **Natural language and interview as source input.** Goals are understood in plain language, and the agent can interview the user to fill in missing details, so that people without programming or AI experience can drive an autonomous agent by talking to it. Plan mode is the default; Ask mode offers a guided interview that produces a verified spec before planning. The same conversation works in chat, on WhatsApp or Slack, or on the command line.
2. **Self-extension through tool and skill creation.** The agent drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche tools tailored to a user's own task. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
3. **Human-in-the-loop decision.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Work runs in a sandbox first, is verified by code, and only failed steps are repaired, at most three attempts. The approval card fails closed on timeout, and approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.
4. **DAG workflow generation after successful runs.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

The whole codebase was written between October 26 and November 4, 2026, for the Meta Global AI Developer Hackathon, and the README marks the project as experimental and under active development. This paper is a description of that snapshot, not a report of measured results: the snapshot contains no benchmark numbers, accuracy figures, or latency claims, and none are asserted here.

## 2. Related Work

The snapshot does not cite external literature, so this section is deliberately general and describes categories of approach rather than specific systems.

- **Prompt-driven assistants.** The baseline approach asks the user to supply the procedure. Aidon's stated position is the inverse: the user supplies the goal, and the agent supplies the procedure. The interview-to-spec path is the mechanism by which missing procedure is elicited from the user rather than assumed.
- **Tool-using agent loops.** A ReAct-style loop is present in the codebase (`run_react` in `src/agentic/loop.py`), and a tool registry (`src/capabilities/tools.py`) is documented as "the only tools the loop executes directly." Aidon therefore sits in the general family of tool-calling agents, but distinguishes itself by gating live actions behind a human decision card and by verifying results in code.
- **Planners and workflow graphs.** Rather than emitting a loose list of steps, Aidon represents plans as DAGs with dependencies, deliverables, and acceptance criteria (`src/agentic/dag.py`, `src/agentic/dag_executor.py`). Saved graphs can be adapted to new goals (`src/agentic/adapt.py`) or composed and combined (`compose_dags`, `combine_dags`), which is a workflow-reuse posture rather than a from-scratch-replanning posture.
- **Retrieval-augmented memory.** Aidon keeps a hybrid memory stack: dense embeddings from EmbeddingGemma 2, optional learned sparse retrieval via FastEmbed/SPLADE with keyword vectors as fallback, reciprocal-rank fusion in `src/memory/stores.py`, and pluggable stores (in-memory, SQLite, SQLite+FAISS, Qdrant). Research facts are admitted only when a source excerpt contains them, which is a source-grounding constraint rather than a model assertion.
- **Sandboxed execution.** Execution is isolated by backend: Modal remote sandbox, Docker, bubblewrap, subprocess, or SSH to a VM the owner operates. The `Sandbox` class carries resource limits (memory, process count, file size, CPU seconds), an `isolated()` predicate, and a `require_isolation` flag, so isolation is a declared property rather than an assumption.
- **Human-in-the-loop control.** Approval is a first-class component (`src/interface/approval.py`) with a policy, a timeout, and a fail-closed default, plus pre-approval modules in the interface package. Autonomy is bounded by consent rather than by model confidence.

No other system is described here; the comparison is categorical only.

## 3. Method and Architecture

### 3.1 Configuration, entry points, and runtime construction

Aidon is configured from the environment and a `.env` file under an Aidon home directory (`src/system/config.py`: `Config.load`, `default_home`, `load_dotenv`, `ensure_home`, `workdir`, `library_dir`, `ingest_path`, `_tool_posture`). The quickstart is `./setup.sh`, filling in an endpoint, key, and model name in `$AIDON_HOME/.env`, then `./launch.sh` for the WebUI at `http://127.0.0.1:8765/`, `./launch.sh --cli` for conversational command-line chat, or `./launch.sh goal "Plan a dinner for two"`. The equivalent module entry point is `python -m src.system.main goal "..."`.

`src/system/main.py` builds the parser (`cli_parser.build_parser`), can start the WebUI (`cli_webui.run_webui`), and constructs a `GoalRunner` from `src/agentic/loop.py`. Shared construction helpers live in `src/system/runtime.py`: `_make_memory`, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_run_workspace`, `_run_sandbox`, `_network_available`, `_cli_gate`, `_scheduled_gate`, `_startup_style`, and a `_LazyMemory` wrapper that defers memory construction.

Model access is abstracted behind one interface with several implementations (`src/system/model_client.py`): `ModelClient` with `chat`, `chat_stream`, and `chat_response`; `HttpModelClient` (OpenAI-style, with `api_base`, `api_key`, `model`, `timeout`); `NativeModelClient` (endpoint, model, `think`, `num_ctx`); `MetaModelAPIClient`; and `FakeClient`, a deterministic stub used for testing. `ChatResponse` parses native and OpenAI-style tool calls and can estimate tokens and build image-bearing messages.

The README fixes the model roles: Muse Spark Open via the Baseten API is the main agentic model for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results, with lightweight phases able to use a fast tier; Llama 3.2 served by local Ollama handles the front-end chat experience; Clef 9B, served by Modal, handles compact routing and ranking decisions including intent routing and workflow selection; Muse Image 1.0 is an optional tool for image and diagram work; Muse Voice Transcribe provides speech-to-text; SAM provides segmentation for video editing; Fish Audio provides text-to-speech; EmbeddingGemma 2 provides embeddings. The `src/agentic` package contains `router.py`, `semantic_router.py`, `model_router.py` in `src/system`, and `clef_client.py`, `clef_router.py`, `clef_dag.py`, `clef_validate.py`, `clef_recovery.py`; the snapshot supplies no bodies for these, so their internal division of labour is not established here beyond the README's description of Clef's routing and ranking role.

Memory is constructed with automatic backend selection: an existing or configured Qdrant store is preserved, otherwise SQLite+FAISS is preferred, falling back to Qdrant and then plain SQLite; `AIDON_MEMORY_BACKEND` forces a choice. `src/memory/memory.py` exposes `record`, `record_image`, `record_stm`, `record_episodic`, `remember`, `record_access`, `recall`, `recall_both`, `forget_search`, `forget`, `prune`, `promote_to_ltm`, `conversation_history`, `conversation_context`, and `record_summary`. `src/memory/stores.py` implements the adapters and hybrid ranking (`_cosine`, `_rrf`, `_hybrid_search`, `retention_rank`), with retention and decay logic in `src/memory/retention.py`.

A `Governor` (`src/agentic/governor.py`) enforces file-based caps on calls, tokens, and learns per conversation and fails closed.

### 3.2 Step 1 — Mode selection

The README defines the flow's first step as choosing a mode. Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified spec. An attached spec sheet can supply the requirements directly, and Execute mode runs straight through. `GoalRunner.run` accepts `goal`, `spec`, `research_report`, and `live_actions`, and its constructor carries `mode`, `question_ask`, `resume_plan`, `resume_interview`, `deadline_seconds`, `think_max`, `research_mode`, `force_web`, `versioned_writes`, `network_available`, `allowed_side_effect_tools`, `run_control`, and related fields, indicating that mode, resumption, and side-effect policy are explicit run parameters rather than implicit behaviour.

### 3.3 Step 2 — Interview to a verified spec

`src/agentic/interview.py` implements `InterviewRunner` with `start_from_message`, `ensure_template`, `load_attached_spec`, `_prefill`, `_save_spec`, and `_record_exchange`, returning an `InterviewResult`. The interview is conducted in chat rather than in cards, per the module's own description. `src/agentic/spec.py` defines the `Spec` model with `to_dict`, `from_dict`, and `verify`, plus `spec_sheet`, `spec_sheet_md`, `parse_spec_sheet`, `_parse_budget`, and a `SPEC_SHEET_TEMPLATE` with `PLACEHOLDERS`. The spec is therefore a verified artefact: it can be rendered as Markdown, parsed back from a sheet, prefilled from a previous spec, and checked by `Spec.verify`. `_goals_related` compares a new goal against a previous one, which supports the recall-and-adapt path.

### 3.4 Step 3 — Research and recall

`src/agentic/research.py` defines `Source`, `ResearchReport`, and a `Researcher` constructed with a timeout, an allowlist, grants, parallel tools, a local-access flag, and a cache, exposing `fetch` and `research`. The README describes this step as web search and YouTube plus hybrid recall over past episodes and knowledge, with facts admitted only if a source excerpt contains them. `src/memory/memory.py`'s `recall_both` is the hybrid recall entry point, and `src/agentic/planning.py` supplies `_memory_query_variants` and `_memory_context` to build the recall query. Optional search providers are Tavily or SearXNG; YouTube search, metadata, and transcripts live in `src/social`. `src/system/runtime.py` can construct a deep researcher (`make_deep_researcher`), and `src/agentic` contains `deep_research.py`, `research_agents.py`, `research_allow.py`, and `research_cache.py`.

### 3.5 Step 4 — Planning as a DAG

`src/agentic/planning.py` provides `PlanningMixin` with `_plan(goal, failure_context, spec, research_context, skill_full, triage_note)`, `_research_and_replan`, `_memory_context`, `_failure_lessons_note`, and `_fallback_image_edit_plan`. The plan is built from the spec, the research context, recalled memory, failure lessons, and the text of trusted skills; `MAX_REPLANS` bounds replanning after research.

`src/agentic/dag.py` defines `DAGNode` and `DAG` with `add`, `remove`, `modify`, `reorder`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `snapshot`, `relativize`, `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags`. This is the representation the README describes: steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. `route_executor(node)` selects an executor per node, and `relativize_paths` normalises paths against the run directory.

`src/agentic/dag_executor.py` executes the graph with crash-resume checkpoints: `_dag_fingerprint`, `_checkpoint_key`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`, `partial_results`, `execute`, `execute_parallel`, and `resume`, with `_is_transient` distinguishing transient failures and `resolve_parallel_workers` sizing parallelism.

### 3.6 Step 5 — Sandboxed execution

`src/capabilities/sandbox.py` defines `Sandbox` with `workdir`, `timeout_seconds`, `mem_mb`, `nproc`, `fsize_mb`, `cpu_seconds`, `backend`, `allow_network`, and `require_isolation`, plus `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits`, `_bwrap_argv`, and `_interpreter_exposes`, returning a `SandboxResult` with an `ok()` predicate. The README names the backends: Modal Sandbox, Docker, subprocess, or a VM over SSH; bubblewrap is described in the roadmap section as the default local isolation mechanism.

`src/capabilities/tools.py` defines `Tool`, `ToolResult`, and `ToolRegistry` with `call` and `names`, described as the only tools the loop executes directly, with `_confined` path confinement and `_calc` arithmetic. `src/agentic/tool_dispatch.py` dispatches tool calls and normalises shell arguments (`_normalize_shell_args`), and `SIDE_EFFECT_TOOL_WORDS` in `run_types.py` marks tools with side effects.

### 3.7 Step 6 — Verification by code

`src/agentic/verify.py` is described as "evidence, not assertion." It resolves names inside the workdir (`resolve_in_workdir`, `_relative_name`), reads deliverables (`read_deliverable`), extracts text from PDF (`_extract_pdf_text`, `_pdf_literal_strings`), office documents (`_extract_office_text`), and other binaries (`_extract_binary_text`), and evaluates criteria with `check_criterion`. It also derives goal-specific criteria: `budget_currency_criteria` (with `_ledger_total`, `_currency_cents`, `_currency_list`), `requested_shopping_item_criteria`, and `requested_exact_content_criteria`, all feeding `verify_plan(workdir, deliverables, criteria)`.

`src/agentic/plan_run.py` provides `PlanRunMixin._execute_plan(goal, plan)`, coordinating plan-wide validation, repair, and execution. `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` bound repair, and the README states that only failed steps are repaired, at most three attempts. A model verifier is optional and off by default (`_model_verifier_wanted`, `_resolve_model_verifier_mode`, `src/agentic/verifier_model.py`), and a critic mode is separately resolvable (`_critic_wanted`, `_resolve_critic_mode`, `src/agentic/critic.py`).

### 3.8 Step 7 — Human approval

`src/interface/approval.py` defines `Decision` and `ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)`. The README describes one decision card before any live action, failing closed on timeout, with approvals also available by replying `approve` or `reject` on WhatsApp or Slack. `src/interface` additionally contains `preapproval.py`, `preapproval_gate.py`, `mode_stops.py`, `run_control.py`, `reply_delivery.py`, and `result_delivery.py`, indicating that approval, run control, and delivery are separated concerns.

### 3.9 Step 8 — Live execution

After approval, the README states that Aidon executes only what was approved, verifies, and rolls back on failure. `plan_is_reversible` in `run_types.py` classifies reversibility, and `src/agentic/file_versions.py` plus the `versioned_writes` flag support versioned writes. `src/capabilities/repair.py` handles repair of failed steps.

### 3.10 Step 9 — Learning and persistence

`src/agentic/dag_store.py` provides `DagStore` with `list_dags`, `get`, `save`, `learn`, and `delete`, backed by files for the WebUI DAG editor, with `_goal_slug` and `_safe_id` naming. `src/agentic/adapt.py` adapts a saved workflow to a new goal instead of replaying it blindly: `distinctive_words`, `_word_map`, `_replace_word`, `_replace_in_args`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience`, using `dag_similarity_threshold` and `goal_shape_for` from `src/memory/experience.py`. `GoalRunner` exposes `_propose_join_step`, `_composed_plan`, and `_is_image_edit_goal` for composing multiple saved graphs.

Skills and plugins are governed separately. `src/capabilities/plugins.py` provides `preflight_plugin`, `ask_plugin_approval`, `commit_plugin`, and a `PluginRegistry` with `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `call`, `context_for`, and `adopt`. `src/capabilities/plugin_scan.py` supplies `BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `NAME_RE`, `SECRET_RE`, `scan_plugin`, `adoption_gate`, `plugin_tree_hash`, and `sandbox_module_paths`, which is the static scan and adoption gate described in the README. `src/capabilities/skill_lifecycle.py` provides `LifecycleStore` with `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check`, implementing the candidate → validated → trusted lifecycle. `src/agentic/learn_cycle.py` runs an idle self-improvement cycle over the skill library (`run_learn_cycle`, `_consolidate`, `_signature`, `_keywords`) under a daily learn cap.

### 3.11 Cross-cutting controls

Budgets (`src/agentic/budgets.py`), the `Governor`, tracing (`src/agentic/trace.py`), checkpoints, run control and resumption (`src/agentic/resume.py`, `src/interface/run_control.py`), context policy (`src/agentic/context_policy.py`), and elapsed timing (`src/agentic/elapsed.py`, `ElapsedTimer`) bound and record a run. `format_run_stats`, `format_duration`, and `format_elapsed` render the run report, and `src/agentic/run_finalization.py` and `delivery_summary.py` close it out.

## 4. Evaluation

The evaluation below is limited to what the snapshot establishes. **No benchmark numbers, accuracy figures, or speed claims are reported in the snapshot, and none are made here.**

**What the snapshot shows Aidon can do.**

- Accept a goal in plain language through a WebUI, a command-line interface, WhatsApp, or Slack, and run it via `./launch.sh goal "..."` or `python -m src.system.main goal "..."`.
- Run in three modes: default Plan, Ask (interview to a verified spec), and Execute (straight through, or from an attached spec sheet).
- Produce a verified spec through a chat interview, with a Markdown spec sheet that can be parsed back, prefilled from a previous spec, and checked by `Spec.verify`.
- Perform source-grounded research with an allowlist, grants, and caching, and hybrid recall over episodic and knowledge memory, admitting facts only when a source excerpt contains them.
- Represent a plan as a DAG with dependencies, deliverables, and acceptance criteria; validate it structurally (`validate`, `validate_strict`); execute it sequentially or in parallel with checkpoints and crash-resume.
- Execute in a sandbox across Modal, Docker, bubblewrap, subprocess, or SSH to a VM, with declared resource limits and an `isolated()` predicate.
- Verify deliverables by code, including text extraction from PDF, office, and binary artefacts, plus goal-derived criteria for budgets, shopping items, and exact requested content.
- Gate every live action behind a single human decision card that fails closed on timeout, with approval by reply on WhatsApp or Slack.
- Execute only approved actions, verify, and roll back on failure, with reversibility classification and versioned writes.
- Persist DAGs to a file-based library and adapt them to similar goals, with similarity thresholds and word-level substitution, plus composition and combination of saved graphs.
- Grow its own capabilities: draft a plugin directory, sandbox-test it, scan it for unsafe patterns, adopt it on human approval, and move skills through candidate → validated → trusted, with only trusted skills entering plan prompts.
- Bound cost and behaviour with a fail-closed governor over calls, tokens, and learns, plus budgets, replan caps, and attempt caps.
- Support optional multimodal and integration features: image generation and editing, speech-to-text, text-to-speech, segmentation for video editing, charts, documents and office output, GitHub and Gmail tools, YouTube search and transcripts, Playwright MCP browser automation, and an optional 3D avatar viewer.

**What the snapshot does not establish.** The tree contains measurement scaffolding — `src/agentic/benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, `counting.py`, `trace.py` — but the snapshot provides no results from it. Likewise, `src/system/model_client.py` includes a `FakeClient` for deterministic testing, but no test results are given. The README notes that the demo video is "coming soon" and that the project was built over ten days with components still being tested. Any statement about how often Aidon succeeds, how long a run takes, or how many tokens it saves is therefore unsupported by this snapshot.

## 5. Limitations

The following limitations are grounded in the snapshot itself.

- **Experimental and incomplete.** The README marks the status as experimental and states that Aidon was built during a ten-day hackathon and that "not all planned agentic capabilities are implemented yet."
- **Procedural 3D asset generation is limited to primitives.** Cube, sphere, and cylinder primitives exist; a request for an arbitrary crate, chair, or sword gets no usable mesh yet.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam), but a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet exist.
- **Sandbox backend is not settled.** A stronger Tier-2 backend is described as a spike behind the isolation seam, with bubblewrap remaining the default until probes say otherwise. Isolation quality therefore depends on the selected backend.
- **Plan validation is not deterministic across files.** A canonical plan format plus a cross-file validator, so that plan, ledger, and deliverables must agree by code before approval, is listed as future work. Structural DAG validation exists, but this cross-artefact agreement is not yet enforced.
- **Verification is criterion-driven.** Verification checks criteria against deliverables in the workdir; correctness therefore depends on criteria being expressible and on the deliverable being readable by the extractors provided.
- **Bounded repair.** Failed steps are repaired at most three attempts, and replanning is bounded by `MAX_REPLANS`; a step that cannot be repaired within these bounds is not recovered by the described flow.
- **Fail-closed approval blocks progress on timeout.** If no human decision arrives within the timeout, the approval card fails closed, so unattended runs stall rather than proceeding.
- **Model verification is off by default.** The optional model second opinion is disabled unless requested, so verification rests on code checks.
- **Optional integrations require their own configuration.** Tavily or SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, Fish Audio, and remote Modal execution each require local configuration or credentials, and each sends the data its feature needs to its provider.
- **No central hosted service.** Aidon runs on the user's own machine or server; there is no Aidon-hosted service, so availability, scaling, and persistence are the operator's responsibility.
- **Memory backend behaviour is conditional.** Backend selection is automatic with fallbacks (Qdrant preserved if configured, otherwise SQLite+FAISS, then Qdrant, then plain SQLite), and learned sparse retrieval is optional, with keyword vectors used when it is not enabled. Retrieval quality therefore varies with configuration.
- **Platform requirements.** The README lists Python 3.12+ and Ubuntu 22.04, with NVIDIA acceleration; other platforms are not described.
- **Unresolved internal detail.** Several modules appear in the tree without bodies in the snapshot (for example the `clef_*` modules, `swarm.py`, `kernel.py`, `governor` internals, and the `security_rules/` directory), so their behaviour is not established here beyond their names and the README's descriptions.

## 6. Conclusion

Aidon is a compact, human-supervised goal-execution agent whose design centres on three commitments: the user states a goal in ordinary language rather than a procedure; every consequential action passes a human decision card that fails closed; and results are verified by code rather than asserted by a model. Its pipeline — mode selection, interview to a verified spec, source-grounded research and hybrid recall, DAG planning with dependencies and acceptance criteria, sandboxed execution with bounded repair, code-based verification, approval, live execution with rollback, and persistence of the workflow graph and adopted skills — is expressed in the repository as separate, named components, with cost and behaviour bounded by a fail-closed governor and explicit attempt and replan caps. The system also grows its own capabilities through a plugin and skill lifecycle that requires sandbox testing, static scanning, and human adoption. The snapshot supports this architectural description but contains no measurements, so the honest evaluation is that Aidon demonstrates a complete, inspectable design for verifiable, consent-bounded autonomous goal execution, built in ten days, with several capabilities explicitly unfinished.

## 7. References

All references are descriptive entries for the pinned snapshot and its own documents. No external papers, authors, or DOIs are cited, because the snapshot cites none.

1. **Aidon repository.** `OppaAI/Aidon`, commit `5ecbbdec`, pinned 2026-11-04. Apache-2.0 licence; status experimental; start date October 26, 2026. Source of the README, source tree, and core structure signatures used throughout this paper.
2. **README (pinned snapshot).** Project description; the four hackathon capabilities; the seven-step flow (mode selection, research and recall, planning, sandbox, approval, live, learn); quickstart commands; model roles; supporting stack; `src/` layout; post-hackathon future items. Basis for Sections 1, 3, 4, and 5.
3. **`docs/FEATURES.md`** — the four hackathon capabilities and Mermaid workflow diagrams. Referenced by the README; not included in the snapshot.
4. **`docs/INSTALLATION.md`** — prerequisites, setup, and launch. Referenced by the README; not included in the snapshot.
5. **`docs/CONFIGURATION.md`** — models, `.env`, and the Aidon home. Referenced by the README; not included in the snapshot.
6. **`docs/USAGE.md`** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP. Referenced by the README; not included in the snapshot.
7. **`docs/SECURITY.md`** — trust boundaries and safe operation. Referenced by the README; not included in the snapshot.
8. **`docs/ARCHITECTURE.md`** — run order, components, storage, and security boundaries. Referenced by the README; not included in the snapshot.
9. **`docs/ROADMAP.md`** — what is built, what is not built yet, and what is post-hackathon and neither built nor demoed. Referenced by the README; not included in the snapshot. Basis for the future-work items in Section 5.
10. **Aidon source tree (`src/`, vendor and static excluded).** Package grouping: `src/system/` (config, model client, entry point), `src/memory/` (stores, embeddings, records, entity graph, KB, experience, redaction), `src/agentic/` (goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, research), `src/interface/` (WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), `src/capabilities/` (sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video), `src/social/` (one-way publishing to Threads and Instagram, plus YouTube search, metadata, and transcripts), `docker/`, and `compose.yaml`. Basis for Sections 3 and 5.
11. **Aidon core structure (v1 snapshot — signatures, no bodies).** The 24 flow-critical files: `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`. Basis for the component-level claims in Section 3.
12. **DeepWiki documentation link.** The README points readers to Aidon documentation on DeepWiki. Not included in the snapshot; not consulted here.
13. **Demo assets.** `demo/assets/index.html`, the standalone Aidon intro deck, and a YouTube demo link marked "coming soon" in the README. Not included in the snapshot; no measurements are drawn from it.