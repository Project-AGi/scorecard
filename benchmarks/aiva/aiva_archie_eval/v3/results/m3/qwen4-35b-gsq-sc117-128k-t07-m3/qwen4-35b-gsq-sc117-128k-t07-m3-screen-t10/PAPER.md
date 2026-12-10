# Aidon: Human-in-the-Loop Goal Execution with Verifiable Plans, Sandboxed Work, and Learned Workflows

## Abstract

Aidon is an experimental autonomous agent that accepts a goal in plain language and carries it through planning, sandboxed execution, code-based verification, human approval, live execution, and learning. Goals may arrive through a local web interface, WhatsApp, Slack, or a command-line entry point; a mode is then selected, with a plan-first mode as the default and an interview mode, an attached specification sheet, or a direct execution mode as alternatives. In interview mode the agent asks questions until a structured specification can be verified. Research is performed over fetched pages, and past episodes and knowledge are retrieved with a hybrid dense-and-sparse search over SQLite+FAISS or Qdrant. The plan is built as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria; nodes carry arguments and dependency edges that admit topological scheduling, parallel execution, and crash-resume checkpoints. Steps run inside an isolated sandbox (bubblewrap, Docker, subprocess, Modal, or an SSH-hosted VM) and are verified by code that reads the produced deliverables; only failed steps are repaired, within bounded attempt and repair counts. Consequential live actions pass a human approval gate that fails closed on timeout. Completed DAGs, learned skills, and adopted tools are persisted for reuse and adaptation on similar later goals. This paper describes the system as documented in a pinned repository snapshot and its public source tree.

## 1. Introduction

Many people want to delegate complex tasks to AI without knowing how to write effective prompts or how to steer an agent through the intermediate steps a task requires. Aidon is built around the observation that the workflow itself, not the prompt, is usually the missing artifact. The user states a goal; the agent is responsible for deciding how the goal is broken into steps, what capabilities those steps need, and how the result is checked.

The snapshot frames Aidon as targeting four properties: natural-language and interview-based goal intake, self-extension through generated tools and skills, human review before consequential actions, and DAG representation of workflows so that successful runs can be reused. The stated motivation in the README is to let AI determine its own workflow while using as little time and tokens as possible.

What Aidon contributes, as documented, is an integrated pipeline rather than a single model call: intake and mode selection, a verified specification representation, research with sources and memory recall, DAG planning, isolated execution, code-based verification with bounded repair, a blocking approval gate, live execution of approved actions, and persistence of the workflow graph and skills for later reuse.

This paper is descriptive. It is written from a pinned snapshot (commit `5ecbbdec`) containing the README, the `src/` tree, and the signatures — imports, classes, and function names, without bodies — of 24 flow-critical modules. Claims about behavior therefore rest on documentation, docstrings, and signature evidence; implementation details that are not visible are not asserted.

## 2. Related Work

Aidin sits among the broad class of autonomous LLM agents that decompose a user objective into tool-invoking steps. In general terms, such systems differ along a few axes, and Aidon makes visible choices on each.

- **Prompt-driven versus workflow-driven execution.** Many agent frameworks rely on repeated model-decides-next-action cycles against a flat tool list. Aidon's README states that plans are DAGs with dependencies, deliverables, and acceptance criteria rather than loose lists, and the snapshot contains dedicated graph modules (`dag.py`, `dag_executor.py`, `dag_store.py`, `adapt.py`) alongside loop-level responders. A plain react-style helper (`run_react`) also exists in the snapshot, so both styles are present in the codebase.
- **Autonomy versus approval.** Some agent designs execute end-to-end; others require confirmation per action. Aidon's documented stance is that consequential live actions pass a human decision card that fails closed on timeout, with approvals also expressible as a reply on WhatsApp or Slack.
- **Sandboxing.** Executing untrusted generated code safely is a common concern. The snapshot contains a `Sandbox` class with backend selection, resource-limit application, a bubblewrap invocation path, and an `isolated()` predicate, plus README-documented Docker, Modal, subprocess, and SSH backends.
- **Memory.** Retrieval-augmented agents typically store embeddings in a vector store. Aidon's snapshot shows pluggable stores (in-memory, SQLite, SQLite+FAISS, Qdrant), dense plus optional learned sparse vectors combined by reciprocal-rank fusion, retention scoring, episodic-to-long-term promotion, and redaction.
- **Self-extension.** Tool and skill creation is a recurring idea in agent research. The snapshot documents a plugin directory format with manifest and module files, a static scan for unsafe patterns, adoption on human approval, and a skill lifecycle with candidate → validated → trusted states feeding plan prompts.

We deliberately keep this comparison general: the snapshot contains no bibliography, so no external papers are cited.

## 3. Method: Architecture of the Goal-Execution Pipeline

The pipeline below follows the order in which work occurs for a single goal, from arrival to completion. Component names are taken from the source tree; the flow steps are documented in the README's seven-step description.

### 3.1 Configuration and runtime construction

`src/system/config.py` defines a `Config` dataclass loaded from the environment and a `.env` file in an Aidon home directory (`default_home`, `load_dotenv`, `ensure_home`, plus `workdir`, `library_dir`, `ingest_path`, and a `_tool_posture` helper). `src/system/main.py` exposes `main(argv)`, which builds a parser from `cli_parser.build_parser`, can branch to `cli_webui.run_webui`, and otherwise constructs a goal run. `src/system/runtime.py` supplies shared construction helpers used by both entry points: `_make_memory`, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_run_workspace`, `_run_sandbox`, `_network_available`, `_startup_style`, `_cli_gate`, and `_scheduled_gate`. Memory construction is deferred behind `_LazyMemory`, which resolves the real memory object on first attribute access.

### 3.2 Model client abstraction

`src/system/model_client.py` defines a single client interface (`Message`, `ToolCall`, `ChatResponse`, and `ModelClient` with `chat`, `chat_stream`, `chat_response`) implemented by three transports: `HttpModelClient` (OpenAI-style payloads over HTTP with a keep-alive connection cache), `NativeModelClient` (an Ollama-style native endpoint with `think` and `num_ctx` options), and `MetaModelAPIClient`, plus a `FakeClient` for deterministic testing. `ChatResponse` exposes parsers for native and OpenAI-shaped tool calls, `estimate_tokens`, and image-carrying message builders. The README names the configuration tiers:Muse Spark Open as the agentic reasoning model served from Baseten, Llama 3.2 over local Ollama for lightweight conversational turns, Muse Voice Transcribe for speech-to-text, Muse Image 1.0 for image generation and editing, SAM for segmentation, Clef 9B on Modal for compact routing and ranking decisions, and EmbeddingGemma 2 for embeddings, with Fish Audio for speech output.

### 3.3 Intake, mode selection, and the verified spec

The README states that Plan mode is the default, that Ask mode runs a guided interview producing a verified spec, that an attached spec sheet can supply requirements directly, and that Execute mode runs straight through. In the snapshot, `src/agentic/interview.py` implements `InterviewRunner` with `start_from_message` (accepting message, ask, approve, and memory flags), `ensure_template`, `_prefill`, `_save_spec`, `_load_attached_spec`-style handling via `load_attached_spec`, `_record_exchange`, and a `_goals_related` check; its result is an `InterviewResult`. `src/agentic/spec.py` defines a `Spec` dataclass with `to_dict`/`from_dict`, a `verify` method, Markdown rendering (`spec_sheet`, `spec_sheet_md`), sheet parsing (`parse_spec_sheet`), budget parsing (`_parse_budget`), placeholders, and a template. Related modules in the tree include `intake.py`, `intake_schema.py`, `capability_interview.py`, `capability_triage.py`, `chat_brief.py`, and `direction.py`.

### 3.4 Research and recall

`src/agentic/research.py` defines `Source` and `ResearchReport` and a `Researcher` constructed with a timeout, allowlist, grants, parallel-tool, local-access, and cache options; its `fetch(url)` uses a `_NoRedirect` redirect handler, and `research(question, urls, claims)` produces sourced findings. The README states that facts are recorded only when a source excerpt contains them. Recall is served by `src/memory/memory.py`: a `Memory` facade with `record`, `record_image`, `record_stm`, `record_episodic`, `record_access`, `recall`, `recall_both`, `forget_search`, `forget`, `prune`, `promote_to_ltm`, `conversation_history`, `conversation_context`, and `record_summary`. `src/memory/stores.py` implements `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore` behind a common interface plus `make_store`; ranking combines dense cosine similarity with sparse keyword or learned-sparse vectors through `_hybrid_search`, `_rrf`, and `retention_rank`. `Memory` composes an `Embedder` or `HashEmbedder`, an entity graph, and retention helpers from `retention.py` (`decay_score`, `should_prune`, `is_grace_protected`). The README documents automatic backend selection that preserves a configured Qdrant store, otherwise prefers SQLite+FAISS, then falls back to Qdrant and plain SQLite, with `AIDON_MEMORY_BACKEND` as an override.

### 3.5 Planning as a DAG

`src/agentic/planning.py` implements `PlanningMixin` for `GoalRunner`, offering `_plan`, `_memory_context`, `_memory_query_variants`, `_failure_lessons_note`, `_research_and_replan`, and a fallback image-edit plan; `MAX_REPLANS` and a skill-character budget are module constants whose values are not visible in the snapshot. `src/agentic/dag.py` defines `DAGNode` (with serialization), and `DAG` with `add`, `remove`, `modify`, `reorder`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `snapshot`, `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags`, plus `route_executor(node)` and path relativization helpers. `src/agentic/run_types.py` supplies `Plan`, `Step`, and `RunReport`, along with mode-resolution helpers (`_resolve_critic_mode`, `_resolve_model_verifier_mode`, `_resolve_count`) and `plan_is_reversible`; `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` are defined here as constants.

### 3.6 Sandbox execution

`src/capabilities/sandbox.py` defines `Sandbox` with `workdir`, `timeout_seconds`, `mem_mb`, `nproc`, `fsize_mb`, `cpu_seconds`, `backend`, `allow_network`, and `require_isolation`, alongside `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits`, `_bwrap_argv`, and `_interpreter_exposes`, returning a `SandboxResult` with an `ok()` predicate. `src/capabilities/tools.py` defines `ToolResult`, `Tool`, and a `ToolRegistry` constructed with `workdir`, `sandbox`, `versioned_writes`, and `network_available`, exposing `call(name, args)` and `names()`. The README describes this registry as "the only tools the loop executes directly," with additional backends including Modal and an SSH-targeted VM.

### 3.7 Verification and bounded repair

`src/agentic/verify.py` implements verification by reading produced artifacts: `read_deliverable`, `resolve_in_workdir`, text extraction from PDF literal strings, Office documents, and generic binary content, ledger totals (`_ledger_total`, `_currency_cents`, `_currency_list`), and criterion builders — `budget_currency_criteria`, `requested_shopping_item_criteria`, `requested_exact_content_criteria` — plus `check_criterion` and `verify_plan(workdir, deliverables, criteria)`. The README states verification is by code with an optional model second opinion that is off by default; `src/agentic/verifier_model.py`, `critic.py`, `validator.py`, `plan_guard.py`, and `cross_validate.py` appear in the tree. `src/agentic/plan_run.py` implements `PlanRunMixin._execute_plan`, coordinating execution, validation, and repair; the documented bound is that only failed steps are repaired, at most three attempts. `repair.py` sits in `capabilities/`.

### 3.8 Human approval

`src/interface/approval.py` defines `Decision` and `ApprovalGate(decide, timeout_seconds, policy)` with an `ask(kind, title, body)` method. The README states the gate is fail-closed on timeout and that approval may also be granted by replying `approve` or `reject` on WhatsApp or Slack. The tree additionally contains `preapproval.py`, `preapproval_gate.py`, `autonomy.py`, `run_control.py`, and `mode_stops.py`.

### 3.9 Live execution and finalization

The README describes live execution as running only what was approved, verifying it, and rolling back on failure; `plan_is_reversible` in `run_types.py` is the visible reversibility predicate. `src/agentic/loop.py` defines `GoalRunner` — a very wide constructor accepting memory, plugins, execution backend, budget, trace, model verifier, kernel mode, semantic router, run control, researcher, router, deadline, mode, resume plan, Clef client, acquisition governor, and conversation context — plus `run`, `_chat`, `_chat_goal_with_memory`, `_backend_name`, `_propose_join_step`, `_is_image_edit_goal`, and `_composed_plan`. Adjacent modules include `dag_execution`-style support in `dag_executor.py`, `plan_execution.py`, `tool_dispatch.py`, `kernel.py`, `run_finalization.py`, `run_support.py`, `resume.py`, `checkpoint.py`, `delivery_summary.py`, `artifact_inventory.py`, `file_versions.py`, and `result_delivery.py` in `interface/`. `DAGExecutor` takes a DAG, run node, state, and run id, and provides `execute`, `execute_parallel(max_workers)`, `resume`, checkpoint get/set/clear, `partial_results`, and a DAG fingerprint for crash-resume identity.

### 3.10 Learning: workflow persistence and adaptation

`src/agentic/dag_store.py` implements a file-based `DagStore` with `list_dags`, `get`, `save`, `learn`, and `delete`, using goal-word extraction, goal slugs, safe ids, and a similarity threshold imported from memory experience data. `src/agentic/adapt.py` provides `genericize`-style helpers `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, `adapt_experience`, `distinctive_words`, `_word_map`, and argument text replacement; `DAG.adapt_dag` and `compose_dags` operate on stored experience. `src/agentic/learn_cycle.py` implements an idle self-improvement cycle over the skill library with `_keywords`, `_signature`, `_consolidate`, and `run_learn_cycle(home, sandbox, governor_check, max_per_day)`. `src/memory/experience.py`, `failure_lessons.py`, `kb.py`, `library.py`, `experience.py`, `extraction.py`, and `scoring.py` are present in the tree.

### 3.11 Capability acquisition

`src/capabilities/plugins.py` defines `Preflight` (`ok`, `plugin`, `findings`, `gate_findings`, `approved_hash`), `preflight_plugin`, `ask_plugin_approval`, `commit_plugin`, and a `PluginRegistry` with `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `call`, `context_for`, and `adopt`. Its scan module supplies `BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `NAME_RE`, `SECRET_RE`, `scan_plugin`, `plugin_tree_hash`, and adoption gating. `src/capabilities/skill_lifecycle.py` stores `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check`, implementing the README-documented candidate → validated → trusted progression in which only trusted skills appear in plan prompts.

### 3.12 Governance

`src/agentic/governor.py` implements a file-based `Governor(home, max_calls, max_tokens, max_learns)` with `check` and `record`, documented as failing closed. Related modules in the tree include `budgets.py`, `trace.py`, `metrics.py`, `autonomy_metrics.py`, `counting.py`, `elapsed.py`, `context_policy.py`, `think_effort.py`, `router.py`, `semantic_router.py`, and the `clef_*` clients.

## 4. Evaluation

The snapshot supports qualitative evaluation only. No benchmark numbers, accuracy figures, latency measurements, or token counts are present in the README or in the provided signatures, and we therefore make none.

What the snapshot does document is the following capability surface:

- **Intake breadth.** Plan, Ask-interview, attached-spec-sheet, and Execute modes, over WebUI, WhatsApp, Slack, and CLI, using the documented quickstart (`setup.sh`, `launch.sh`, `launch.sh --cli`, `launch.sh goal "..."`, `python -m src.system.main goal "..."`, WebUI on `127.0.0.1:8765`).
- **Verification specificity.** The visible criterion builders cover budget totals in currency, requested shopping items, and requested exact content, with artifact readers for PDF, Office, and generic binary content — that is, verification is code-level and artifact-grounded rather than model-asserted.
- **Execution backends.** Bubblewrap, Docker, subprocess, Modal, and SSH to an owner-operated VM, with `require_isolation` and `isolated()` visible in the sandbox interface.
- **Memory backends.** In-memory, SQLite, SQLite+FAISS, and Qdrant, with dense-then-optional-sparse hybrid ranking and retention-based pruning.
- **Workflow reuse.** A file-based DAG library, DAG adaptation to a new goal with word mapping and template instantiation, DAG composition with a join step, and parallel plus crash-resume execution paths.
- **Capability acquisition.** A documented preflight → scan → human-approval → adopt sequence, with tools usable in the current run and later goals, and a skill lifecycle gate on plan prompts.

The source tree contains `agentic/benchmark.py`, `agentic/eval.py`, `agentic/metrics.py`, `agentic/autonomy_metrics.py`, and `agentic/counting.py`, indicating measurement scaffolding; however, no results are recorded in the snapshot, so no quantitative outcome is reported here. The README also notes that the demo video link is a placeholder marked "coming soon," and that the demo itself uses Meta's model API at runtime.

## 5. Limitations

Grounded in the snapshot and the README:

- **No performance evidence.** The snapshot reports no benchmark numbers, accuracy figures, or speed claims, and no measured budgets. Efficiency is asserted as a design goal ("as little time and tokens as possible") without measurement in this snapshot.
- **Maturity.** The status badge is "experimental"; the README states all code was written between October 26 and November 4, 2026, that the implementation is under development, and that not all planned agentic capabilities are implemented.
- **Explicitly unbuilt items.** The roadmap lists a 3D game-asset generator where only cube, sphere, and cylinder primitives exist; a dedicated live toolset as a distinct subsystem (individual live tools such as YouTube and webcam exist); a stronger sandbox backend behind the isolation seam as a spike; deterministic plan validation via a canonical plan format plus a cross-file validator so plan, ledger, and deliverables must agree by code before approval; and a biological simulation layer as an open research direction.
- **Consequences of missing deterministic validation.** Because the canonical-format cross-file validator is not yet built, agreement among plan, ledger, and deliverables is not enforced by code at approval time in the way described as future work.
- **Bounded repair.** Repair is capped at three attempts per the README, and plan replanning and repair constants exist in `run_types.py` and `planning.py` without visible values, so recovery is bounded rather than open-ended.
- **Fail-closed approvals.** The approval gate times out closed, so an absent approver blocks consequential actions rather than allowing them.
- **Evidence scope of this paper.** We inspected signatures without bodies; statements about internal behavior derive from README text, docstrings, and interface names. Any behavior implied only by module naming is not asserted as verified.
- **Operational dependencies.** Many integrations (Tavily or SearXNG, YouTube Data API, Gmail, Slack, Playwright MCP, Fish Audio, Modal) require their own local configuration or credentials; with Modal selected, the configured sandbox workdir is sent to Modal, and non-Meta providers receive the data required for their features.

## 6. Conclusion

Aidon is an experimental agent that converts a plain-language goal into a verified DAG of steps, executes those steps in an isolated sandbox, verifies outcomes by reading produced artifacts, blocks on human approval before consequential live actions, and persists both the workflow graph and adopted skills so that similar future goals can be adapted rather than replanned. Its contribution as documented is the integration of these stages behind a single natural-language entry point, with layered model clients, pluggable vector stores, pluggable execution backends, and file-based governance that fails closed. The snapshot provides no measurements, so the honest characterization is an architectural demonstration built in ten days, with several roadmap components — deterministic plan validation, richer 3D asset generation, and a dedicated live toolset — explicitly not yet built.

## References

1. Aidon repository, OppaAI/Aidon, pinned snapshot at commit `5ecbbdec` (2026-11-04): README (`What this project wants to showcase for the Meta Global AI Developer Hackathon`, quickstart, models, supporting stack, layout, roadmap, future items).
2. `README.md`, sections: "Autonomous AI agent. You give it one goal — it does the rest," "What is new here," "Quickstart," "Models," "Supporting stack (non-Meta)," "Layout," "Future — post-hackathon."
3. `docs/FEATURES.md` — the four hackathon capabilities and workflow diagrams (referenced from README; contents not included in this snapshot).
4. `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md` — referenced from the README as guides for installation, models and `.env`, usage and the core loop, trust boundaries, run order and components, and built versus unbuilt scope; contents not included in this snapshot.
5. Aidon source tree (`src/` excluding `vendor/` and `static/`), at commit `5ecbbdec`: groups `system/`, `agentic/`, `capabilities/`, `interface/`, `memory/`, `social/`, plus `docker/` and `compose.yaml`.
6. `src/system/main.py`, `src/system/config.py`, `src/system/runtime.py`, `src/system/model_client.py` — entry point, configuration loading, runtime construction helpers, and the model client abstraction (signatures only).
7. `src/agentic/loop.py`, `src/agentic/plan_run.py`, `src/agentic/planning.py` — goal loop, plan execution and repair coordination, and plan construction mixins (signatures only).
8. `src/agentic/dag.py`, `src/agentic/dag_store.py`, `src/agentic/dag_executor.py`, `src/agentic/adapt.py` — DAG representation and validation, file-based DAG library, checkpointed and parallel execution, and adaptation of stored workflows (signatures only).
9. `src/agentic/interview.py`, `src/agentic/spec.py` — conversational interview to a verified specification, and the specification model with sheet parsing (signatures only).
10. `src/agentic/verify.py`, `src/agentic/research.py` — artifact-grounded verification criteria and source-backed research objects (signatures only).
11. `src/memory/memory.py`, `src/memory/stores.py` — memory facade and hybrid vector-store adapters (signatures only).
12. `src/capabilities/sandbox.py`, `src/capabilities/tools.py` — isolated command execution and the sandbox tool registry (signatures only).
13. `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py` — plugin preflight, scan, adoption, and the skill lifecycle store (signatures only).
14. `src/agentic/governor.py`, `src/interface/approval.py` — file-based call/token/learn caps and the fail-closed approval gate (signatures only).