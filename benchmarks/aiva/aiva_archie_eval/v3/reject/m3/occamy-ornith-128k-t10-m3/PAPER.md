# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution from Natural Language

## Abstract

Aidon is an autonomous AI agent that executes user goals expressed in plain natural language, with safety and verifiability as first-class design constraints. Developed during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026), Aidon bridges the gap between user intent and multi-step AI completion by planning workflows, acquiring capabilities on demand, validating work in isolated sandboxes, and gating all consequential actions behind human approval. The agent accepts goals via chat, WhatsApp, Slack, or the command line, and optionally conducts a guided interview (Ask mode) to produce a verified goal specification before planning. Its execution pipeline proceeds in order: mode selection, research and memory recall, DAG-based planning with dependencies, deliverables, and acceptance criteria, sandboxed execution with code-based verification, human approval, live execution with rollback, and finally learning — persisting successful workflows and newly adopted tools/skills for reuse. Aidon grows its own capabilities through an adoption-gated plugin system: plugins are sandbox-tested, scanned for unsafe patterns, reviewed by the human operator, and adopted only on approval, following a candidate → validated → trusted skill lifecycle. Model selection is modular via a unified model client supporting Meta's Muse and Llama families, decision routing via Clef 9B, and dense/sparse retrieval via EmbeddingGemma 2 backed by SQLite, FAISS, or Qdrant. The entire system is self-hosted, keeping local model, memory, and sandbox data on the operator's machine.

## 1. Introduction

Many people wish to use AI to accomplish complex, multi-step tasks but lack the expertise to write effective prompts or guide an language model through the required intermediate steps. Aidon addresses this problem by letting the agent itself figure out the workflow needed to complete a user's goal, while using as little time and tokens as possible. A user supplies a single goal in natural language — no structured prompt engineering required — and Aidon plans, builds the capabilities it needs, and validates its own work.

Aidon's contributions are:

- **Natural-language and interview-driven specification.** Goald input works in chat, WhatsApp, Slack, or CLI. In Ask mode, an interview runner asks clarifying questions and produces a verified specification sheet; the same conversation works with bare chat.
- **A DAG-based planning representation.** Plans are directed acyclic graphs of steps with explicit dependencies, deliverables, and acceptance criteria rather than unordered task lists, so the agent knows what depends on what and what "done" means per step.
- **Isolated, verifiable execution.** Plans run in sandboxes (Modal Sandbox, Docker, Bubblewrap, subprocess, or an SSH-targeted VM); correctness is checked by code against deliverables, failed steps are repaired with bounded attempts, and nothing unproven proceeds to live action.
- **Human-in-the-loop decision approval.** Every consequential action passes through a single decision card that fails closed on timeout, with rollback on failure.
- **Self-growing capability via adoption-gated plugins and skills.** The agent drafts, sandbox-tests, and scans tools and skills, adopting them only on human approval; skills follow a candidate → validated → trusted lifecycle, with only trusted skills entering plan prompts.
- **Workflow learning across runs.** Successful workflows are persisted as DAGs and can be recalled and adapted to similar future goals, reducing repeated planning over time.

The implementation is experimental and the result of a 10-day hackathon; not all planned agentic capabilities are yet implemented.

## 2. Related Work

Aidon sits in the general area of autonomous AI agents that pursue complex goals using large language models. Related prior approaches typically combine (a) a planning layer that decomposes a goal into sub-steps, (b) tool use or code execution to act in the world, and (c) memory to reuse past experience. Common safety themes in the broader literature include human-in-the-loop approval gates and execution sandboxing. Aidon combines all of these elements in a self-hosted Python package with a chosen calling chain from natural-language request through interview, planning, sandbox execution, approval, live execution, and learning. As with many hackathon-scale prototypes, the current implementation covers a defined subset of these capabilities end to end, a point discussed further in the limitations section.

## 3. Method / Architecture

Aidon's architecture is organized into five source groups under `src/`: `system/` (entry point, configuration, model client, runtime construction), `memory/` (storage, embeddings, entity graph, experience, redaction), `agentic/` (goal loop, DAG planning and adaptation, interview, validation, research, governance), `interface/` (WebUI, messaging surfaces, approval, MCP, v1 API, scheduler), and `capabilities/` (sandbox execution, tools and plugins, search, voice, image, video, and integrations). The flow-critical subsystems and their calling chain are described below in execution order, from the user's goal to completion.

### 3.1 Mode Selection and Entry

The entry point (`system/main.py`) exposes three launch paths: a WebUI, a conversational CLI, and a single-shot `goal` command. On startup, `runtime.py` constructs the configuration, memory, governor, sandbox, web researcher, and approval gate, applying a mode-specific startup sequence. The agent then selects one of three operating modes:

- **Plan mode (default)** — the agent proceeds directly to research and planning.
- **Ask mode** — an interview is conducted first, producing a verified spec sheet before planning.
- **Execute mode** — the goal runs straight through with the provided specification.

An attached spec sheet can also supply requirements without an interview. The same conversation surface (chat, WhatsApp, Slack, CLI) is used throughout.

### 3.2 Interview and Verified Specification (Ask Mode)

In `agentic/interview.py`, `InterviewRunner` drives a guided interview in chat rather than in approval cards, asking up to a bounded number of clarifying questions and recording the exchange. The goal model lives in `agentic/spec.py`: the `Spec` class provides `to_dict`/`from_dict`, a `verify()` method, and Markdown/Oberwit-sheet rendering via `spec_sheet`/`spec_sheet_md`. Parsing of an attached spec sheet is performed by `parse_spec_sheet`. The interview runner can optionally load an attached spec sheet and cross-check it, and it replays previous turns when needed.

### 3.3 Research and Hybrid Recall

Before planning, Aidon gathers evidence. `agentic/research.py` contains `Researcher`, which performs web research with source attribution (`Source`, `ResearchReport`) — returning facts with cited excerpts rather than model assertions — and supports parallel tool calls and a configurable allowlist. `deep_research.py` and `research_agents.py` extend this with multi-source research workflows. Recall draws from `memory/memory.py`, which unifies hybrid ranking (`retention_rank`) over dense and sparse (keyword/SPLADE) vectors, and `memory/stores.py`, providing `SQLiteFaissStore` (preferred) with `QdrantStore` and plain `SQLiteStore` as fallbacks. Episode and knowledge recalls are combined via `recall_both`; `entity_graph.py` supplies relational context. `research_allow.py` and `research_cache.py` gate and cache research calls.

### 3.4 DAG-Based Planning

Planning is coordinated by `agentic/planning.py` (`PlanningMixin`), whose `_plan` method assembles steps, deliverables, and criteria into a `Plan`, and `_research_and_replan` replans when evidence warrants. The plan is realized as a DAG in `agentic/dag.py`: `DAGNode` carries dependencies, deliverables, and criteria; `DAG` supports `add`, `remove`, `modify`, `reorder`, topological ordering (`topological_order`), `to_plan_steps`, and strict validation. The DAG is adaptive: `agentic/adapt.py` generalizes a saved workflow's nodes and instantiates a template for a new goal using a goal-shape (`_word_map`, `_replace_in_args`), so workflows are adapted rather than replayed blindly. This is distinct from generic tool-list adaptation because the restructuring unit is a *task node*, not a tool.

### 3.5 Sandbox Execution with Code Verification

The `capabilities/sandbox.py` `Sandbox` class runs commands in an isolated working directory with resource limits (memory, CPU seconds, file size, process count) and optional network denial, choice of isolation backend (Bubblewrap default), and reporting via `SandboxResult` with an `ok()` predicate. `capabilities/tools.py` defines `Tool`/`ToolRegistry`, and critically includes a note that sandbox tools are the only tools the planning loop executes directly, mediating all other capability calls. `agentic/dag_executor.py` (`DAGExecutor`) executes the DAG with `execute`/`execute_parallel`, crash-resume checkpoints keyed per node (`_checkpoint_key`/`_set_checkpoint`), and partial-result recovery.

Verification is code-based (`agentic/verify.py`): `verify_plan` checks deliverables against criteria such as `budget_currency_criteria`, `requested_exact_content_criteria`, and `requested_shopping_item_criteria`, using extractors for PDF/office/binary content (`_extract_pdf_text`, `_extract_office_text`). `verify.py` and `_verifier_model.py` define when a model second opinion is used (off by default). Repair is limited to failed steps only, with a bounded number of attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS`). `agentic/plan_run.py` (`PlanRunMixin._execute_plan`) coordinates plan-wide validation, repair, and execution; `governor.py` records per-conversation caps on calls, tokens, and learns, failing closed when reached.

### 3.6 Human Approval Gate

`interface/approval.py` defines the `ApprovalGate`, which issues a single `Decision` card (`ask`) before any live action, with a timeout policy that fails closed. `interface/preapproval.py` and `preapproval_gate.py` extend pre-approval handling. Decisions can be delivered and received across surfaces, including WhatsApp/Slack replies of `approve` or `reject`.

### 3.7 Live Execution and Rollback

Once approved, `capabilities/execution.py` drives live action separated from sandbox action by an isolation boundary; `plan_execution.py` and `plan_guard.py` guard live plan execution. On failure, live steps roll back. `capability_triage.py` routes the goal to the appropriate capability subset, and `chain.py` links capability calls.

### 3.8 Learning Across Runs

Successful workflows persist via `agentic/dag_store.py` (`DagStore`), a file-based DAG library supporting `save`/`learn`/`list_dags`/`get`, with similarity-based recall (`dag_similarity_threshold`). `agentic/learn_cycle.py` runs an idle self-improvement cycle over the skill library (`_consolidate`, `run_learn_cycle`). Skills are governed by `capabilities/skill_lifecycle.py` (`LifecycleStore`: candidate → validated → trusted, `governor_check` per day) and `capabilities/skill_library.py`.

### 3.9 Plugin and Skill Acquisition

`capabilities/plugins.py` defines the plugin adoption gate: `scan_plugin` detects blocking patterns (`BLOCKING_TYPES`, `SECRET_RE`, `NAME_RE`), `adoption_gate`/`preflight_plugin` run sandbox preflight, `commit_plugin` adopts only on human approval, and `PluginRegistry.call` dispatches to adopted plugins. `mcp_acquisition.py` and `mcp_discovery.py` handle MCP tool discovery and acquisition; `acquisition_governor.py` governs acquisition volume. Tool and skill discovery is indexed by `capabilities/tool_catalog.py`/`tool_discovery.py`.

### 3.10 Model Client and Decision Routing

`system/model_client.py` provides a unified `ModelClient` interface with `MetaModelAPIClient`, `NativeModelClient`, `HttpModelClient`, and a `FakeClient` for testing; `chat_response` supports tool calling and image messages. `system/model_router.py` routes phases to model tiers (`_resolve_count`, `_resolve_critic_mode`), letting lightweight phases use a fast tier. `agentic/clef_client.py`, `_clef_router.py`, and `_clef_validate.py` handle compact routing/ranking via Clef 9B. Voice input/output is handled by `capabilities/voice.py` (Muse Voice Transcribe for speech-to-text, Fish Audio for TTS) and `capabilities/image_gen.py` (Muse Image 1.0, approval-gated and credit-aware).

### 3.11 Surfaces and Orchestration

`interface/webui.py` and the `webui_*.py` files render the WebUI; `interface/messaging.py`, `whatsapp.py`, `slack_inbound.py`/`slack_inbox.py`/`slack_polling.py` handle messaging surfaces. `interface/triggers.py` and `scheduler_loop.py`/`practice_schedule.py` provide event and schedule triggers. The v1 API (`v1.py`) and MCP server (`mcp_server.py`)/client expose programmatic access.

## 4. Evaluation

The evaluation below is grounded solely in the provided snapshot. The snapshot does not contain benchmark suites, accuracy numbers, throughput figures, or latency measurements, and therefore no quantitative performance claims are made here.

**What the snapshot demonstrates.** The pinned codebase implements an end-to-end flow for all seven pipeline stages described in the introduction: (1) mode selection across WebUI, CLI, WhatsApp, and Slack; (2) an interview-to-spec path in Ask mode with a verified `Spec` and Markdown sheet; (3) research with source attribution (`Researcher`/`Source`/`ResearchReport`) plus hybrid memory recall (`SQLiteFaissStore`/`QdrantStore` over EmbeddingGemma 2 vectors) and `deep_research.py`; (4) DAG planning with dependencies and deliverables (`DAG`/`DAGNode`) and adaptation of past workflows (`adapt_dag`, `instantiate_template`); (5) sandboxed execution with per-node checkpoints (`DAGExecutor`), code-based verification of deliverables (`verify_plan` across PDF/office/content criteria), bounded repair of failed steps only, and a fail-closed governor (`Governor`); (6) a human approval gate (`ApprovalGate`) that fails closed on timeout, with decisions reachable in chat, WhatsApp, and Slack; and (7) learning — DAG persistence and recall (`DagStore`), idle self-improvement over the skill library (`run_learn_cycle`), and adoption-gated plugin/skill growth (`commit_plugin`, `LifecycleStore`).

**Safety-relevant design properties observable in the snapshot.** Model second opinion for verification is opt-out (off by default). The approval card fails closed on timeout. Plugin adoption is gated behind a blocking-pattern scan, sandbox preflight, and human approval. Only trusted skills enter prompt plans. Live action is separated from sandbox action by an isolation seam with Bubblewrap as the default backend. None of these are performance measurements; they are structural properties verifiable from the code signatures.

**Intended, not yet validated, capabilities.** The README also describes post-hackathon items (procedural 3D game-asset generation, a dedicated live toolset, a Tier-2 sandbox backend, deterministic plan validation) as ideas not yet in the repository; the current snapshot reflects the first three as work-in-progress rather than completed capabilities.

## 5. Limitations

The limitations below are drawn directly from the snapshot.

- **Experimental, hackathon-scale scope.** Aidon was built in 10 days and is explicitly under active development; not all planned agentic capabilities are implemented yet.
- **No measured performance.** The snapshot contains no benchmark results, accuracy numbers, speed measurements, or cost figures. Any capability claim in this paper is qualitative and structural, not quantitative.
- **Planned capabilities not yet present.** Post-hackathon roadmap items — procedural 3D game-asset generation (only primitive cubes/spheres/cylinders exist; no usable mesh for arbitrary requests), a dedicated live toolset subsystem distinct from sandbox tools, a Tier-2 sandbox backend behind the isolation seam, and deterministic cross-file plan validation — are not yet in the repository.
- **Approval gating scope.** The approval card gates live action, but the precise set of actions classed as "live" vs. "sandbox" and the coverage of that gate across every tool class depend on configuration and ongoing development rather than being uniformly enforced at this snapshot.
- **Model dependency.** The agent's reasoning engine depends on external model APIs (e.g., Muse Spark Open via Baseten), meaning full autonomy from those services is not guaranteed.

## 6. Conclusion

Aidon is an experimental, self-hosted autonomous agent that executes user goals given in plain natural language through a verifiable pipeline: interview or direct spec, research with source attribution, DAG-based planning, sandboxed and code-verified execution, fail-closed human approval, live action with rollback, and workflow learning. Its distinguishing properties are the task-level DAG adaptation across runs, the adoption-gated plugin and skill lifecycle, and a unified model client that keeps operator data local while routing reasoning, routing, vision, and voice through configurable providers. Built during a 10-day hackathon, it demonstrates a complete end-to-end flow with safety as a structural constraint rather than an add-on, and it lays the groundwork for the post-hackathon capabilities still under development.

## 7. References

- Aidon repository (`OppaAI/Aidon`), commit 5ecbbdec, 2026-11-04. The pinned snapshot of the README, source tree, and flow-critical file signatures used throughout this paper.
- Aidon README — project description, model inventory, quickstart, and hackathon scope.
- `src/system/main.py` — entry point wiring `GoalRunner`, `Sandbox`, `Config`, and the CLI/WebUI launch paths.
- `src/agentic/loop.py` (`GoalRunner`) and `src/agentic/run_types.py` (`Plan`, `Step`, `RunReport`, attempt/replan caps).
- `src/agentic/planning.py` (`PlanningMixin._plan`) and `src/agentic/dag.py` (`DAG`, `DAGNode`) — DAG plan construction and manipulation.
- `src/agentic/adapt.py` (`adapt_dag`, `instantiate_template`, `adapt_tools_skills`) — workflow adaptation to new goals.
- `src/agentic/dag_executor.py` (`DAGExecutor`) — checkpoint-based DAG execution with resume.
- `src/agentic/verify.py` (`verify_plan`) and `src/agentic/plan_run.py` (`PlanRunMixin._execute_plan`) — code-based verification and execution coordination.
- `src/interface/approval.py` (`ApprovalGate`, `Decision`) — fail-closed human decision gate.
- `src/capabilities/sandbox.py` (`Sandbox`) and `src/capabilities/tools.py` (`ToolRegistry`) — isolated execution and sandbox tool mediation.
- `src/capabilities/plugins.py` (`PluginRegistry`, `commit_plugin`, `scan_plugin`, `adoption_gate`) — adoption-gated plugin growth.
- `src/capabilities/skill_lifecycle.py` (`LifecycleStore`) — candidate → validated → trusted skill lifecycle.
- `src/agentic/learn_cycle.py` (`run_learn_cycle`) and `src/agentic/dag_store.py` (`DagStore`) — idle self-improvement and DAG persistence/recall.
- `src/system/model_client.py` (`ModelClient`, `MetaModelAPIClient`, `HttpModelClient`, `NativeModelClient`) — unified model interface.
- `src/agentic/interview.py` (`InterviewRunner`) and `src/agentic/spec.py` (`Spec`) — interview-driven verified specification.
- `src/memory/memory.py` and `src/memory/stores.py` (`SQLiteFaissStore`, `QdrantStore`, hybrid ranking) — memory and retrieval framework.