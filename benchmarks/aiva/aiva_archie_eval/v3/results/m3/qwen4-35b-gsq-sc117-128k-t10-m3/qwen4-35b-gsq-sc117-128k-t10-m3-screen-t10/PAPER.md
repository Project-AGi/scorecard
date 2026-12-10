# Aidon: An Autonomous Agent for Human-Approved, Sandbox-Verified Goal Execution with Adaptable Workflow Graphs

## Abstract

Aidon is an experimental, self-hosted agent that accepts a single goal in plain natural language and carries it through to a verified result. It was written from scratch during a ten-day developer hackathon (October 26 – November 4, 2026) and shipped as a Dockerized Python application whose state lives in a single local home directory. Aidon is designed around three commitments drawn from the README: the user supplies intent rather than prompt engineering, no consequential action reaches "live" without human approval, and no step is considered done on assertion alone.

The system's flow begins at one of several surfaces — a WebUI, a conversational command line, WhatsApp, or Slack — where a goal is received by the CLI entry point and assembled into runtime objects (configuration, model clients, memory, governor, sandbox, approval gate). Plan mode is the default; an Ask mode conducts an in-conversation interview that fills placeholders in a specification template until a `Spec` verifies; an attached spec sheet or direct Execute mode can bypass planning. Planning produces steps with deliverables and acceptance criteria, structured as a directed acyclic graph of nodes with dependencies, which is topologically ordered and validated before execution. Work runs first in an isolated sandbox (Bubblewrap, Docker, plain subprocess, Modal Sandbox, or a remote VM over SSH), is verified by code over the produced deliverables, and only failed steps are repaired, bounded by an attempt cap. A single approval card then gates any live action and fails closed on timeout. Successful workflows and skills are persisted for later recall, similarity-based adaptation, and reuse. This paper describes the architecture and capabilities as evidenced by the pinned snapshot: README, source tree, and the signatures of its flow-critical files.

## 1. Introduction

Many people want AI to complete multi-step tasks but do not want to author the prompts, sequence the steps, or judge whether the output is correct. Aidon's stated motivation (README, "What is new here") is to remove that burden: the user expresses an outcome, and the agent decides the workflow, builds or acquires the capabilities the workflow needs, validates its own output, and asks a human only where consent is required.

The snapshot positions Aidon as a demonstration of four capabilities:

1. **Natural-language and interview-based input**, with a guided interview mode for users without programming or AI experience.
2. **Self-growth of capabilities**, through generated tool plugins and skills that are sandbox-tested, scanned, and adopted only on human approval.
3. **Human-in-the-loop decisions**, with one approval card before live action, fail-closed timeouts, and verification plus rollback.
4. **DAG representation and reuse of workflows**, with eligible successful runs saved and later recalled and adapted to similar goals.

The contribution of this paper is therefore not a new algorithm but a documented, implementation-level account of how those four ideas are wired together in a working system: an intake-to-appreciation pipeline in which research, memory recall, planning, sandboxed execution, code-level verification, human approval, and learning are separate, inspectable stages rather than a single prompt loop.

## 2. Related Work

Nothing in the snapshot cites external literature, so this section is deliberately general and does not attribute specific papers.

Agent frameworks in the broader landscape typically expose one of two shapes. The first is an elaborately hand-authored workflow: a developer encodes the steps, and the runtime executes them. The second is an open-ended model loop in which the model decides its own next action. Aidon sits between them: the loop is model-driven (`run_react`), but its output is *plan-shaped* — steps with deliverables and acceptance criteria — and that plan is normalized into a validated DAG before any execution. The DAG structure is what makes the plan inspectable, re-orderable, repairable per node, and persistable across runs (`dag.py`, `dag_store.py`, `adapt.py`).

Memory in agent systems commonly means one vector index. The snapshot describes a layered memory framework instead: episodic and knowledge collections in SQLite with optional FAISS dense indexes and a Qdrant adapter, hybrid dense-plus-sparse ranking with reciprocal rank fusion, retention-based decay and grace protection, an entity graph, experience records, and failure lessons (`memory/`).

Autonomy in agent systems is commonly bounded only by tool permissions. Aidon instead composes several independent bounds: resource limits and isolation in the sandbox (`sandbox.py`), file-based governor caps on calls, tokens, and learns that fail closed (`governor.py`), attempt and replan caps (`run_types.py`, `planning.py`), and a blocking approval gate (`approval.py`).

## 3. Method / Architecture

The pipeline below follows the order of execution in the snapshot, from the user's goal to completion.

### 3.1 Configuration and runtime assembly

`src/system/config.py` defines `Config.load(home)`, `default_home()`, `ensure_home()`, and a `load_dotenv` helper; configuration is read from the environment and from a `.env` file inside the Aidon home, with `_env_int`, `_env_float`, and `_tool_posture` accessors and directory helpers (`workdir`, `library_dir`, `ingest_path`). Keys stay in local configuration outside the repository.

`src/system/runtime.py` is the shared constructor used by CLI and service startup. It builds the attention surface element by element: `_cli_gate` (timeout and conversation-scoped approval gate), `_scheduled_gate` (for non-interactive runs), `_make_memory` behind a `_LazyMemory` proxy, `_make_governor` per budget key, `_make_web_researcher`, `make_deep_researcher`, `_network_available`, and `_run_workspace` / `_run_sandbox` for execution placement.

### 3.2 Model layer

`src/system/model_client.py` exposes one interface with several implementations: `ModelClient.chat`, `chat_stream`, and `chat_response(messages, sampling, tools)`; `HttpModelClient` for OpenAI-style HTTP endpoints; `NativeModelClient` for Ollama's native chat API; `MetaModelAPIClient` for the Meta model API; and `FakeClient`, a deterministic stand-in used by the entry point. `ChatResponse` parses both native and OpenAI tool-call formats and provides `estimate_tokens`, plus image message constructors.

The README assigns roles across these clients rather than using one model for everything: Llama 3.2 through local Ollama for lightweight front-end conversation, Muse Spark Open (Baseten) as the agentic reasoning engine, and Clef 9B (served on Modal) for compact routing and ranking such as intent routing and workflow selection, all configurable. Model tiering appears in `src/system/model_router.py` and `src/agentic/think_effort.py`, consistent with the README's note that lightweight phases may use a fast tier.

### 3.3 Intake and mode selection

`src/system/main.py::main(argv)` builds a parser (`cli_parser.build_parser`), optionally launches the WebUI (`cli_webui.run_webui`, served at `http://127.0.0.1:8765/` by default), or runs a goal directly through `GoalRunner`, constructing the sandbox, goal tools, governor, memory, and gate, and formatting run stats via `format_run_stats`.

Mode selection follows the README: **Plan** is the default; **Ask** runs a guided interview that ends in a verified specification; an attached **spec sheet** can supply requirements; **Execute** runs straight through. Intake support appears in `intake.py`, `intake_schema.py`, `chat_brief.py`, `capability_interview.py`, and `capability_triage.py`, and conversation routing in `router.py`, `semantic_router.py`, and the Clef-backed routers.

### 3.4 Interview to a verified specification

`src/agentic/spec.py` defines a `Spec` dataclass with `to_dict`/`from_dict` and a `verify()` method, plus a template, a `PLACEHOLDERS` set, `spec_sheet`, `spec_sheet_md`, `parse_spec_sheet`, and budget parsing. `src/agentic/interview.py` implements `InterviewRunner` with `start_from_message(message, ask, approve, use_memory)`, `ensure_template`, `load_attached_spec(sheet_text, approve)`, `_prefill`, exchange recording, and `_save_spec`, returning an `InterviewResult`. The interview happens in chat, not in forms; the output is the same `Spec` object used by later stages.

### 3.5 Research and hybrid recall

`src/agentic/research.py` implements a `Researcher` with an allowlist, grants, parallel tool support, local-file access, and a cache; `fetch()` restricts redirects via `_NoRedirect`, and `research(question, urls, claims)` returns a `ResearchReport` of `Source`-backed items. The README states the constraint precisely: facts only if a source excerpt contains them — the report carries provenance rather than model assertion. Deeper variants appear as `deep_research.py`, `research_agents.py`, `research_allow.py`, and `research_cache.py`; search providers are named as Tavily or SearXNG.

Recall runs over memory in parallel. `src/memory/memory.py` implements `record`, `record_image`, `record_stm`, `record_episodic`, `remember`, `recall`, `recall_both(episode_limit, knowledge_limit)`, `forget`, `prune`, `promote_to_ltm`, `conversation_history`, and `conversation_context`. `src/memory/stores.py` supplies `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore`, and `InMemoryStore`, with `_cosine`, `_rrf`, `_hybrid_search`, and `retention_rank`. Embeddings come from EmbeddingGemma 2 loaded locally through Sentence Transformers; optional FastEmbed/SPLADE adds learned sparse vectors, with keyword vectors used otherwise. Backend selection prefers an existing configured Qdrant store, then SQLite+FAISS, then Qdrant, then SQLite, overridable by `AIDON_MEMORY_BACKEND`. Retention decay and grace protection live in `retention.py`; redaction in `redaction.py`; failure lessons in `failure_lessons.py`; recall budgeting in `recall_budget.py`.

### 3.6 Planning into a DAG

`PlanningMixin._plan(goal, failure_context, spec, research_context, skill_full, triage_note)` composes a plan from the verified spec, the research report, memory context, and the text of trusted skills. Adjacent helpers include `_memory_query_variants`, `_memory_context`, `_failure_lessons_note`, and `_fallback_image_edit_plan`, and `MAX_REPLANS` bounds research-driven replanning (`_research_and_replan`).

The plan's shape is fixed by `src/agentic/dag.py`: `DAGNode` and `DAG` carry arguments, deliverables, dependencies, and acceptance criteria, with `validate`, `validate_strict`, `topological_order`, `compute_levels`, `to_plan_steps`, `reorder`, `modify`, `relativize_paths`, and a `route_executor` selector. `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags` support reuse across goals, and `_assumption_holds` compares an assumption against old and new goals. `src/agentic/adapt.py` supports adaptation itself: distinctive-word extraction, word mapping between an old and a new goal, token substitution into node arguments, node generalization, template instantiation, and tool/skill adaptation.

### 3.7 Sandboxed execution and repair

`src/capabilities/sandbox.py` defines `Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)`, with `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits`, `_bwrap_argv`, and `SandboxResult.ok()`. Named backends are Bubblewrap, Docker, plain subprocess, Modal Sandbox, and SSH to a VM the owner operates.

`src/capabilities/tools.py` states that its tools are "the only tools the loop executes directly," offering `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call(name, args)` and `names()`, plus path confinement via `_confined` and a `_calc` helper. Tool dispatch is a mixin (`tool_dispatch.py`) over the same registry; plugin tools arrive through `PluginRegistry.call`.

Execution is coordinated by `PlanRunMixin._execute_plan(goal, plan)` and `Step`/`Plan` types in `run_types.py`, with `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`. `DAGExecutor` runs the graph with checkpointing (`_checkpoint_key`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_dag_fingerprint`), transient-failure detection, sequential `execute()`, `execute_parallel(max_workers)` with `resolve_parallel_workers`, and `resume()` for crash recovery. Only failed steps are sent to repair (`capabilities/repair.py`). Two optional quality checks sit beside this: a critic (`run_types._critic_wanted`, `critic.py`) and a model verifier whose README-stated default is off (`verifier_model.py`, `_model_verifier_wanted`).

### 3.8 Code-level verification

`src/agentic/verify.py` implements `verify_plan(workdir, deliverables, criteria)`. Rather than trusting a model's summary, it reads produced artifacts: `read_deliverable` for configured head lengths, `_extract_pdf_text` with `_pdf_literal_strings` and zlib decompression, `_extract_office_text`, `_extract_binary_text`, `resolve_in_workdir` for path resolution, and derived criteria such as `budget_currency_criteria` (with `_ledger_total` and `_currency_cents`), `requested_shopping_item_criteria`, `requested_exact_content_criteria`, and `check_criterion`.

### 3.9 Human approval

`src/interface/approval.py` provides `ApprovalGate(decide, timeout_seconds, policy)` with `ask(kind, title, body)` returning a `Decision`. The README describes one decision card before any live action, fail-closed behavior on timeout, and approval by replying `approve` or `reject` in WhatsApp or Slack. Related gates and controls appear as `preapproval.py`, `preapproval_gate.py`, `mode_stops.py`, and `run_control.py`, with delivery handled by `reply_delivery.py`, `result_delivery.py`, and `report.py`.

### 3.10 Live execution

Live execution is limited to what the approval card authorized: only approved actions run, results are verified again, and failure triggers rollback. Reversibility is a declared property of the plan (`plan_is_reversible`), and versioned writes plus `file_versions.py` support undo of file effects. `run_finalization.py` closes the run and `delivery_summary.py` presents the outcome.

### 3.11 Learning, skills, and capability acquisition

Successful workflows persist through `DagStore` (`list`, `get`, `save`, `learn`, `delete`, with goal slugs and safe ids for the WebUI editor), enabling later recall and adaptation to similar goals. Memory promotion (`promote_to_ltm`), `experience.py`, and `failure_lessons.py` carry the run's lessons forward.

Capability growth follows a governed pipeline. `plugin_scan.py` exposes `BLOCKING_TYPES`, `MAX_PLUGIN_BYTES`, `NAME_RE`, `SECRET_RE`, `ScanFinding`, `scan_plugin`, `load_plugin`, `plugin_tree_hash`, and `adoption_gate`; `plugins.py` implements `preflight_plugin`, `ask_plugin_approval`, `commit_plugin`, and `PluginRegistry.adopt(...)`, where adopted tools are usable immediately in the current run and every later goal. `skill_lifecycle.py` maintains a `LifecycleStore` — `state`, `record_success`, `record_failure`, `record_learn`, and `governor_check(max_learns_per_day)` — corresponding to the README's candidate → validated → trusted lifecycle, with only trusted skills entering plan prompts. `learn_cycle.py` runs an idle consolidation pass over the skill library with a `max_per_day` bound and auto-retirement. Governor caps on `max_calls`, `max_tokens`, and `max_learns` constrain how much learning a conversation can drive.

### 3.12 Instrumentation and surfaces

The layout includes trace, metrics, counting, checkpoint, and budget modules (`trace.py`, `metrics.py`, `counting.py`, `checkpoint.py`, `budgets.py`, `autonomy_metrics.py`), which are visible by name and import in the signature set but whose bodies are not in the snapshot. Externally, Aidon offers a WebUI split across many `webui_*.py` modules, messaging surfaces (`messaging.py`, `whatsapp.py`, `slack_*.py`, `repl.py`, `surfaces.py`), a v1 HTTP API, and an MCP server with client, HTTP, and OAuth modules, plus a scheduler loop and triggers for non-interactive operation.

## 4. Evaluation

The snapshot is a code and documentation artifact, not a results table. The honest evaluation is therefore of capability presence and of what the artifact does not claim.

**Capabilities documented in the snapshot.** The README documents goal intake over chat, WhatsApp, Slack, and CLI; a default Plan mode and an Ask interview mode producing a verified spec; source-backed research with web search and YouTube; DAG plans with deliverables and acceptance criteria; execution in Modal Sandbox, Docker, subprocess, or over SSH; code-based verification with an optional model second opinion that is off by default; repair of failed steps only, capped at 3 attempts; a fail-closed approval card as the single gate before live action; rollback on failure; persistence and reuse of DAGs and skills; plugin testing, scanning, and human-approved adoption; and one-way social publishing to Threads and Instagram. Named models include Muse Spark Open (reasoning), Muse Image 1.0 (optional image and diagram generation, approval-gated and credit-aware), Muse Voice Transcribe (speech-to-text), SAM (segmentation for video editing), Llama 3.2 via local Ollama (conversation), Clef 9B (routing and ranking), EmbeddingGemma 2 (embeddings), and Fish Audio (speech output). Deployment is self-hosted via `setup.sh`, `launch.sh`, Dockerfiles, and a single `compose.yaml` with standard, development, desktop, and clean-home profiles.

**Structural properties visible in the signatures.** Isolation is parameterized rather than assumed (`require_isolation`, `isolated()`, mem, nproc, fsize, cpu-seconds limits); network access is a flag detected by `_network_available`; verification is artifact-based rather than self-reported; approvals block by default and decay closed; execution supports checkpointed resume; and deterministic model substitution (`FakeClient`) is available through the entry point, so the pipeline can be exercised without a live model.

**Measurements: none present.** The snapshot contains modules named `benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, and `counting.py`, but the pinned signature set includes none of their bodies and no result files. Consequently this paper reports **no benchmark numbers, no accuracy figures, and no latency or token-cost measurements**, because none are recorded in the pinned snapshot. The README likewise states that the demo video is "coming soon," that the project is experimental, and that components "continue to be tested as more features are added."

## 5. Limitations

- **Development maturity.** The repository is explicitly experimental, built over roughly ten days, and "not all planned agentic capabilities are implemented yet" (README note; ROADMAP is referenced but its body is not in the snapshot).
- **Asset generation is primitive.** Procedural 3D generation supports cube, sphere, and cylinder primitives only; an arbitrary crate, chair, or sword yields no usable mesh.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam), but live operation is not a subsystem separate from sandbox tools.
- **Sandbox hardening is provisional.** A stronger second-tier backend behind the isolation seam is described as a spike, with Bubblewrap remaining the default until probes say otherwise; `security_probe.py` and `security_search`-adjacent gating files exist, but no probe results are in the snapshot.
- **No cross-file plan validation.** The README lists deterministic plan validation — a canonical plan format plus a cross-file validator forcing plan, ledger, and deliverables to agree by code before approval — as future work. Today, `plan_guard.py`, `validator.py`, and `verify.py` check criteria and structure, but plan/ledger/deliverable agreement is not enforced as a single canonically validated artifact.
- **Bounded autonomy by design and by cap.** Repair is limited to failed steps within `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`; replanning is bounded by `MAX_REPLANS`; governor caps fail closed on calls, tokens, and learns. These constraints trade throughput for predictability.
- **Approval requires a human.** Fail-closed-on-timeout means an unattended run cannot promote an unreviewed action to live; `_scheduled_gate` covers scheduled execution but does not remove the gate.
- **Recall and research are evidence-bound.** Research contributes facts only where a source excerpt contains them, and memory recall is limited by configured episode/knowledge limits, recall budgets, and retention decay — older context may be pruned or decayed out.
- **Integration surface requires credentials.** Tavily or SearXNG, the YouTube Data API, Gmail, Slack, Playwright MCP, and Fish Audio each need their own local configuration; enabling Modal sends the configured sandbox workdir to Modal, so data placement depends on the selected backend.
- **Snapshot coverage.** The evaluation here reflects the README, the source tree, and signature-only excerpts of the flow-critical files; bodies are not available, so behavior claims about uncovered modules are limited to their names and imports.

## 6. Conclusion

Aidon is a small, self-contained implementation of a specific claim: an agent can plan in natural language, execute behind an isolation boundary, prove its work against the artifacts it produced, and ask a human for consent exactly once — while keeping its own workflow durable and reusable. The snapshot shows this as a pipeline rather than a slogan: an interview-verified `Spec`, source-backed research, hybrid memory recall, a DAG with dependencies and acceptance criteria validated before execution, sandboxed runs with per-failure repair, artifact-level verification, a blocking approval gate with closed failure modes, and persisted workflows and skills that later runs adapt. It is early-stage work with an honest gap list — no benchmark numbers, no cross-file plan validator, no second-tier sandbox verdict, and primitive asset generation — and its contribution is an inspectable, four-capability demonstration together with the source and documentation that make its behavior checkable.

## References

1. **Aidon README** (pinned snapshot, commit `5ecbbdec`, 2026-11-04). *Aidon — Autonomous AI agent for safe, verifiable goal execution.* Project overview, the four hackathon capabilities, model and service stack, run order summary, layout description, and post-hackathon future items. Repository: `OppaAI/Aidon`, Apache-2.0, status experimental, start date October 26, 2026.
2. **Aidon source tree** (pinned snapshot, `src/`, vendor and static excluded). Directory layout of `src/system`, `src/agentic`, `src/memory`, `src/interface`, `src/capabilities`, `src/social`, `docker/`, and `compose.yaml`; used for component inventory only, not for behavior claims about files whose bodies are absent.
3. **Pinned signature snapshot of flow-critical files.** Imports, classes, and function signatures — no bodies — for the files cited throughout this paper: `system/main.py`, `system/model_client.py`, `system/config.py`, `system/runtime.py`, `agentic/loop.py`, `agentic/interview.py`, `agentic/spec.py`, `agentic/research.py`, `agentic/planning.py`, `agentic/dag.py`, `agentic/adapt.py`, `agentic/dag_executor.py`, `agentic/plan_run.py`, `agentic/verify.py`, `agentic/dag_store.py`, `agentic/learn_cycle.py`, `agentic/governor.py`, `memory/memory.py`, `memory/stores.py`, `capabilities/sandbox.py`, `capabilities/plugins.py`, `capabilities/skill_lifecycle.py`, and `interface/approval.py`.
4. **Aidon documentation files referenced by the README** (titles as listed; bodies not included in the snapshot): `docs/FEATURES.md` — the four hackathon capabilities and Mermaid workflow diagrams; `docs/INSTALLATION.md` — prerequisites, setup, launch; `docs/CONFIGURATION.md` — models, `.env`, the Aidon home; `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, the v1 API, and MCP; `docs/SECURITY.md` — trust boundaries and safe operation; `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries; `docs/ROADMAP.md` — built, not built, and post-hackathon items.
5. **Demo assets.** `demo/assets/index.html` — the standalone Aidon intro deck; the 3-minute YouTube demo referenced in the README is described in the snapshot as "coming soon."
6. **Services and libraries named in the README**, cited descriptively as deployment dependencies rather than as related literature: Baseten (Muse Spark Open inference), Ollama serving Llama 3.2, Modal (remote sandbox and Clef 9B inference), Docker and Bubblewrap (local isolation), SSH to owner-operated VMs, SQLite with FAISS and Qdrant (memory backends), EmbeddingGemma 2 via Sentence Transformers and PyTorch, optional FastEmbed/SPLADE, Fish Audio (text-to-speech), Muse Voice Transcribe (speech-to-text), Muse Image 1.0 (images), SAM (segmentation), Tavily or SearXNG (web search), the YouTube Data, Gmail, and Slack APIs, Playwright MCP, FFmpeg, Pillow, and Three.js with three-vrm.
7. **Attribution note.** All code described here was written from scratch during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and is described only as found in the pinned snapshot; no external papers, authors, or DOIs are cited.