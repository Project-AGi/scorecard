# Aidon: A Human-in-the-Loop Autonomous Agent for Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, for safe, verifiable goal execution. A user states a goal in plain natural language through a WebUI, a command-line interface, WhatsApp, or Slack. Aidon then chooses a working mode, researches and recalls relevant information, constructs a plan as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria, executes the plan first in a sandbox, verifies results by code, repairs only failed steps, and requests human approval before any live action. After approval, it executes the approved live actions, verifies them, and rolls back on failure. Successful workflows are persisted as DAGs and skills so that similar later goals can reuse and adapt them.

The main agentic reasoning model is Muse Spark Open, served through the Baseten API. Supporting components include Llama 3.2 through local Ollama for front-end chat, Clef 9B through Modal for routing decisions, EmbeddingGemma 2 for embeddings, SQLite with FAISS or Qdrant for memory, and Modal, Docker, Bubblewrap, subprocess, or SSH-based execution backends. Aidon is experimental and under active development; the snapshot reports no benchmark measurements, accuracy figures, or speed claims.

## 1. Introduction

Many people want AI assistance with complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this problem by letting users express a goal in natural language and having the agent plan, build the capabilities it needs, and validate its work.

The snapshot presents four intended capabilities:

1. **Natural-language and interview input.** Aidon understands goals in plain language and can interview the user to fill in missing details. Plan mode is the default; Ask mode provides a guided interview that produces a verified spec before planning. The same conversation can work in chat, on WhatsApp or Slack, or on the command line.
2. **Growth of capabilities through tools and skills.** Aidon can draft, sandbox-test, scan, and adopt tools and skills that plug into its workflows. A tool plugin is a directory with a manifest and module files. Skills follow a candidate, validated, and trusted lifecycle, and only trusted skills enter plan prompts.
3. **Human decision-making for consequential actions.** Every consequential action passes through human review and approval before going live. Work runs in a sandbox first, is verified by code, and only failed steps are repaired, at most 3 attempts. The approval card fails closed on timeout.
4. **DAG generation and reuse after successful runs.** Plans are DAGs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.

The contribution described in the snapshot is therefore not a single model, but an integrated loop: intake, research and recall, DAG planning, sandboxed execution, verification, approval, live execution, and learning.

## 2. Related Work

Autonomous agents are commonly described along several axes: how they interpret natural-language goals, how they decompose work into plans, how they use tools, how they remember prior work, and how they handle risk when acting in the world. Aidon's design can be understood against those general axes.

Some agent approaches emphasize a single model that directly produces actions from a prompt. Aidon instead separates front-end conversation, agentic reasoning, decision routing, memory, and execution. Its front-end chat uses Llama 3.2 through local Ollama, while Muse Spark Open handles agentic reasoning, interviewing, plan and DAG construction, recall and adaptation, repair, and verification.

Other approaches rely on loose step lists. Aidon uses DAGs, so dependencies and acceptance criteria are explicit. This makes it possible to check what depends on what and what "done" means for each step, and to reuse successful DAGs by adaptation rather than blind replay.

Many agents execute directly in the user's environment. Aidon places sandbox execution, code-based verification, and a human approval gate before live actions. This reflects a human-in-the-loop stance: autonomy is bounded by consent, and unproven work does not go live.

The snapshot does not provide a comparative literature review, and this paper does not invent citations to real papers. Aidon should be read as a hackathon-built system integrating these general ideas into one pipeline, rather than as a claim to have superseded prior work.

## 3. Method / Architecture

### 3.1 Overview

Aidon is organized in `src/` into groups: `src/system/` for configuration, model clients, and entry points; `src/agentic/` for the goal loop, DAG handling, interview, research, validation, budgets, and trace; `src/memory/` for memory stores, embeddings, and knowledge; `src/capabilities/` for sandbox and execution, tools and plugins, search, voice, image, and other capabilities; `src/interface/` for WebUI, messaging, approval, and run control; and `src/social/` for social publishing and YouTube-related functions.

The entry point is `src/system/main.py`, which uses `src/system/runtime.py` to construct shared runtime components such as the approval gate, sandbox, researcher, governor, and memory. The central execution class is `GoalRunner` in `src/agentic/loop.py`, described as the goal loop: plan, execute in sandbox, verify, approve, learn.

### 3.2 Goal-Execution Pipeline

The pipeline, in order, is as follows.

**1. Choose a mode and intake the goal.** Plan mode is the default. In Ask mode, `src/agentic/interview.py` conducts an interview in chat to produce a verified spec, represented by `Spec` in `src/agentic/spec.py` and parseable from a spec sheet. A user may also attach a spec sheet or run in Execute mode. The intake path therefore ends either in a verified spec, a directly usable goal, or a plan-ready starting point.

**2. Research and recall.** Aidon performs web search and YouTube research, and hybrid recall over past episodes and knowledge. The research component in `src/agentic/research.py` is described as facts with sources, not model assertions, and recall is constrained so that facts are used only if a source excerpt contains them. Research and recall supply context for planning rather than replacing it.

**3. Plan as a DAG.** Planning in `src/agentic/planning.py` and `src/agentic/dag.py` produces steps, deliverables, and criteria as a DAG, not a loose list. The DAG representation includes nodes, dependencies, modification and reordering operations, validation, topological ordering, and conversion to plan steps. Planning can use memory context, trusted skills, and prior failure lessons. If research reveals a need to revise, planning can research and replan.

**4. Sandbox execution.** The plan is executed first in a sandbox. Backends named in the snapshot include Modal Sandbox, Docker, subprocess, Bubblewrap, and a VM over SSH. The `Sandbox` class in `src/capabilities/sandbox.py` runs a command in an isolated workdir, with resource limits and isolation reporting. Sandbox tools in `src/capabilities/tools.py` are the tools the loop executes directly.

**5. Verify by code and repair only failed steps.** Verification in `src/agentic/verify.py` checks deliverables and criteria against the workdir, including file contents, ledgers, currency, and requested content. An optional model second opinion exists but is off by default. Repair is bounded: only failed steps are repaired, at most 3 attempts. Plan-wide validation, repair, and execution coordination are handled by `PlanRunMixin` in `src/agentic/plan_run.py`.

**6. Human approval before live action.** The approval gate in `src/interface/approval.py` asks a human to decide before any live action. The approval card fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack. A governor in `src/agentic/governor.py` enforces file-based caps and fails closed.

**7. Live execution, verification, and rollback.** Only approved actions go live. After live execution, Aidon verifies again and rolls back on failure. Live execution is therefore a distinct, gated phase after sandboxed execution, not an automatic continuation of it.

**8. Learn from successful runs.** Eligible successful workflows are persisted as DAGs and skills. `src/agentic/dag_store.py` stores DAGs for the WebUI DAG editor, `src/agentic/adapt.py` adapts a saved workflow to a new goal instead of replaying it blindly, and `src/agentic/dag_executor.py` supports checkpointed execution and crash-resume. `src/agentic/learn_cycle.py` performs an idle self-improvement cycle over the skill library, and `src/capabilities/skill_lifecycle.py` tracks skill and plugin lifecycle state. The intent stated in the snapshot is that the next similar goal reuses and adapts prior work, saving tokens and calls.

### 3.3 Memory and Models

Memory uses SQLite with FAISS and Qdrant as backends. The `Memory` class in `src/memory/memory.py` records episodic and knowledge points, supports recall, promotion, pruning, and conversation context. Stores in `src/memory/stores.py` implement in-memory, SQLite, SQLite+FAISS, and Qdrant adapters with hybrid dense and sparse ranking. Embeddings come from Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch, with optional FastEmbed/SPLADE sparse retrieval.

Model roles in the snapshot are:

- **Muse Spark Open** through Baseten: main agentic reasoning, including goal understanding, interviewing, plan and DAG construction, recall and adaptation, repair, and verification. Lightweight phases may use a fast model tier.
- **Llama 3.2** through local Ollama: front-end chat experience.
- **Clef 9B** through Modal: compact routing and ranking decisions, including intent routing and workflow selection.
- **Muse Image 1.0**: image generation and editing for workflows that need them, approval-gated and credit-aware.
- **Muse Voice Transcribe**: speech-to-text input.
- **Fish Audio**: text-to-speech output.
- **SAM**: segmentation for video editing, via the Meta Model API Responses API.

The model client layer in `src/system/model_client.py` provides a single interface with implementations for HTTP, native, and Meta Model API clients, plus a fake client for testing.

### 3.4 Tools, Skills, and Plugins

Tools and plugins are governed by lifecycle and safety checks. `src/capabilities/plugins.py` handles preflight, approval, and commit of plugins. A plugin is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. After adoption, its tools are usable immediately in the current run and in later goals. Skills follow a candidate, validated, and trusted lifecycle; only trusted skills enter plan prompts. The snapshot also describes a plugin scan, adoption gate, and test backend in the capabilities layer.

## 4. Evaluation

The snapshot gives no benchmark numbers, accuracy figures, or speed claims. No evaluation results, test-set scores, or comparative measurements are reported in the README, tree, or structure snapshot. This section therefore describes what Aidon can do according to the snapshot, without inventing measurements.

Functionally, the snapshot describes Aidon as able to:

- accept goals in chat, on WhatsApp or Slack, or on the command line;
- interview a user to produce a verified spec in Ask mode, or accept an attached spec sheet;
- research the web and YouTube and recall past episodes and knowledge;
- plan as a DAG with dependencies, deliverables, and acceptance criteria;
- execute in Modal Sandbox, Docker, subprocess, Bubblewrap, or over SSH;
- verify deliverables by code and repair only failed steps, at most 3 attempts;
- require one approval decision before live action, failing closed on timeout;
- execute approved live actions, verify them, and roll back on failure;
- persist successful DAGs and skills for reuse and adaptation;
- draft, sandbox-test, scan, and adopt tool plugins on human approval;
- use Muse Spark Open for agentic reasoning, Llama 3.2 for front-end chat, Clef 9B for routing, EmbeddingGemma 2 for embeddings, and optional image, transcription, speech output, and segmentation models.

The snapshot also describes a WebUI, a v1 API, MCP support, triggers, scheduling, budgets, trace, and a demo intro deck. It does not report whether these components were measured for latency, token use, success rate, or user satisfaction. Any such claim would go beyond the snapshot.

## 5. Limitations

Aidon is experimental and under active development. The README states that it was built during a 10-day hackathon and that not all planned agentic capabilities are implemented yet.

Specific limitations grounded in the snapshot include:

- **Unimplemented future items.** Procedural 3D game-asset generation has only cube, sphere, and cylinder primitives; a dedicated live toolset as a subsystem does not yet exist; a stronger Tier-2 sandbox backend is a spike with Bubblewrap remaining default; deterministic plan validation with a canonical plan format and cross-file validator is not yet built; and a biological simulation layer with a fruit fly connectome is a long-term research direction, not a built component.
- **Bounded repair and approval.** Repair is limited to at most 3 attempts and only failed steps. Approval fails closed on timeout, so a run may stop rather than proceed without a human decision.
- **Sandbox and integration dependence.** Execution depends on configured backends such as Modal, Docker, Bubblewrap, SSH, or local subprocess. Optional integrations such as Tavily or SearXNG, YouTube Data API, Gmail API, Slack API, Playwright MCP, Fish Audio, and others require their own local configuration or credentials.
- **No central hosted service.** Aidon runs on the user's own computer or server. If Modal is selected, the configured sandbox workdir is sent to Modal; integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers.
- **Model and cost dependence.** Muse Spark calls are the main agentic cost; lightweight phases may use a fast tier to keep costs down, but the snapshot gives no cost or latency measurements.
- **No reported empirical evaluation.** The snapshot reports no benchmark numbers, accuracy figures, or speed claims, so generalizability beyond the demonstrated pipeline is not established by the snapshot.

## 6. Conclusion

Aidon contributes an integrated, human-in-the-loop pipeline for goal execution: natural-language intake and interview, research and recall, DAG planning, sandboxed execution, code-based verification, bounded repair, human approval, live execution with rollback, and learning from successful runs. Its distinguishing emphasis is that unproven work stays in the sandbox, consequential action requires consent, and successful workflows become reusable DAGs and skills rather than one-off plans. The snapshot presents Aidon as an experimental hackathon system whose architecture is substantially described, but whose empirical performance and several planned extensions remain unmeasured or unbuilt.

## References

[1] Aidon README, pinned snapshot at commit 5ecbbdec (2026-11-04). Project description, quickstart, models, supporting stack, layout, and future items.

[2] Aidon source tree (`TREE`), pinned snapshot at commit 5ecbbdec (2026-11-04). Directory layout of `src/agentic/`, `src/capabilities/`, `src/interface/`, `src/memory/`, `src/social/`, and `src/system/`.

[3] Aidon core structure (`STRUCTURE`), pinned snapshot at commit 5ecbbdec (2026-11-04). Signatures for `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.

[4] Aidon repository: https://github.com/OppaAI/Aidon. Source repository for the pinned snapshot.

[5] Aidon documentation set referenced in the README: `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.