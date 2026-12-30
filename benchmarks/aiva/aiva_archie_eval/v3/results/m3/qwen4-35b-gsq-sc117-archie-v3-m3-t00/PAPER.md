# Aidon: Human-Approved, Verifiable Goal Execution with Adaptive Workflow Graphs

## Abstract

Aidon is an experimental autonomous agent that accepts a single goal expressed in plain natural language and carries it toward completion under human supervision. The user states a goal in chat, on WhatsApp or Slack, or on the command line; Aidon then selects a mode (Plan by default, Ask for a guided interview, or Execute), optionally interviews the user to fill in missing details, and produces a verified goal specification. It gathers evidence through web search and YouTube research, recalls prior episodes and knowledge from a hybrid vector store, and constructs a plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria rather than a loose list. Work is executed in a sandbox (Modal, Docker, subprocess, or a VM over SSH) and verified by code, with an optional model second opinion that is off by default; only failed steps are repaired, at most three attempts. Before any live action, a single approval card is presented to the human and fails closed on timeout. Approved work is executed, verified, and rolled back on failure. Successful workflows are persisted as DAGs and new tools and skills are adopted through a candidate → validated → trusted lifecycle, so later similar goals can be recalled and adapted instead of replanned. This paper describes the architecture and pipeline as evidenced by a pinned snapshot of the repository, and states plainly where the snapshot supports no measurement.

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or how to guide an AI through the necessary steps. Aidon was created to address that gap: rather than asking the user to author the workflow, the agent infers the workflow itself, while attempting to use as little time and tokens as possible. The user expresses a goal; the agent plans, builds the capabilities it needs, and validates its work.

The design is oriented around three commitments that recur throughout the codebase. First, **verifiability**: results are checked by code against deliverables and acceptance criteria, not asserted by the model. Second, **consent**: consequential actions pass through a human approval gate that fails closed. Third, **accumulation**: successful workflows and newly created tools and skills are persisted so that similar future goals reuse and adapt them.

The contributions described here, all grounded in the pinned snapshot, are:

1. A natural-language intake path with an optional interview that produces a verified specification, plus support for an attached spec sheet and a direct execute path.
2. A goal-execution pipeline that plans as a DAG, executes in a sandbox, verifies by code, repairs only failed steps, requests one human approval, executes live with rollback, and learns.
3. A tool, skill, and plugin system in which generated capabilities are sandbox-tested, statically scanned, adopted only on human approval, and governed by a lifecycle store.
4. A memory and workflow-recall layer with pluggable vector backends, hybrid dense/sparse ranking, and DAG adaptation for new goals.

The system is explicitly experimental. The entire codebase was written between October 26 and November 4, 2026, for the Meta Global AI Developer Hackathon, and not all planned agentic capabilities are implemented.

## 2. Related Work

This section is deliberately general. The snapshot contains no bibliography, so no external papers are cited; the following describes broad categories of approaches to autonomous agents and positions Aidon against them qualitatively.

**Conversational assistants and chat front ends.** A large family of systems presents a chat interface over a language model. Aidon's front-end conversation is handled by a locally served model (Llama 3.2 through Ollama), while agentic reasoning is delegated to a separate model. The distinction is architectural rather than novel in itself.

**Tool-using agents with reactive loops.** The `agentic` package contains a `run_react` function and a `ToolRegistry` described in its own docstring as "the only tools the loop executes directly," indicating a reactive tool-calling loop. This is a common pattern; what the snapshot emphasizes is that tool execution is confined to a sandbox workdir and that side-effecting tools are gated by an approval path.

**Planner–executor architectures.** Aidon separates planning (`planning.py`, `planner.py`, `dag.py`) from execution (`dag_executor.py`, `plan_run.py`, `plan_execution.py`) and represents the plan as a graph with dependencies and acceptance criteria rather than a flat task list.

**Retrieval-augmented memory.** The `memory` package implements short-term, episodic, and knowledge collections over SQLite, SQLite+FAISS, Qdrant, or an in-memory store, with dense embeddings, optional learned sparse retrieval, reciprocal-rank hybrid ranking, retention decay, and promotion from episodic to long-term storage.

**Sandboxed code execution.** Aidon supports Modal sandboxes, Docker, Bubblewrap, subprocess, and SSH to a VM the owner already operates, with resource limits and an isolation check.

**Human-in-the-loop approval.** Rather than treating approval as a logging step, Aidon places a single decision card before any live action, with a fail-closed timeout policy and approval by replying `approve` or `reject` in messaging channels.

No quantitative comparison against any of these categories is possible from the snapshot, and none is offered.

## 3. Method and Architecture

Aidon has no central Aidon-hosted service. The application and WebUI run on the owner's own computer or server; keys remain in local configuration outside the repository. Code is grouped under `src/system`, `src/memory`, `src/agentic`, `src/interface`, `src/capabilities`, and `src/social`, with `docker/` and a single `compose.yaml` providing container profiles.

The pipeline below follows the order in which the flow executes, from the user's goal to completion.

### 3.1 Entry, configuration, and runtime construction

`src/system/main.py` exposes `main(argv)`, built on a CLI parser (`cli_parser.build_parser`) and a WebUI launcher (`cli_webui.run_webui`). The documented entry points are `./setup.sh`, `./launch.sh` (WebUI at `http://127.0.0.1:8765/`), `./launch.sh --cli`, `./launch.sh goal "..."`, and `python -m src.system.main goal "..."`.

`Config` (`src/system/config.py`) loads configuration from the environment and a `.env` file under the Aidon home (`default_home`, `load_dotenv`, `Config.load`, `ensure_home`) and exposes `workdir`, `library_dir`, `ingest_path`, and a tool posture (`_tool_posture`). `src/system/runtime.py` supplies shared construction helpers used by both CLI and service startup: `_make_governor`, `_make_memory`, `_make_web_researcher`, `make_deep_researcher`, `_run_workspace`, `_run_sandbox`, `_network_available`, `_cli_gate`, `_scheduled_gate`, and a lazily constructed `_LazyMemory`.

### 3.2 Model access

`src/system/model_client.py` defines one interface with several implementations: `ModelClient` with `chat`, `chat_stream`, and `chat_response`; `HttpModelClient` for an OpenAI-style endpoint; `NativeModelClient` for a native chat API with `think` and `num_ctx` parameters; and `MetaModelAPIClient`, which selects a client for a given configuration. `ChatResponse` parses both native and OpenAI-style tool calls and provides `estimate_tokens`, `image_message`, and `image_file_message`. A `FakeClient` returning a fixed reply is provided for deterministic use. Connection reuse is handled by `_KeepAlive`.

Per the README, the main agentic model is Muse Spark Open served from the Baseten API; Llama 3.2 through local Ollama handles lightweight conversational turns; Clef 9B handles compact routing and ranking decisions including intent routing and workflow selection; EmbeddingGemma 2 provides embeddings; Muse Image 1.0, Muse Voice Transcribe, SAM, and Fish Audio provide optional image, speech-to-text, segmentation, and speech-output capabilities. The `agentic` package contains `clef_client.py`, `clef_router.py`, `clef_dag.py`, `clef_validate.py`, and `clef_recovery.py`, alongside `router.py`, `semantic_router.py`, and `model_router.py`.

### 3.3 Mode selection and intake

The user chooses a mode. **Plan mode** is the default. **Ask mode** runs a guided interview that turns chat answers into a verified spec. An attached spec sheet can supply the requirements directly, and **Execute mode** runs straight through.

`src/agentic/interview.py` implements `InterviewRunner` over a model client, home directory, memory, approval gate, conversation id, and a maximum question count. It offers `start_from_message`, `ensure_template`, `load_attached_spec`, `_prefill` from a previous spec, `_save_spec`, and `_record_exchange`, returning an `InterviewResult`. Helpers `_content_words` and `_goals_related` relate a new goal to a previous one.

`src/agentic/spec.py` defines the `Spec` dataclass with `to_dict`, `from_dict`, and `verify`, plus `spec_sheet`, `spec_sheet_md`, `parse_spec_sheet`, `_parse_budget`, a `SPEC_SHEET_TEMPLATE`, and `PLACEHOLDERS`. Verification is a code-level check on the specification, not a model judgement.

### 3.4 Research and recall

`src/agentic/research.py` implements a `Researcher` constructed with a timeout, an allowlist, grants, parallel tools, a local-access flag, and a cache, exposing `fetch(url)` and `research(question, urls, claims)`. It returns `Source` and `ResearchReport` objects. The stated rule is that facts are reported only when a source excerpt contains them; HTML is stripped via `memory.kb.strip_html`, and redirect handling is constrained by `_NoRedirect`. Related modules include `deep_research.py`, `research_agents.py`, `research_allow.py`, and `research_cache.py`.

Recall runs over `src/memory/memory.py`. `Memory` records short-term turns (`record_stm`), episodic content (`record_episodic`), images (`record_image`), and knowledge (`record`), and retrieves via `recall`, `recall_both`, and `forget_search`, with `promote_to_ltm`, `prune`, `conversation_history`, `conversation_context`, and `record_summary`. `src/memory/stores.py` provides `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore` behind `make_store`, with cosine similarity, reciprocal-rank fusion (`_rrf`), hybrid search, and retention ranking. Backend selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS, then falls back to Qdrant, then plain SQLite; `AIDON_MEMORY_BACKEND` forces a choice. Optional FastEmbed/SPLADE adds learned sparse retrieval, with keyword vectors used when it is disabled. Retention behaviour lives in `retention.py` (`decay_score`, `is_grace_protected`, `should_prune`), and redaction in `redaction.py`.

### 3.5 Planning as a DAG

`src/agentic/planning.py` provides `PlanningMixin` with `_plan(goal, failure_context, spec, research_context, skill_full, triage_note)`, `_research_and_replan`, `_memory_context`, `_memory_query_variants`, `_failure_lessons_note`, and a `_fallback_image_edit_plan`. Constants `MAX_REPLANS` and `_SKILL_FULL_CHARS` bound replanning and skill text inclusion.

`src/agentic/run_types.py` defines `Plan`, `Step`, and `RunReport`, along with `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `SIDE_EFFECT_TOOL_WORDS`, `plan_is_reversible`, and resolvers for critic and model-verifier modes.

`src/agentic/dag.py` defines `DAGNode` and `DAG` with `snapshot`, `add`, `remove`, `modify`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags`, plus `route_executor` for per-node executor selection. Nodes carry dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step.

### 3.6 Sandbox execution

`src/capabilities/sandbox.py` implements `Sandbox` over a workdir with timeout, memory, process, file-size, and CPU-second limits, a backend selector, a network flag, and a `require_isolation` flag. It exposes `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits`, `_bwrap_argv`, and `_interpreter_exposes`, returning a `SandboxResult` with an `ok()` predicate. The README lists Modal Sandbox, Docker, subprocess, and SSH to a VM as execution targets, with Bubblewrap and Docker for local execution.

`src/capabilities/tools.py` implements `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call(name, args)` and `names()`, a `Tool` type, a `ToolResult`, path confinement via `_confined`, and a `_calc` helper. `src/agentic/loop.py` provides `GoalRunner`, whose `run(goal, spec, research_report, live_actions)` drives the loop, and `run_react` for the reactive tool loop.

### 3.7 Verification by code

`src/agentic/verify.py` implements `verify_plan(workdir, deliverables, criteria)` and `check_criterion`, reading deliverables through `read_deliverable` with text extractors for PDF (`_pdf_literal_strings`, `_extract_pdf_text`), office documents (`_extract_office_text`), and binary content (`_extract_binary_text`), using `zipfile` and `zlib`. It also derives criteria from the goal itself: `budget_currency_criteria`, `requested_shopping_item_criteria`, and `requested_exact_content_criteria`, with currency arithmetic in cents via `_currency_cents` and `_currency_list`. An optional model second opinion exists (`verifier_model.py`, `_model_verifier_wanted`) and is off by default; a critic mode is likewise resolvable (`critic.py`, `_critic_wanted`).

### 3.8 Repair of failed steps

`src/agentic/plan_run.py` provides `PlanRunMixin._execute_plan(goal, plan)`, coordinating plan-wide validation, repair, and execution. Repair is limited to failed steps and bounded by `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`. Supporting modules include `capabilities/repair.py`, `agentic/clef_recovery.py`, `checkpoint.py`, and `resume.py`.

### 3.9 Human approval

`src/interface/approval.py` implements `ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)` and a `Decision` type. One decision card is presented before any live action, and the card fails closed on timeout. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. Related gating modules include `preapproval.py`, `preapproval_gate.py`, `mode_stops.py`, and `run_control.py`.

### 3.10 Live execution and rollback

Only what was approved is executed live, then verified, with rollback on failure. Reversibility is assessed by `plan_is_reversible`, and versioned writes are supported through `versioned_writes` and `capabilities/file_versions.py`. `src/agentic/dag_executor.py` provides `DAGExecutor` with per-node checkpoints keyed by node id, a DAG fingerprint for identity, `execute`, `execute_parallel(max_workers)`, `resume`, and `partial_results`, with `_is_transient` distinguishing transient failures.

### 3.11 Learning and capability growth

`src/agentic/dag_store.py` implements a file-based `DagStore` with `list_dags`, `get`, `save`, `learn`, and `delete`, used by the WebUI DAG editor. `src/agentic/adapt.py` adapts a saved workflow to a new goal instead of replaying it blindly, via `distinctive_words`, `_word_map`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience`, using `dag_similarity_threshold` and `goal_shape_for` from `memory/experience.py`.

`src/capabilities/plugins.py` implements `PluginRegistry` with `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `call`, `context_for`, and `adopt`, together with `preflight_plugin`, `ask_plugin_approval`, and `commit_plugin`. `plugin_scan.py` supplies `BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `NAME_RE`, `SECRET_RE`, `ScanFinding`, `adoption_gate`, `scan_plugin`, `plugin_tree_hash`, and `sandbox_module_paths`. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable in the current run and in every later goal. `src/capabilities/skill_lifecycle.py` provides `LifecycleStore` with `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check`, implementing the candidate → validated → trusted lifecycle; only trusted skills enter plan prompts.

### 3.12 Cross-cutting controls

`src/agentic/governor.py` implements a file-based `Governor(home, max_calls, max_tokens, max_learns)` with `check` and `record`, failing closed. `budgets.py`, `trace.py`, `metrics.py`, `counting.py`, `elapsed.py`, and `autonomy_metrics.py` provide budgeting, tracing, and instrumentation. `context_policy.py`, `image_guard.py`, `plan_guard.py`, and `capabilities/security_gate.py` and `security_probe.py` provide additional guards.

## 4. Evaluation

The evaluation below is limited to what the pinned snapshot supports. **The snapshot contains no benchmark numbers, accuracy figures, or latency measurements, and none are reported here.**

**What the snapshot demonstrates structurally.** The repository contains a runnable entry point (`main.py`), a documented quickstart, a WebUI, a CLI, and messaging surfaces for WhatsApp and Slack. The `agentic` package contains `benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, `trace.py`, and `counting.py`, indicating that instrumentation exists; however, the snapshot exposes only signatures, so no measured results can be quoted. A `FakeClient` in `model_client.py` supports deterministic, reply-fixed execution, which is consistent with testable plumbing, but no test results are included in the snapshot.

**Capabilities described in the README.** Aidon accepts goals in plain language across chat, WhatsApp, Slack, and the command line; interviews the user to fill in missing details; produces a verified spec; performs web and YouTube research with source excerpts; plans as a DAG; executes in a sandbox with code verification and bounded repair; requests one human approval that fails closed; executes approved work with rollback; and persists DAGs and skills for reuse. Tool and skill creation is described as sandbox-tested, statically scanned, and adopted on human approval.

**Deployment posture.** The system is self-hosted with no central Aidon service. Selecting Modal sends the configured sandbox workdir to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers.

**Demo status.** The README links a standalone intro deck at `demo/assets/index.html` and a three-minute YouTube demo marked "coming soon," with a placeholder video identifier. No demo video is therefore available in the snapshot.

**Status.** The project is labelled experimental, was written in a ten-day window, and is described as still under active development with components continuing to be tested.

## 5. Limitations

The following limitations are grounded in the snapshot.

- **Incomplete agentic coverage.** The README states that not all planned agentic capabilities are implemented, and the roadmap document distinguishes what is built from what is post-hackathon and not built or not demoed.
- **No reported measurements.** No benchmark numbers, accuracy figures, or speed claims appear in the snapshot. Any evaluation of quality or cost must be performed outside this document.
- **Procedural 3D asset generation is limited.** Cube, sphere, and cylinder primitives exist; a request for an arbitrary crate, chair, or sword yields no usable mesh.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam), but a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet.
- **Sandbox backend is provisional.** A stronger Tier-2 backend is described as a spike behind the isolation seam, with Bubblewrap remaining the default until probes indicate otherwise.
- **Plan validation is not deterministic across files.** A canonical plan format plus a cross-file validator, so that plan, ledger, and deliverables must agree by code before approval, is listed as future work.
- **Bounded repair.** Repair is limited to failed steps with at most three attempts, and plan repairs are bounded by `MAX_PLAN_REPAIRS`; a goal requiring more attempts is not completed by the loop.
- **Fail-closed approval.** The approval card fails closed on timeout, so an unattended run stalls rather than proceeding.
- **Verification is extractor-based.** Code verification depends on text extractors for PDF, office, and binary content; deliverables in formats without an extractor are checked less thoroughly.
- **Model verifier is optional and off by default.** The model second opinion is not enabled unless requested.
- **Memory backend variability.** Backend selection falls back from SQLite+FAISS to Qdrant to plain SQLite, and learned sparse retrieval is optional, so retrieval behaviour depends on configuration.
- **Long-term research questions are open.** The roadmap's biological simulation layer, including bio-inspired circuits, reinforcement learning with reward signals, and the question of whether machine sentience could emerge, is stated as direction rather than implemented capability.

## 6. Conclusion

Aidon is an experimental agent that turns a single natural-language goal into a verified, human-approved, and reproducible run. Its contribution, as evidenced by the pinned snapshot, is an end-to-end pipeline in which intake produces a verified specification, research and recall supply grounded context, planning is expressed as a DAG with dependencies and acceptance criteria, execution happens in a sandbox and is verified by code, a single fail-closed approval gate precedes live action, and successful workflows and newly adopted tools and skills are persisted for reuse and adaptation. The system is self-hosted, with no central service, and it is explicitly incomplete: the snapshot supports a description of architecture and capability, not of measured performance.

## 7. References

All references are descriptive pointers to the pinned snapshot (commit `5ecbbdec`, dated 2026-11-04) and its documents. No external papers, authors, or DOIs are cited, because the snapshot contains none.

1. **Aidon repository.** `OppaAI/Aidon`, Apache-2.0, status experimental, start date October 26, 2026. Source of the README, the source tree, and the pinned core-structure snapshot used throughout this paper.
2. **README (pinned snapshot).** Describes the four hackathon capabilities, the seven-step goal flow, the model stack, the supporting stack, the layout of `src/`, the quickstart, and the post-hackathon future items.
3. **`docs/FEATURES.md`.** The four hackathon capabilities and Mermaid workflow diagrams.
4. **`docs/INSTALLATION.md`.** Prerequisites, setup, and launch.
5. **`docs/CONFIGURATION.md`.** Models, `.env`, and the Aidon home.
6. **`docs/USAGE.md`.** WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.
7. **`docs/SECURITY.md`.** Trust boundaries and safe operation.
8. **`docs/ARCHITECTURE.md`.** Run order, components, storage, and security boundaries.
9. **`docs/ROADMAP.md`.** What is built, what is not built yet, and what is post-hackathon and not built or not demoed.
10. **Source tree (`src/`, vendor and static excluded).** Grouped layout: `src/system`, `src/memory`, `src/agentic`, `src/interface`, `src/capabilities`, `src/social`, plus `docker/` and `compose.yaml`.
11. **Pinned core-structure snapshot (24 flow-critical files, signatures only).** `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, `src/interface/approval.py`.
12. **DeepWiki documentation link.** The README points readers to Aidon documentation on DeepWiki.
13. **Demo assets.** `demo/assets/index.html`, the standalone Aidon intro deck referenced by the README.