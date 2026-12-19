# Aidon: A Human-in-the-Loop Autonomous Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent that takes a goal expressed in plain natural language and carries it through planning, sandboxed execution, verification, human approval, live execution, and learning. Its default Plan mode constructs a workflow as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria, rather than as a loose list of instructions. Ask mode instead interviews the user to produce a verified specification before planning, and an attached specification sheet can supply requirements directly. Before planning, Aidon may research sources and recall past episodes and knowledge from a memory store. Execution first occurs in a sandbox — Modal Sandbox, Docker, subprocess, or over SSH on a user-operated virtual machine — and is checked by code-based verification, with repair of failed steps only, for at most three attempts. No consequential live action proceeds without a human decision card that fails closed on timeout. Successful eligible workflows are persisted as DAGs and skills for reuse and adaptation on similar goals. Aidon was built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and remains experimental and under active development.

## 1. Introduction

Many people who want to use AI to accomplish complex tasks do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by letting a user state a goal in natural language — in chat, on WhatsApp or Slack, or on the command line — and then planning, building the capabilities it needs, and validating its work.

The snapshot describes Aidon as an autonomous AI agent for safe, verifiable goal execution. Its central claim is that autonomy should not outrun the owner's consent: work runs in a sandbox first, is verified by code, and only failed steps are repaired; consequential actions pass through human review and approval before going live, with verification and rollback on failure.

This paper describes Aidon as presented in the pinned snapshot at commit `5ecbbdec` (2026-11-04). It is a research-paper-style account of the system as documented and as structured in its source tree, not a report of external benchmarks.

### Contributions

The snapshot presents four capabilities Aidon aims to showcase:

1. **Natural-language and interview input.** Goals are understood in plain language, and Ask mode can interview the user to fill in missing details, producing a verified spec before planning. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

2. **Growth of its own capabilities.** Aidon drafts, sandbox-tests, and adopts tools and skills that plug into agentic workflows, including niche tools tailored to a user's task. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval.

3. **Human-in-the-loop decision.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

4. **DAG workflows after successful runs.** Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

## 2. Related Work

Aidon belongs to the general family of autonomous agents that accept a goal, plan a sequence of actions, execute tools, and report results. Within that family, Aidon is distinguished in the snapshot not by a new model architecture, but by its combination of mechanisms: a DAG representation of plans, sandbox-first execution, code-based verification, human approval before live actions, and persistence of successful workflows for later adaptation.

The snapshot does not position Aidon against specific published systems with citations, and this paper does not invent such citations. Related approaches in general terms include prompt-driven agents that generate plans as text and execute tools directly, retrieval-augmented agents that recall prior context, and human-in-the-loop agents that require approval for side effects. Aidon's documented design choices — verification by code rather than by model assertion alone, an approval card that fails closed on timeout, and repair limited to failed steps — are presented in the snapshot as its own safeguards within that broader landscape.

## 3. Method / Architecture

### 3.1 Overview

Aidon is organized in `src/` into groups: `src/system/` (configuration, model client, and `main.py`, the entry point), `src/agentic/` (goal loop, DAG, adapt, interview, validation, budgets, trace, research), `src/memory/` (SQLite + FAISS and Qdrant memory stores, embeddings, application records, entity graph, knowledge base, experience, redaction), `src/capabilities/` (sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video), `src/interface/` (WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, run control), and `src/social/` (one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts).

The entry point is `src/system/main.py`, which wires a `GoalRunner`, a `Sandbox`, a model client, and runtime helpers. Configuration is loaded from the environment and `.env` in `src/system/config.py`. The model client in `src/system/model_client.py` provides one interface behind which multiple clients sit, including an HTTP client, a native client, a Meta Model API client, and a fake client for testing.

### 3.2 Goal-Execution Pipeline

The pipeline, in order, is as follows.

**1. Choose a mode.** Plan mode is the default. In Plan mode, Aidon proceeds to research, recall, and planning. Ask mode is a guided interview that turns chat answers into a verified spec before planning. Execute mode runs straight through. An attached spec sheet can also provide the requirements. The goal loop is implemented in `src/agentic/loop.py` as `GoalRunner.run(goal, spec, research_report, live_actions)`.

**2. Interview to a verified spec (Ask mode).** `InterviewRunner` in `src/agentic/interview.py` conducts the interview in chat, not in cards. The resulting specification is modeled in `src/agentic/spec.py` as a `Spec` with `verify`, `spec_sheet`, and Markdown sheet parsing. `InterviewRunner` can start from a message, ensure a template, save a spec, load an attached spec, prefill from a previous spec, and record exchanges. The verified spec then feeds planning.

**3. Research and recall.** Aidon performs web search and YouTube research, and hybrid recall over past episodes and knowledge. Facts are taken only if a source excerpt contains them. Research is implemented in `src/agentic/research.py` as `Researcher.research(question, urls, claims)`, producing a `ResearchReport` of `Source` objects, and in `src/agentic/deep_research.py` and `src/agentic/research_agents.py` for deeper research. Recall uses the memory system described in Section 3.4. Planning may also draw on failure lessons recorded in memory.

**4. Plan as a DAG.** Planning is performed by `PlanningMixin` in `src/agentic/planning.py`, which builds a plan from the goal, failure context, spec, research context, and skills, and can research and replan. The plan is represented as a DAG in `src/agentic/dag.py`: `DAG` and `DAGNode` support adding, removing, modifying, and reordering nodes, validation, strict validation, topological ordering, conversion to plan steps, and computing levels. A DAG node carries dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. The DAG can be executed by `DAGExecutor` in `src/agentic/dag_executor.py`, which supports checkpoints and crash-resume, sequential and parallel execution, and resuming from partial results.

**5. Sandbox execution.** Execution first occurs in a sandbox. `Sandbox` in `src/capabilities/sandbox.py` runs a command in an isolated workdir, with resource limits and backends including Modal Sandbox, Docker, subprocess, and SSH to a user-operated VM. The snapshot also mentions Bubblewrap for local execution. Tools executed directly by the loop are those in `src/capabilities/tools.py` (`ToolRegistry`), confined to the workdir. Plan-wide execution and repair are coordinated by `PlanRunMixin` in `src/agentic/plan_run.py` via `_execute_plan`.

**6. Verify by code.** Verification is evidence, not assertion. `verify_plan` in `src/agentic/verify.py` checks deliverables and criteria against the workdir, including criteria for budget currency, requested shopping items, and exact content. An optional model second opinion exists but is off by default. Only failed steps are repaired, for at most three attempts (`MAX_ATTEMPTS` in `src/agentic/run_types.py`).

**7. Human approval.** Before any live action, a decision card is presented. `ApprovalGate` in `src/interface/approval.py` asks for a decision with a timeout; the card fails closed on timeout, meaning no approval is assumed. Approvals can also be given by replying approve or reject on WhatsApp or Slack. The gate is constructed in runtime helpers in `src/system/runtime.py` (`_cli_gate`, `_scheduled_gate`).

**8. Live execution.** Only what was approved is executed live. After live execution, results are verified again, and rollback is applied on failure. Live execution is coordinated through the goal loop and the capabilities layer, including `src/capabilities/execution.py` and `src/capabilities/live.py`.

**9. Learn.** After successful runs, eligible workflows are persisted: the DAG is saved via `DagStore` in `src/agentic/dag_store.py` and via `learn` methods, and new skills are recorded. `src/agentic/adapt.py` adapts a saved workflow to a new goal instead of replaying it blindly, generalizing nodes, instantiating templates, and adapting tools and skills. `src/agentic/dag.py` also provides `adapt_dag`, `compose_dags`, and `combine_dags` for recalling and adapting past workflows. An idle self-improvement cycle over the skill library is implemented in `src/agentic/learn_cycle.py`. Budgets, trace, and governor mechanisms in `src/agentic/governor.py`, `src/agentic/budgets.py`, and `src/agentic/trace.py` bound calls, tokens, and learns and record the run.

### 3.3 Models and Supporting Stack

The main agentic model is Muse Spark Open, served through the Baseten API, used for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier. Muse Image 1.0 generates and edits images and diagrams, generation approval-gated and credit-aware. Muse Voice Transcribe provides speech-to-text. Llama 3.2, served through local Ollama, handles the front-end chat experience. SAM, via the Meta Model API Responses API, handles segmentation for video editing.

Supporting components include: Clef 9B, served through Modal, for compact routing and ranking decisions such as intent routing and workflow selection; Google EmbeddingGemma 2 (`google/embeddinggemma-2`), loaded locally through Sentence Transformers and PyTorch, for embeddings; Fish Audio for text-to-speech; and optional integrations including Tavily or SearXNG for web search, YouTube Data API, Gmail API, Slack API, Playwright MCP for browser automation, Three.js and three-vrm for an optional 3D avatar viewer, and FFmpeg and Pillow for video and image processing. Aidon has no central Aidon-hosted service: it runs on the user's own computer or server, with Modal used only when selected for remote sandbox and Clef inference.

### 3.4 Memory

Memory is implemented in `src/memory/memory.py` as `Memory`, with stores in `src/memory/stores.py` (`SQLiteFaissStore`, `SQLiteStore`, `QdrantStore`, `InMemoryStore`). The preferred backend is SQLite + FAISS, with Qdrant as an alternative; automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite. `AIDON_MEMORY_BACKEND` can force a backend. The store supports hybrid search combining dense and sparse retrieval, retention ranking, and pruning. `Memory` records episodic and knowledge points, supports recall over both, conversation history and context, promotion to long-term memory, and forgetting. Redaction and retention logic live in `src/memory/redaction.py` and `src/memory/retention.py`.

### 3.5 Tools, Skills, and Plugins

Tools and plugins are managed in `src/capabilities/plugins.py` (`PluginRegistry`) and `src/capabilities/skill_lifecycle.py` (`LifecycleStore`). A plugin is a directory with a manifest and module files. Preflight scans the plugin for unsafe patterns (`scan_plugin`, `adoption_gate`), tests it in the sandbox, and commits it only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts. The lifecycle store records success, failure, and learns, and enforces a governor check on learns per day.

### 3.6 Interfaces

Aidon can be run with `python -m src.system.main goal "..."` or `./launch.sh goal "..."`, and via `./launch.sh` for the WebUI at `http://127.0.0.1:8765/` or `./launch.sh --cli` for conversational command-line chat. Interfaces live in `src/interface/`: WebUI (`webui.py` and related modules), messaging (`messaging.py`, `whatsapp.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`), v1 API (`v1.py`), MCP client and server (`mcp_client.py`, `mcp_http.py`, `mcp_server.py`, `mcp_oauth.py`), triggers and scheduler (`triggers.py`, `scheduler_loop.py`), approval (`approval.py`, `preapproval.py`, `preapproval_gate.py`), and run control (`run_control.py`).

## 4. Evaluation

The snapshot gives no benchmark numbers, accuracy figures, or speed claims, and this paper invents none. Evaluation here is therefore a description of what the snapshot shows Aidon can do, and of the mechanisms by which it checks its own work.

**What Aidon can do, per the snapshot.** Aidon accepts a goal in natural language in chat, on WhatsApp or Slack, or on the command line; interviews the user in Ask mode to produce a verified spec; researches sources and recalls past episodes and knowledge; plans as a DAG with dependencies, deliverables, and acceptance criteria; executes in a sandbox and verifies by code, repairing only failed steps up to three attempts; requires human approval before live actions, failing closed on timeout; executes only approved actions live, verifies again, and rolls back on failure; and persists eligible successful DAGs and skills for reuse on similar goals. It also drafts, sandbox-tests, and adopts tool plugins on human approval, and maintains a skill lifecycle in which only trusted skills enter plan prompts. Optional capabilities include image generation and editing, speech-to-text, segmentation for video editing, text-to-speech, web search, YouTube research, email and GitHub tools, browser automation via Playwright MCP, and social publishing.

**How correctness is checked.** The snapshot's evaluation mechanism is internal verification rather than external benchmarking: `verify_plan` checks deliverables and criteria against the workdir; the approval gate requires a human decision before live actions; the governor caps calls, tokens, and learns and fails closed; and the sandbox isolates execution before anything goes live. The snapshot also includes modules named `eval.py`, `benchmark.py`, `autonomy_metrics.py`, and `metrics.py` in `src/agentic/`, but the pinned snapshot provided here gives no results from them, and no measurements are reported in this paper.

**What is not measured.** The snapshot gives no measurement of plan quality, verification accuracy, repair success rate, token or time savings from reuse, or comparative performance against other agents. Claims in the README about saving tokens and calls through reuse are design intentions, not measured results in the snapshot.

## 5. Limitations

Aidon is marked experimental in the snapshot and is under active development. The README states that not all planned agentic capabilities are implemented yet, and that components continue to be tested as more features are added and deployed. The codebase was written from scratch during a ten-day hackathon (October 26 – November 4, 2026).

Specific limitations documented in the snapshot include:

- **Future items not yet built.** Procedural 3D game-asset generation beyond cube, sphere, and cylinder primitives; a dedicated live toolset as a subsystem distinct from sandbox tools; a stronger Tier-2 sandbox backend (spike, with Bubblewrap staying default until probes say otherwise); deterministic plan validation via a canonical plan format and cross-file validator; and a Biological Simulation Layer with a fruit fly connectome. These are listed as post-hackathon ideas, not present in the repository except for small parts of the first two.

- **Approval and autonomy trade-offs.** Human approval is required for consequential actions, and the approval card fails closed on timeout. This bounds autonomy by design: nothing unproven goes live.

- **Repair bound.** Only failed steps are repaired, at most three attempts. A goal that needs more repair than that is not guaranteed to complete.

- **Model verification is optional.** The model second opinion in verification is off by default; verification rests primarily on code-based checks.

- **Configuration dependence.** Integrations such as Fish Audio, Gmail, Slack, Tavily or SearXNG, YouTube Data API, and Modal require their own local configuration or credentials. Aidon has no central Aidon-hosted service; data stays on the user's machine except when Modal is selected for remote execution or an integration sends data to its provider.

- **No reported measurements.** The snapshot provides no benchmark numbers, accuracy figures, or speed claims, so the degree to which reuse saves tokens or calls, or to which verification catches errors, is not established by the snapshot.

## 6. Conclusion

Aidon is an experimental autonomous agent built around a simple idea: let the user state a goal in plain language, let the agent plan it as a DAG, prove it in a sandbox, and only then let a human approve what goes live. Its pipeline — mode selection, interview to a verified spec, research and recall, DAG planning, sandboxed execution, code-based verification with bounded repair, human approval that fails closed, live execution with verification and rollback, and learning from successful runs — is implemented across a modular codebase spanning goal loop, DAG, memory, sandbox, tools and plugins, and interfaces. The snapshot shows a working architecture for safe, verifiable goal execution, while also making clear that the system is still under development, with several planned capabilities not yet built and no external benchmark results reported.

## References

- Aidon README — the pinned snapshot's top-level documentation: overview, the four hackathon capabilities, models, supporting stack, layout, quickstart, and future items. Repository: OppaAI/Aidon.

- Aidon source tree (`TREE`) — the `src/` layout: `src/system/`, `src/agentic/`, `src/memory/`, `src/capabilities/`, `src/interface/`, and `src/social/`, as pinned at commit `5ecbbdec` (2026-11-04).

- Aidon core structure (`STRUCTURE`) — signatures (imports, classes, functions, no bodies) for 24 flow-critical files, including `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.

- Aidon documentation set referenced in the README: `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.