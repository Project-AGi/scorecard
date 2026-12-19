# Aidon: A Human-Gated Autonomous Agent for Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent that takes a goal expressed in plain natural language and carries it through planning, sandboxed execution, verification, human approval, live execution, and learning. The system is entered through a WebUI, a conversational command-line interface, or messaging surfaces including WhatsApp and Slack. Plan mode is the default; Ask mode conducts an interview that produces a verified specification before planning, while an attached specification sheet or Execute mode provides alternative entry points. Aidon represents work as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, executes steps in isolated backends such as Modal Sandbox, Docker, subprocess, or a virtual machine over SSH, and verifies deliverables by code rather than by assertion alone. Consequential live actions require human approval through a gate that fails closed on timeout. Successful workflows and trusted skills are persisted so later, similar goals can recall and adapt them. Aidon also supports creation of tools and plugins that are tested in a sandbox, scanned, and adopted only on human approval. The snapshot describes Aidon as experimental and under active development following a ten-day hackathon build; it provides no benchmark measurements.

## 1. Introduction

Many users want AI assistance with complex, multi-step tasks but do not know how to formulate effective prompts or guide an agent through the necessary steps. Aidon addresses this problem by allowing a user to state a goal in natural language and by making the agent responsible for the subsequent workflow: understanding the goal, researching relevant information, constructing a plan, executing it safely, verifying the result, obtaining approval before live action, and learning from successful runs.

The contribution described in the snapshot is a complete, integrated goal-execution loop rather than a single model or interface. Its principal elements are:

1. Natural-language and interview-based input, including a verified specification produced in Ask mode.
2. Research and hybrid recall over past episodes and knowledge, with facts constrained by source excerpts.
3. Planning as a directed acyclic graph (DAG) with dependencies, deliverables, and acceptance criteria.
4. Sandboxed execution with code-based verification and bounded repair of failed steps.
5. Human approval before live action, with verification and rollback on failure.
6. Persistence of successful DAGs and skills for reuse and adaptation on later goals.
7. Governed creation of tools, skills, and plugins through sandbox testing, scanning, and human adoption.

Aidon is presented as a locally run application with no central Aidon-hosted service. Its configuration, memory, and sandbox options may keep data on the user's own computer or server, subject to the providers selected for remote execution and integrations.

## 2. Related Work

Autonomous agents are commonly described in terms of planning, tool use, memory, and interaction with external systems. Aidon's design combines these familiar concerns in a particular arrangement: a model-driven goal loop, a DAG representation of work, sandboxed execution, and a human approval gate before live effects.

Aidon differs in emphasis from a purely conversational assistant, because its central object is not a single response but a sequence of verifiable steps leading to deliverables. It differs from a purely scripted workflow system, because plans are generated and adapted for a goal, past experiences can be recalled and adapted, and new tools or skills may be drafted and tested. It also differs from an unrestricted autonomous executor, because consequential actions are mediated by approval, budgets, and verification.

The snapshot does not provide a systematic comparison with other agent frameworks or prior systems, and this paper therefore makes no comparative performance claims. Related approaches in general include model-based planning, retrieval-augmented memory, sandboxed code execution, and human-in-the-loop approval. Aidon's snapshot instantiates these ideas in its own modules: `GoalRunner` for the goal loop, `DAG` and `DAGExecutor` for structured execution, `Memory` for recall, `Sandbox` for isolation, and `ApprovalGate` for human decision-making.

## 3. Method

### 3.1 Entry and Configuration

The command-line entry point is `src/system/main.py`. It exposes commands including a WebUI launch and a goal command. Configuration is loaded by `Config` in `src/system/config.py` from the environment and a `.env` file under the Aidon home. Runtime construction helpers in `src/system/runtime.py` assemble components shared by the command line and service startup, including the approval gate, sandbox, governor, memory, researcher, and deep researcher.

Model access is abstracted by `ModelClient` in `src/system/model_client.py`. Implementations include HTTP, native, and Meta Model API clients, together with `FakeClient` for testing. The snapshot identifies Muse Spark Open, served through Baseten, as the main agentic model for reasoning, interviewing, planning and DAG construction, adaptation, repair, and verification. Llama 3.2 through local Ollama handles lightweight front-end chat, Muse Image 1.0 provides optional image generation and editing, Muse Voice Transcribe provides speech-to-text, SAM is used for segmentation in video editing, Clef 9B handles compact routing and ranking decisions, and Google EmbeddingGemma 2 provides embeddings for memory.

### 3.2 Mode Selection and Specification

Aidon chooses a mode before execution. Plan mode is the default. In Ask mode, `InterviewRunner` in `src/agentic/interview.py` conducts an interview in chat to fill missing details and produce a verified specification. The `Spec` model in `src/agentic/spec.py` represents the specification, supports conversion to and from dictionaries, verification, and Markdown sheet rendering; `parse_spec_sheet` reads an attached specification sheet. Execute mode runs directly through the goal loop. The same conversation model is described for chat, WhatsApp, Slack, and the command line.

### 3.3 Research and Recall

Before planning, Aidon performs research and recall. `Researcher` in `src/agentic/research.py` fetches sources and produces a `ResearchReport` with `Source` records. The design states that facts should come from source excerpts rather than model assertion. Research integrations named in the snapshot include web search through Tavily or SearXNG and YouTube search, metadata, and transcripts through the YouTube Data API.

Recall uses `Memory` in `src/memory/memory.py`. Memory records episodic and knowledge points, supports recall over collections, and can use SQLite with FAISS or Qdrant backends. `stores.py` provides `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore`, and an in-memory store, with hybrid ranking combining dense and sparse signals. The snapshot states that automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite plus FAISS and falls back to Qdrant, then plain SQLite; `AIDON_MEMORY_BACKEND` can force a backend. Past experiences, including DAGs, are recalled and adapted rather than replayed blindly.

### 3.4 Planning as a DAG

Planning is performed by `PlanningMixin` in `src/agentic/planning.py`, which includes `_plan`, research-and-replan, memory context, and failure-lesson notes. The resulting plan is represented as a DAG in `src/agentic/dag.py`. `DAGNode` and `DAG` support adding, removing, modifying, and reordering nodes, validation, topological ordering, conversion to plan steps, and computation of dependency levels. `adapt_dag`, `compose_dags`, and `combine_dags` support adapting, composing, and joining DAGs.

`adapt.py` generalizes nodes from an old goal, instantiates templates for a new goal, and adapts tools and skills from prior experience. `dag_store.py` provides `DagStore`, a file-based library for saving, listing, retrieving, learning, and deleting DAGs for reuse.

### 3.5 Sandboxed Execution

Execution is coordinated by `GoalRunner` in `src/agentic/loop.py`, together with mixins for planning, plan execution, tool dispatch, and run finalization. `PlanRunMixin` in `src/agentic/plan_run.py` coordinates plan-wide validation, repair, and execution. `DAGExecutor` in `src/agentic/dag_executor.py` executes a DAG with checkpoints for crash-resume and supports parallel execution.

Commands run through `Sandbox` in `src/capabilities/sandbox.py`, which runs a command in an isolated workdir and reports isolation status. Backends named in the snapshot are Modal Sandbox, Docker, subprocess, Bubblewrap, and SSH to a user-operated virtual machine. `ToolRegistry` in `src/capabilities/tools.py` provides the sandbox tools that the loop executes directly, confined to the workdir.

### 3.6 Verification and Repair

Verification is performed by `verify_plan` in `src/agentic/verify.py`, which checks deliverables against criteria using evidence from files, including text extraction from documents, office files, and PDFs, and checks for budget, currency, shopping-item, and exact-content criteria. An optional model second opinion exists but is off by default. Failed steps are repaired individually, at most three attempts. `Governor` in `src/agentic/governor.py` enforces file-based caps on calls, tokens, and learns, failing closed. Budgets, trace, and related controls are represented in modules including `budgets.py`, `trace.py`, and `run_types.py`.

### 3.7 Human Approval and Live Execution

Before any live action, the `ApprovalGate` in `src/interface/approval.py` asks a human for a decision. The gate is described as failing closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack. Only approved actions proceed to live execution. Live execution is followed by verification, with rollback on failure. The snapshot also describes pre-approval and run-control interfaces in `src/interface/`.

### 3.8 Learning, Skills, and Plugins

After a successful run, Aidon persists the DAG and new skills so a later similar goal can reuse and adapt them. `learn_cycle.py` provides an idle self-improvement cycle over the skill library. `skill_lifecycle.py` provides a lifecycle store with states, success and failure recording, and a per-day learn governor.

Tool and plugin creation follows a governed path. A tool plugin is a directory containing a manifest and module files. `PluginRegistry` in `src/capabilities/plugins.py` loads plugins, exposes their tools and skills, and adopts a plugin after preflight. Preflight includes `scan_plugin` and adoption-gate checks for unsafe patterns and secrets. A plugin is tested in the sandbox first, scanned, and adopted only on human approval; after adoption, its tools are usable in the current run and later goals. Skills follow a candidate, validated, trusted lifecycle, and only trusted skills enter plan prompts.

### 3.9 Interfaces

The WebUI is served at `http://127.0.0.1:8765/` when launched with `./launch.sh`. Interfaces include the WebUI, command-line chat, WhatsApp, Slack, a v1 API, and Model Context Protocol (MCP) support. Supporting capabilities include email, GitHub, search, voice, image generation, charts, documents, video, Unity, Playwright MCP, SAM, and social publishing. These integrations require their own configuration or credentials when used.

## 4. Evaluation

The snapshot evaluates Aidon by describing its intended capabilities and its implementation structure, not by reporting measurements. No benchmark numbers, accuracy figures, speed claims, token counts, or comparative results are provided in the snapshot, and none are claimed here.

From the snapshot alone, the following capabilities are described:

- A user can give a goal in plain language through the WebUI, command-line chat, WhatsApp, or Slack, with Plan mode as the default.
- Ask mode can interview the user and produce a verified specification; an attached specification sheet can also supply requirements.
- Research and recall are integrated into the goal loop, with source-based facts and hybrid memory recall.
- Plans are DAGs with dependencies, deliverables, and acceptance criteria.
- Execution occurs in a sandbox, with code-based verification and repair of failed steps, at most three attempts.
- Live actions require human approval through a fail-closed gate.
- Successful workflows can be saved as DAGs and recalled and adapted for similar goals.
- Tools and plugins can be drafted, sandbox-tested, scanned, and adopted on human approval; skills progress through candidate, validated, and trusted states.
- The system supports optional image generation, speech-to-text, text-to-speech, video and image processing, and selected integrations such as Gmail, Slack, GitHub, and YouTube.

The snapshot states that Aidon was built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and that it is still under active development. It does not report how many goals were completed successfully, how often verification passed, how often repair succeeded, or how much time or tokens were saved by reuse. Any such claim would require measurements not present in the snapshot.

## 5. Limitations

Aidon is marked experimental in the snapshot. The README states that not all planned agentic capabilities are implemented yet and that components continue to be tested as features are added. Several limitations are explicit:

- Procedural 3D game-asset generation is incomplete: cube, sphere, and cylinder primitives exist, but a request for an arbitrary crate, chair, or sword yields no usable mesh yet.
- A dedicated live toolset is not yet a subsystem distinct from sandbox tools, although individual live tools such as YouTube and webcam exist.
- A stronger Tier-2 sandbox backend is a spike; Bubblewrap remains the default until probes indicate otherwise.
- Deterministic plan validation is not yet implemented: a canonical plan format and cross-file validator, so plan, ledger, and deliverables must agree by code before approval, remain future work.
- A Biological Simulation Layer with a fruit-fly connectome is a long-term, post-hackathon research idea, not a present capability.

Other limitations follow from the design. The optional model second opinion for verification is off by default. Approval is required for consequential actions, so autonomy is intentionally bounded by human consent. Remote execution through Modal sends the configured sandbox workdir to Modal, and integrations such as Fish Audio, Gmail, and Slack send data required for their features to their providers; keys remain in local Aidon configuration. The snapshot provides no evidence about robustness across domains, failure rates, or performance relative to other agents.

## 6. Conclusion

Aidon contributes an integrated, human-gated goal-execution loop: natural-language input and interview-based specification, research and memory recall, DAG planning, sandboxed execution, code-based verification with bounded repair, fail-closed human approval, live execution with rollback, and learning from successful runs. Its governed tool, skill, and plugin lifecycle extends the same principle to capability growth. The snapshot presents Aidon as an experimental hackathon system whose architecture is substantially present but whose evaluation is descriptive rather than measured, and whose future work includes stronger sandbox isolation, deterministic plan validation, and a dedicated live toolset.

## References

[1] Aidon Repository. OppaAI/Aidon, pinned snapshot commit `5ecbbdec`, 2026-11-04. README, source tree, and core structure signatures.

[2] Aidon README. Project overview, hackathon capabilities, quickstart, model stack, layout, and future work.

[3] Aidon Documentation: `docs/FEATURES.md`. The four hackathon capabilities and workflow diagrams.

[4] Aidon Documentation: `docs/ARCHITECTURE.md`. Run order, components, storage, and security boundaries.

[5] Aidon Documentation: `docs/USAGE.md`. WebUI and messaging, core loop, specification sheet, tools and plugins, triggers, research and live execution, budgets, trace, v1 API, and MCP.

[6] Aidon Documentation: `docs/CONFIGURATION.md`. Models, `.env`, and the Aidon home.

[7] Aidon Documentation: `docs/INSTALLATION.md`. Prerequisites, setup, and launch.

[8] Aidon Documentation: `docs/SECURITY.md`. Trust boundaries and safe operation.

[9] Aidon Documentation: `docs/ROADMAP.md`. What is built, what is not built yet, and what is post-hackathon.

[10] Aidon Source Tree (`src/`). Modules for the goal loop, DAG, memory, sandbox, approval, plugins, interfaces, and capabilities.

[11] Aidon Core Structure (v1 snapshot). Signatures for `main.py`, `model_client.py`, `config.py`, `runtime.py`, `loop.py`, `interview.py`, `spec.py`, `research.py`, `planning.py`, `dag.py`, `adapt.py`, `dag_executor.py`, `plan_run.py`, `verify.py`, `dag_store.py`, `learn_cycle.py`, `governor.py`, `memory.py`, `stores.py`, `sandbox.py`, `tools.py`, `plugins.py`, `skill_lifecycle.py`, and `approval.py`.