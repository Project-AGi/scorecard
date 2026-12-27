# Aidon: A Human-Gated, Verifiable Agent for Goal Execution

## Abstract

Aidon is an autonomous AI agent for safe, verifiable goal execution. A user gives a goal in plain natural language through chat, WhatsApp, Slack, or the command line, and Aidon plans, executes, verifies, and learns from the result. Plan mode is the default; Ask mode conducts a guided interview that produces a verified spec before planning, and Execute mode runs straight through. Aidon researches with web search and YouTube, recalls past episodes and knowledge from hybrid memory, and constructs plans as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Work is first executed in a sandbox, verified by code, and repaired step by step, with at most three attempts. Consequential actions require human approval before going live, with verification and rollback on failure. Successful workflows are persisted as DAGs and skills, so similar goals can reuse and adapt them. Aidon uses Muse Spark Open as its main agentic model, supported by local, routing, embedding, speech, image, and execution services. The snapshot reports no benchmark measurements.

## 1. Introduction

Many people want AI assistance for complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this problem by letting users express goals in natural language while the agent plans, builds capabilities it needs, and validates its work.

The pinned snapshot is an experimental implementation built between October 26 and November 4, 2026, for the Meta Global AI Developer Hackathon. Its central idea is that autonomy should not outrun the owner's consent: work is proven in a sandbox before it goes live, and consequential actions pass through human review.

The contributions described in the snapshot are:

1. Natural-language and interview input, including Ask mode, attached spec sheets, and Execute mode.
2. Self-grown tools and skills, created, sandbox-tested, scanned, and adopted only on human approval.
3. Human-in-the-loop decision-making, with verification, rollback, and fail-closed approval on timeout.
4. DAG representation of workflows, with successful workflows saved, recalled, and adapted to similar goals.

## 2. Related Work

Aidon belongs to the broad family of autonomous agents that interpret a goal, plan actions, use tools, and execute them in an environment. Other approaches in this general area often emphasize either open-ended tool use, multi-step planning, or direct execution. Aidon distinguishes itself in the snapshot by combining those elements with explicit human approval, code-based verification, sandbox-first execution, and persistent DAG workflows.

The snapshot does not provide a formal literature comparison, and this paper therefore does not invent citations to real papers. The related-work discussion is limited to the general distinction between planning, tool use, memory, and execution, and Aidon's specific combination of those elements as documented in the README and source layout.

## 3. Method

### 3.1 Overview

Aidon is implemented in Python 3.12+ under `src/`, grouped into `system/`, `agentic/`, `capabilities/`, `interface/`, `memory/`, and `social/`. The entry point is `src/system/main.py`, which uses configuration from `src/system/config.py`, model access from `src/system/model_client.py`, and runtime construction from `src/system/runtime.py`.

The main agentic model is Muse Spark Open, served through the Baseten API. Lightweight front-end chat uses Llama 3.2 through local Ollama. Clef 9B, served by Modal, handles compact routing and ranking decisions. Google EmbeddingGemma 2 provides embeddings for memory. Muse Voice Transcribe provides speech-to-text, Fish Audio provides text-to-speech, Muse Image 1.0 provides optional image generation and editing, and SAM supports segmentation for video editing.

### 3.2 Goal-Execution Pipeline

The pipeline proceeds in the following order:

1. **Choose a mode.** Plan mode is the default. Ask mode conducts a guided interview in chat, turning answers into a verified spec. An attached spec sheet can also provide requirements. Execute mode runs straight through.

2. **Research and recall.** Aidon performs web search and YouTube research, and recalls past episodes and knowledge using hybrid memory. Facts are expected only if a source excerpt contains them. The researcher in `src/agentic/research.py` fetches sources and builds a research report.

3. **Plan.** Aidon constructs steps, deliverables, and acceptance criteria as a directed acyclic graph, not a loose list. Planning is handled by `src/agentic/planning.py` and the DAG implementation in `src/agentic/dag.py`. A DAG can be validated, ordered topologically, adapted to a new goal, and composed from saved experiences.

4. **Sandbox.** Aidon executes in Modal Sandbox, Docker, subprocess, or on a VM over SSH. The sandbox in `src/capabilities/sandbox.py` runs commands in an isolated workdir. Results are verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most three attempts. The plan coordinator in `src/agentic/plan_run.py` and the verifier in `src/agentic/verify.py` support this stage.

5. **Approve.** One decision card is presented before any live action. The approval gate in `src/interface/approval.py` fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

6. **Live.** Only approved actions execute live. Aidon verifies the result and rolls back on failure.

7. **Learn.** Aidon persists the DAG and new skills. The next similar goal reuses and adapts the saved workflow, saving tokens and calls. DAG storage is handled by `src/agentic/dag_store.py`, adaptation by `src/agentic/adapt.py`, and the idle self-improvement cycle by `src/agentic/learn_cycle.py`.

### 3.3 Interview and Specification

`src/agentic/interview.py` implements interview-to-spec in chat rather than in cards. The specification model in `src/agentic/spec.py` supports verification and Markdown spec-sheet parsing. Interview results can be saved, loaded from an attached sheet, and prefilled from previous specifications.

### 3.4 Execution and Verification

The goal loop in `src/agentic/loop.py` coordinates planning, sandbox execution, verification, approval, and learning. The DAG executor in `src/agentic/dag_executor.py` supports crash-resume checkpoints and parallel execution. The verifier checks deliverables and criteria against evidence in the workdir rather than relying only on model assertion.

### 3.5 Tools, Plugins, and Skills

Sandbox tools are the tools the loop executes directly, implemented in `src/capabilities/tools.py`. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. After adoption, its tools are usable immediately in the current run and every later goal. Skills follow a candidate, validated, trusted lifecycle, and only trusted skills enter plan prompts. Plugin handling is implemented in `src/capabilities/plugins.py` and skill lifecycle handling in `src/capabilities/skill_lifecycle.py`.

### 3.6 Memory

Memory uses SQLite plus FAISS, with Qdrant as an alternative backend. Automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite plus FAISS and falls back to Qdrant, then plain SQLite. `AIDON_MEMORY_BACKEND` can force a backend. Memory supports episodic and knowledge recall, conversation history, summaries, retention, and forgetting. The implementation is in `src/memory/memory.py` and `src/memory/stores.py`.

### 3.7 Interfaces and Supporting Services

Aidon can be used through the WebUI, the command line, WhatsApp, and Slack. It also includes a v1 API, MCP support, triggers, and a scheduler. Supporting integrations include Tavily or SearXNG for web search, YouTube Data API, Gmail API, Slack API, Playwright MCP for browser automation, and FFmpeg and Pillow for video and image processing. Aidon has no central Aidon-hosted service; the app and WebUI run on the user's own computer or server.

## 4. Evaluation

The evaluation in the pinned snapshot is descriptive rather than quantitative. The snapshot gives no benchmark numbers, accuracy figures, or speed claims, and this paper does not invent any.

From the snapshot, Aidon can:

- Accept goals in plain natural language through chat, WhatsApp, Slack, or the command line.
- Interview users to fill missing details and produce a verified spec.
- Research with web search and YouTube, and recall past episodes and knowledge.
- Plan as a DAG with dependencies, deliverables, and acceptance criteria.
- Execute in a sandbox, verify by code, and repair only failed steps, at most three attempts.
- Require human approval before live actions, fail closed on timeout, and roll back on failure.
- Create, test, scan, and adopt tools and plugins, and manage skills through a lifecycle.
- Persist successful DAGs and skills for reuse and adaptation on similar goals.
- Generate or edit images when a workflow requires them, transcribe speech, and use optional integrations such as email, GitHub, charts, video, and browser automation.

The snapshot includes modules named `benchmark.py` and `eval.py`, but no results from them are given in the provided snapshot. Therefore no performance conclusion can be drawn from the snapshot alone.

## 5. Limitations

Aidon is experimental and under active development. Not all planned agentic capabilities are implemented yet.

The future, post-hackathon items listed in the snapshot are ideas only. Small parts of the first two exist, but the full items are not in the repository. Procedural 3D game-asset generation has only cube, sphere, and cylinder primitives; a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet. Individual live tools exist, but a dedicated live toolset as a subsystem distinct from sandbox tools does not yet exist. A stronger Tier-2 sandbox backend is a spike, with Bubblewrap staying default until probes say otherwise. Deterministic plan validation, a canonical plan format plus cross-file validator, is not yet implemented. The Biological Simulation Layer with Fruit fly connectome is a long-term research direction, not an implemented capability.

Other limitations follow from the design. Aidon requires local configuration, endpoint, key, and model settings in the Aidon home. Some integrations require their own credentials or local configuration. The model verifier is optional and off by default. The demo video is marked coming soon. The snapshot provides no measurements, so claims about speed, accuracy, token savings, or reliability remain unquantified.

## 6. Conclusion

Aidon is a human-gated, verifiable agent built around a simple pipeline: choose a mode, research and recall, plan as a DAG, sandbox and verify, approve, execute live, and learn. Its distinctive features are natural-language interview input, self-grown tools and skills, human approval before live actions, and persistent reusable DAG workflows. The snapshot presents an experimental hackathon implementation, with several planned capabilities still to come and no reported benchmark measurements.

## References

- Aidon README: project description, four hackathon capabilities, quickstart, guides, models, supporting stack, layout, and future items.
- Aidon source tree (`TREE`): `src/` layout for `agentic/`, `capabilities/`, `interface/`, `memory/`, `social/`, and `system/`.
- Aidon core structure (`STRUCTURE`): signatures for 24 flow-critical files, including `main.py`, `model_client.py`, `config.py`, `runtime.py`, `loop.py`, `interview.py`, `spec.py`, `research.py`, `planning.py`, `dag.py`, `adapt.py`, `dag_executor.py`, `plan_run.py`, `verify.py`, `dag_store.py`, `learn_cycle.py`, `governor.py`, `memory.py`, `stores.py`, `sandbox.py`, `tools.py`, `plugins.py`, `skill_lifecycle.py`, and `approval.py`.
- Aidon repository: OppaAI/Aidon, pinned snapshot commit `5ecbbdec`, 2026-11-04.
- Aidon documentation guides listed in the README: `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.