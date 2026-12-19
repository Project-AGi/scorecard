# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent for goal execution from a natural-language statement. A user gives one goal in chat, on WhatsApp or Slack, or on the command line, and Aidon selects a working mode, researches and recalls relevant information, constructs a plan as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria, executes the plan in a sandbox, verifies the results by code, repairs only failed steps, seeks human approval before live action, executes approved actions, and persists successful workflows for reuse.

The default mode is Plan mode; Ask mode conducts a guided interview to produce a verified specification, and Execute mode proceeds directly. The main agentic model is Muse Spark Open, with supporting models for chat, embeddings, routing, transcription, image generation, and segmentation. Memory combines SQLite with FAISS or Qdrant, and execution can use Modal Sandbox, Docker, subprocess, or SSH to a user-operated virtual machine. Aidon also supports creating and adopting new tools and skills after sandbox testing, scanning, and human approval. The snapshot reports no benchmark measurements, and Aidon remains experimental and under active development.

## Introduction

Many users want AI assistance with complex, multi-step tasks but do not know how to formulate effective prompts or guide an agent through planning, tool use, verification, and completion. Aidon addresses this gap by taking a goal expressed in plain natural language and carrying it through a structured execution loop: intake, research and recall, planning, sandboxed execution, verification, human approval, live execution, and learning.

The contribution described in the snapshot is an integrated system rather than a single model. Its components include a goal loop, a DAG representation and executor, a verifier that checks deliverables against criteria, a sandbox for isolated execution, an approval gate that fails closed on timeout, memory for episodes and knowledge, and a plugin and skill lifecycle that allows new capabilities to be tested before adoption. The codebase was written from scratch during the Meta Global AI Developer Hackathon, between October 26 and November 4, 2026, and is described as experimental and still under development.

## Related Work

Aidon belongs to the general class of autonomous or agentic systems that accept a user goal, decompose it into steps, use tools, and act over multiple turns. Within that class, Aidon distinguishes itself in the snapshot by combining several design choices in one system: a DAG plan with explicit deliverables and acceptance criteria; code-based verification rather than reliance on model assertion alone; sandboxed execution before live action; a human approval decision before consequential actions; and persistence of successful DAGs and skills so later goals can reuse and adapt them.

Other approaches to autonomous agents commonly emphasize planning, tool use, memory, or multi-agent coordination. Aidon also includes research with sourced facts, hybrid memory recall, an interview to a verified specification, and a lifecycle for tools and skills. The snapshot does not provide comparative studies against other systems, and no such comparison is claimed here. Aidon should be understood from its own snapshot: a hackathon-built, experimental implementation that integrates these mechanisms, rather than a system shown to outperform prior work on a measured benchmark.

## Method / Architecture

### System layout

Aidon is implemented in Python 3.12 or later, with code under `src/`, grouped by function:

- `src/system/` contains configuration, the model client, and `main.py`, the entry point.
- `src/agentic/` contains the goal loop, DAG construction and execution, planning, interview, research, validation, budgets, trace, adaptation, and verification.
- `src/memory/` contains memory stores, embeddings, knowledge base, experience, entity graph, and redaction.
- `src/capabilities/` contains sandbox and execution support, tools and plugins, search, voice, image, video, and other capability modules.
- `src/interface/` contains the WebUI, messaging, approval, API, MCP, triggers, and scheduler components.
- `src/social/` contains one-way social publishing and YouTube search, metadata, and transcript support.

The main entry point is `src/system/main.py`; it wires the `GoalRunner`, model client, sandbox, and runtime helpers together. Configuration is loaded from the environment and `.env`, with the Aidon home directory holding configuration and data. Aidon has no central Aidon-hosted service: the application and WebUI run on the user's own computer or server.

### Models and supporting services

The main agentic model is Muse Spark Open, served through the Baseten API. It is used for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases may use a fast model tier.

Supporting components include:

- Llama 3.2, served locally through Ollama, for front-end chat turns.
- Clef 9B, served through Modal, for compact routing and ranking decisions, including intent routing and workflow selection.
- Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch, for text and image embeddings.
- Muse Voice Transcribe for speech-to-text.
- Muse Image 1.0 for image generation and editing, through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware.
- SAM, via the Meta Model API Responses API, for segmentation in video editing.
- Fish Audio for text-to-speech.
- Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation; FFmpeg and Pillow for video and image processing.

Aidon also supports Modal for remote sandbox and Clef inference, Docker and Bubblewrap for local execution, and SSH to a virtual machine already operated by the owner.

### Goal-execution pipeline

The pipeline proceeds from the user's goal to completion in the following order.

**1. Mode selection and intake.** The user gives a goal in plain language in chat, on WhatsApp or Slack, or on the command line. Plan mode is the default. In Ask mode, `InterviewRunner` conducts a conversational interview to fill in missing details and produce a verified specification, using `Spec` and the spec-sheet parsing in `src/agentic/spec.py`. An attached spec sheet can also provide requirements. Execute mode runs straight through.

**2. Research and recall.** Before planning, Aidon gathers context from two sources. First, research: the `Researcher` fetches sources and builds a `ResearchReport` with facts tied to source excerpts, so a claim is supported by a source rather than asserted by the model. Second, recall: the `Memory` system retrieves relevant past episodes and knowledge using hybrid search over dense and sparse vectors. The planning context also draws on failure lessons, trusted skills, and any previously learned DAGs.

**3. Planning as a DAG.** The planner constructs a plan as a `DAG` of `DAGNode` objects in `src/agentic/dag.py`. Each step carries dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. The `DAG` supports validation, topological ordering, modification, reordering, and conversion to plan steps. If a step fails during execution, `PlanningMixin` can research and replan.

**4. Sandboxed execution.** The `GoalRunner` executes the plan through the `Sandbox` in `src/capabilities/sandbox.py`, which runs commands in an isolated workdir with resource limits and configurable isolation backends: Modal Sandbox, Docker, subprocess, or SSH to a user-operated VM. Tools available in the loop are registered in `ToolRegistry` in `src/capabilities/tools.py`, confined to the workdir. The `DAGExecutor` supports checkpointing and crash-resume, executing nodes in dependency order or in parallel.

**5. Verification by code.** After each step and after the plan, the verifier in `src/agentic/verify.py` checks deliverables against criteria: file existence and content, ledger totals, currency amounts, requested items, and exact content. Verification is evidence-based, not assertion-based. An optional model second opinion exists but is off by default.

**6. Repair of failed steps only.** If verification fails, only the failed steps are repaired, with at most 3 attempts, rather than replanning the whole goal from scratch. The plan-run coordinator in `src/agentic/plan_run.py` manages plan-wide validation, repair, and execution.

**7. Human approval before live action.** Every consequential action passes through `ApprovalGate` in `src/interface/approval.py`. The gate presents one decision card before any live action, and it fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack. Nothing unproven goes live.

**8. Live execution and rollback.** Only approved actions are executed live. If live execution fails, rollback is applied. The execution backend may be the sandbox, Docker, Modal, or SSH, depending on configuration.

**9. Learning and reuse.** Eligible successful workflows are saved as DAGs in the `DagStore` and as experiences in memory. Later goals can recall and adapt them with `adapt_dag`, `adapt_experience`, and `compose_dags`, reusing structure instead of planning from scratch. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts. Tools and skills can also be created: a tool plugin is a directory with a manifest and module files, tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable in the current run and every later goal.

### Governance, budgets, and trace

The `Governor` enforces file-based caps on calls, tokens, and learns, failing closed when exceeded. Budgets, elapsed time, and run statistics are tracked in `run_types.py` and related modules. The system also records a trace of each run for inspection.

## Evaluation

The snapshot provides a functional description of what Aidon can do, but it provides no benchmark results, accuracy figures, or speed claims. No measurements of task success rate, token use, latency, or comparison against other systems are given in the snapshot, and none are claimed here.

What can be evaluated from the snapshot is the presence and wiring of the mechanisms described above:

- **Goal intake and specification.** Plan mode, Ask mode with interview to a verified spec, attached spec sheets, and Execute mode are all present in the code and documented in the README.
- **Research and recall.** The `Researcher`, `ResearchReport`, and hybrid memory stores are present, with the design intent that facts come from source excerpts.
- **DAG planning and execution.** The `DAG`, `DAGExecutor`, and checkpoint/resume logic are present.
- **Sandboxed execution and verification.** The `Sandbox`, `ToolRegistry`, and `verify.py` are present, with repair limited to at most 3 attempts for failed steps.
- **Human approval.** The `ApprovalGate` is present and fails closed on timeout.
- **Learning and adaptation.** The `DagStore`, `adapt.py`, `learn_cycle.py`, and skill lifecycle modules are present.
- **Interfaces.** The WebUI, command-line chat, WhatsApp, Slack, v1 API, and MCP components are present.

The README notes a 3-minute demo video was planned, with a placeholder link, and describes the system as experimental and under active development. Because the snapshot contains no measured evaluation, the honest evaluation statement is that Aidon's capabilities are described as implemented mechanisms in the snapshot, not as measured performance.

## Limitations

Aidon is experimental, built during a 10-day hackathon, and not all planned agentic capabilities are implemented yet. The snapshot lists the following as future, post-hackathon items not yet built:

- Procedural 3D game-asset generation: primitive shapes exist, but arbitrary meshes such as a crate, chair, or sword are not yet usable.
- A dedicated live toolset as a distinct subsystem from sandbox tools; individual live tools exist, but the dedicated toolset does not.
- A stronger sandbox backend (Tier-2) behind the isolation seam; Bubblewrap remains the default until probes indicate otherwise.
- Deterministic plan validation: a canonical plan format plus a cross-file validator so plan, ledger, and deliverables must agree by code before approval.
- A Biological Simulation Layer with a fruit fly connectome: an open research direction, not a built component.

Other limitations are inherent in the design. Approval is required before live action, so autonomy is bounded by human consent. Repair is bounded at 3 attempts. The model verifier is off by default. The system depends on external services — Baseten, Modal, Ollama, Fish Audio, and optional APIs — whose availability and configuration affect operation. Memory backend selection falls back through SQLite+FAISS, Qdrant, and plain SQLite, and the choice affects recall behavior. Finally, the snapshot gives no measurements, so the system's effectiveness on real goals beyond the demo is not quantified in the snapshot.

## Conclusion

Aidon is an experimental, hackathon-built autonomous agent that takes a natural-language goal through mode selection, interview to a verified spec when needed, research and recall, DAG planning, sandboxed execution, code-based verification, bounded repair, human approval, live execution, and learning. Its contribution is the integration of these mechanisms into one goal-execution loop, with tools and skills that can be created, tested, scanned, and adopted under human approval, and with successful workflows persisted for reuse. The snapshot reports no benchmark numbers, and Aidon remains under active development.

## References

- Aidon repository, `OppaAI/Aidon`, pinned snapshot at commit `5ecbbdec` (2026-11-04).
- Aidon README — project overview, hackathon capabilities, models, supporting stack, layout, and future work.
- `src/` tree and structure snapshot — the 24 flow-critical files, including `src/system/main.py`, `src/agentic/loop.py`, `src/agentic/dag.py`, `src/agentic/dag_executor.py`, `src/agentic/verify.py`, `src/capabilities/sandbox.py`, `src/interface/approval.py`, and `src/memory/memory.py`.
- Aidon documentation: `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.
- Aidon DeepWiki documentation index, as linked from the README.