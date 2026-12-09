# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution via Adaptive DAG Workflows

## Abstract

Aidon is an autonomous AI agent that executes user goals expressed in natural language through a verified, sandboxed, and human-governed pipeline. Built from scratch during the Meta Global AI Developer Hackathon (October 26–November 4, 2026), Aidon accepts goals via chat, messaging platforms, or the command line and can optionally interview users to produce a verified specification. It plans workflows as directed acyclic graphs (DAGs) of steps with explicit deliverables and acceptance criteria, executes them in isolated sandboxes, and verifies outcomes by code with an optional model second opinion. Every consequential live action passes through a fail-closed human approval gate, with rollback on failure. Aidon reduces repeated planning overhead by recalling and adapting past DAG workflows and by growing its own tools and skills through a sandbox-tested, security-scanned, human-approved adoption lifecycle. Its stack combines Meta models (Muse Spark Open for agentic reasoning, with optional Muse Image 1.0, Muse Voice Transcribe, and SAM) alongside local and cloud supporting services for routing, embedding, memory, and execution. Aidon is presented as an experimental, from-scratch implementation; the snapshot provides no benchmark numbers, accuracy figures, or speed claims.

## 1. Introduction

Many users wish to leverage AI for complex, multi-step tasks but lack the prompt-engineering or workflow-design skills required to guide an agent reliably. Aidon addresses this gap by shifting the burden of workflow design from the user to the agent: the user supplies a single goal in plain language, and Aidon determines how to accomplish it while minimizing time and token consumption.

The project contributes an integrated goal-execution pipeline that prioritizes verifiability and human consent over raw autonomy. Its main contributions, as observable in the codebase snapshot, are:

1. **Natural-language and interview-driven intake**, with a verified specification output before planning.
2. **DAG-based planning**, where steps carry dependencies, deliverables, and acceptance criteria rather than forming a loose task list.
3. **Sandboxed execution with code-based verification**, repairing only failed steps and capping repair attempts.
4. **A fail-closed human approval gate**, ensuring no consequential live action proceeds without explicit consent.
5. **DAG persistence and adaptation**, allowing successful workflows to be recalled and adapted to similar future goals.
6. **Self-growing capability acquisition**, where tools and skills are drafted, sandbox-tested, security-scanned, and human-approved before adoption.

Aidon is experimental and under active development. The entire repository was written during a 10-day hackathon, and the snapshot reflects a working but incomplete agentic system.

## 2. Related Work

Aidon sits within the broader landscape of autonomous agentic systems that decompose high-level goals into executable steps. General directions in this space include plan-and-execute agents that generate sequential workflows, retrieval-augmented agents that ground their reasoning in external or stored knowledge, and sandboxed agents that isolate execution to protect the host environment. Aidon relates to these trends by combining structured workflow planning, hybrid vector/sparse recall, and isolated sandbox execution in a single pipeline.

What distinguishes Aidon, within the scope of this snapshot, is its explicit verification-before-approval discipline and its fail-closed human-in-the-loop gate. Rather than trusting model output alone, Aidon verifies deliverables by code (with an optional, disabled-by-default model second opinion), restricts live actions to human-approved decision cards, and rolls back on failure. Its capability-acquisition pipeline further treats tool and skill adoption as a governed, sandbox-first, human-approved lifecycle rather than an automatic download-and-run process.

The snapshot does not reference or build upon other specific named agent systems. Aidon is presented as an independent, from-scratch implementation, and no comparisons to other frameworks are made within the repository.

## 3. Method and Architecture

Aidon's architecture follows a single ordered goal-execution pipeline. The following sections trace the flow from the user's goal to completion, drawing on the 24 flow-critical source files in the snapshot.

### 3.1 Goal Intake and Mode Selection

The entry point is `src/system/main.py`, which parses CLI arguments and launches either the WebUI or a conversational CLI. `src/system/config.py` loads runtime configuration from environment variables and a `.env` file into a `Config` object, establishing the Aidon home directory, model endpoints, and backend choices. `src/system/runtime.py` assembles the runtime components: a lazy-initialized memory store (`_LazyMemory`), a `Governor`, a web researcher, a `Sandbox`, and the network availability gate.

`src/agentic/loop.py` defines the `GoalRunner`, which coordinates the entire run. At startup the user selects one of three modes:
- **Plan mode** (default): the agent plans and executes autonomously subject to the approval gate.
- **Ask mode**: a guided interview produces a verified specification before any planning.
- **Execute mode**: runs the goal directly, bypassing the interview.

### 3.2 Interview and Verified Specification

When Ask mode is selected, `src/agentic/interview.py` drives the `InterviewRunner`, which conducts a structured Q&A with the user. The interview result is materialized as a `Spec` object in `src/agentic/spec.py`. The spec can also be supplied directly via an attached spec sheet, parsed by `parse_spec_sheet`. The `Spec.verify()` method enforces structural validity before the pipeline proceeds, ensuring that downstream planning operates on a consistent requirement set rather than an under-specified goal.

### 3.3 Research and Hybrid Recall

Before planning, Aidon grounds its reasoning in evidence. `src/agentic/research.py` provides the `Researcher`, which fetches web and YouTube sources and returns a `ResearchReport` composed of `Source` objects. The design enforces an evidence discipline: facts are accepted only when a source excerpt contains them, rather than relying on model assertion alone.

Contextual recall is handled by `src/memory/memory.py` (`Memory`), which records conversational, episodic, and knowledge points and retrieves them via `recall`/`recall_both`. `src/memory/stores.py` implements the storage adapters: `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore`, selected via the `AIDON_MEMORY_BACKEND` configuration with automatic fallback. Dense vectors are produced by `src/memory/embedder.py` using EmbeddingGemma 2 (loaded locally via Sentence Transformers/PyTorch), while keyword sparse vectors are used when FastEmbed/SPLADE is not enabled. `src/memory/kb.py` and `src/memory/experience.py` support knowledge-base and past-experience recall, including entity-graph and retention/decay logic.

### 3.4 DAG-Based Planning

`src/agentic/planning.py` (`PlanningMixin._plan`) constructs a `Plan` (defined in `src/agentic/run_types.py`) comprising `Step` objects with deliverables and acceptance criteria. `src/agentic/dag.py` represents the plan as a `DAG` of `DAGNode` objects, enforcing dependency structure, topological ordering, and validation (`validate`/`validate_strict`). The DAG can be adapted from past experience via `adapt_dag` and `adapt_experience` in `src/agentic/adapt.py`, which generalize nodes, substitute goals and tools, and compose or combine DAGs. `src/agentic/clef_dag.py` integrates the Clef 9B decision model into DAG construction and validation.

### 3.5 Sandboxed Execution and Code Verification

Execution is coordinated by `src/agentic/plan_run.py` (`PlanExecutionMixin._execute_plan`) and `src/agentic/dag_executor.py` (`DAGExecutor`). The executor runs DAG nodes in topological order, supports parallel workers, and persists crash-resume checkpoints (`_set_checkpoint`/`_get_checkpoint`/`resume`). Isolation is provided by `src/capabilities/sandbox.py` (`Sandbox`), which runs commands in an isolated working directory with resource limits, supporting Modal Sandbox, Docker, Bubblewrap, subprocess, or a VM over SSH.

Direct tool calls within the sandbox are dispatched through `src/capabilities/tools.py` (`ToolRegistry`), which confines execution to the workdir and tracks versioned writes. After execution, `src/agentic/verify.py` verifies deliverables by code: it extracts text from PDFs, office documents, and binary files, and applies criteria such as budget/currency checks, exact-content checks, and shopping-item checks. A model-based second opinion is available via `src/agentic/verifier_model.py` and `src/agentic/clef_validate.py` but is disabled by default. Failed steps are repaired automatically at most three times (`MAX_ATTEMPTS`/`MAX_PLAN_REPAIRS` in `run_types.py`), with `src/capabilities/repair.py` handling the retry logic.

### 3.6 Human Approval Gate

Before any live (non-sandboxed) action, `src/interface/approval.py` presents a `Decision` card through the `ApprovalGate`. The gate is fail-closed on timeout, and approvals can be given by replying `approve` or `reject` on WhatsApp or Slack (`src/interface/messaging.py`, `src/interface/whatsapp.py`, `src/interface/slack_*.py`). This ensures the agent's autonomy never outruns the owner's consent.

### 3.7 Live Execution and Rollback

Approved actions proceed to live execution through `src/capabilities/live.py`, `src/capabilities/execution.py`, and `src/capabilities/remote_hub.py`/`src/capabilities/remote_hub_server.py`. Live runs verify outcomes and roll back on failure, mirroring the sandbox verification discipline. `src/capabilities/computer_use.py`, `src/capabilities/x11_driver.py`, and `src/capabilities/playwright_mcp.py` provide desktop/browser automation capabilities within this layer.

### 3.8 Learning, DAG Persistence, and Capability Acquisition

After a successful run, `src/agentic/dag_store.py` (`DagStore.learn`) persists the DAG to a file-based library (`src/agentic/dag_store.py`, `src/capabilities/registry_db.py`), enabling recall and adaptation for similar future goals. `src/agentic/learn_cycle.py` runs an idle self-improvement cycle that consolidates the skill library (`_consolidate`, `run_learn_cycle`).

Capability growth is governed by `src/capabilities/plugins.py` (`PluginRegistry`, `commit_plugin`, `ask_plugin_approval`), `src/capabilities/plugin_scan.py` (security scanning for blocking patterns and secret leakage), `src/capabilities/plugin_acceptance.py` (adoption gate), and `src/capabilities/skill_lifecycle.py` (`LifecycleStore`), which enforces a candidate → validated → trusted lifecycle. Only trusted skills enter plan prompts. `src/capabilities/acquisition_governor.py`, `src/capabilities/mcp_acquisition.py`, `src/capabilities/mcp_discovery.py`, `src/capabilities/plugin_generation.py`, and `src/capabilities/tool_discovery.py` support the discovery, generation, and registration of new tools and skills. `src/capabilities/tool_catalog.py` and `src/capabilities/capability_*.py` maintain the capability registry.

### 3.9 Governance and Budgeting

`src/agentic/governor.py` (`Governor`) enforces file-based caps on API calls, tokens, and learning events per conversation, failing closed when limits are approached. `src/agentic/budgets.py`, `src/agentic/counting.py`, `src/agentic/trace.py`, and `src/agentic/metrics.py` track usage, trace execution, and record autonomy metrics throughout the run. `src/agentic/context_policy.py`, `src/agentic/plan_guard.py`, and `src/capabilities/security_gate.py`/`src/capabilities/security_probe.py` enforce context and security policies.

## 4. Evaluation

The snapshot provides a structural and capability description of Aidon rather than quantitative performance measurements. The following capabilities are verifiable from the codebase itself; no benchmark numbers, accuracy figures, or speed claims are made, as none are reported in the snapshot.

- **Natural-language and interview-driven goal intake.** The `GoalRunner` mode selection, `InterviewRunner`, and `Spec.verify()` pipeline demonstrate that users can drive the agent via plain-language goals or a guided interview that produces a verified specification.
- **Structured DAG planning.** `DAG`, `DAGNode`, topological ordering, validation, and the `Plan`/`Step` types with deliverables and acceptance criteria confirm that workflows are represented as dependency graphs rather than flat lists.
- **Sandboxed and verified execution.** `Sandbox` with multiple backends (Modal, Docker, Bubblewrap, subprocess, SSH), `DAGExecutor` with checkpoints, `ToolRegistry` with workdir confinement, and `verify_plan` with code-based extraction and criteria functions demonstrate execution isolation and evidence-based verification.
- **Human-governed live actions.** `ApprovalGate` with fail-closed timeout, decision cards, and WhatsApp/Slack reply handling confirm that live actions require explicit human consent.
- **Workflow persistence and adaptation.** `DagStore.learn`/`get`/`delete`, `adapt_dag`, `adapt_experience`, and `compose_dags` show that successful workflows are saved and can be recalled and adapted.
- **Self-growing capabilities.** `scan_plugin`, `ask_plugin_approval`, `commit_plugin`, `LifecycleStore`, and the candidate→validated→trusted skill lifecycle demonstrate that tools and skills are sandbox-tested, security-scanned, and human-approved before adoption.
- **Hybrid recall.** `Memory` with `SQLiteStore`/`SQLiteFaissStore`/`QdrantStore`, `Embedder` (EmbeddingGemma 2), and keyword sparse retrieval show that past episodes and knowledge can be recalled to inform planning.
- **Governance.** `Governor` with file-based caps on calls, tokens, and learns, plus `trace.py` and `metrics.py`, show that usage is bounded and observable.

No quantitative evaluation (throughput, latency, token efficiency, accuracy, or success rates) is included in the snapshot. The project is explicitly labeled experimental, and the `docs/ROADMAP.md` reference indicates that some planned agentic capabilities remain unimplemented.

## 5. Limitations

Based solely on the snapshot, Aidon has the following limitations:

- **Experimental and incomplete status.** The README and roadmap explicitly state that Aidon was built during a 10-day hackathon and is under active development; not all planned agentic capabilities are implemented.
- **No quantitative evaluation.** The snapshot contains no benchmark datasets, accuracy measurements, latency numbers, or token-efficiency evaluations. Claims about capability are structural, not empirical.
- **Sandbox backend maturity.** While multiple backends are supported (Modal, Docker, Bubblewrap, subprocess, SSH), the roadmap notes that a dedicated Tier-2 backend behind the isolation seam is still a spike, with Bubblewrap remaining the default pending probe results.
- **Limited procedural 3D asset generation.** Cube, sphere, and cylinder primitives exist, but the agent cannot yet generate usable meshes for arbitrary game assets such as crates, chairs, or swords.
- **No dedicated live toolset subsystem.** Individual live tools exist (e.g., YouTube, webcam), but a distinct live-toolset subsystem separate from sandbox tools is not yet implemented.
- **Deterministic plan validation is not yet built.** The roadmap indicates that a canonical plan format and cross-file validator (so that plan, ledger, and deliverables must agree by code before approval) is a future item, meaning current verification relies on the existing criteria functions rather than a fully canonical, cross-file check.
- **Model dependency constraints.** The main agentic reasoning model (Muse Spark Open) requires the Baseten API, and optional modalities (images, voice, segmentation) depend on their respective APIs and credentials; local execution is possible for some components but the full stack is not entirely self-hosted.
- **Image and voice capabilities are optional and gated.** Muse Image 1.0 is approval-gated and credit-aware, and voice input/output depends on separate TTS/ASR providers (Fish Audio, Muse Voice Transcribe), so these modalities are not universally available in every run.

## 6. Conclusion

Aidon is an experimental autonomous agent that executes natural-language goals through a structured pipeline: interview or direct intake, evidence-based research and hybrid recall, DAG planning with deliverables and acceptance criteria, sandboxed execution with code verification, a fail-closed human approval gate, live execution with rollback, and persistence/adaptation of successful workflows. Its capability-acquisition system lets the agent grow its own tools and skills through sandbox testing, security scanning, and human approval. Built from scratch during the Meta Global AI Developer Hackathon, Aidon demonstrates a complete, safety-oriented agentic flow, with governance, memory, and multi-backend sandboxing integrated from the ground up. The current snapshot establishes the architecture and capability structure; quantitative evaluation and remaining roadmap items are left to future development.

## References

1. **Aidon README** (`README.md`) — Project overview, hackathon context (Meta Global AI Developer Hackathon, October 26–November 4, 2026), capability summary, quickstart, model stack, and post-hackathon roadmap.
2. **Aidon source tree** (`src/` directory listing in the snapshot) — Top-level layout of `src/` into `system/`, `memory/`, `agentic/`, `interface/`, `capabilities/`, and `social/` packages, with `__init__.py` grouping and no top-level modules.
3. **Aidon core structure (v1 snapshot)** — Signatures (imports, classes, functions; no bodies) of the 24 flow-critical files used to reconstruct the goal-execution pipeline in this paper.
4. **`src/system/main.py`** — CLI entry point, WebUI launch, and `GoalRunner` integration.
5. **`src/system/config.py`** — Environment and `.env`-driven configuration and Aidon home directory management.
6. **`src/system/model_client.py`** — Unified model interface (`ModelClient`, `HttpModelClient`, `NativeModelClient`, `MetaModelAPIClient`, `FakeClient`) with tool-call parsing and streaming.
7. **`src/system/runtime.py`** — Runtime construction helpers (`_make_memory`, `_make_governor`, `_make_web_researcher`, `_run_sandbox`, `_LazyMemory`).
8. **`src/agentic/loop.py`** — `GoalRunner` and the central goal loop coordinating planning, execution, verification, and finalization.
9. **`src/agentic/interview.py`** and **`src/agentic/spec.py`** — Ask-mode interview flow and verified `Spec` model with spec-sheet parsing.
10. **`src/agentic/research.py`** — `Researcher` and `ResearchReport`/`Source` for evidence-grounded fact retrieval.
11. **`src/agentic/planning.py`** and **`src/agentic/dag.py`** — `Plan`/`Step` construction and adaptive `DAG`/`DAGNode` manipulation, adaptation, and composition.
12. **`src/agentic/dag_executor.py`** — `DAGExecutor` with parallel execution and crash-resume checkpoints.
13. **`src/agentic/plan_run.py`** and **`src/agentic/verify.py`** — Plan-wide execution coordination and code-based deliverable verification criteria.
14. **`src/agentic/dag_store.py`** and **`src/agentic/learn_cycle.py`** — File-based DAG persistence and idle skill-library consolidation.
15. **`src/agentic/governor.py`** and **`src/agentic/budgets.py`** — File-based caps on calls, tokens, and learns with fail-closed behavior.
16. **`src/memory/memory.py`** and **`src/memory/stores.py`** — `Memory` framework with `SQLiteStore`, `SQLiteFaissStore`, and `QdrantStore` adapters and hybrid dense/sparse retrieval.
17. **`src/memory/embedder.py`** — EmbeddingGemma 2 embedding generation and token/sparse-vector utilities.
18. **`src/capabilities/sandbox.py`** — `Sandbox` with isolated workdir execution, resource limits, and multi-backend support.
19. **`src/capabilities/tools.py`** and **`src/capabilities/plugins.py`** — Sandboxed `ToolRegistry` and plugin/skill adoption pipeline with security scanning and human approval.
20. **`src/capabilities/skill_lifecycle.py`** — `LifecycleStore` enforcing the candidate → validated → trusted skill lifecycle.
21. **`src/interface/approval.py`** — `ApprovalGate` and `Decision` for fail-closed human consent before live actions.
22. **`src/capabilities/acquisition_governor.py`**, **`src/capabilities/mcp_acquisition.py`**, **`src/capabilities/plugin_generation.py`**, and **`src/capabilities/tool_discovery.py`** — Capability discovery, generation, and registration machinery.
23. **Aidon documentation suite** (`docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`) — Referenced in the README for features, setup, configuration, usage, security boundaries, run order, and post-hackathon direction.
24. **Aidon repository** (`https://github.com/OppaAI/Aidon`, commit `5ecbbdec`, 2026-11-04) — Pinned snapshot source for the README, source tree, and signature files analyzed in this paper.