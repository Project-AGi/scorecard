# Aidon: A Human-Gated Autonomous Agent for Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent that takes a goal expressed in plain natural language and carries it through planning, sandboxed execution, verification, human approval, live execution, and learning. The system is organized around a goal-execution pipeline in which a user chooses Plan mode by default, Ask mode for a guided interview that produces a verified specification, or Execute mode for direct execution. Before acting, Aidon performs research and recall over past episodes and knowledge, then constructs a plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria. Work is first executed in a sandbox — Modal Sandbox, Docker, subprocess, or over SSH on a user-operated virtual machine — and verified by code, with only failed steps repaired, at most three attempts. Consequential live actions require a single human decision card that fails closed on timeout. Successful workflows are persisted as reusable DAGs and skills, allowing similar goals to be recalled and adapted. Aidon is an experimental system built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and not all planned capabilities are implemented yet.

## 1. Introduction

Many users want AI assistance with complex, multi-step tasks but do not know how to write effective prompts or guide an agent through the necessary steps. Aidon addresses this problem by allowing a user to state a goal in plain language in chat, on WhatsApp or Slack, or on the command line, and then planning, building the capabilities it needs, executing the work, and validating the result.

The contribution described in the snapshot is not a single model but an integrated system: a goal loop that moves from intake through research, DAG planning, sandboxed execution, verification, approval, live execution, and learning; a memory and recall subsystem; a sandbox and tool/plugin system; and human-in-the-loop approval gates. Aidon uses Muse Spark Open as its main agentic reasoning model, with Llama 3.2 for front-end chat, and supporting services for embeddings, decision routing, speech, images, and execution.

## 2. Related Work

Autonomous agents are commonly organized around three ideas: an agent interprets a goal, decomposes it into a plan, and executes actions through tools. Aidon follows this general pattern, but adds two distinguishing emphases present in the snapshot: plans are represented as DAGs with explicit dependencies, deliverables, and acceptance criteria, and live actions are separated from sandboxed work by verification and human approval.

Other approaches to autonomous agents emphasize either model-driven planning, tool use, or retrieval over past experience. Aidon combines these in one pipeline: research and hybrid recall inform planning; past successful workflows are stored and adapted rather than replayed blindly; and tools and skills can be drafted, tested in a sandbox, scanned, and adopted only with human approval. The snapshot does not position Aidon against specific published systems with comparative measurements, and this paper therefore makes no claims of superiority over other approaches. The related-work discussion is deliberately general: Aidon is presented as an experimental integration of planning, memory, sandboxed execution, verification, and approval, rather than as a benchmarked advance over a named prior system.

## 3. Method / Architecture

### 3.1 Overall organization

Aidon is a Python system rooted in `src/`, grouped into `src/system/`, `src/agentic/`, `src/memory/`, `src/capabilities/`, `src/interface/`, and `src/social/`. The entry point is `src/system/main.py`, which wires configuration, a model client, a sandbox, a goal runner, and an approval gate. Configuration is loaded from the environment and `.env` via `src/system/config.py`. Model access goes through `src/system/model_client.py`, which provides a common interface for chat, streaming chat, and tool-calling responses behind different model clients.

The main agentic model is Muse Spark Open, served through the Baseten API. Llama 3.2, served through local Ollama, handles the front-end chat experience. Clef 9B, served through Modal, handles compact routing and ranking decisions such as intent routing and workflow selection. EmbeddingGemma 2 provides embeddings for memory. Muse Voice Transcribe provides speech-to-text; Fish Audio provides text-to-speech; Muse Image 1.0 provides image generation and editing as a tool; and SAM, via the Meta Model API Responses API, supports segmentation for video editing workflows.

### 3.2 Goal-execution pipeline

The pipeline proceeds in the following order.

**1. Intake and mode selection.** The user gives a goal in plain language. Plan mode is the default. In Ask mode, the agent interviews the user to fill in missing details, producing a verified specification before planning. A user may instead supply an attached spec sheet, or run straight through in Execute mode. The interview is implemented in `src/agentic/interview.py`, with the specification model and sheet parsing in `src/agentic/spec.py`.

**2. Research and recall.** Before planning, Aidon performs web search and YouTube research, and hybrid recall over past episodes and knowledge. Research is intended to be source-grounded: facts are drawn from source excerpts rather than model assertion alone. This is implemented in `src/agentic/research.py` and related research modules, and in `src/memory/memory.py` for recall over stored points.

**3. Planning as a DAG.** The agent constructs a plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria. The DAG representation, adaptation, and execution are implemented in `src/agentic/dag.py`, `src/agentic/dag_executor.py`, `src/agentic/planning.py`, and `src/agentic/loop.py`. Successful workflows can be saved and recalled for similar goals, and adapted rather than replayed blindly, using `src/agentic/adapt.py` and `src/agentic/dag_store.py`.

**4. Sandboxed execution.** Work is first executed in a sandbox: Modal Sandbox, Docker, subprocess, or on a virtual machine over SSH. The sandbox implementation is in `src/capabilities/sandbox.py`, which runs a command in an isolated workdir. The goal loop coordinates plan execution through `src/agentic/plan_run.py` and `src/agentic/plan_execution.py`.

**5. Verification and repair.** Verification is by code, with an optional model second opinion that is off by default. The verifier in `src/agentic/verify.py` checks deliverables and acceptance criteria against evidence in the workdir. Only failed steps are repaired, at most three attempts. The attempt limits are represented in `src/agentic/run_types.py`.

**6. Human approval.** Before any live action, the user sees one decision card. The approval gate in `src/interface/approval.py` asks for a decision and fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

**7. Live execution.** Only what was approved is executed live. On failure, rollback is used. Live execution and related capabilities are implemented in `src/capabilities/` and coordinated through the goal loop.

**8. Learning and reuse.** After a successful run, the DAG and new skills are persisted so the next similar goal can reuse and adapt them, saving tokens and calls. Eligible successful workflows are saved for recall. Memory persistence is handled by `src/memory/`; skill and plugin lifecycle is handled by `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/agentic/learn_cycle.py`.

### 3.3 Memory and recall

Memory stores points in SQLite with FAISS, or in Qdrant when selected. The snapshot describes automatic backend selection that preserves an existing or configured Qdrant store, otherwise prefers SQLite+FAISS and falls back to Qdrant, then plain SQLite, with `AIDON_MEMORY_BACKEND` to force a backend. The memory layer includes episodic and knowledge collections, an entity graph, and hybrid dense and sparse retrieval. EmbeddingGemma 2 turns text and images into dense vectors, loaded locally through Sentence Transformers and PyTorch. Optional FastEmbed/SPLADE adds learned sparse retrieval; otherwise keyword vectors are used.

### 3.4 Tools, skills, and plugins

Aidon can grow its own capabilities by drafting, sandbox-testing, and adopting tools and skills. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts. This is implemented in `src/capabilities/plugins.py`, `src/capabilities/plugin_scan.py`, `src/capabilities/skill_lifecycle.py`, and `src/capabilities/skill_library.py`.

### 3.5 Interfaces

Aidon is usable through a WebUI at `http://127.0.0.1:8765/`, a conversational command-line chat, and messaging surfaces including WhatsApp and Slack. The interface layer includes `src/interface/webui.py`, `src/interface/messaging.py`, `src/interface/whatsapp.py`, `src/interface/slack_inbox.py`, `src/interface/v1.py`, and `src/interface/mcp_server.py`. A single Docker Compose file provides standard, development, desktop, and clean-home profiles.

### 3.6 Budgets and governance

A governor in `src/agentic/governor.py` enforces file-based caps on calls, tokens, and learns, failing closed. Budget and trace modules in `src/agentic/` support limiting resource use during runs.

## 4. Evaluation

The snapshot provides a functional description of what Aidon can do, but it provides no benchmark numbers, accuracy figures, or speed claims. No such measurements are reported here.

What the snapshot does describe is the following capabilities:

- **Goal intake in natural language** in chat, WhatsApp, Slack, and the command line, with Plan mode as the default, Ask mode for a guided interview producing a verified spec, an attached spec sheet as an alternative source of requirements, and Execute mode for direct execution.
- **Research and recall** using web search and YouTube, plus hybrid recall over past episodes and knowledge, with facts drawn from source excerpts.
- **DAG planning** with steps, deliverables, and acceptance criteria, and recall and adaptation of successful past workflows.
- **Sandboxed execution** in Modal Sandbox, Docker, subprocess, or over SSH on a user-operated VM, with verification by code and repair of only failed steps, at most three attempts.
- **Human approval** through a single decision card that fails closed on timeout, with approve or reject replies on WhatsApp or Slack.
- **Learning** by persisting DAGs and skills for reuse on similar goals.
- **Tool and skill creation** through sandbox testing, unsafe-pattern scanning, and human approval before adoption.
- **Supporting capabilities** including speech-to-text via Muse Voice Transcribe, image generation and editing via Muse Image 1.0, text-to-speech via Fish Audio, and optional integrations for web search, YouTube, Gmail, Slack, Playwright MCP for browser automation, and FFmpeg and Pillow for video and image processing.

The snapshot also notes that Aidon is still under active development, was built during a 10-day hackathon, and that not all planned agentic capabilities are implemented yet. The evaluation therefore reflects the presence of these components in the snapshot, not measured performance.

## 5. Limitations

The limitations below are grounded in the snapshot.

- **Experimental and incomplete.** Aidon is described as experimental and under active development, built between October 26 and November 4, 2026. Not all planned agentic capabilities are implemented yet.
- **No reported measurements.** The snapshot provides no benchmark numbers, accuracy figures, or speed claims, so no quantitative performance can be claimed.
- **Future items are not built.** Procedural 3D game-asset generation beyond cube, sphere, and cylinder primitives, a dedicated live toolset distinct from sandbox tools, a stronger Tier-2 sandbox backend, deterministic plan validation across plan, ledger, and deliverables, and a Biological Simulation Layer with a fruit fly connectome are described as future, post-hackathon items, not present capabilities.
- **Local setup and credentials.** Aidon has no central Aidon-hosted service; it runs on the user's own computer or server. Keys remain in local configuration outside the repository, and optional integrations require their own local configuration or credentials.
- **Fail-closed by design.** The approval card fails closed on timeout, and nothing unproven goes live: work runs in a sandbox first, is verified by code, and is repaired only on failed steps, at most three attempts.
- **Model and service dependence.** The system depends on Muse Spark Open through Baseten, Llama 3.2 through local Ollama, Clef 9B through Modal, EmbeddingGemma 2, and optional services such as Modal, Fish Audio, and Muse Voice Transcribe. Lightweight phases may use a fast model tier to keep costs down, but cost and availability still depend on those providers.

## 6. Conclusion

Aidon is an experimental autonomous agent that connects natural-language goal intake, research and recall, DAG planning, sandboxed execution, code-based verification, human approval, live execution, and learning into a single pipeline. Its central idea is that autonomy should be bounded by verification and consent: plans are explicit DAGs, work is proven in a sandbox before it goes live, and only approved actions are executed. The snapshot shows a substantial system built in ten days, but also marks it as incomplete, with several planned capabilities still to be implemented and no quantitative evaluation reported.

## References

- Aidon README — the top-level description of Aidon, its four hackathon capabilities, models, supporting stack, quickstart, guides, and future items. Snapshot commit `5ecbbdec`, 2026-11-04.
- Aidon `src/` tree — the layout of `src/system/`, `src/agentic/`, `src/memory/`, `src/capabilities/`, `src/interface/`, and `src/social/`.
- Aidon core structure (signatures) — the module-level signatures for the 24 flow-critical files, including `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
- Aidon documentation — `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`, as listed in the README.
- Aidon repository — https://github.com/OppaAI/Aidon