# Aidon: A Human-Gated, Verifiable Agent for Goal Execution

## Abstract

Aidon is an autonomous AI agent that takes a goal expressed in plain natural language and carries it through planning, sandboxed execution, verification, human approval, live action, and learning. Built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, Aidon is presented as an experimental system rather than a finished product. Its central design is a goal-execution loop in which a model proposes a plan as a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria; work is first executed in a sandbox and verified by code; only failed steps are repaired, at most three attempts; and consequential live actions require a human decision through an approval gate that fails closed on timeout. Aidon also supports an interview mode that turns conversation into a verified specification, research grounded in source excerpts, recall and adaptation of past workflows, and the creation of tools and skills that are tested, scanned, and adopted only on approval. The system combines Muse Spark Open for agentic reasoning, Llama 3.2 for front-end chat, Clef 9B for routing decisions, EmbeddingGemma 2 with SQLite/FAISS or Qdrant memory, and Modal or Docker sandboxes. The snapshot provides no benchmark measurements, so this paper describes the architecture and intended behaviour as documented, without claiming measured accuracy or speed.

## 1. Introduction

Many people who want to use AI for complex tasks do not know how to write effective prompts or guide an agent through the necessary steps. Aidon addresses this problem by letting a user state a goal in ordinary language — in chat, on WhatsApp or Slack, or on the command line — and then planning, building the capabilities it needs, and validating its work.

The snapshot presents Aidon as a showcase of four capabilities for the Meta Global AI Developer Hackathon:

1. **Natural-language and interview input.** Goals are understood from plain language, and Ask mode can interview the user to fill in missing details, producing a verified specification before planning. The same conversation is intended to work in chat, on WhatsApp or Slack, or on the command line.
2. **Growth of capabilities through tools and skills.** Aidon can draft, sandbox-test, and adopt tools and skills that plug into its workflows, including niche tools tailored to a user's task.
3. **Human-in-the-loop decision.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure.
4. **DAG workflows and reuse.** Successful workflows are saved as DAGs and can be recalled and adapted to similar goals, reducing repeated planning work.

The contribution of the snapshot is therefore an integrated, human-gated goal-execution pipeline: intake and specification, research and recall, DAG planning, sandboxed execution with code-based verification and bounded repair, approval before live action, and learning from successful runs. The system is explicitly experimental and under active development; not all planned agentic capabilities are implemented yet.

## 2. Related Work

Aidon belongs to the general family of autonomous and agentic systems in which a language model plans actions, calls tools, and iterates on feedback. Within that broad family, its distinguishing emphasis — as documented in the snapshot — is not a new model architecture but a workflow discipline: plans are represented as DAGs with explicit acceptance criteria; execution is separated into a sandbox phase and a live phase; verification is performed by code rather than by assertion; and adoption of new tools, skills, and live actions is gated by human approval.

Other approaches to autonomous agents commonly rely on free-form step lists, model self-assessment, or direct execution of tool calls. Aidon's documented approach differs in that it requires dependencies and criteria before execution, confines first execution to a sandbox, repairs only failed steps within a bound, and fails closed when an approval decision does not arrive in time. Its memory design — episodic and knowledge recall over a vector store, with past DAGs adapted rather than replayed blindly — is likewise presented as a mechanism for reuse with checking, not unconditional replay.

This paper makes no claim that Aidon supersedes any particular prior system, and the snapshot contains no comparative evaluation against other agents. References are therefore descriptive of the Aidon snapshot itself, not of external literature.

## 3. Method / Architecture

### 3.1 Overview of components

The codebase is organised under `src/` in groups rather than as a flat set of files:

- **`src/system/`** — configuration, model clients, and `main.py`, the entry point. The model client provides one interface behind which different model backends sit.
- **`src/agentic/`** — the goal loop, DAG construction and adaptation, interview, research, validation, budgets, trace, and related planning components.
- **`src/memory/`** — SQLite + FAISS and Qdrant memory stores, embeddings, application records, entity graph, knowledge base, experience, and redaction.
- **`src/capabilities/`** — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, video, and related capabilities.
- **`src/interface/`** — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control.
- **`src/social/`** — one-way social publishing and YouTube search, metadata, and transcripts.

The principal orchestration class is `GoalRunner` in `src/agentic/loop.py`, described as the goal loop: plan, execute in sandbox, verify, approve, learn. It composes planning, plan execution, tool dispatch, verification, and finalisation mixins, and is driven from `src/system/main.py` and the runtime helpers in `src/system/runtime.py`.

### 3.2 The goal-execution pipeline

The pipeline proceeds in order from the user's goal to completion:

**Step 1 — Choose a mode and intake the goal.** Plan mode is the default. In Plan mode, the goal is taken directly for planning. Ask mode runs a guided interview that turns chat answers into a verified specification; an attached specification sheet can also provide requirements. Execute mode runs straight through. The interview component (`src/agentic/interview.py`, `src/agentic/spec.py`) produces a `Spec` that can be verified and rendered as a specification sheet. The entry point accepts a goal from the command line, the WebUI, or messaging surfaces.

**Step 2 — Research and recall.** Before or during planning, Aidon may research and recall. The research component (`src/agentic/research.py`) fetches sources and returns a report in which facts are tied to source excerpts rather than model assertions. Recall is hybrid, over past episodes and knowledge, using the memory system described below. Research and recall inform planning but do not by themselves authorise live action.

**Step 3 — Plan as a DAG.** The planner constructs a plan of steps with deliverables and acceptance criteria, represented as a directed acyclic graph. The DAG component (`src/agentic/dag.py`) defines nodes with dependencies, supports validation, topological ordering, and conversion to plan steps, and supports adaptation of a saved DAG to a new goal and composition of multiple DAGs. Planning may be preceded by capability triage and may draw on trusted skills and past experiences.

**Step 4 — Sandbox execution, verification, and bounded repair.** The plan is executed in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH, with Bubblewrap also supported for local execution. The sandbox component (`src/capabilities/sandbox.py`) runs a command in an isolated workdir and reports isolation status. Verification is by code: `verify_plan` in `src/agentic/verify.py` checks deliverables against criteria, including budget and content checks where applicable. An optional model second opinion exists but is off by default. Only failed steps are repaired, at most three attempts. A DAG executor with crash-resume checkpoints supports sequential and parallel execution and resumption.

**Step 5 — Human approval.** Before any live action, a single decision card is presented through the approval gate (`src/interface/approval.py`). The gate is fail-closed on timeout: without a decision, the action does not go live. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

**Step 6 — Live execution, verification, and rollback.** Only what was approved is executed live. Results are verified, and rollback is applied on failure. Live tools are the tools the loop executes directly, confined to the workdir through the tool registry in `src/capabilities/tools.py`.

**Step 7 — Learn.** On success, the DAG and new skills are persisted so the next similar goal can reuse and adapt them, saving tokens and calls. Eligible successful workflows are saved and recalled by similarity; adaptation generalises and instantiates a saved workflow for a new goal rather than replaying it blindly. A separate idle learn cycle can consolidate the skill library, governed by caps.

### 3.3 Tools, skills, and plugins

Tool and skill creation follows a gated lifecycle. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval; after adoption its tools are usable immediately in the current run and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts. The plugin system (`src/capabilities/plugins.py`) performs preflight, adoption, and registry management, and the lifecycle store (`src/capabilities/skill_lifecycle.py`) tracks state and a governor cap on learns per day.

### 3.4 Memory

Memory is built around `Memory` in `src/memory/memory.py`, with stores in `src/memory/stores.py`: SQLite + FAISS is preferred, with Qdrant as an alternative, and plain SQLite as a fallback. Embeddings are produced by Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch. Memory records episodes and knowledge, supports recall, retention ranking, promotion to long-term memory, and redaction. The backend is selected automatically, preserving an existing or configured Qdrant store, otherwise preferring SQLite + FAISS, falling back to Qdrant, then plain SQLite; `AIDON_MEMORY_BACKEND` can force a backend.

### 3.5 Models and supporting services

- **Main agentic model:** Muse Spark Open, served through the Baseten API, used for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases may use a fast model tier.
- **Front-end chat:** Llama 3.2 served through local Ollama, handling lightweight conversational turns so Muse Spark calls stay focused on agentic planning and tool work.
- **Decision model:** Clef 9B, served through Modal, handling compact routing and ranking decisions, including intent routing and workflow selection.
- **Speech and image:** Muse Voice Transcribe for speech-to-text; Muse Image 1.0 for image generation and editing, approval-gated and credit-aware; Fish Audio for text-to-speech; SAM for segmentation in video editing.
- **Execution hosting:** Modal for remote sandbox and Clef inference; Docker, Bubblewrap, subprocess, or SSH to a VM for local or owner-operated execution.

Aidon has no central Aidon-hosted service: the app and WebUI run on the user's own computer or server. If Modal is selected, the configured sandbox workdir is sent to Modal; integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers. Keys remain in local configuration outside the repository.

### 3.6 Budgets, governance, and trace

A governor component enforces file-based caps on calls, tokens, and learns, failing closed. Budgets, trace, and run control components record execution and bound resource use. These mechanisms are part of the same principle as the approval gate: autonomy is bounded by explicit, checkable limits.

## 4. Evaluation

The snapshot describes what Aidon is intended to do, but it provides **no benchmark numbers, accuracy figures, or speed claims**. No evaluation results, task-success rates, token counts, or latency measurements are given in the pinned snapshot, and none are claimed here.

What can be stated honestly from the snapshot is the range of behaviours the system is built to support:

- Taking a goal in plain language in chat, on WhatsApp or Slack, or on the command line, and running it through mode selection, research and recall, DAG planning, sandbox execution, verification, approval, live execution, and learning.
- Interviewing a user to produce a verified specification, or accepting an attached specification sheet, before planning.
- Researching with source excerpts and recalling past episodes and knowledge.
- Planning as a DAG with dependencies, deliverables, and acceptance criteria; adapting saved DAGs to new goals.
- Executing in a sandbox, verifying by code, and repairing only failed steps, at most three attempts.
- Presenting a single approval card before live action, failing closed on timeout, with approve/reject by reply on messaging surfaces.
- Creating, sandbox-testing, scanning, and adopting tools and plugins on human approval, and promoting skills through a candidate → validated → trusted lifecycle.
- Persisting successful DAGs and skills for reuse on later goals.
- Using the documented model and service stack: Muse Spark Open, Llama 3.2 via Ollama, Clef 9B, EmbeddingGemma 2, Muse Image 1.0, Muse Voice Transcribe, SAM, Fish Audio, Modal, Docker, and optional integrations such as Tavily or SearXNG, YouTube Data API, Gmail API, Slack API, and Playwright MCP.

The README notes a demo video and a demo deck, with the video marked "coming soon" in the snapshot. No quantitative evaluation of the demo is provided.

## 5. Limitations

Limitations are grounded in the snapshot:

- **Experimental status and incomplete implementation.** Aidon is marked experimental, was built during a ten-day hackathon (October 26 – November 4, 2026), and is under active development. Not all planned agentic capabilities are implemented yet, and components continue to be tested as more features are added.
- **Future items are not built.** The roadmap lists items that are not in the repository or not yet demoed: procedural 3D game-asset generation (only cube, sphere, and cylinder primitives exist; arbitrary meshes such as a crate, chair, or sword are not usable yet), a dedicated live toolset as a subsystem, a stronger Tier-2 sandbox backend (a spike, with Bubblewrap staying default until probes say otherwise), deterministic plan validation with a canonical plan format and cross-file validator, and a biological simulation layer with a fruit-fly connectome. Small parts of the first two exist; the rest are direction, not delivered features.
- **Verification is code-based but bounded.** Verification checks deliverables against criteria; a model second opinion is optional and off by default. Repair is bounded at three attempts, after which a run may fail rather than continue indefinitely.
- **Human gating is a constraint, not just a feature.** Live action requires approval, and the approval card fails closed on timeout. This protects consent but means unattended live execution is not the design.
- **Local and credential-dependent operation.** Aidon has no central hosted service. Models, memory, and sandbox options run locally or through configured providers; integrations require their own local configuration or credentials. Modal execution sends the configured sandbox workdir to Modal.
- **No measured performance.** The snapshot gives no benchmark, accuracy, or speed measurements, so claims about efficiency gains from reuse — such as saving tokens and calls — are stated as design intent, not as measured results.

## 6. Conclusion

Aidon is a human-gated, verifiable goal-execution agent built around a single discipline: plan as a DAG, execute first in a sandbox, verify by code, repair only what failed within a bound, approve before anything goes live, and learn from what succeeded. Its snapshot shows an integrated pipeline — interview and specification, research and recall, DAG planning, sandboxed execution, approval, live action, and reuse — together with a memory system, a tool and skill lifecycle, and a multi-model stack. As an experimental, hackathon-built system with no quantitative evaluation in the snapshot, Aidon's contribution at this stage is architectural: a concrete, inspectable design for keeping an autonomous agent's autonomy within its owner's consent.

## References

- Aidon repository, OppaAI/Aidon — pinned snapshot, commit `5ecbbdec`, 2026-11-04. README: project description, four hackathon capabilities, models, supporting stack, layout, quickstart, and future work.
- Aidon source tree (`src/`) — layout of `system/`, `agentic/`, `memory/`, `capabilities/`, `interface/`, and `social/` groups.
- Aidon core structure (v1 snapshot) — signatures for the flow-critical files, including `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
- Aidon documentation in the repository: `docs/FEATURES.md` (four hackathon capabilities and workflow diagrams), `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md` (what is built, what is not built yet, and what is post-hackathon).