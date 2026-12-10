# Aidon: A Human-in-the-Loop Agent for Safe, Verifiable Goal Execution

**Paper written from a pinned snapshot of the Aidon repository (commit `5ecbbdec`, 2026-11-04).** All claims below are grounded in that snapshot: the README, the `src/` layout, and the signature listings of 24 flow-critical files. Where the snapshot contains no measurement, this paper says so rather than supplying a number.

---

## Abstract

Aidon is an experimental autonomous agent that accepts a single goal in plain language and carries it to completion through a fixed pipeline: mode selection, research and recall, DAG-based planning, sandboxed execution, code-based verification, human approval, live execution of only the approved actions, and learning. The goal may arrive through a WebUI, a conversational command line, WhatsApp, or Slack; Plan mode is the default, Ask mode runs a guided interview that produces a verified specification, an attached spec sheet can supply requirements directly, and Execute mode runs straight through. Plans are represented as directed acyclic graphs of steps carrying dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means per step. Work runs first in a sandbox (Modal, Docker, subprocess, or a VM over SSH) with resource limits, is verified by code rather than by model assertion, and only failed steps are repaired, at most three attempts. Every consequential action passes a single approval card that fails closed on timeout. Successful workflows are persisted as DAGs and can be recalled and adapted to similar goals; tools and skills are drafted, sandbox-tested, scanned, and adopted only on human approval, with a candidate → validated → trusted lifecycle. The agent is model-agnostic at its client layer and is configured for a stack in which Meta models provide agentic reasoning and optional image and speech-to-text, a local model handles front-end chat, and a decision model handles compact routing. The snapshot reports no benchmark numbers.

---

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or how to guide a model through the necessary steps. Aidon's stated premise is that the agent should work out the workflow itself, while using as little time and as few tokens as possible, so that a user can express a goal in natural language and the agent plans, builds the capabilities it needs, and validates its work.

Three properties distinguish Aidon from a bare "prompt a model and let it act" loop, and all three are visible in the snapshot:

1. **Verifiability by code.** Verification is a separate subsystem (`src/agentic/verify.py`) that reads deliverables from the workdir and checks acceptance criteria — including PDF text extraction, Office and binary text extraction, ledger totals, currency criteria, requested shopping-item criteria, and requested exact-content criteria. An optional model second opinion exists (`verifier_model.py`) and is off by default.
2. **Human consent before live action.** `src/interface/approval.py` exposes an `ApprovalGate` with a `timeout_seconds` and a `policy`, and an `ask(kind, title, body)` method returning a `Decision`. The README states that the approval card fails closed on timeout and that approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.
3. **Cumulative capability.** Successful workflows are stored as DAGs (`dag_store.py`, `memory/experience.py`) and can be adapted to new goals (`adapt.py`, `dag.adapt_dag`), and tools and skills can be generated, sandbox-tested, scanned, and adopted (`plugins.py`, `plugin_scan.py`, `skill_lifecycle.py`).

This paper describes the system as it appears in the snapshot: the pipeline from goal to completion, the subsystems that support it, what it can do, and where it is limited.

---

## 2. Related Work

The snapshot does not cite external literature, so this section stays general and does not invent citations.

Autonomous-agent systems in general pair a language model with a tool loop and a memory store. Aidon's shape is recognizably in that family, but its emphasis differs in three ways that the snapshot makes explicit:

- **Plan representation.** Rather than a loose list of steps, Aidon plans as a DAG with dependencies, deliverables, and acceptance criteria (`dag.py`, `run_types.py`), with topological ordering, level computation, strict validation, and conversion back to plan steps.
- **Verification as a first-class stage.** Verification is code-based and reads artifacts from disk (`verify.py`), with repair scoped to failed steps only and bounded by attempt and repair constants (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS` in `run_types.py`).
- **Approval as a gate, not a suggestion.** Live execution is separated from sandbox execution by an approval gate that fails closed, with pre-approval machinery (`preapproval.py`, `preapproval_gate.py`) and mode stops (`mode_stops.py`) in the interface layer.

Aidon also differs from hosted-agent services in deployment: the README states there is no central Aidon-hosted service, and the app and WebUI run on the user's own machine or server, with keys kept in local configuration outside the repository.

---

## 3. Method / Architecture

### 3.1 Entry, configuration, and runtime construction

`src/system/main.py` is the command line. It builds an argument parser (`cli_parser.build_parser`), can start the WebUI (`cli_webui.run_webui`), and drives the goal loop (`agentic.loop.GoalRunner`). The README documents `python -m src.system.main goal "..."`, `./launch.sh`, `./launch.sh --cli`, and `./launch.sh goal "Plan a dinner for two"`, with the WebUI at `http://127.0.0.1:8765/`.

`src/system/config.py` defines `Config` with `load(home)`, `workdir()`, `library_dir()`, `ingest_path()`, and `ensure_home()`, plus `load_dotenv`, `default_home`, `_env_int`, `_env_float`, and `_tool_posture`. Configuration is loaded from the environment and `.env` under the Aidon home.

`src/system/runtime.py` supplies the shared construction helpers used by both CLI and service startup: `_make_memory`, `_make_governor`, `_make_web_researcher`, `make_deep_researcher`, `_network_available`, `_run_workspace`, `_run_sandbox`, `_cli_gate`, `_scheduled_gate`, `_startup_style`, and a `_LazyMemory` wrapper that defers memory construction.

`src/system/model_client.py` provides one interface over many models: `ModelClient` with `chat`, `chat_stream`, and `chat_response`, implemented by `HttpModelClient`, `NativeModelClient`, and `MetaModelAPIClient`, plus a `FakeClient` that returns a canned reply for deterministic runs. `ChatResponse` parses native and OpenAI-style tool calls and can build image messages. Routing across tiers is handled by `model_router.py`, `router.py`, `semantic_router.py`, and the Clef clients (`clef_client.py`, `clef_router.py`, `clef_dag.py`, `clef_validate.py`, `clef_recovery.py`). The README describes Muse Spark Open as the main agentic model, Llama 3.2 on local Ollama for front-end chat, and Clef 9B for compact routing and ranking decisions including intent routing and workflow selection, with lightweight phases able to use a fast model tier.

### 3.2 Step 1 — Mode selection

The README defines four entry modes: **Plan** (default), **Ask** (a guided interview that produces a verified spec before planning), an **attached spec sheet** that supplies requirements directly, and **Execute**, which runs straight through. `GoalRunner.run` accepts a `mode`, `question_ask`, `spec`, `research_report`, and `live_actions`, and `mode_stops.py` in the interface layer governs where a mode stops.

### 3.3 Step 2 — Interview to a verified spec

`src/agentic/interview.py` implements `InterviewRunner` with `start_from_message`, `ensure_template`, `load_attached_spec`, `_prefill`, `_save_spec`, `_record_exchange`, and `_reply`, returning an `InterviewResult`. It uses `_goals_related` to decide whether a new goal relates to a previous one, and `_content_words` to judge content.

`src/agentic/spec.py` defines the `Spec` dataclass with `verify()`, `to_dict`/`from_dict`, `spec_sheet`, `spec_sheet_md`, `_parse_budget`, and `parse_spec_sheet`, alongside `PLACEHOLDERS` and `SPEC_SHEET_TEMPLATE`. The interview is conducted in chat rather than in cards, and the resulting spec is verified before planning. Related intake modules (`intake.py`, `intake_schema.py`, `capability_interview.py`, `capability_triage.py`, `interview_store.py`) support requirement capture and capability triage.

### 3.4 Step 3 — Research and recall

`src/agentic/research.py` implements `Researcher` with `fetch(url)` and `research(question, urls, claims)`, constructed with a timeout, an allowlist, grants, parallel tools, a local-access flag, and a cache. It returns a `ResearchReport` of `Source` objects. The README states that facts are admitted only if a source excerpt contains them — research yields facts with sources, not model assertions. Supporting modules include `research_cache.py`, `research_allow.py`, `research_agents.py`, `deep_research.py`, `capabilities/search.py`, and the YouTube path in `src/social/youtube.py` and `youtube_transcript.py`.

Recall runs over the memory framework in parallel. `src/memory/memory.py` exposes `record`, `record_stm`, `record_episodic`, `record_image`, `remember`, `recall`, `recall_both`, `forget_search`, `forget`, `prune`, `promote_to_ltm`, `conversation_history`, `conversation_context`, and `record_summary`. `src/memory/stores.py` provides `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore` behind `make_store`, with hybrid ranking via `_cosine`, `_rrf`, `_hybrid_search`, and `retention_rank`. Embeddings come from `embedder.py` (`Embedder`, `HashEmbedder`, `keyword_sparse_vector`); the README names EmbeddingGemma 2 loaded locally through Sentence Transformers, with optional FastEmbed/SPLADE sparse retrieval and keyword vectors when it is not enabled. Backend selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS, then falls back to Qdrant, then plain SQLite, with `AIDON_MEMORY_BACKEND` able to force a choice. `recall_budget.py`, `scoring.py`, `retention.py`, and `redaction.py` bound and shape recall.

### 3.5 Step 4 — Planning as a DAG

`src/agentic/planning.py` implements `PlanningMixin` with `_plan(goal, failure_context, spec, research_context, skill_full, triage_note)`, `_memory_context`, `_memory_query_variants`, `_failure_lessons_note`, `_research_and_replan`, and `_fallback_image_edit_plan`, bounded by `MAX_REPLANS`. Plan and step types live in `run_types.py` (`Plan`, `Step`, `RunReport`, `SIDE_EFFECT_TOOL_WORDS`, `plan_is_reversible`, and the resolver helpers `_resolve_count`, `_resolve_critic_mode`, `_resolve_model_verifier_mode`, `_critic_wanted`, `_mentions_file`).

`src/agentic/dag.py` defines `DAGNode` and `DAG` with `snapshot`, `add`, `remove`, `modify`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags`, plus `route_executor` and path relativization helpers. `dag_executor.py` provides `DAGExecutor` with checkpointed execution (`execute`, `execute_parallel`, `resume`, `_checkpoint_key`, `_dag_fingerprint`, `_is_transient`, `resolve_parallel_workers`). `plan_run.py` provides `PlanRunMixin._execute_plan`, coordinating plan-wide validation, repair, and execution; `plan_execution.py` and `plan_guard.py` support the same stage.

### 3.6 Step 5 — Sandboxed execution

`src/capabilities/sandbox.py` defines `Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)` with `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits`, `_bwrap_argv`, and `_interpreter_exposes`, returning a `SandboxResult` with `ok()`. The README names Modal Sandbox, Docker, subprocess, and a VM over SSH as backends, with Bubblewrap as the local isolation default.

`src/capabilities/tools.py` defines `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call(name, args)` and `names()`, plus `Tool`, `ToolResult`, `_confined`, and `_calc`. The README states these are the only tools the loop executes directly. `tool_dispatch.py` dispatches tool calls and normalizes shell arguments; `execution.py`, `modal_workers.py`, `remote_hub.py`, and `remote_hub_server.py` support remote and worker execution.

### 3.7 Step 6 — Verification by code

`src/agentic/verify.py` implements `verify_plan(workdir, deliverables, criteria)` and `check_criterion`, with `read_deliverable`, `resolve_in_workdir`, `_extract_pdf_text`, `_extract_office_text`, `_extract_binary_text`, `_pdf_literal_strings`, `_ledger_total`, `_currency_cents`, `_currency_list`, `budget_currency_criteria`, `requested_shopping_item_criteria`, and `requested_exact_content_criteria`. `verifier_model.py` supplies the optional model second opinion, off by default; `critic.py`, `validator.py`, `cross_validate.py`, `artifact_inventory.py`, `file_versions.py`, and `checkpoint.py` support critique, validation, inventory, versioned writes, and checkpoints.

### 3.8 Step 7 — Repair of failed steps

Only failed steps are repaired, at most three attempts, per the README; `run_types.py` exposes `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`. `capabilities/repair.py` and `agentic/clef_recovery.py` implement repair, and `memory/failure_lessons.py` plus `planning._failure_lessons_note` feed prior failures back into planning. `resume.py` supports resuming work.

### 3.9 Step 8 — Human approval

`src/interface/approval.py` defines `ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)` and a `Decision` type. One decision card is presented before any live action, and it fails closed on timeout. `preapproval.py` and `preapproval_gate.py` handle pre-approval, and `messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`, and `reply_delivery.py` carry approvals and replies over messaging surfaces.

### 3.10 Step 9 — Live execution

Live execution runs only what was approved, verifies the result, and rolls back on failure; `plan_is_reversible` in `run_types.py` and `allowed_side_effect_tools` in `GoalRunner` mark and gate side-effecting tools via `SIDE_EFFECT_TOOL_WORDS`. `outbox.py`, `result_delivery.py`, and `delivery_summary.py` deliver results.

### 3.11 Step 10 — Learning and capability growth

`dag_store.py` provides `DagStore` with `list_dags`, `get`, `save`, `learn`, and `delete`, backed by files for the WebUI DAG editor. `dag.adapt_dag` and `dag_from_experience` recall and adapt saved workflows; `adapt.py` implements `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience`, using `dag_similarity_threshold` and `goal_shape_for` from `memory/experience.py`. `learn_cycle.py` runs an idle self-improvement cycle over the skill library (`run_learn_cycle`, `_consolidate`, `_signature`, `_keywords`).

Tool and skill adoption is governed: `plugins.py` provides `PluginRegistry` with `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `call`, `context_for`, and `adopt`, plus `preflight_plugin`, `ask_plugin_approval`, `commit_plugin`, and `plugin_tree_size`; `plugin_scan.py` supplies `scan_plugin`, `BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `NAME_RE`, `SECRET_RE`, and `adoption_gate`; `plugin_generation.py`, `plugin_acceptance.py`, `plugin_runtime.py`, `skill_library.py`, `skill_import.py`, and `skill_test_backend.py` cover generation, acceptance, runtime, and testing. `skill_lifecycle.py` provides `LifecycleStore` with `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check`, implementing the candidate → validated → trusted lifecycle; only trusted skills enter plan prompts. `acquisition_governor.py`, `mcp_discovery.py`, `mcp_acquisition.py`, `tool_catalog.py`, `tool_discovery.py`, `capability_registry.py`, `capability_hub.py`, and `capability_lookup.py` support discovery and registration.

### 3.12 Cross-cutting governance, budgets, and interfaces

`governor.py` defines `Governor(home, max_calls, max_tokens, max_learns)` with `check` and `record`, file-based and fail-closed; `budgets.py`, `metrics.py`, `counting.py`, `elapsed.py`, `trace.py`, `run_control.py`, `autonomy.py`, and `scheduler_loop.py` bound and observe runs. `src/interface/` provides the WebUI (`webui.py` and its page, auth, runs, settings, workflows, studios, messaging, and HTTP modules), a REPL (`repl.py`), a v1 API (`v1.py`), MCP server and client (`mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`), triggers and scheduling (`triggers.py`, `scheduler_loop.py`, `practice.py`, `practice_schedule.py`), and surface handling (`surfaces.py`, `phrasing.py`, `report.py`). `src/capabilities/` additionally provides image generation (`image_gen.py`, `modal_images.py`, `image_guard.py`), charts, documents, Office and ebook export, video and SAM segmentation, Unity and VRM checks, webcam and live tools, email and Gmail, GitHub, RSS, computer use and an X11 driver, Playwright MCP, uploads, and security gating (`security_gate.py`, `security_probe.py`, `security_rules/`). `src/social/` provides one-way publishing to Threads and Instagram plus YouTube search, metadata, and transcripts.

---

## 4. Evaluation

The snapshot supports a capability-level evaluation only. It contains **no benchmark numbers, no accuracy figures, and no latency or token measurements**, and this section reports none.

**What the snapshot shows Aidon can do:**

- Accept a goal in natural language through a WebUI, a conversational CLI, WhatsApp, or Slack, and run it end to end through the pipeline in §3.
- Run a guided interview that produces a verified spec (`InterviewRunner`, `Spec.verify`), or accept an attached spec sheet.
- Produce plans as DAGs with dependencies, deliverables, and acceptance criteria, with strict validation and topological ordering.
- Execute in a sandbox with configurable timeout, memory, process, file-size, and CPU-second limits, an isolation flag, and a network flag; backends include Modal, Docker, subprocess, and SSH to a VM.
- Verify deliverables by code, including text extraction from PDF, Office, and binary artifacts, ledger totals, currency criteria, shopping-item criteria, and exact-content criteria.
- Repair only failed steps, bounded by attempt and repair constants.
- Present one approval card before live action, failing closed on timeout, with approval by reply on WhatsApp or Slack.
- Persist successful workflows as DAGs and adapt them to similar goals; generate, sandbox-test, scan, and adopt tools and skills on human approval.
- Recall from hybrid dense/sparse memory over SQLite+FAISS or Qdrant, with retention, pruning, redaction, and promotion of episodic points to long-term memory.
- Enforce file-based governor caps on calls, tokens, and learns, failing closed.

**What the snapshot shows about measurement infrastructure:** `src/agentic/` contains `benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, `counting.py`, `elapsed.py`, and `trace.py`, and `model_client.py` exposes `estimate_tokens`. These indicate that measurement scaffolding exists, but the snapshot provides signatures only, with no bodies and no reported results, so no quantitative claim can be made here.

**Deterministic testing affordance:** `FakeClient` returns a fixed reply, and `main.py` imports it, indicating that runs can be exercised without a live model. The snapshot does not report what such runs assert.

**Deployment facts:** the README states there is no central Aidon-hosted service; the app and WebUI run on the user's own machine or server; selecting Modal sends the configured sandbox workdir to Modal, and integrations such as Fish Audio, Gmail, or Slack send the data their feature requires. Keys stay in local configuration outside the repository.

**Project status:** the repository is marked experimental, was written between October 26 and November 4, 2026, and the README notes that not all planned agentic capabilities are implemented. The demo video is listed as "coming soon," with a standalone intro deck at `demo/assets/index.html`.

---

## 5. Limitations

Grounded in the snapshot:

- **No quantitative evaluation is available.** The snapshot contains no benchmark numbers, accuracy figures, or speed claims, and no reported results from `benchmark.py`, `eval.py`, `metrics.py`, or `autonomy_metrics.py`.
- **Procedural 3D asset generation is limited to primitives.** Cube, sphere, and cylinder exist; an arbitrary crate, chair, or sword does not yet yield a usable mesh.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam); a dedicated live subsystem, distinct from sandbox tools, does not yet.
- **Sandbox isolation is not yet hardened beyond the default.** A stronger Tier-2 backend is described as a spike behind the isolation seam, with Bubblewrap remaining the default until probes say otherwise.
- **Plan validation is not deterministic across files.** A canonical plan format plus a cross-file validator that forces plan, ledger, and deliverables to agree by code before approval is listed as future work.
- **The model verifier is off by default**, so verification rests on code checks unless explicitly enabled.
- **Approval fails closed on timeout**, which is safe but means an unattended run can stall at the approval boundary.
- **Optional integrations require their own configuration or credentials** (Tavily or SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, Fish Audio), and the memory backend selection is heuristic unless `AIDON_MEMORY_BACKEND` is set.
- **The Biological Simulation Layer with a fruit fly connectome is an idea only**, including the long-term open question of whether machine sentience could emerge; no implementation is described.
- **The snapshot itself is signature-only.** Bodies are not included, so behavior described above is inferred from names, docstrings, and the README rather than from inspected implementations.

---

## 6. Conclusion

Aidon is an experimental agent that turns one natural-language goal into a verified outcome through a fixed, inspectable pipeline: mode selection, interview or spec intake, sourced research and hybrid recall, DAG planning with deliverables and acceptance criteria, sandboxed execution under resource limits, code-based verification, bounded repair of failed steps, a single fail-closed human approval before live action, and learning that persists successful DAGs and adopted tools and skills. Its contribution, as evidenced by the snapshot, is architectural rather than empirical: a separation of sandbox from live execution by an approval gate, verification by code rather than by model assertion, and a governed lifecycle for self-generated capabilities. The snapshot reports no measurements, and the project itself states that not all planned capabilities are implemented.

---

## References

1. **Aidon repository.** `OppaAI/Aidon`, pinned snapshot at commit `5ecbbdec`, dated 2026-11-04. Licensed Apache-2.0; status experimental; start date October 26, 2026. Source of all claims in this paper.
2. **README (pinned snapshot).** Project description, the four hackathon capabilities, the seven-step goal flow, model and supporting-stack listings, quickstart commands, `src/` layout, and the post-hackathon future section.
3. **`docs/FEATURES.md`** — the four hackathon capabilities and Mermaid workflow diagrams (referenced by the README; contents not included in the snapshot).
4. **`docs/INSTALLATION.md`** — prerequisites, setup, and launch (referenced; contents not included).
5. **`docs/CONFIGURATION.md`** — models, `.env`, and the Aidon home (referenced; contents not included).
6. **`docs/USAGE.md`** — WebUI and messaging, core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP (referenced; contents not included).
7. **`docs/SECURITY.md`** — trust boundaries and safe operation (referenced; contents not included).
8. **`docs/ARCHITECTURE.md`** — run order, components, storage, and security boundaries (referenced; contents not included).
9. **`docs/ROADMAP.md`** — what is built, what is not built yet, and what is post-hackathon (referenced; contents not included).
10. **Aidon source tree (`src/`, vendor and static excluded).** Directory listing of `src/agentic/`, `src/capabilities/`, `src/interface/`, `src/memory/`, `src/social/`, and `src/system/`, plus `docker/` and `compose.yaml`.
11. **Aidon core structure (v1 snapshot — signatures, no bodies).** Signature listings for 24 flow-critical files: `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
12. **`demo/assets/index.html`** — the standalone Aidon intro deck referenced from the README.
13. **DeepWiki documentation link** for `OppaAI/Aidon`, referenced from the README as the place to read Aidon documents.