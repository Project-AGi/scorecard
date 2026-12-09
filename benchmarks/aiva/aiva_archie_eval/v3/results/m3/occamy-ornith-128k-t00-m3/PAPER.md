# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution from Natural Language

## Abstract

Aidon is an autonomous AI agent that executes user goals expressed in plain natural language. Given a single goal statement, Aidon determines an execution mode, optionally interviews the user to produce a verified specification, researches the task using source-grounded retrieval, constructs a directed acyclic graph (DAG) plan with explicit steps, deliverables, and acceptance criteria, and then executes that plan inside an isolated sandbox. Every consequential action passes through a human approval gate that fails closed on timeout before anything goes live. Execution is verified by code against deliverables, failed steps are repaired with a bounded number of attempts, and successful workflows are persisted as adaptable DAGs so that future similar goals require less planning. Capability acquisition is governed by a sandbox-first, security-scanned, human-approved lifecycle in which tools and skills progress from candidate to trusted. The system is built from scratch over a ten-day hackathon, is under active development, and runs entirely on the user's own machine or server with no central hosted service. This paper describes the architecture and goal-execution pipeline as realized in the committed source snapshot.

## 1. Introduction

Many users want to accomplish complex tasks with AI but do not know how to write effective prompts or guide an model through the required steps. Aidon addresses this by letting a user state a goal in natural language and letting the agent determine the workflow, build any capabilities it needs, and validate its own work. The agent's autonomy is deliberately constrained: nothing unproven goes live. Work runs in a sandbox first, is verified by code, only failed steps are repaired (at most three attempts), and a human holds a decision card before every live action.

The contributions embodied in the current snapshot are:

- A **goal-execution pipeline** that runs from a natural-language goal through mode selection, research, DAG planning, sandbox execution, human approval, live execution, and learning.
- An **adaptive DAG representation** of plans, where steps carry dependencies, deliverables, and acceptance criteria, and where past workflows are recalled and adapted to new goals rather than replayed blindly.
- A **capability acquisition system** in which tools and skills are drafted, sandbox-tested, security-scanned, and adopted only on human approval, with skills following a candidate–validated–trusted lifecycle.
- A **human-in-the-loop approval gate** that is fail-closed on timeout and is reachable from chat, WhatsApp, Slack, and the command line.
- A **hybrid memory system** (SQLite with FAISS and Qdrant) that supports episodic and knowledge recall for research and plan adaptation.
- A **verification layer** that checks deliverables by code against acceptance criteria, with an optional model-based second opinion that is off by default.

Aidon is experimental and was built during the Meta Global AI Developer Hackathon (October 26–November 4, 2026). Not all planned agentic capabilities are implemented.

## 2. Related Work

Aidon sits within the broader area of autonomous agentic systems that chain tool use, planning, and memory toward goal completion. It shares the general shape of recent agentic frameworks that delegate workflow design to the model itself rather than requiring the user to script steps. Where Aidon diverges from typical agentic toolkits is in its emphasis on verification and consent: plans are represented as dependency graphs with explicit deliverables and acceptance criteria, execution is sandboxed and code-verified before any live action, and a human approval gate is a first-class component rather than an afterthought. This design choice prioritizes safety and verifiability over raw autonomy. The capability-acquisition mechanism—draft, test, scan, adopt—relates to the broader idea of agents that extend their own toolboxes, though Aidon gates adoption on human approval and security scanning. The system does not claim novelty over any specific prior published system; the description here is grounded solely in the committed source snapshot.

## 3. Method / Architecture

The architecture is organized into six source groups under `src/`: `system/` (configuration, model client, entry point), `memory/` (stores, embeddings, knowledge base), `agentic/` (the goal loop, DAG, planning, verification, research), `interface/` (WebUI, messaging, approval, run control), `capabilities/` (sandbox, tools, plugins, search, voice, media), and `social/` (one-way social publishing). The goal-execution pipeline proceeds in order below.

### 3.1. Mode Selection

The user supplies a goal through one of four surfaces: the WebUI, a conversational command-line interface, WhatsApp, or Slack. Aidon chooses one of three modes:

- **Plan mode** (default): the agent researches, plans, and executes with minimal interruption.
- **Ask mode**: a guided interview converts chat answers into a verified specification before planning. An attached spec sheet can also supply requirements.
- **Execute mode**: the goal runs straight through using a provided specification.

Mode selection and the initial goal understanding are handled by the agentic reasoning model. The `GoalRunner` entry point (`loop.py`) accepts the goal, an optional spec, a research report, and live-action flags, and orchestrates the subsequent phases.

### 3.2. Interview and Verified Specification (Ask Mode)

In Ask mode, `InterviewRunner` (`interview.py`) conducts a guided interview, asking questions to fill missing details and recording each exchange. It can also load an attached spec sheet via `load_attached_spec`. The resulting `Spec` object (`spec.py`) is verified (`Spec.verify`) against a schema and rendered as a spec sheet. Only a verified spec proceeds to planning. This mode is designed so that users without programming or AI experience can drive the agent by talking.

### 3.3. Research and Recall

Before planning, the agent may research the goal. `Researcher` (`research.py`) performs source-grounded research: it fetches URLs and produces a `ResearchReport` containing `Source` objects with excerpts, so that facts are attributed rather than asserted. Research is constrained by an allowlist (`research_allow.py`) and a cache (`research_cache.py`), and deep research is coordinated by `deep_research.py` with dedicated research agents (`research_agents.py`).

Concurrent with research, the system performs hybrid recall over past episodes and knowledge. `Memory.recall_both` queries both episodic and knowledge collections. The memory backbone (`memory.py`, `stores.py`) uses Google EmbeddingGemma 2 embeddings loaded locally via Sentence Transformers and PyTorch, with a preferred store of SQLite plus FAISS CPU indexes and a fallback to Qdrant. Keyword (sparse) vectors are used when learned sparse retrieval is not enabled. Recall results inform plan construction and adaptation.

### 3.4. DAG Planning

Plans are constructed as directed acyclic graphs rather than linear lists. `DAG` (`dag.py`) manages `DAGNode` elements, each carrying arguments, a deliverable, and dependencies, and supports `add`, `remove`, `modify`, `reorder`, `validate`, `topological_order`, and conversion to plan steps via `to_plan_steps`. The `PlanningMixin` (`planning.py`) builds the initial plan with `_plan` and replans after research with `_research_and_replan`, incorporating failure lessons from past runs.

When a similar past workflow exists, `adapt.py` adapts it to the new goal instead of planning from scratch. `adapt_experience` generalizes the old nodes, builds a word mapping between the old and new goals, and instantiates a template plan. `compose_dags` and `combine_dags` merge multiple DAGs. Adaptation is gated by a goal-shape similarity threshold from the experience store.

### 3.5. Sandbox Execution and Verification

The plan is executed inside an isolated `Sandbox` (`sandbox.py`), which runs commands in a confined working directory with resource limits. Supported backends include subprocess, Bubblewrap (default for local isolation), Docker, and SSH to a user-operated VM; remote execution is hosted on Modal. The `ToolRegistry` (`tools.py`) is the only interface through which the loop executes tools directly, keeping the execution surface bounded.

`DAGExecutor` (`dag_executor.py`) executes the DAG in topological order, with support for parallel workers and crash-resume via per-node checkpoints. Verification is performed by `verify.py`: deliverables are read from the workdir and checked against acceptance criteria by code (e.g., budget/currency criteria, exact-content criteria). An optional model-based second opinion (`verifier_model.py`) is off by default. Failed steps are repaired by `repair.py` with a bounded number of attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS` in `run_types.py`). The `governor.py` enforces file-based caps on calls, tokens, and learns per conversation, failing closed when limits are reached.

### 3.6. Human Approval Gate

Before any live action, `ApprovalGate` (`interface/approval.py`) presents a single decision card to the human, who may approve or reject. The gate fails closed on timeout. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. The gate is wired into the pipeline via `run_control.py` and `preapproval_gate.py`, and the `Decision` type records the outcome. Nothing unproven goes live: sandbox execution is verified by code, and only approved actions proceed to the live environment.

### 3.7. Live Execution and Rollback

Once approved, `PlanRunMixin._execute_plan` (`plan_run.py`) carries out the live actions. The system verifies the live outcome and rolls back on failure. `clef_recovery.py` and `clef_validate.py` provide additional recovery and validation support using the decision model. `run_finalization.py` and `delivery_summary.py` finalize the run and produce a delivery summary.

### 3.8. Learning and Capability Acquisition

After a successful run, the DAG and any new skills are persisted. `DagStore` (`dag_store.py`) saves workflows in a file-based library keyed by goal slug, and `adapt.py` enables recall and adaptation for similar future goals. `learn_cycle.py` runs an idle self-improvement cycle over the skill library, consolidating entries and retiring weak ones under a daily-learn governor.

Capability acquisition is governed by a sandbox-first, security-scanned, human-approved lifecycle. `PluginRegistry` (`plugins.py`) adopts plugins from a source directory after `plugin_scan.py` scans for unsafe patterns (`BLOCKING_TYPES`, `SECRET_RE`) and `adoption_gate` requires human approval. Tools are tested in the sandbox first (`plugin_acceptance.py`, `plugin_generation.py`). Skills follow a candidate–validated–trusted lifecycle (`skill_lifecycle.py`, `skill_library.py`); only trusted skills enter plan prompts. `acquisition_governor.py` and `cross_validate.py` coordinate acquisition governance, and `mcp_acquisition.py`/`mcp_discovery.py` handle MCP-based tool discovery and acquisition. The `governor` caps learns per day, and the lifecycle store records success and failure.

### 3.9. Model and Infrastructure Stack

The agentic reasoning engine is Muse Spark Open (served via Baseten). Supporting models and services include Muse Image 1.0 (image generation/editing, approval-gated and credit-aware), Muse Voice Transcribe (speech-to-text), and SAM (segmentation, via the Meta Model API Responses API). Front-end conversational turns are handled locally by Ollama serving Llama 3.2. The decision model Clef 9B handles compact routing and ranking, including intent routing and workflow selection, served on Modal. Embeddings use Google EmbeddingGemma 2. Speech output uses Fish Audio TTS. Web search uses Tavily or SearXNG; YouTube, Gmail, and Slack integrations use their respective APIs. The `ModelClient` hierarchy (`model_client.py`) provides a single chat interface behind `HttpModelClient`, `NativeModelClient`, and `MetaModelAPIClient`, with `FakeClient` for testing.

## 4. Evaluation

The committed snapshot provides no benchmark numbers, accuracy figures, or speed measurements, and this paper reports no such figures. What the snapshot demonstrates, described honestly from the code alone:

- **Goal intake across four surfaces**: a working CLI (`launch.sh`), WebUI (`webui.py`), and messaging integrations for WhatsApp and Slack (`whatsapp.py`, `slack_inbound.py`, `slack_polling.py`), plus a `--cli` conversational mode and a `goal` argument for one-shot execution.
- **Mode selection** between Plan, Ask, and Execute modes, with Ask mode implementing a full interview loop backed by `InterviewRunner` and a verified `Spec`.
- **Source-grounded research** via `Researcher`, with allowlisting, caching, and deep-research coordination.
- **DAG planning** with `DAG`/`DAGNode`, topological ordering, validation, and adaptation of past workflows via `adapt.py`.
- **Sandboxed execution** with `Sandbox` across subprocess, Bubblewrap, Docker, SSH, and Modal backends, with resource limits and isolation.
- **Code-based verification** via `verify.py` with multiple deliverable-checking criteria and an optional, off-by-default model verifier.
- **Bounded repair** of failed steps (`repair.py`, `MAX_ATTEMPTS`/`MAX_PLAN_REPAIRS`).
- **Human approval gating** via `ApprovalGate` with fail-closed-on-timeout behavior, reachable from chat and messaging surfaces.
- **Live execution with rollback** via `PlanRunMixin` and run-finalization components.
- **Learning and capability acquisition**, including DAG persistence (`DagStore`), idle skill-library consolidation (`learn_cycle.py`), and a sandbox-first, scanned, human-approved plugin/skill adoption path (`PluginRegistry`, `plugin_scan.py`, `skill_lifecycle.py`).
- **Hybrid memory** with SQLite+FAISS (default) and Qdrant backends, EmbeddingGemma 2 embeddings, episodic and knowledge collections, and retention/pruning.
- **Budget and governance controls** via `governor.py` (file-based, fail-closed) and `budgets.py`.

No quantitative evaluation of these components is included in the snapshot; the claims above are structural observations drawn from the source signatures and README.

## 5. Limitations

The following limitations are grounded in the committed snapshot:

- **Experimental status**: the README marks Aidon as experimental and states it was built during a ten-day hackathon. Not all planned agentic capabilities are implemented yet.
- **No quantitative evaluation**: the snapshot contains no benchmark, accuracy, or speed measurements. Any such claim would be invented and is deliberately omitted.
- **Capability acquisition is incomplete**: tool and skill creation is present as a governed lifecycle, but the README notes that niche capabilities tailored to a user's task are still being developed. The post-hackathon roadmap lists items not yet in the repository, including deterministic plan validation, a dedicated live toolset, a stronger Tier-2 sandbox backend, and procedural 3D game-asset generation.
- **Model dependency**: the agentic reasoning engine (Muse Spark Open) and several supporting models run through external APIs (Baseten, Meta Model API, Modal). Local execution is supported for the front-end chat model (Ollama/Llama 3.2) and embeddings, but full offline operation depends on the user's own configuration and credentials.
- **Sandbox isolation defaults**: Bubblewrap is the default local isolation backend, with a planned (not yet built) Tier-2 backend behind the isolation seam.
- **One-way social publishing**: the `social/` module supports one-way publishing to Threads and Instagram and YouTube search/upload; it does not implement two-way social interaction.
- **No central service, but provider data egress**: while Aidon runs on the user's machine, selected integrations (Fish Audio, Gmail, Slack, Modal sandbox workdir) send required data to their respective providers. Keys remain in local configuration outside the repository.

## 6. Conclusion

Aidon is an experimental autonomous agent that turns a single natural-language goal into a verified, sandbox-executed, human-approved plan. Its distinguishing design choices are a DAG-based plan representation with explicit deliverables and acceptance criteria, code-based verification with bounded repair, a fail-closed human approval gate before every live action, and a sandbox-first, security-scanned, human-approved capability-acquisition lifecycle. The system persists successful workflows as adaptable DAGs and consolidates its skill library during idle cycles, reducing repeated planning over time. Built from scratch over a ten-day hackathon and running entirely on the user's machine, Aidon prioritizes safety and verifiability alongside autonomy. The current snapshot is under active development, with several planned capabilities still to be implemented.

## 7. References

- Aidon repository (OppaAI/Aidon), commit 5ecbbdec, 2026-11-04. The primary source of this snapshot, including the README, source tree, and documented configuration and guides.
- Aidon README (`README.md`), commit 5ecbbdec. Project overview, hackathon scope, four showcased capabilities, model stack, quickstart, and post-hackathon roadmap.
- Aidon source tree (`src/`), commit 5ecbbdec. The pinned layout and signatures of the 24 flow-critical files used in this paper.
- Aidon Architecture guide (`docs/ARCHITECTURE.md`), as referenced in the README. Run order, components, storage, and security boundaries.
- Aidon Features guide (`docs/FEATURES.md`), as referenced in the README. The four hackathon capabilities and workflow diagrams.
- Aidon Usage guide (`docs/USAGE.md`), as referenced in the README. WebUI, messaging, core loop, spec sheet, tools, plugins, triggers, research, live execution, budgets, trace, v1 API, and MCP.
- Aidon Security notes (`docs/SECURITY.md`), as referenced in the README. Trust boundaries and safe operation.
- Aidon Roadmap (`docs/ROADMAP.md`), as referenced in the README. What is built, what is not yet built, and post-hackathon items.
- Aidon Configuration guide (`docs/CONFIGURATION.md`), as referenced in the README. Models, `.env`, and the Aidon home.
- Aidon Installation guide (`docs/INSTALLATION.md`), as referenced in the README. Prerequisites, setup, and launch.