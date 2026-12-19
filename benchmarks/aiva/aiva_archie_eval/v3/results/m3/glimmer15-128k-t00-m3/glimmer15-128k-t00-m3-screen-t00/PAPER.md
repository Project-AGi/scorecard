# Aidon: A Human-in-the-Loop Autonomous Agent for Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent that takes a goal expressed in plain natural language and carries it through planning, sandboxed execution, verification, human approval, live execution, and learning. Built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and released as an experimental project, Aidon addresses the gap between users who have goals but lack programming or prompt-engineering experience and the multi-step workflows needed to complete them.

Aidon represents plans as directed acyclic graphs (DAGs) of steps with dependencies, deliverables, and acceptance criteria. It can interview a user to produce a verified specification, research facts with sources, recall and adapt past workflows, execute work first in a sandbox, verify deliverables by code, repair only failed steps, and require human approval before any live action. Successful workflows are persisted so similar goals can reuse and adapt them.

The main agentic model is Muse Spark Open, served through Baseten, with Llama 3.2 through local Ollama for front-end chat, Clef 9B for routing decisions, EmbeddingGemma 2 for memory embeddings, and optional Meta models for image generation and speech transcription. Aidon runs locally with no central Aidon-hosted service. The snapshot provides no benchmark measurements; its evaluation is therefore descriptive, based on the implemented pipeline and its stated design constraints.

## 1. Introduction

Many people want AI assistance with complex, multi-step tasks but do not know how to write effective prompts or guide an agent through the necessary steps. Aidon was created to let AI itself figure out the workflow for completing a user's goal, using as little time and tokens as possible, while keeping a human in control of consequential actions.

Aidon accepts a goal in chat, on WhatsApp or Slack, or on the command line, and in the WebUI. Its stated contributions in the snapshot are:

1. **Natural-language and interview input.** Goals can be given in plain language. In Ask mode, a guided interview turns chat answers into a verified spec before planning. Plan mode is the default.
2. **Capability growth through tools and skills.** Aidon can draft, sandbox-test, scan, and, on human approval, adopt tools and skills that plug into later workflows.
3. **Human-in-the-loop decision-making.** Consequential actions pass through human review and approval before going live, with verification and rollback on failure.
4. **DAG-based workflows and reuse.** Plans are DAGs with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.

The snapshot describes Aidon as still under active development, built in ten days for a hackathon, with not all planned agentic capabilities implemented yet.

## 2. Related Work

Autonomous agents commonly combine a language model, tools, memory, and a planning loop. Aidon's design is distinguished in the snapshot not by a new model architecture, but by the combination of explicit DAG planning, code-based verification, sandboxed execution before live action, and human approval gates.

Other approaches to autonomous agents often rely on loose step lists, model self-assessment of success, or direct execution of live actions. Aidon instead uses a DAG with acceptance criteria, verifies deliverables by inspecting files and criteria in code, repairs only failed steps with a bounded number of attempts, and fails closed when approval times out.

Aidon also differs from purely conversational assistants by treating past successful runs as reusable, adaptable workflows stored in memory, rather than starting each goal from scratch. Its memory combines SQLite with FAISS or Qdrant, and its tool system includes a lifecycle for skills and plugins, from candidate to validated to trusted, with only trusted skills entering plan prompts.

No specific prior systems are cited in the snapshot, and this paper therefore makes no claims about comparative performance against other agents.

## 3. Method / Architecture

### 3.1 Overview

Aidon is organized in `src/` into groups: `src/system/` for configuration, model clients, and entry point; `src/agentic/` for the goal loop, DAG, interview, validation, budgets, trace, and research; `src/memory/` for memory stores, embeddings, and knowledge; `src/capabilities/` for sandbox and execution, tools and plugins, search, voice, and other capabilities; `src/interface/` for WebUI, messaging, API, MCP, triggers, scheduler, and approval; and `src/social/` for social publishing and YouTube search.

The entry point is `src/system/main.py`, which wires the `GoalRunner`, model client, sandbox, and runtime helpers. Configuration is loaded from the environment and `.env` in `src/system/config.py`.

### 3.2 Goal-Execution Pipeline

The pipeline proceeds in order from the user's goal to completion:

**1. Choose a mode and intake the goal.** Plan mode is the default. In Ask mode, `InterviewRunner` in `src/agentic/interview.py` conducts an interview in chat to produce a verified `Spec` in `src/agentic/spec.py`, which can be parsed from a spec sheet. Execute mode runs straight through. The goal may arrive via WebUI, CLI, WhatsApp, or Slack.

**2. Research and recall.** The `Researcher` in `src/agentic/research.py` fetches sources and builds a `ResearchReport` of facts with sources, rather than model assertions. The `GoalRunner` in `src/agentic/loop.py` also recalls past episodes and knowledge through the memory system, using hybrid recall over SQLite+FAISS or Qdrant stores with EmbeddingGemma 2 embeddings. Facts are used only if a source excerpt contains them.

**3. Plan as a DAG.** `PlanningMixin` in `src/agentic/planning.py` constructs a plan with steps, deliverables, and acceptance criteria. The `DAG` class in `src/agentic/dag.py` represents the plan as nodes with dependencies, supports validation, topological ordering, and adaptation. `adapt.py` generalizes and instantiates saved workflows for new goals instead of replaying them blindly. `DAGExecutor` in `src/agentic/dag_executor.py` executes DAGs with crash-resume checkpoints.

**4. Sandbox execution and verification.** Work runs first in a sandbox. The `Sandbox` class in `src/capabilities/sandbox.py` runs commands in an isolated workdir, with backends including Modal Sandbox, Docker, subprocess, Bubblewrap, or SSH to a user-operated VM. The `ToolRegistry` in `src/capabilities/tools.py` provides sandbox tools the loop executes directly. Verification is by code: `verify_plan` in `src/agentic/verify.py` checks deliverables and criteria, including budget, currency, and exact-content criteria. An optional model second opinion exists but is off by default. Only failed steps are repaired, at most 3 attempts, as recorded in `run_types.py` constants `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`.

**5. Human approval.** Before any live action, the `ApprovalGate` in `src/interface/approval.py` presents one decision card. The gate fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack. The `Governor` in `src/agentic/governor.py` enforces file-based caps on calls, tokens, and learns, failing closed.

**6. Live execution.** Only approved actions go live. Live execution is verified, with rollback on failure. The snapshot lists live capabilities including YouTube, webcam, email, GitHub, and other tools in `src/capabilities/`, each requiring its own configuration or credentials when used.

**7. Learn.** Eligible successful workflows are persisted as DAGs through `DagStore` in `src/agentic/dag_store.py` and memory in `src/memory/memory.py`, so the next similar goal can recall and adapt them, saving tokens and calls. Skills follow a candidate → validated → trusted lifecycle managed in `src/capabilities/skill_lifecycle.py` and `src/capabilities/plugins.py`; only trusted skills enter plan prompts. Tools and plugins are tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval.

### 3.3 Models and Supporting Stack

- **Main agentic model:** Muse Spark Open, from Baseten API, for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier.
- **Front-end chat:** Llama 3.2, served through local Ollama.
- **Decision model:** Clef 9B, served through Modal, for compact routing and ranking decisions including intent routing and workflow selection.
- **Embedding model:** Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch.
- **Image model:** Muse Image 1.0, through the same API key and endpoint as the chat model, generation approval-gated and credit-aware.
- **Speech-to-text:** Muse Voice Transcribe, via a transcribe tool.
- **Speech output:** Fish Audio for text-to-speech.
- **Segmentation:** SAM, via the Meta Model API Responses API, for video editing.
- **Sandbox and inference hosting:** Modal for remote sandbox and Clef inference; local options include Bubblewrap and Docker.

The model client layer in `src/system/model_client.py` provides one interface, `ModelClient`, with implementations including `HttpModelClient`, `NativeModelClient`, and `MetaModelAPIClient`, plus a `FakeClient` for testing.

### 3.4 Memory

Memory is implemented in `src/memory/memory.py` and `src/memory/stores.py`. The preferred backend is SQLite+FAISS, with Qdrant as an alternative. Stores support dense and sparse hybrid search, retention ranking, and collections for episodes, knowledge, and conversations. Automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite. `AIDON_MEMORY_BACKEND` can force a backend.

## 4. Evaluation

The snapshot provides no benchmark numbers, accuracy figures, or speed claims. This section therefore describes what Aidon can do, honestly from the snapshot only, and states where measurement is absent.

**What the snapshot shows as implemented:**

- A complete goal loop in `GoalRunner.run`, covering planning, sandbox execution, verification, approval, and learning.
- Interview-to-spec flow in `InterviewRunner` and `Spec.verify`.
- Research with sources in `Researcher.research`.
- DAG construction, validation, topological ordering, and adaptation in `dag.py` and `adapt.py`.
- Sandboxed execution with resource limits in `Sandbox`.
- Code-based verification in `verify_plan`.
- Human approval with fail-closed timeout in `ApprovalGate`.
- Memory recall and persistence in `Memory` and `DagStore`.
- Plugin and skill lifecycle with sandbox testing, scanning, and human adoption in `plugins.py` and `skill_lifecycle.py`.

**What the snapshot does not provide:**

- No quantitative evaluation of plan success rate, verification accuracy, repair effectiveness, token savings from reuse, or latency.
- No comparison against other agents.
- No user study results.
- No demo video measurement; the README lists a demo video as coming soon.

The README describes Aidon as experimental and under active development, built in ten days for a hackathon. The evaluation in the snapshot is therefore functional and architectural: the pipeline components exist and are wired together, but their effectiveness has not been measured in the provided material.

## 5. Limitations

Limitations are grounded in the snapshot:

- **Not all planned capabilities are implemented.** The README states Aidon is still under active development and not all planned agentic capabilities are implemented yet.
- **Future items are not built.** Post-hackathon items listed in the README include procedural 3D game-asset generation beyond cube, sphere, and cylinder primitives; a dedicated live toolset as a subsystem; a stronger Tier-2 sandbox backend; deterministic plan validation with a canonical plan format; and a biological simulation layer. Small parts of the first two exist, but the full items are not in the repository.
- **Bounded repair.** Only failed steps are repaired, at most 3 attempts. A plan that still fails after repair does not proceed to live execution.
- **Human approval is required.** Nothing unproven goes live. The approval card fails closed on timeout, so autonomy is bounded by human consent.
- **Optional model verification is off by default.** Verification is by code; a model second opinion is optional.
- **Local and credential-dependent.** Aidon has no central Aidon-hosted service. It runs on the user's computer or server. Integrations such as Modal, Fish Audio, Gmail, Slack, YouTube, and others require their own configuration or credentials.
- **No measured performance.** The snapshot gives no benchmark numbers, so claims about speed, accuracy, or token savings from reuse are design goals, not measured results.

## 6. Conclusion

Aidon is an experimental autonomous agent that turns a plain-language goal into a DAG plan, executes it first in a sandbox, verifies it by code, requires human approval before live action, and learns reusable workflows from successful runs. Its contribution in the snapshot is the integration of interview-to-spec intake, source-grounded research, DAG planning and adaptation, sandboxed execution with bounded repair, fail-closed approval, and persistent memory for reuse — all built in ten days for the Meta Global AI Developer Hackathon. The snapshot shows a working pipeline architecture, but not yet measured performance or all planned capabilities.

## References

- Aidon repository, OppaAI/Aidon, commit 5ecbbdec, 2026-11-04. Pinned snapshot used for this paper.
- Aidon README. Project description, hackathon context, models, supporting stack, layout, and future items.
- Aidon `src/` tree. Layout of `src/system/`, `src/agentic/`, `src/memory/`, `src/capabilities/`, `src/interface/`, and `src/social/`.
- Aidon core structure signatures. Signatures for `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
- Aidon documentation index in README: `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.