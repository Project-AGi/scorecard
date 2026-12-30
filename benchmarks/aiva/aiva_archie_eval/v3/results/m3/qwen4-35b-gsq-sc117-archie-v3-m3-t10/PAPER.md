# Aidon: A Sandboxed, Human-Approved Goal-Execution Agent with Verifiable Plans and Recycled Workflows

## Abstract

Aidon is an experimental autonomous agent that takes a goal expressed in plain natural language and carries it to completion through a fixed pipeline: intake, optional interview, research and recall, planned execution in a sandbox, code-based verification, human approval, live execution, and learning. The design is driven by two stated concerns: that most users can describe a goal but cannot write effective prompts or supply the missing requirements, and that an agent's autonomy should not outrun its owner's consent.

The pipeline is mode-selective. Plan mode is the default. Ask mode runs a guided interview that fills in missing details and produces a specification that is validated in code (`Spec.verify`) before planning. An attached spec sheet can supply requirements directly, or the system can run straight through in Execute mode. Research is restricted to evidence: facts are accepted only when a retrieved source excerpt contains them, and past episodes and knowledge are recalled through a hybrid dense-plus-sparse store over SQLite/FAISS with a Qdrant fallback. Plans are represented as directed acyclic graphs whose nodes carry dependencies, deliverables, and acceptance criteria; work runs in an isolated backend (Bubblewrap, Docker, Modal, subprocess, or an SSH VM), is verified by code rather than by model assertion, and only failing steps are repaired, with a bounded attempt count. Every consequential action passes a blocking approval gate that fails closed on timeout. Successful workflows can be saved, recalled, generalized, and re-instantiated for similar goals.

This paper describes the system as observed from a pinned source snapshot: the README, the source tree, and signature-level dumps of the flow-critical modules. The snapshot contains no benchmark numbers, so this paper reports capabilities and code structure, not measurements.

## 1. Introduction

A common failure mode of assistant-style AI systems is that the human supplies the procedure and the machine supplies only the words. Aidon inverts the division of labour: the user supplies a goal, and the agent supplies the procedure. The repository states the motivation plainly — many people want AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps — and proposes letting the AI itself determine how to complete the goal while using little time and few tokens.

Four capabilities are presented as the project's thesis: (i) natural language plus interview as the only required input surface, available in chat, on WhatsApp or Slack, or on the command line; (ii) self-created tools and skills, drafted, sandbox-tested, statically scanned, and adopted only on human approval; (iii) a human in the loop for every consequential decision, with verification and rollback, and an approval card that fails closed on timeout; and (iv) plans expressed as DAGs, with eligible successful workflows saved and later adapted to similar goals.

The contribution of this paper is a single coherent description of how these claims map onto the code that exists at the pinned commit, plus an honest statement of what the snapshot does and does not let a reader conclude. Two properties of the snapshot shape the paper. First, the code was written between October 26 and November 4, 2026, during a ten-day hackathon, and the README states that not all planned agentic capabilities are implemented. Second, the snapshot provides signatures without bodies; therefore the description below is grounded in docstrings, file names, dataclass fields, defaults, constants, and public interfaces, not in line-level behavior.

## 2. Related Work

The snapshot does not include comparisons to other agent frameworks, so related work is described by category rather than by citation, and no external papers are cited.

**Plan-and-execute agents.** A large family of agent designs separates a planner from an executor and iterates over steps. Aidon belongs to this family but constrains the plan to a DAG with typed node fields (dependencies, deliverables, acceptance criteria) and adds graph-level validation (`validate`, `validate_strict`), topological ordering, parallel level computation, and executor-level checkpointing. The README's fourth capability positions the DAG as a durable artifact, not a transient scratchpad.

**ReAct-style tool loops.** The module `src/agentic/loop.py` exposes `run_react(client, messages, tools)`, and the sandbox tool registry is documented as "the only tools the loop executes directly." The system therefore combines an interactive tool-calling core with a batched, graph-ordered executor for the planned portion of a run.

**Memory-augmented agents.** Aidon separates conversation state, episodic records, and knowledge, with promotion from episodic to long-term storage, decay-based retention, and a hybrid ranking path (cosine similarity fused with reciprocal rank fusion over dense and sparse signals). Retrieval is deliberately evidence-bound: the README restricts recalled facts to those contained in a retrieved source excerpt.

**Human-in-the-loop and gated autonomy.** Rather than treating approval as a logging feature, Aidon implements approval as a blocking gate with a timeout and a policy, used for live actions, plugin adoption, and image generation. The claim is that autonomy is bounded by consent, not by confidence thresholds.

**Self-extending tool ecosystems.** Aidon's plugin system requires a manifest, sandbox pre-test, static scanning for blocking patterns and secrets, human approval bound to an approved tree hash, and a candidate → validated → trusted skill lifecycle in which only trusted skills are injected into plan prompts. Capability acquisition is itself governed (an acquisition governor and a per-day learn cap), which distinguishes it from unconstrained tool self-modification.

**Isolation and execution backends.** The sandbox seam exposes multiple interchangeable backends with resource limits, plus an isolation probe (`isolated()`, `require_isolation`), which is closer to an execution-policy abstraction than to a single hard-coded runner.

## 3. Method and Architecture

The following description follows the pipeline in execution order. Component names refer to modules visible in the pinned source tree and signature dump.

### 3.1 Configuration and startup

`src/system/main.py` is the command-line entry point. It builds an argument parser (`cli_parser.build_parser`), loads configuration from the environment and `.env` (`Config.load`, `load_dotenv`, `default_home`, `ensure_home`, plus paths for the workdir and the capability library, and a `_tool_posture` setting), and either starts the WebUI (`cli_webui.run_webui`) or runs a goal through `agentic.loop.GoalRunner`. `launch.sh` provides `--cli` for a conversational command line and `goal "..."` for a one-shot run; the documented WebUI listens on `127.0.0.1:8765`.

`src/system/runtime.py` centralizes construction shared by CLI and service startup: `_run_workspace` and `_run_sandbox` select execution backends, `_make_memory` and `_LazyMemory` construct memory lazily, `_make_governor` builds the resource governor, `_make_web_researcher` and `make_deep_researcher` build researchers, `_network_available` probes reachability, and `_cli_gate` / `_scheduled_gate` construct approval gates. The README states there is no central Aidon-hosted service: the app, WebUI, memory, and model configuration run on the user's own machine, with Modal, Fish Audio, Gmail, and Slack receiving only the data their features require.

Model plumbing is isolated behind `system/model_client.py`, which defines one `ModelClient` interface with `chat`, `chat_stream`, and `chat_response`. Implementations include `HttpModelClient` (HTTP endpoint with tool-call parsing for both native and OpenAI-style payloads, token estimation, and image-bearing messages), `NativeModelClient` (a local native chat API, with `think` and `num_ctx`), `MetaModelAPIClient`, a connection-pooling `_KeepAlive`, and `FakeClient` as a deterministic stand-in. Per the README, Muse Spark Open (Baseten) is the agentic reasoning engine; Llama 3.2 served locally through Ollama handles lightweight conversational turns; Muse Image 1.0 provides image generation and editing as a tool; Muse Voice Transcribe provides speech-to-text; Fish Audio provides text-to-speech; SAM provides segmentation for video editing; EmbeddingGemma 2 provides embeddings; and Clef 9B, served on Modal, handles compact routing and ranking decisions such as intent routing and workflow selection (model identifiers are configurable).

### 3.2 Intake and mode selection

A goal arrives in plain language, either directly, attached as a spec sheet, or through conversation. `mode_stops.py` and `intake.py` / `intake_schema.py` in the interface and agentic groups correspond to the mode selection described in the README: Plan mode is the default; Ask mode runs a guided interview; an attached spec sheet can supply requirements; Execute mode runs straight through. Surfacing is handled across WebUI (`webui.py` plus the page, HTTP, runs, settings, workflows, messaging, and auth modules), a command-line REPL, WhatsApp, and Slack (`slack_inbound`, `slack_inbox`, `slack_polling`), with a v1 HTTP API and an MCP server/client pair for programmatic access.

### 3.3 Interview to a verified specification

In Ask mode, `agentic/interview.py` runs `InterviewRunner` over a `ModelClient`. Its interface includes `ensure_template` (a spec sheet template with `PLACEHOLDERS`), `start_from_message`, `load_attached_spec`, `_prefill` from a previous specification, `_record_exchange` into conversation state, `_save_spec`, and a `_goals_related` check that compares a new goal against a previous one. The requirement side is code, not prose: `agentic/spec.py` defines `Spec` with `to_dict`, `from_dict`, and `verify`, plus `spec_sheet`, `spec_sheet_md`, `parse_spec_sheet`, and `_parse_budget`. A specification is therefore validated by `Spec.verify` before it can feed planning, which is the mechanism behind the README's claim of an interview that produces a *verified* spec. `capability_interview`, `capability_triage`, and `chat_brief` in `src/agentic/` support gathering and triaging capability requirements during intake.

### 3.4 Memory, recall, and routing

`memory/memory.py` implements `Memory` over `memory/stores.py` adapters: `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore`, with `make_store` performing backend selection. The README states that automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite, and that `AIDON_MEMORY_BACKEND` forces a backend. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used otherwise, and `stores.py` carries `keyword_sparse_vector` and `sparse_weights` alongside `_cosine`, `_rrf`, `retention_rank`, and `_hybrid_search`.

Recording is role- and store-aware: `record_stm`, `record_episodic`, `record`, `record_image`, and `remember`. Retrieval is `recall`, `recall_both`, and `forget_search`; retention is `prune`, `forget`, `promote_to_ltm`, and `_mark_promoted`, with `memory/retention.py` supplying `decay_score`, `is_grace_protected`, and `should_prune`. Conversation state is exposed through `conversation_history`, `conversation_context`, and `record_summary`. Redaction (`memory/redaction.py`), an entity graph, a knowledge base, experience records, extraction, recall budgets, and library/document stores round out the memory group.

Routing decisions — intent routing, workflow selection, and other compact ranking — are attributed to Clef 9B, with `router.py`, `semantic_router.py`, `clef_client.py`, `clef_router.py`, `clef_dag.py`, `clef_validate.py`, and `clef_recovery.py` in `src/agentic/`. `use_semantic_router_skip` is a `GoalRunner` parameter, indicating that semantic routing can be bypassed.

### 3.5 Research and evidence gathering

`agentic/research.py` defines `Source`, `ResearchReport`, and `Researcher` with `fetch(url)` and `research(question, urls, claims)`, constructed from a timeout, an allowlist, grants, parallel tools, a local-network toggle, and a cache, with a `_NoRedirect` handler. `research_allow.py`, `research_cache.py`, `research_agents.py`, and `deep_research.py` implement allowlisting, caching, multi-agent research, and deep research. Web search is delegated to Tavily or SearXNG; YouTube search, metadata, and transcripts live in `src/social/`. The README states the evidentiary rule explicitly: facts are accepted only if a source excerpt contains them.

### 3.6 Planning as a DAG

`agentic/planning.py` implements `PlanningMixin`: `_plan(goal, failure_context, spec, research_context, skill_full, triage_note)` composes the planning prompt from the specification, retrieved research context, prior failure lessons, trusted skill text, and a triage note, with `MAX_REPLANS` bounding replanning and `_SKILL_FULL_CHARS` limiting injected skill text. `_research_and_replan(plan, goal, spec)` replans after research; `_memory_context` and `_memory_query_variants` supply recalled context.

Plan objects are typed in `run_types.py` (`Plan`, `Step`, `RunReport`, `SIDE_EFFECT_TOOL_WORDS`, `MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`, plus `plan_is_reversible` and resolvers for critic and model-verifier modes). `dag.py` then represents the plan structurally: `DAGNode` with serialization, `DAG` with `add`, `remove`, `modify`, `reorder`, `validate`, `validate_strict`, `topological_order`, `compute_levels`, `to_plan_steps`, and `relativize_paths`, plus `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags`. Where several recalled workflows are candidates, `_composed_plan(experiences, goal)` and `_propose_join_step(goal, dags)` select or join them. `plan_execution.py` and `plan_run.py` coordinate execution; `plan_guard`, `image_guard`, and `image_gen`/`modal_images` cover image-editing paths and image generation, which the README describes as approval-gated and credit-aware.

### 3.7 Sandbox execution

`capabilities/sandbox.py` defines `Sandbox(workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)` with `isolated()`, `run(command, env, input_text)`, `_apply_resource_limits`, `_bwrap_argv`, and `_interpreter_exposes`, returning `SandboxResult` with an `ok` predicate. The README lists Modal Sandbox, Docker, subprocess, and a VM over SSH; Bubblewrap is described as the default local isolation, with a stronger Tier-2 backend listed as a post-hackathon spike.

`capabilities/tools.py` states that sandbox tools are the only tools the loop executes directly, via `ToolRegistry(workdir, sandbox, versioned_writes, network_available)` with `call`, `names`, `_confined`, and `_calc`. `tool_dispatch.py` dispatches tool calls and normalizes shell arguments; `execution.py` provides execution primitives; `repair.py` implements repair; `file_versions.py` supports versioned writes.

Graph execution is handled by `dag_executor.py`: `DAGExecutor(dag, run_node, state, run_id)` with `_dag_fingerprint`, `_checkpoint_key`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`, `partial_results`, `execute`, `execute_parallel(max_workers)`, `resume`, and `_is_transient`. Checkpointed execution therefore permits both parallelism across independent nodes and crash-resume.

### 3.8 Verification by code

`agentic/verify.py` states the principle as "evidence, not assertion." `verify_plan(workdir, deliverables, criteria)` checks acceptance criteria against the filesystem through `read_deliverable` (with `resolve_in_workdir`, `_relative_name`), `_extract_pdf_text` over PDF literal strings, `_extract_office_text`, and `_extract_binary_text` using `zipfile` and `zlib`. Specialized criterion builders include `budget_currency_criteria` (with `_ledger_total`, `_currency_cents`, `currency_list`), `requested_exact_content_criteria`, and `requested_shopping_item_criteria`. The README adds that an optional model second opinion exists and is off by default; `verifier_model.py`, `critic.py`, and `validator.py` supply that layer. Repair is bounded: only failed steps are repaired, at most three attempts (`MAX_ATTEMPTS`), with `MAX_PLAN_REPAIRS` bounding plan-level repair.

### 3.9 Human approval

`interface/approval.py` defines `Decision` and `ApprovalGate(decide, timeout_seconds, policy)` whose `ask(kind, title, body)` blocks (the module imports `threading`). One decision card is presented before any live action, and the gate fails closed on timeout. `preapproval.py` and `preapproval_gate.py` cover pre-approval paths, `mode_stops.py` covers mode-boundary stopping, and `run_control.py` covers run control. The README states that approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack, with `reply_delivery`, `result_delivery`, and `messaging` handling outbound responses.

### 3.10 Live execution and finalization

Only approved work runs live, then is verified, and failure triggers rollback (`run_types.plan_is_reversible` and the live/live-tool modules in `capabilities/`). Social publishing is one-way and limited to Threads and Instagram per the README (`src/social/social.py`). `run_finalization.py`, `delivery_summary.py`, `artifact_inventory.py`, `report.py`, and `metrics.py` assemble the closing summary. `trace.py` and `elapsed.py` maintain the run trace and elapsed-time reporting, and `format_run_stats` renders run statistics at the CLI.

### 3.11 Learning, skills, and workflow reuse

`governor.py` implements a file-based, fail-closed `Governor(home, max_calls, max_tokens, max_learns)` with per-conversation `check` and `record`, enforcing the README's token and call discipline.

`capabilities/plugins.py` implements adoption: `preflight_plugin` produces a `Preflight(ok, plugin, findings, gate_findings, approved_hash, body, message)`; `ask_plugin_approval` asks the gate; `commit_plugin` commits under a registry lock (`_toolbox_lock`); and `PluginRegistry` exposes `load_all`, `tool_names`, `tool_owner`, `skill_texts`, `_trusted_skill_stems`, `context_for`, `call`, and `adopt`. Scanning lives in `plugin_scan.py` with `BLOCKING_TYPES`, `SECRET_RE`, `NAME_RE`, `MAX_PLUGIN_BYTES`, `scan_plugin`, `plugin_tree_hash`, `adoption_gate`, and `_existing_approved_plugin`, so adoption is bound to a specific plugin tree hash. Skills follow `skill_lifecycle.py`'s `LifecycleStore` (`state`, `record_success`, `record_failure`, `record_learn`, `governor_check` against a per-day learn cap) and appear to prompts only when trusted; `skill_import.py`, `skill_library.py`, and `skill_test_backend.py` cover import, storage, and sandbox testing.

Workflow reuse is handled by `dag_store.py` (`DagStore` with `list`, `get`, `save`, `learn`, `delete`, backed by files and supporting a WebUI DAG editor) and by `adapt.py`: `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, and `adapt_experience`, using `goal_shape_for`, `dag_similarity_threshold`, and word-level mapping between old and new goals. `dag_from_experience` and `adapt_dag` connect a saved workflow to a new goal, and `_assumption_holds(assumption, old_goal, new_goal)` tests whether a node's assumption survives the change of goal. `learn_cycle.py` runs an idle consolidation pass over the skill library (`_consolidate`, `_signature`, `_keywords`, with automatic retirement and a per-day cap).

## 4. Evaluation

The snapshot supports a structural evaluation only. There is a benchmark harness (`agentic/benchmark.py`), an evaluation module (`agentic/eval.py`), metric modules (`metrics.py`, `autonomy_metrics.py`, `counting.py`), and a tracing module (`trace.py`), but the pinned snapshot contains no bodies and no results, so **no benchmark numbers, accuracy figures, latency figures, or throughput claims are reported here.** Where a measurement is not present in the snapshot, this paper says so rather than estimating one.

What the snapshot does establish is the following:

- **Entry points.** A goal can be submitted through a CLI (`main.py`, `launch.sh goal`, `--cli` REPL), a local WebUI (`127.0.0.1:8765`), WhatsApp, or Slack, and programmatically through a v1 API and an MCP server.
- **Isolation.** Execution is confined to a workdir with configurable memory, process count, file size, and CPU-second limits, network access as a flag, an isolation assertion (`require_isolation`, `isolated()`), and selectable backends including Bubblewrap, Docker, Modal, subprocess, and SSH.
- **Bounded repair.** Failure is repaired stepwise with a maximum of three attempts and bounded plan repairs; only failing steps are re-run.
- **Code-based verification.** Acceptance criteria are checked against artifacts actually in the workdir, including PDF text extraction, Office document text, ledger totals, currency arithmetic, and exact-content requirements.
- **Fail-closed approval.** The approval gate blocks on a human decision and denies on timeout, for live actions and for plugin adoption.
- **Deterministic testability.** `FakeClient` provides a fixed reply, and `model_client` parses both native and OpenAI-style tool-call payloads, which together support reproducible local testing of the loop.
- **Backend flexibility in memory.** Four store adapters plus selectable dense/sparse retrieval make the memory layer testable without a vector service.

Qualitatively, the README demonstrates four capabilities — interview-based intake, self-created tools and skills, approval-gated live actions, and DAG workflows with recall and adaptation — and links an intro deck at `demo/assets/index.html`. The linked three-minute demo video is marked "coming soon" with a template placeholder still in the README, so no demo runtime evidence is available from the snapshot either.

## 5. Limitations

- **Incomplete implementation.** The README states Aidon was built during a ten-day hackathon and that not all planned agentic capabilities are implemented; `docs/ROADMAP.md` separates built, not built, and post-hackathon items.
- **3D asset generation.** Cube, sphere, and cylinder primitives exist, but a request for an arbitrary crate, chair, or sword produces no usable mesh yet.
- **No dedicated live toolset.** Individual live tools exist (YouTube, webcam), but a dedicated live toolset as a subsystem, distinct from sandbox tools, does not.
- **Sandbox backend.** Bubblewrap remains the default; the stronger Tier-2 backend behind the isolation seam is described as a spike pending probes.
- **Plan validation is not deterministic across files.** A canonical plan format plus a cross-file validator that forces plan, ledger, and deliverables to agree by code before approval is listed as future work. Verification is therefore strongest where specialized criteria builders apply (ledger totals, currency, exact content, shopping lists) and otherwise rests on generic criterion checking.
- **Default-off model verifier.** The optional model second opinion on verification is off by default, so in the default configuration verification is code-only.
- **Evidence-bound recall.** Because facts are accepted only when a source excerpt contains them, and web research depends on an allowlist and on configured search providers (Tavily or SearXNG), recall can be narrower than the model's parametric knowledge would allow.
- **Configuration burden.** Optional features — Modal, Ollama, Fish Audio, Gmail, Slack, YouTube Data API, Playwright MCP, Qdrant, sparse retrieval — each require their own credentials or local setup, and network paths depend on `_network_available` and per-run flags.
- **Governed learning rate.** Learning is throttled by the file-based governor and the per-day learn cap, so capability growth is deliberately slow.
- **Unverified biological layer.** The fruit-fly-connectome-inspired simulation layer with reinforcement signals and the longer-term question of machine sentience are stated as direction, not implemented capability.
- **Snapshot-limited claims.** This paper is written from signatures without bodies. Docstrings and file names indicate intent; only line-level inspection can confirm behavior.

## 6. Conclusion

Aidon is a compact study in constrained autonomy. Its architecture couples a natural-language intake path with a code-verified specification, an evidence-bound research and recall stage, a DAG representation of plans whose nodes carry dependencies, deliverables, and acceptance criteria, sandboxed execution with bounded stepwise repair and checkpointed resume, code-based verification of artifacts in the workdir, a fail-closed human approval gate before live actions, and a persistence layer that generalizes successful workflows and adopts new tools only after sandbox testing, static scanning, and human approval. The snapshot's evidence is structural rather than quantitative: it shows that the pipeline exists as code and that its safety properties are enforced by construction (gates that block, limits that cap, criteria that read files), while the README is explicit that much remains unimplemented. The honest summary is that Aidon demonstrates a design in which autonomy is budgeted, verified, and consented to, and that its performance remains to be measured.

## References

1. OppaAI, **Aidon** repository, commit `5ecbbdec` (pinned snapshot dated 2026-11-04). Apache-2.0. Source tree `src/system`, `src/agentic`, `src/memory`, `src/interface`, `src/capabilities`, `src/social`, plus `docker/` and `compose.yaml`. Cited for all structural claims above.
2. Aidon, `README.md` (same commit). Cited for the four hackathon capabilities, the seven-step goal pipeline, the model and service stack (Muse Spark Open, Muse Image 1.0, Muse Voice Transcribe, SAM, Llama 3.2 via Ollama, Clef 9B, EmbeddingGemma 2, Fish Audio; Baseten, Modal, Docker, Bubblewrap, SSH), the memory backend selection order, and the post-hackathon future items.
3. Aidon, `docs/FEATURES.md` — the four capabilities and workflow diagrams (referenced by the README; contents not included in the snapshot).
4. Aidon, `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries (referenced by the README; contents not included in the snapshot).
5. Aidon, `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP (referenced by the README; contents not included in the snapshot).
6. Aidon, `docs/SECURITY.md` — trust boundaries and safe operation (referenced by the README; contents not included in the snapshot).
7. Aidon, `docs/CONFIGURATION.md`, `docs/INSTALLATION.md`, and `docs/ROADMAP.md` — configuration and `.env`, prerequisites and launch, and the built / not-built / post-hackathon split (referenced by the README; contents not included in the snapshot).
8. Aidon, pinned source signature dump, `src/system/*` (`main.py`, `config.py`, `runtime.py`, `model_client.py`) — cited for startup, configuration, runtime construction, and the model-client interface.
9. Aidon, pinned source signature dump, `src/agentic/*` (`loop.py`, `interview.py`, `spec.py`, `research.py`, `planning.py`, `dag.py`, `adapt.py`, `dag_executor.py`, `plan_run.py`, `verify.py`, `dag_store.py`, `learn_cycle.py`, `governor.py`) — cited for the goal-execution pipeline described in Section 3.
10. Aidon, pinned source signature dump, `src/memory/*` (`memory.py`, `stores.py`) — cited for the memory tiers, store adapters, hybrid ranking, and retention.
11. Aidon, pinned source signature dump, `src/capabilities/*` (`sandbox.py`, `tools.py`, `plugins.py`, `skill_lifecycle.py`) and `src/interface/approval.py` — cited for isolation, the tool registry, plugin adoption and scanning, the skill lifecycle, and the blocking approval gate.
12. Aidon, `demo/assets/index.html` — the standalone intro deck linked from the README; the associated demo video link is listed as "coming soon" in the snapshot.
13. OppaAI, Aidon on DeepWiki (`deepwiki.com/OppaAI/Aidon`) — documentation assistant linked from the README; not used as evidence in this paper.