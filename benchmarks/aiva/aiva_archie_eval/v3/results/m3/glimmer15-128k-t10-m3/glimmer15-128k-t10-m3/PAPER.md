# Aidon: A Human-in-the-Loop Autonomous Agent for Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent that accepts a goal in plain natural language and attempts to carry it through planning, sandboxed execution, verification, human approval, live execution, and learning. The system is built around a goal-execution loop in which an initial goal is interpreted through Plan, Ask, or Execute modes, researched and recalled from prior episodes, represented as a directed acyclic graph (DAG) of steps with deliverables and acceptance criteria, executed in a sandbox, verified against evidence, repaired only where steps fail, and approved by a human before any live action. After successful runs, eligible workflows and skills are persisted for recall and adaptation to similar goals. Aidon uses Muse Spark Open for agentic reasoning, Llama 3.2 for front-end chat, and a supporting stack including Clef 9B for routing decisions, EmbeddingGemma 2 with SQLite/FAISS or Qdrant memory, Modal and Docker sandboxes, and optional tools for search, image generation, speech transcription, and related capabilities. The snapshot from which this paper is written is an experimental, hackathon-built system under active development; no benchmark measurements are reported in that snapshot.

## 1. Introduction

Many people who want to use AI for complex tasks do not know how to write effective prompts or guide an agent through the necessary steps. Aidon addresses this problem by letting a user state a goal in natural language — in chat, on WhatsApp or Slack, or on the command line — and by having the agent itself work out a workflow for completing that goal.

The central claim of the Aidon design is that autonomy should not outrun consent or evidence. Consequential actions pass through human review and approval before they go live. Work runs first in a sandbox, is verified by code, and only failed steps are repaired, at most three attempts. The approval mechanism fails closed on timeout. Plans are represented as DAGs rather than loose lists, so dependencies and the meaning of “done” for each step are explicit through deliverables and acceptance criteria.

Aidon was built from scratch between October 26 and November 4, 2026, for the Meta Global AI Developer Hackathon, and the repository describes it as still under active development, with not all planned agentic capabilities implemented yet. This paper describes the system as pinned in that snapshot, without adding components, connections, or capabilities beyond it.

The contributions described in the snapshot are:

1. A natural-language and interview-based input path, including Plan mode by default and Ask mode for a guided interview that produces a verified specification before planning.
2. A DAG-based goal-execution pipeline with sandbox execution, code-based verification, bounded repair, and human approval before live action.
3. A mechanism for growing capabilities through tools, skills, and plugins that are drafted, sandbox-tested, scanned, and adopted only on human approval.
4. A learning loop in which eligible successful workflows are saved and recalled and adapted to similar goals.

## 2. Related Work

Autonomous agents are commonly described in terms of a loop of perceiving a goal, planning actions, executing tools, and observing results. Aidon is presented as an instance of this general pattern, not as a replacement for any particular prior system. Its design combines several widely used ideas: natural-language interfaces, retrieval over past experience, structured plans, sandboxed tool execution, and human oversight.

Relative to a purely prompt-driven assistant, Aidon attempts to make the workflow explicit and checkable. Instead of relying on a single response, it separates specification, planning, execution, verification, approval, and learning into distinct stages, each represented by modules in the snapshot. Relative to fully autonomous execution, Aidon constrains autonomy: live actions require approval, the approval card fails closed on timeout, and sandbox verification precedes live execution.

Relative to agents that treat memory as a simple history buffer, Aidon uses a structured memory system with episodic and knowledge collections, embeddings, and hybrid recall, and it persists successful workflows as DAGs that can be adapted rather than replayed blindly.

This paper makes no claim that these ideas are novel in general. The contribution claimed in the snapshot is their combination in a single, locally runnable system built around Meta models and supporting services, with explicit safety boundaries. No citations to specific prior papers are given, because the snapshot provides none and this paper does not invent them.

## 3. Method

### 3.1 Overview

Aidon is organized in `src/` into five groups:

- `src/system/` — configuration, model clients, and the entry point.
- `src/agentic/` — the goal loop, DAG handling, interview, validation, budgets, trace, and research.
- `src/memory/` — memory stores, embeddings, application records, entity graph, knowledge base, experience, and redaction.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, image, video, and other capabilities.
- `src/interface/` — WebUI, messaging, API, MCP, triggers, scheduler, approval, and run control.

The entry point is `src/system/main.py`, which wires together the `GoalRunner`, the model client, the `Sandbox`, goal tools, and runtime helpers. Configuration is loaded from the environment and a `.env` file by `src/system/config.py`. The model client in `src/system/model_client.py` provides one interface behind which HTTP, native, Meta Model API, and fake clients can be used.

### 3.2 Goal-Execution Pipeline

The pipeline below follows the order given in the README and the flow-critical modules.

**Step 1: Choose a mode and capture the goal.** Plan mode is the default. In Plan mode, the user states a goal directly. In Ask mode, the `InterviewRunner` in `src/agentic/interview.py` conducts a guided interview in chat, turning answers into a verified spec before planning. A user may also attach a spec sheet, which is parsed by `src/agentic/spec.py` into a `Spec` object with `verify()`, `spec_sheet()`, and `spec_sheet_md()` helpers. Execute mode runs straight through. The same conversation surface works in the WebUI, on WhatsApp or Slack, or on the command line.

**Step 2: Research and recall.** Before planning, Aidon gathers context. The `Researcher` in `src/agentic/research.py` fetches sources and produces a `ResearchReport` of facts with sources, intended so that claims are grounded in source excerpts rather than model assertion. The `Memory` system in `src/memory/memory.py` supports hybrid recall over episodic and knowledge collections, using embeddings from EmbeddingGemma 2 and stores backed by SQLite with optional FAISS, or Qdrant. The `PlanningMixin` in `src/agentic/planning.py` builds memory context and failure-lesson notes for the planner. Research may use web search (Tavily or SearXNG) and YouTube search, metadata, and transcripts, where configured.

**Step 3: Plan as a DAG.** The planner constructs a plan of steps, deliverables, and acceptance criteria. Plans are represented as a DAG in `src/agentic/dag.py`, with `DAGNode` and `DAG` classes supporting add, remove, modify, reorder, validation, topological ordering, and conversion to plan steps. `PlanningMixin._research_and_replan` supports replanning after research. The `GoalRunner` in `src/agentic/loop.py` coordinates the overall run, including composing plans from recalled experiences and proposing join steps when multiple DAGs are combined.

**Step 4: Execute in a sandbox.** The `Sandbox` in `src/capabilities/sandbox.py` runs a command in an isolated workdir with resource limits. Backends include Modal Sandbox, Docker, subprocess, Bubblewrap, and, over SSH, a virtual machine the owner already operates. The `DAGExecutor` in `src/agentic/dag_executor.py` executes DAG nodes with crash-resume checkpoints and parallel execution. The `ToolRegistry` in `src/capabilities/tools.py` exposes the sandbox tools the loop executes directly.

**Step 5: Verify by code, with bounded repair.** `src/agentic/verify.py` provides `verify_plan`, which checks deliverables and criteria against evidence in the workdir — for example, extracting text from PDFs or office files, checking currency totals, and checking requested content criteria. An optional model second opinion exists but is off by default. The `PlanRunMixin` in `src/agentic/plan_run.py` coordinates plan-wide validation, repair, and execution. Only failed steps are repaired, at most three attempts.

**Step 6: Approve before live action.** The `ApprovalGate` in `src/interface/approval.py` presents one decision card before any live action. The gate fails closed on timeout. Approvals may also be given by replying “approve” or “reject” on WhatsApp or Slack. The `Governor` in `src/agentic/governor.py` enforces file-based caps on calls, tokens, and learns, failing closed when caps are exceeded.

**Step 7: Execute only what was approved, live.** After approval, only the approved actions are executed live, then verified, with rollback on failure. This stage uses the same tool and plugin infrastructure as the sandbox stage, gated by the approval decision.

**Step 8: Learn.** Eligible successful workflows are persisted. The `DagStore` in `src/agentic/dag_store.py` saves DAGs for the WebUI editor and recall. `src/agentic/adapt.py` generalizes nodes from a past experience and instantiates a template for a new goal, so a recalled workflow is adapted rather than replayed blindly. The `learn_cycle.py` module runs an idle self-improvement cycle over the skill library. New skills follow a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts.

### 3.3 Models and Supporting Stack

The main agentic model is Muse Spark Open, served through the Baseten API, used for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases may use a fast model tier.

The front-end chat model is Llama 3.2, served through local Ollama. Muse Image 1.0 generates and edits images through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware. Muse Voice Transcribe provides speech-to-text. SAM is used for video-editing segmentation via the Meta Model API Responses API.

Supporting components include Clef 9B, served through Modal, for compact routing and ranking decisions including intent routing and workflow selection; EmbeddingGemma 2 for text and image embeddings; Fish Audio for text-to-speech; and optional integrations for Gmail, Slack, Playwright MCP for browser automation, Three.js and three-vrm for an optional 3D avatar viewer, and FFmpeg and Pillow for video and image processing. Aidon has no central Aidon-hosted service; the app and WebUI run on the user’s own computer or server.

### 3.4 Growing Capabilities: Tools, Skills, and Plugins

A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. This is implemented by `PluginRegistry` in `src/capabilities/plugins.py`, which loads, preflights, scans, and adopts plugins, and by `src/capabilities/skill_lifecycle.py`, which tracks skill and plugin lifecycle state and a governor check.

## 4. Evaluation

The snapshot provides no benchmark numbers, accuracy figures, or speed claims, and this paper invents none. Evaluation here is therefore a description of what the snapshot contains and what it does not measure.

**What the snapshot contains.** The repository includes a complete source tree with the modules described above, a WebUI and CLI launch path (`./launch.sh`, `./launch.sh --cli`, `./launch.sh goal "..."`), and documentation guides for features, installation, configuration, usage, security, architecture, and roadmap. The flow-critical files expose the expected interfaces: a `GoalRunner.run()` that takes a goal, spec, research report, and live actions; an `InterviewRunner` that starts from a message and saves a spec; a `Researcher.research()` that returns a report; a `DAG` with validation and topological ordering; a `DAGExecutor` with checkpointed execution; a `verify_plan()` function; a `Sandbox.run()` method; and an `ApprovalGate.ask()` method.

**What can be observed from the snapshot alone.** A reader can verify that the pipeline stages exist as code, that verification is implemented against workdir evidence, that repair is bounded, that approval fails closed on timeout, that memory supports hybrid recall, and that successful workflows can be stored and adapted. The snapshot also documents that the demo uses Meta’s Model API at runtime for Muse Spark reasoning and optional Muse Image and transcription.

**What is not measured.** The snapshot reports no task-success rates, no comparison against baselines, no latency or token measurements, no human-study results, and no accuracy figures for verification, recall, or planning. The status badge in the README is “experimental.” Any quantitative claim about Aidon’s effectiveness would go beyond the evidence in the snapshot.

## 5. Limitations

The following limitations are grounded in the snapshot.

**Experimental and incomplete.** Aidon was built during a ten-day hackathon, is under active development, and not all planned agentic capabilities are implemented yet. The README lists future items that are not in the repository: procedural 3D game-asset generation beyond cube, sphere, and cylinder primitives; a dedicated live toolset distinct from sandbox tools; a stronger sandbox backend spike; deterministic plan validation with a canonical plan format; and a biological simulation layer. Small parts of the first two exist, but the full items are not built, not demoed, and not part of this paper.

**Bounded autonomy.** Repair is limited to at most three attempts, only failed steps are repaired, and the model verifier is off by default. The governor caps calls, tokens, and learns. These bounds are design choices in the snapshot, not evidence that larger bounds would work.

**Human dependence.** The system depends on human approval for live actions, plugin adoption, and image generation. The approval gate fails closed on timeout, so a run may stop rather than proceed unattended. This is intentional in the design, but it limits fully unattended operation.

**Configuration and external dependencies.** Aidon requires local configuration, API keys, and, where used, external services such as Modal, Baseten, Ollama, Fish Audio, Gmail, Slack, and YouTube. When Modal is selected, the configured sandbox workdir is sent to Modal; integrations send the data required for that feature to their providers. Keys remain in local configuration outside the repository.

**Verification scope.** `verify_plan` checks deliverables and criteria against workdir evidence, including file contents and currency totals. It does not, in the snapshot, guarantee correctness of open-ended goals whose acceptance criteria cannot be checked by code.

## 6. Conclusion

Aidon is a human-in-the-loop autonomous agent that turns a natural-language goal into a verified specification, a DAG plan, a sandboxed and verified execution, a human-approved live action, and a reusable learned workflow. Its distinctive design choices are that plans are DAGs with explicit deliverables and criteria, that verification is by code against evidence, that only failed steps are repaired, that approval fails closed, and that successful workflows are adapted rather than replayed blindly. The snapshot shows a working, experimental implementation of this loop, but also shows that it is incomplete, unmeasured by benchmarks in the snapshot, and dependent on human approval and external services. The contribution is therefore best read as a concrete, inspectable architecture for safe, verifiable goal execution, not as a proven performance result.

## References

[1] Aidon Repository. OppaAI/Aidon, commit 5ecbbdec, 2026-11-04. The pinned snapshot used for this paper, including README, source tree, and flow-critical file signatures.

[2] Aidon README. Description of the four hackathon capabilities, the seven-step goal pipeline, models, supporting stack, layout, and future work.

[3] Aidon Source Tree (TREE). `src/` layout: `src/system/`, `src/agentic/`, `src/memory/`, `src/capabilities/`, `src/interface/`, `src/social/`.

[4] Aidon Core Structure (STRUCTURE). Signatures for the 24 flow-critical files, including `src/system/main.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/dag.py`, `src/agentic/dag_executor.py`, `src/agentic/verify.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/memory/memory.py`, `src/interface/approval.py`, and `src/agentic/governor.py`.

[5] Aidon Documentation. `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`, as listed in the README.