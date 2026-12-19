# Aidon: A Human-Gated Autonomous Agent for Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent that takes a goal expressed in plain natural language and carries it through planning, sandboxed execution, verification, human approval, live execution, and learning. Built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and pinned at commit `5ecbbdec`, Aidon is presented as an experimental system rather than a finished product. Its main agentic reasoning is performed by Muse Spark Open, served through the Baseten API, with Llama 3.2 through local Ollama for front-end chat, Muse Image 1.0 for optional image generation and editing, Muse Voice Transcribe for speech-to-text, SAM for segmentation, Clef 9B for compact routing and ranking decisions, and EmbeddingGemma 2 for embeddings. Aidon represents plans as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Work is first executed in a sandbox — Modal Sandbox, Docker, subprocess, or over SSH to a user-operated VM — and verified by code, with repair of failed steps only, at most 3 attempts. Consequential live actions require a single approval decision, which fails closed on timeout. Successful workflows can be persisted and later recalled and adapted to similar goals. The snapshot provides no benchmark measurements, accuracy figures, or speed claims; its evaluation is therefore descriptive, based on the components present in the repository.

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this problem by letting a user state a goal in natural language — in chat, on WhatsApp or Slack, or on the command line — and then planning, building the capabilities it needs, and validating its work.

The snapshot describes four intended capabilities:

1. **Natural-language and interview input.** Aidon understands goals in plain language and can interview the user to fill in missing details. Plan mode is the default; Ask mode provides a guided interview that produces a verified spec before planning. An attached spec sheet can also provide requirements, or a goal can run in Execute mode.
2. **Growth of its own capabilities.** Aidon can draft, sandbox-test, and adopt tools and skills that plug into agentic workflows, including niche tools tailored to a user's task.
3. **Human-in-the-loop decision.** Every consequential action passes through human review and approval before going live, with verification and rollback on failure.
4. **DAG generation after successful runs.** Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.

The contribution of the snapshot is an integrated, human-gated goal-execution pipeline: intake and specification, research and recall, DAG planning, sandboxed execution and verification, approval, live execution, and learning — implemented across `src/system/`, `src/agentic/`, `src/capabilities/`, `src/interface/`, `src/memory/`, and `src/social/`.

## 2. Related Work

Autonomous agents are commonly described as systems that take a goal, decompose it into steps, use tools, and act in an environment. Aidon's design is distinguished in the snapshot not by a new model architecture, but by the combination of explicit human gating, sandboxed-first execution, code-based verification, and reuse of successful workflows as DAGs.

Other approaches to autonomous agents often emphasize either free-form tool use by a large model, or deterministic workflow engines with fixed steps. Aidon sits between these poles in the snapshot: planning and adaptation are model-driven, using Muse Spark Open for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results, while execution is constrained by a sandbox, a DAG structure, acceptance criteria, budgets, and an approval gate. Memory is similarly hybrid: SQLite with FAISS, with Qdrant as an alternative backend, rather than a single proprietary store.

This paper makes no claim that Aidon outperforms other systems. The snapshot contains no comparative evaluation, and no citations to prior work are given in the snapshot documents. Related work is therefore discussed only at this general level.

## 3. Method / Architecture

### 3.1 Entry points and configuration

Aidon is launched from `src/system/main.py`, which parses command-line arguments and constructs a `GoalRunner` with a model client, sandbox, approval gate, memory, and related runtime objects. Configuration is loaded from the environment and `.env` in `src/system/config.py`, with the Aidon home directory holding configuration, memory, and run state. The WebUI is served at `http://127.0.0.1:8765/` when launched with `./launch.sh`; `./launch.sh --cli` provides conversational command-line chat, and `./launch.sh goal "..."` runs a goal directly.

The model interface is abstracted in `src/system/model_client.py`. Implementations include `HttpModelClient`, `NativeModelClient`, and `MetaModelAPIClient`, plus a `FakeClient` for testing. This allows the same `chat`, `chat_stream`, and `chat_response` interface to be used across backends.

### 3.2 Goal intake: mode, interview, and spec

The pipeline begins with mode selection. Plan mode is the default. In Ask mode, `src/agentic/interview.py` runs an `InterviewRunner` that conducts a conversation to produce a verified spec. The spec model is defined in `src/agentic/spec.py`, which includes parsing of Markdown spec sheets and a `verify` method. An attached spec sheet can supply requirements directly, and Execute mode runs straight through.

The same conversation surfaces are supported across chat, WhatsApp, Slack, and the command line, as described in the README and implemented under `src/interface/` (`webui.py`, `messaging.py`, `whatsapp.py`, `slack_inbound.py`, `repl.py`).

### 3.3 Research and recall

Before planning, Aidon performs research and recall. `src/agentic/research.py` defines a `Researcher` that fetches sources and builds a `ResearchReport` of facts with sources, rather than model assertions alone. Web search integrations include Tavily or SearXNG, and YouTube search, metadata, and transcripts under `src/social/youtube.py` and `src/agentic/research.py` and related modules.

Recall uses the memory system in `src/memory/`. `Memory` in `src/memory/memory.py` records and recalls episodic and knowledge collections, with hybrid dense and sparse retrieval in `src/memory/stores.py`. Embeddings are produced by EmbeddingGemma 2 through Sentence Transformers and PyTorch. The default backend is SQLite + FAISS, with Qdrant as an alternative; automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite. The backend can be forced with `AIDON_MEMORY_BACKEND`. Recall is described as hybrid over past episodes and knowledge, with facts only if a source excerpt contains them.

### 3.4 Planning as a DAG

Planning produces a DAG, not a loose list. `src/agentic/dag.py` defines `DAGNode` and `DAG`, with methods to add, remove, modify, reorder, validate, compute topological order, and convert to plan steps. `src/agentic/planning.py` provides `PlanningMixin` for plan construction and research replanning. `src/agentic/loop.py` defines `GoalRunner`, the central orchestrator, which composes plans from recalled experiences and adapts them to the current goal.

Each step carries deliverables and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. `src/agentic/dag_executor.py` executes a DAG with crash-resume checkpoints, supporting sequential and parallel execution.

### 3.5 Sandboxed execution and verification

Execution first occurs in a sandbox. `src/capabilities/sandbox.py` defines `Sandbox`, which runs a command in an isolated workdir with resource limits, supporting Bubblewrap, Docker, subprocess, and Modal backends, and SSH to a user-operated VM. `src/capabilities/tools.py` defines the `ToolRegistry` of sandbox tools that the loop executes directly.

Verification is by code. `src/agentic/verify.py` defines `verify_plan`, which checks deliverables against criteria, including currency, shopping-item, and exact-content checks. An optional model second opinion exists but is off by default. Failed steps are repaired only, at most 3 attempts, as described in the README and reflected in `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS` in `src/agentic/run_types.py`. `src/agentic/plan_run.py` coordinates plan-wide validation, repair, and execution.

### 3.6 Human approval

Before any live action, a decision card is presented. `src/interface/approval.py` defines `ApprovalGate` and `Decision`. The gate fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack. The governor in `src/agentic/governor.py` enforces file-based caps on calls, tokens, and learns, failing closed when exceeded.

### 3.7 Live execution and rollback

Only approved actions go live. `src/agentic/plan_execution.py` and related mixins execute the approved plan, verify results, and roll back on failure. Live capabilities include email, GitHub, social publishing, and other integrations under `src/capabilities/` and `src/social/`, each requiring its own configuration or credentials when used.

### 3.8 Learning and capability growth

After a successful run, eligible workflows are saved as DAGs. `src/agentic/dag_store.py` provides a file-based `DagStore` for the WebUI DAG editor. `src/agentic/adapt.py` adapts a saved workflow to a new goal instead of replaying it blindly, generalizing nodes and instantiating templates. `src/agentic/learn_cycle.py` runs an idle self-improvement cycle over the skill library.

Tools and skills follow a lifecycle. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns in `src/capabilities/plugin_scan.py`, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts. `src/capabilities/skill_lifecycle.py` tracks skill state and governor checks.

### 3.9 Supporting services

The supporting stack includes:

- **Front-end chat:** Llama 3.2 served through local Ollama.
- **Decision model:** Clef 9B, served through Modal, for compact routing and ranking decisions, including intent routing and workflow selection.
- **Speech output:** Fish Audio for text-to-speech; Muse Voice Transcribe for speech-to-text.
- **Image generation:** Muse Image 1.0, approval-gated and credit-aware.
- **Segmentation:** SAM via the Meta Model API Responses API.
- **Other integrations:** Playwright MCP for browser automation, FFmpeg and Pillow for video and image processing, Three.js and three-vrm for an optional 3D avatar viewer.

Aidon has no central Aidon-hosted service; it runs on the user's own computer or server. If Modal is selected, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers.

## 4. Evaluation

The snapshot provides no benchmark numbers, accuracy figures, or speed claims. No evaluation results, test scores, or comparative measurements are given in the README, TREE, or STRUCTURE documents. This section therefore describes what Aidon can do, as evidenced by the snapshot, without inventing measurements.

**What the snapshot shows Aidon can do:**

- Accept a goal in natural language via WebUI, CLI, WhatsApp, or Slack, and run it through Plan, Ask, or Execute mode.
- Interview a user to produce a verified spec, or parse an attached spec sheet.
- Research the web and YouTube and recall past episodes and knowledge through hybrid memory.
- Construct a DAG plan with dependencies, deliverables, and acceptance criteria.
- Execute steps in a sandbox, verify deliverables by code, and repair only failed steps, at most 3 attempts.
- Require human approval before live actions, failing closed on timeout.
- Persist successful DAGs and adapt them to similar goals.
- Draft, sandbox-test, scan, and adopt tool plugins on human approval, and promote skills through candidate → validated → trusted.

**What is not measured:** The snapshot does not report how often plans succeed, how accurately verification catches errors, how much time or tokens a run consumes, or how Aidon compares to other agents. The README notes that Aidon is still under active development and that not all planned agentic capabilities are implemented yet. The demo video is listed as coming soon.

## 5. Limitations

Aidon is experimental and was built during a 10-day hackathon. The snapshot states that not all planned agentic capabilities are implemented yet, and that components continue to be tested as more features are added.

Specific limitations grounded in the snapshot:

- **Future items not built.** Procedural 3D game-asset generation has only cube, sphere, and cylinder primitives; a dedicated live toolset as a subsystem does not yet exist; a stronger Tier-2 sandbox backend is a spike, with Bubblewrap staying default until probes say otherwise; deterministic plan validation via a canonical plan format and cross-file validator is not yet implemented; and a Biological Simulation Layer with a fruit fly connectome is a long-term research direction, not a built component.
- **Human gating by design.** Autonomy is bounded by approval: nothing unproven goes live, and the approval card fails closed on timeout. This limits fully autonomous live execution.
- **Sandbox-first constraint.** Work runs in a sandbox first and is verified by code; live execution is only what was approved.
- **Repair bound.** Only failed steps are repaired, at most 3 attempts, which bounds recovery from persistent failures.
- **Configuration dependence.** Integrations such as Gmail, Slack, Fish Audio, Modal, and Playwright MCP require their own local configuration or credentials. Keys remain in local Aidon configuration, outside the repository.
- **No measured evaluation.** The snapshot provides no benchmark numbers, accuracy figures, or speed claims, so effectiveness cannot be quantified from the snapshot alone.

## 6. Conclusion

Aidon is an experimental, human-gated autonomous agent that takes a natural-language goal through specification, research and recall, DAG planning, sandboxed execution and code-based verification, human approval, live execution, and learning. Its main contribution in the snapshot is the integration of these stages into a single pipeline, with Muse Spark Open as the reasoning engine, a DAG representation of workflows, and a memory system that allows successful runs to be reused and adapted. The snapshot is a hackathon prototype: it demonstrates the pipeline and its components, but it is not yet a fully measured or fully implemented system.

## References

- Aidon README — project description, four hackathon capabilities, models, supporting stack, quickstart, and future items. Snapshot commit `5ecbbdec`, 2026-11-04.
- Aidon source tree (`TREE`) — layout of `src/system/`, `src/agentic/`, `src/capabilities/`, `src/interface/`, `src/memory/`, and `src/social/`.
- Aidon core structure (`STRUCTURE`) — signatures for 24 flow-critical files, including `src/system/main.py`, `src/system/model_client.py`, `src/agentic/loop.py`, `src/agentic/dag.py`, `src/agentic/verify.py`, `src/capabilities/sandbox.py`, `src/interface/approval.py`, and `src/memory/memory.py`.
- Aidon documentation index in the README — `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.
- Aidon repository — https://github.com/OppaAI/Aidon