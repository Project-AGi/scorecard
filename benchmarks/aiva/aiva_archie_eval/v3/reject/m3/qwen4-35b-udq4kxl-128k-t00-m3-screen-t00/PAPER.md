# Aidon: A Human-Approved, DAG-Based Architecture for Verifiable Autonomous Goal Execution

## Abstract

Aidon is an experimental autonomous AI agent that takes a single goal in plain natural language and carries it through research, planning, sandboxed execution, verification, human approval, live execution, and learning. The system is designed around a simple premise: many users want complex tasks completed by an agent but do not want to write prompts or orchestrate steps themselves, so the agent should derive its own workflow while keeping a human in the loop for consequential decisions. Aidon accepts goals through a WebUI, a conversational command line, WhatsApp, or Slack; it can interview the user to turn an underspecified request into a verified specification, or accept an attached spec sheet. Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria rather than flat lists. Work runs in a sandbox (Modal, Docker, subprocess, bubblewrap, or a remote VM over SSH), is verified by code that inspects the produced artifacts, and only failed steps are repaired, under a bounded repair budget. Before any live action, a single approval card is presented and fails closed on timeout. Successful workflows and newly adopted tools and skills are persisted so that similar future goals can recall and adapt them. This paper describes Aidon's architecture and goal-execution pipeline as evidenced by a pinned snapshot of its source tree and signatures, and states plainly what the snapshot does and does not allow one to claim.

## 1. Introduction

Autonomous agents are usually presented as a choice between two failure modes. A conversational assistant is safe but passive: it produces text and leaves the work to the human. A fully autonomous tool loop is active but hard to audit: it acts on model assertions, and the user learns after the fact whether the work was done. Aidon, described in its README as an "autonomous AI agent for safe, verifiable goal execution," takes the position that the interesting design problem is not how to remove the human from the loop, but how to place the human at exactly one high-leverage point in the loop while making the rest of the loop checkable by code.

The project states its motivation directly: many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps, so the agent should figure out the workflow itself while using as little time and tokens as possible. Four capabilities are presented as the project's contribution:

1. **Natural language and interview as source input.** Goals are expressed in plain language; the agent can interview the user to fill in missing details. Plan mode is the default; Ask mode runs a guided interview that produces a verified spec before planning. The same conversation works in chat, on WhatsApp or Slack, or on the command line.
2. **Self-extension through tool and skill creation.** The agent drafts, sandbox-tests, and adopts tools and skills that plug into its own workflows. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable in the current run and later runs. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
3. **Human-in-the-loop decision.** Every consequential action passes through human review before it goes live, with verification and rollback on failure. Work runs in a sandbox first, is verified by code, and only failed steps are repaired, at most three attempts; the approval card fails closed on timeout.
4. **DAG generation of workflows after successful runs.** Plans are DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.

The contribution of this paper is a faithful description of that architecture as it exists in a pinned snapshot (commit `5ecbbdec`, 2026-11-04), together with an explicit account of the boundary between what the snapshot demonstrates structurally and what it leaves unmeasured.

## 2. Related Work

Aidon is best situated against several broad families of approaches to autonomous agents, described here generally rather than by citation.

**Prompt-driven assistants.** The dominant interface for general-purpose language models is a chat turn: the user supplies instructions, the model returns text. Aidon shares the interface but not the contract — a goal is treated as an input to a pipeline that produces artifacts, not a message that produces a reply.

**ReAct-style tool loops.** A common pattern interleaves model reasoning with tool invocation until the model declares completion. Aidon retains such a loop (`run_react` in `src/agentic/loop.py`) but wraps it in explicit structure: a typed plan, a DAG with dependencies, code-level verification of deliverables, and a bounded repair budget. Completion is decided by artifact inspection rather than by the model's own statement.

**Graph and workflow planners.** Representing work as a graph of steps with dependencies is a well-established idea. Aidon's DAG carries deliverables and acceptance criteria per node, supports strict validation, topological ordering, level computation, executor routing, and — distinctively — mutation operations (`add`, `remove`, `modify`, `reorder`) plus composition and combination, so the agent can edit its own workflow in place.

**Retrieval-augmented memory.** Vector stores over past interactions are common. Aidon's memory layer is hybrid: dense embeddings plus sparse keyword vectors combined by reciprocal rank fusion, with pluggable backends (in-memory, SQLite, SQLite+FAISS, Qdrant), retention decay with grace protection, and promotion of episodic points into long-term knowledge.

**Sandboxed code execution.** Running generated code in an isolated environment is standard practice. Aidon treats the sandbox as a first-class trust boundary with resource limits, an explicit isolation requirement, and a loud failure mode when isolation is unavailable.

**Skill and plugin libraries.** Systems that accumulate reusable procedures over time exist in several forms. Aidon's distinguishing feature is that adoption is gated: a plugin is scanned, sandbox-tested, hash-pinned, and approved by a human before its tools become callable, and only trusted skills are surfaced to the planner.

**Human-in-the-loop approval.** Approval prompts are widely used as a safety valve. Aidon makes the gate the single mandatory checkpoint before live action, gives it a policy and a timeout, and specifies fail-closed behavior.

## 3. Method: The Goal-Execution Pipeline

This section follows a goal from arrival to completion. Component names are taken from the pinned source tree; behavior is described only where the README or the exposed signatures support it.

### 3.1 Entry, configuration, and runtime construction

Aidon is launched as `python -m src.system.main goal "..."` or `./launch.sh goal "..."`; `./launch.sh` starts a WebUI at `http://127.0.0.1:8765/` and `./launch.sh --cli` starts a conversational command line. `src/system/main.py` builds an argument parser (`cli_parser.build_parser`), optionally hands off to the WebUI (`cli_webui.run_webui`), and otherwise constructs a `GoalRunner` and reports run statistics via `format_run_stats`.

Configuration is loaded from the environment and a `.env` file under the Aidon home (`Config.load`, `Config.ensure_home`, `default_home`, `load_dotenv`), with derived paths for the work directory, library directory, and ingest path, and a `_tool_posture` setting. `src/system/runtime.py` provides the shared construction helpers used by both CLI and service startup: `_make_memory`, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_run_workspace`, `_run_sandbox`, `_network_available`, `_cli_gate`, `_scheduled_gate`, and a `_LazyMemory` wrapper that defers memory construction.

Model access is abstracted behind a single `ModelClient` interface with `chat`, `chat_stream`, and `chat_response`. Three concrete clients implement it — `HttpModelClient` (an OpenAI-style HTTP endpoint), `NativeModelClient` (a native chat API with `think` and `num_ctx` parameters), and `MetaModelAPIClient` — selected by `client_for_config(config)`. A `FakeClient` returns a fixed reply, providing a deterministic seam for testing. `ChatResponse` carries helpers for parsing native and OpenAI-style tool calls, estimating tokens, and constructing image-bearing messages. The README documents the deployed configuration: Muse Spark Open via Baseten as the agentic reasoning engine, Llama 3.2 served by local Ollama for front-end conversational turns, Clef 9B for compact routing and ranking decisions, EmbeddingGemma 2 for embeddings, Muse Image 1.0 for images, Muse Voice Transcribe for speech-to-text, SAM for segmentation, and Fish Audio for text-to-speech.

### 3.2 Intake and mode selection

A goal arrives through one of several surfaces: the WebUI (`src/interface/webui*.py`), messaging (`messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`), the REPL (`repl.py`), the v1 API (`v1.py`), or MCP (`mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`). `src/agentic/intake.py` and `intake_schema.py` handle goal intake; `chat_brief.py` and `conversation_workspace.py` manage conversation state.

Three modes are documented. **Plan mode** is the default. **Ask mode** runs a guided interview that produces a verified spec before planning. **Execute mode** runs straight through. An attached spec sheet can also supply requirements directly.

### 3.3 Interview to a verified spec

`InterviewRunner` (`src/agentic/interview.py`) is constructed with a model client, home, memory, an approval gate, a conversation id, and a maximum question count. `start_from_message` begins an interview from a user message; `_prefill` seeds a spec from a previous one; `_record_exchange` logs the dialogue; `_save_spec` persists the result; `load_attached_spec` ingests a user-supplied sheet; `ensure_template` materializes the template. `_goals_related` and `_content_words` support deciding whether a new message continues the previous goal. The interview is explicitly conversational — "in chat, not in cards."

The artifact of the interview is a `Spec` (`src/agentic/spec.py`), a dataclass with `to_dict`/`from_dict`, a `verify` method, and renderers `spec_sheet` and `spec_sheet_md`. The module also exposes `PLACEHOLDERS`, `SPEC_SHEET_TEMPLATE`, `parse_spec_sheet`, and `_parse_budget`, so a spec carries structured requirements including a parsed budget and can be verified before it drives planning.

### 3.4 Recall over memory

Before planning, Aidon recalls what it already knows. `Memory` (`src/memory/memory.py`) records short-term turns (`record_stm`), episodic content (`record_episodic`), images (`record_image`), free-form notes (`remember`), and conversation summaries (`record_summary`), and recalls via `recall`, `recall_both`, and `forget_search`, with `record_access` tracking use. `promote_to_ltm` moves an episodic point into long-term knowledge.

The store layer (`src/memory/stores.py`) defines `Point` and `Hit` and four adapters — `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore` — with `make_store` selecting a backend. Retrieval is hybrid: `_cosine` over dense vectors, `keyword_sparse_vector`/`sparse_weights` for sparse keyword vectors, `_rrf` for reciprocal rank fusion, and `_hybrid_search` to combine them. `retention_rank` and the retention module (`decay_score`, `is_grace_protected`, `should_prune`) govern pruning. Embeddings come from `src/memory/embedder.py`; the README documents EmbeddingGemma 2 loaded locally through Sentence Transformers and PyTorch, with optional FastEmbed/SPLADE learned sparse retrieval and keyword vectors as the fallback.

`PlanningMixin._memory_context` and `_memory_query_variants` build the recall query, and `_chat_goal_with_memory` injects recalled context into the goal conversation.

### 3.5 Research with sources

Aidon distinguishes research from assertion. `Researcher` (`src/agentic/research.py`) is constructed with a timeout, an allowlist, grants, parallel-tool and local-access flags, and a cache; it exposes `fetch(url)` and `research(question, urls, claims)`, returning a `ResearchReport` composed of `Source` objects. A `_NoRedirect` handler controls redirect behavior. The README states the rule plainly: facts only if a source excerpt contains them.

Supporting modules include `deep_research.py`, `research_agents.py`, `research_cache.py`, `research_allow.py`, and `question_dates.py`. Web search is backed by Tavily or SearXNG when configured; YouTube search, metadata, and transcripts live in `src/social/youtube.py` and `youtube_transcript.py`.

### 3.6 Planning as a DAG

`PlanningMixin._plan` (`src/agentic/planning.py`) constructs a plan from the goal together with a failure context, the spec, research context, trusted skill text, and a triage note. `_research_and_replan` allows research findings to trigger replanning under `MAX_REPLANS`. `_fallback_image_edit_plan` supplies a default plan for image-edit goals.

The plan is a DAG (`src/agentic/dag.py`). `DAGNode` serializes with `to_dict`/`from_dict`; `DAG` supports `snapshot`, `add`, `remove`, `modify`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, and `compute_levels`. `route_executor(node)` assigns an executor per node, and `relativize_paths` normalizes paths against the run directory. `Plan` and `Step` are defined in `run_types.py` alongside `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, `SIDE_EFFECT_TOOL_WORDS`, and helpers including `plan_is_reversible`, `_critic_wanted`, `_model_verifier_wanted`, `_mentions_file`, and `_resolve_count`.

Routing and ranking decisions are delegated to a compact decision model: `clef_client.py`, `clef_router.py`, `clef_dag.py`, `clef_validate.py`, `clef_recovery.py`, and `router.py`/`semantic_router.py` in `src/agentic/`. The README describes Clef 9B as handling intent routing and workflow selection.

### 3.7 Recalling and adapting past workflows

Successful workflows are stored and reused. `DagStore` (`src/agentic/dag_store.py`) is a file-based DAG library with `list_dags`, `get`, `save`, `learn`, and `delete`, keyed by a goal slug and safe id, and it consults `dag_similarity_threshold` when matching. `DAG.dag_from_experience` reconstructs a DAG from a stored experience; `DAG.adapt_dag` adapts it to a new goal; `_assumption_holds` tests whether an assumption from the old goal still applies.

`src/agentic/adapt.py` implements the adaptation mechanics: `distinctive_words` identifies goal-specific terms, `_word_map` builds an old-to-new mapping, `_replace_word` and `_replace_in_args` rewrite text and arguments, `generalize_nodes` abstracts nodes, `instantiate_template` fills a template for a new goal, `adapt_tools_skills` adjusts tool and skill references, and `adapt_experience` orchestrates the process with a model client. `goal_shape_for` in `src/memory/experience.py` characterizes goal shape for similarity.

### 3.8 Sandboxed execution

`Sandbox` (`src/capabilities/sandbox.py`) runs a command in an isolated work directory. Its constructor takes `workdir`, `timeout_seconds`, `mem_mb`, `nproc`, `fsize_mb`, `cpu_seconds`, `backend`, `allow_network`, and `require_isolation`. `isolated()` reports whether isolation is actually in effect; `run(command, env, input_text)` returns a `SandboxResult` with an `ok()` method; `_apply_resource_limits` and `_bwrap_argv` implement limits and bubblewrap invocation; `_interpreter_exposes` inspects the interpreter environment. The README documents Modal Sandbox, Docker, subprocess, and SSH-to-VM backends, with bubblewrap as the local default.

`ToolRegistry` (`src/capabilities/tools.py`) is described as "the only tools the loop executes directly." It is constructed with a work directory, sandbox, `versioned_writes` flag, and `network_available` flag, and exposes `call(name, args)` and `names()`. `_confined(workdir, name)` confines file access to the work directory, and `_calc` evaluates expressions. `ToolDispatchMixin` in `src/agentic/tool_dispatch.py` dispatches calls and normalizes shell arguments; `SIDE_EFFECT_TOOL_WORDS` and `allowed_side_effect_tools` distinguish side-effecting from inert tools.

### 3.9 Verification by code

Verification is artifact-based. `verify_plan(workdir, deliverables, criteria)` in `src/agentic/verify.py` checks each criterion via `check_criterion`. The module reads deliverables directly: `read_deliverable`, `_extract_pdf_text`, `_extract_office_text`, `_extract_binary_text`, and `resolve_in_workdir`/`_relative_name` for path resolution. It also derives criteria from the goal itself: `budget_currency_criteria` (with `_ledger_total`, `_currency_cents`, `_currency_list`), `requested_shopping_item_criteria`, and `requested_exact_content_criteria`.

An optional model second opinion exists (`verifier_model.py`, `_model_verifier_wanted`, `_resolve_model_verifier_mode`) and is off by default per the README. A critic path (`critic.py`, `_critic_wanted`, `_resolve_critic_mode`) and `cross_validate.py` in capabilities provide additional checking.

### 3.10 Repair of failed steps

`PlanRunMixin._execute_plan` (`src/agentic/plan_run.py`) coordinates plan-wide validation, repair, and execution, importing the verification helpers, `Decision`, `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, and `plan_is_reversible`. `src/capabilities/repair.py` implements repair; `clef_recovery.py` supports recovery routing. `PlanningMixin._failure_lessons_note` and `src/memory/failure_lessons.py` feed prior failures back into planning. The documented bound is that only failed steps are repaired, at most three attempts.

### 3.11 Human approval

`ApprovalGate` (`src/interface/approval.py`) is constructed with a `decide` callback, a `timeout_seconds`, and a `policy`, and exposes `ask(kind, title, body)` returning a `Decision`. It is threaded, so it can block a run while a human responds. The README specifies one decision card before any live action, fail-closed on timeout, and approval by replying `approve` or `reject` on WhatsApp or Slack. `preapproval.py` and `preapproval_gate.py` support pre-approval flows; `mode_stops.py` governs where a run stops for a decision; `_cli_gate` and `_scheduled_gate` in `runtime.py` construct gates for interactive and scheduled runs respectively.

### 3.12 Live execution and rollback

After approval, only the approved actions execute. `plan_is_reversible` determines whether a plan can be rolled back; `file_versions.py` and the `versioned_writes` flag support versioned file writes so that live changes can be undone. `src/capabilities/execution.py` and `chain.py` handle live execution and sequencing.

### 3.13 Checkpointing, resume, and run control

`DAGExecutor` (`src/agentic/dag_executor.py`) executes a DAG with crash-resume checkpoints. It computes a `_dag_fingerprint`, ensures run identity, and stores per-node checkpoints (`_checkpoint_key`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`). `execute()` runs sequentially, `execute_parallel(max_workers)` runs concurrently with `resolve_parallel_workers` sizing the pool, `resume()` continues from checkpoints, `partial_results()` reports what completed, and `_is_transient` classifies retryable failures. `checkpoint.py`, `resume.py`, and `src/interface/run_control.py` provide the surrounding run-control surface.

### 3.14 Learning: DAGs, skills, and plugins

`DagStore.learn(goal, nodes)` persists a workflow. `src/capabilities/skill_lifecycle.py` maintains a `LifecycleStore` with `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check(name, max_learns_per_day)`; the README describes the candidate → validated → trusted lifecycle, with only trusted skills entering plan prompts.

Plugin adoption is gated end to end. `preflight_plugin(source_dir)` produces a `Preflight` with findings; `plugin_scan.py` supplies `scan_plugin`, `BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `NAME_RE`, `SECRET_RE`, `ScanFinding`, `plugin_tree_hash`, `sandbox_module_paths`, `adoption_gate`, and `plugin_is_adopted`; `ask_plugin_approval` presents the decision; `commit_plugin` records the adopted plugin against an approved hash. `PluginRegistry` then exposes `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `context_for`, `call`, and `adopt`. Acquisition is supported by `plugin_generation.py`, `plugin_acceptance.py`, `plugin_runtime.py`, `skill_import.py`, `skill_library.py`, `skill_test_backend.py`, `tool_catalog.py`, `tool_discovery.py`, `capability_hub.py`, `capability_registry.py`, and MCP discovery/acquisition modules.

`run_learn_cycle(home, sandbox, governor_check, max_per_day)` in `src/agentic/learn_cycle.py` performs an idle self-improvement pass over the skill library, with `_consolidate` handling retirement and survivor notes.

### 3.15 Delivery, reporting, and governance

`run_finalization.py`, `delivery_summary.py`, `result_delivery.py`, `reply_delivery.py`, and `report.py` produce the user-facing outcome; `artifact_inventory.py` inventories produced artifacts; `trace.py` and `ElapsedTimer` record the run. Cross-cutting caps are enforced by `Governor` (`src/agentic/governor.py`), a file-based, fail-closed limiter over `max_calls`, `max_tokens`, and `max_learns` with `check` and `record` per conversation, alongside `budgets.py`, `recall_budget.py`, and `acquisition_governor.py`. `security_gate.py`, `security_probe.py`, `security_rules/`, `image_guard.py`, `plan_guard.py`, and `memory/redaction.py` cover the remaining trust boundaries.

## 4. Evaluation

The pinned snapshot supports a structural evaluation and not a quantitative one. No benchmark numbers, accuracy figures, latency measurements, or token-cost figures are present in the snapshot, and none are reported here.

**What the snapshot demonstrates structurally.** The pipeline of Section 3 is present as code: intake and mode selection, an interview that produces a verifiable `Spec`, hybrid memory recall, source-grounded research, DAG planning with strict validation, workflow adaptation, sandboxed execution with resource limits, code-level verification of deliverables, bounded repair, a blocking approval gate, checkpointed execution with resume, and persistence of DAGs and skills. Several invariants are visible in the signatures themselves: `Sandbox.isolated()` and `require_isolation` make the isolation state explicit rather than assumed; `verify_plan` inspects artifacts rather than trusting model output; `ApprovalGate` takes a timeout and a policy; `Governor.check` is fail-closed; `DAG.validate_strict` and `plan_is_reversible` are separate from execution; and `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, and `MAX_REPLANS` bound the loops.

**What the snapshot leaves unmeasured.** The tree contains modules named `benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, `counting.py`, and `elapsed.py` under `src/agentic/`, which indicates that measurement machinery exists, but the pinned snapshot exposes signatures without bodies and without result files, so no measured value can be quoted. `FakeClient` in `model_client.py` provides a deterministic reply for testing, again indicating a test seam without reporting outcomes. The README itself characterizes the project as experimental, built during a ten-day hackathon (October 26 – November 4, 2026), with components still being tested as features are added.

**Deployment surface.** The snapshot shows a self-hosted deployment: no central Aidon-hosted service, with the app and WebUI run on the user's own machine or server, and local model, memory, and sandbox options keeping data on that machine. Selecting Modal sends the configured sandbox workdir to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data their features require.

## 5. Limitations

**Incomplete implementation.** The README states that Aidon was built during a ten-day hackathon and that not all planned agentic capabilities are implemented. The roadmap document is described as separating what is built from what is post-hackathon and "NOT built, NOT demoed."

**3D asset generation is primitive-only.** Cube, sphere, and cylinder primitives exist; a request for an arbitrary crate, chair, or sword yields no usable mesh.

**No dedicated live toolset.** Individual live tools exist (YouTube, webcam), but a dedicated live toolset as a subsystem, distinct from sandbox tools, does not yet.

**Sandbox isolation is host-dependent.** Bubblewrap remains the default local backend, with a stronger Tier-2 backend described only as a spike behind the isolation seam. `Sandbox.isolated()` and the `require_isolation` flag exist precisely because isolation cannot be assumed.

**Plan validation is not yet deterministic and cross-file.** A canonical plan format plus a cross-file validator that forces plan, ledger, and deliverables to agree by code before approval is listed as future work.

**Verification is partly optional.** The model second opinion is off by default, so code-level checks carry the verification burden; the snapshot does not report how often those checks are insufficient.

**Approval is a single point of blocking.** The gate fails closed on timeout, which is the safe direction but means an unattended run stalls rather than proceeding.

**Optional integrations require separate configuration.** Tavily or SearXNG, the YouTube Data API, Gmail, Slack, Playwright MCP, and the 3D avatar viewer each require their own credentials or local setup.

**Backend selection is heuristic.** Memory backend choice preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS, then falls back to Qdrant, then plain SQLite, with `AIDON_MEMORY_BACKEND` available to force a choice.

**Packaging inconsistency in the snapshot.** The documented layout groups code under `src/system`, `src/agentic`, and so on, while the pinned files import by flat module name (for example `from config import Config`, `from agentic.loop import GoalRunner`). The snapshot does not resolve how these import forms are reconciled at runtime.

**No reported performance.** Beyond the documented bound of at most three repair attempts, the snapshot contains no quantitative claims about cost, latency, or success rate.

## 6. Conclusion

Aidon's contribution is an architecture rather than a model. It takes a goal in ordinary language, converts it into a verified specification when the request is underspecified, plans it as a DAG of steps with deliverables and acceptance criteria, executes it in a sandbox, verifies the result by reading the artifacts, repairs only what failed under a bounded budget, asks a human exactly once before anything goes live, and persists the resulting workflow and any newly adopted tools so that the next similar goal starts further along. The design choices that distinguish it — code-level verification instead of model assertion, fail-closed approval, gated plugin adoption with a trusted-skill lifecycle, and a mutable, adaptable DAG — are all aimed at the same problem: making an autonomous agent's work auditable without asking the user to direct it step by step. The snapshot shows the machinery in place; it does not yet show measurements, and this paper reports it that way.

## References

1. **Aidon repository.** `OppaAI/Aidon`, Apache-2.0, status experimental, start date October 26, 2026. Pinned snapshot at commit `5ecbbdec`, dated 2026-11-04. Source of the README, source tree, and the four stated hackathon capabilities.
2. **README (pinned snapshot).** Project description, quickstart, model and supporting-stack listings, `src/` layout, and the post-hackathon future-work list.
3. **`docs/FEATURES.md`.** The four hackathon capabilities and Mermaid workflow diagrams (referenced by the README; contents not included in the snapshot).
4. **`docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`.** Prerequisites and setup; models, `.env`, and the Aidon home; WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP (referenced by the README; contents not included in the snapshot).
5. **`docs/SECURITY.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`.** Trust boundaries and safe operation; run order, components, storage, and security boundaries; what is built, what is not built yet, and what is post-hackathon (referenced by the README; contents not included in the snapshot).
6. **Aidon source tree (`src/`, vendor and static excluded).** Directory listing of `src/agentic/`, `src/capabilities/`, `src/interface/`, `src/memory/`, `src/social/`, and `src/system/`, plus `docker/` and `compose.yaml`.
7. **Aidon core structure, v1 snapshot.** Imports, classes, and function signatures without bodies for 24 flow-critical files: `src/system/main.py`, `model_client.py`, `config.py`, `runtime.py`; `src/agentic/loop.py`, `interview.py`, `spec.py`, `research.py`, `planning.py`, `dag.py`, `adapt.py`, `dag_executor.py`, `plan_run.py`, `verify.py`, `dag_store.py`, `learn_cycle.py`, `governor.py`; `src/memory/memory.py`, `stores.py`; `src/capabilities/sandbox.py`, `tools.py`, `plugins.py`, `skill_lifecycle.py`; `src/interface/approval.py`.
8. **Aidon demo deck.** `demo/assets/index.html`, the standalone intro deck referenced by the README.
9. **DeepWiki documentation index.** `deepwiki.com/OppaAI/Aidon`, linked from the README as the generated documentation surface for the repository.