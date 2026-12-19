# Aidon: A Human-Gated, Sandbox-Verified Autonomous Agent for Natural-Language Goal Execution

## Abstract

Aidon is an autonomous AI agent built for the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and described in the pinned snapshot at commit 5ecbbdec. It allows a user to state a goal in plain natural language through a WebUI, command-line interface, WhatsApp, or Slack, and then guides that goal through specification, research, planning, sandboxed execution, verification, human approval, live execution, and learning. Its central design is a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria. Work is first executed in an isolated sandbox, verified by code, repaired only where failed, and subjected to a human decision before any live action. Successful workflows may be persisted and adapted to later goals. Aidon uses Muse Spark Open for agentic reasoning, Llama 3.2 through Ollama for front-end chat, Clef 9B for compact routing decisions, and EmbeddingGemma 2 for memory embeddings. The snapshot presents Aidon as experimental and under active development, with no benchmark measurements reported.

## 1. Introduction

Many people who want to use AI for complex tasks do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this problem by letting AI itself construct a workflow for a user's goal, using as little time and tokens as possible according to the project's stated aim.

Aidon contributes four capabilities showcased in the snapshot:

1. **Natural-language and interview input.** Goals may be stated in plain language. In Ask mode, the agent interviews the user to fill in missing details and produce a verified specification before planning.
2. **Capability growth through tools and skills.** Aidon can draft, sandbox-test, scan, and adopt tools and skills that plug into its workflows, subject to human approval.
3. **Human-in-the-loop decision-making.** Consequential actions pass through human review and approval before going live, with verification and rollback on failure.
4. **Reusable DAG workflows.** Successful workflows are represented as DAGs and may be recalled and adapted to similar goals.

The snapshot describes Aidon as an experimental project still under active development, built from scratch during the hackathon, with not all planned agentic capabilities implemented yet.

## 2. Related Work

Aidon belongs to the general family of autonomous agents that take a goal, decompose it into steps, use tools, and execute actions in an environment. Its distinguishing emphasis in the snapshot is not a new model architecture, but a workflow discipline: specification before planning, DAG representation, sandbox-first execution, code-based verification, bounded repair, human approval before live action, and reuse of successful workflows.

The snapshot does not present Aidon as a formal comparison against other published systems, and no benchmark results are reported. Accordingly, this paper makes no claim that Aidon outperforms any other approach. The relevant contrast is internal to the design: loose step lists are replaced by DAGs with explicit dependencies and acceptance criteria; model assertions are checked by a verifier that inspects deliverables; and live actions are separated from sandboxed trials by an approval gate. Related approaches in general agent design commonly include planning, tool use, memory, and human oversight, but Aidon's specific combination and implementation are those documented in its snapshot.

## 3. Method and Architecture

### 3.1 Entry points and runtime

Aidon runs locally with no central Aidon-hosted service. The entry point is `src/system/main.py`, with configuration loaded from the environment and `.env` by `src/system/config.py`. The runtime in `src/system/runtime.py` constructs shared components such as the approval gate, sandbox, memory, governor, and researcher. The WebUI is served at `http://127.0.0.1:8765/` in the quickstart, and the command line supports conversational chat and direct goal invocation.

The model interface is abstracted in `src/system/model_client.py`, which provides clients for HTTP, native, and Meta Model API endpoints, plus a fake client for testing. The main reasoning model is Muse Spark Open, served through the Baseten API. Lightweight front-end chat uses Llama 3.2 through local Ollama. Clef 9B, served through Modal in the deployed setup, handles compact routing and ranking decisions such as intent routing and workflow selection. EmbeddingGemma 2 produces embeddings for memory. Optional capabilities use Muse Image 1.0 for image generation and editing, Muse Voice Transcribe for speech-to-text, SAM for segmentation, and Fish Audio for text-to-speech.

### 3.2 Goal intake: Plan, Ask, and Execute modes

Plan mode is the default. In Plan mode, the agent proceeds from the stated goal toward planning and execution. Ask mode is a guided interview that turns chat answers into a verified specification before planning. Execute mode runs straight through. An attached specification sheet may also provide requirements.

The interview implementation in `src/agentic/interview.py` and the specification model in `src/agentic/spec.py` support this stage. A `Spec` can be serialized, parsed from a Markdown sheet, and verified. The interview runner records exchanges and saves a specification. The goal is thus converted from an informal statement into a checked structure before the execution pipeline commits to a plan.

### 3.3 Research and recall

Before and during planning, Aidon gathers evidence and reuses prior experience.

The researcher in `src/agentic/research.py` fetches sources and produces a `ResearchReport` with `Source` records, so facts are tied to source excerpts rather than model assertions alone. Web search may use Tavily or SearXNG, and YouTube search, metadata, and transcripts are provided through the social and capabilities modules.

Memory is implemented in `src/memory/memory.py` and `src/memory/stores.py`. It supports episodic and knowledge collections, short-term conversation records, entity graph, knowledge base, experience, and redaction. The preferred store is SQLite with FAISS; Qdrant is an alternative backend, with automatic selection preserving an existing or configured Qdrant store, otherwise preferring SQLite+FAISS and falling back to Qdrant, then plain SQLite. Hybrid recall combines dense and sparse retrieval. Past successful DAGs are stored through `src/agentic/dag_store.py` and the experience memory, and may be adapted rather than replayed blindly.

### 3.4 Planning as a DAG

Planning constructs steps, deliverables, and acceptance criteria as a DAG, not a loose list. The core types are in `src/agentic/dag.py`: `DAGNode` and `DAG`, with operations to add, remove, modify, reorder, validate, topologically order, and convert to plan steps. `adapt.py` generalizes nodes from a previous goal, instantiates templates for a new goal, and adapts tools and skills. `compose_dags` and `combine_dags` support joining multiple DAGs.

The `GoalRunner` in `src/agentic/loop.py` orchestrates the loop. It composes plans from recalled experiences, proposes join steps, and handles image-edit goals through a fallback plan. Planning support in `src/agentic/planning.py` includes memory context, failure lessons, and research-and-replan.

### 3.5 Sandboxed execution and verification

Execution first occurs in a sandbox. The `Sandbox` class in `src/capabilities/sandbox.py` runs a command in an isolated workdir with configurable timeout, memory, processor, file-size, and CPU limits, and supports backends including Modal Sandbox, Docker, Bubblewrap, subprocess, and SSH to an owner-operated VM. The snapshot states that when isolation is required, the sandbox says so loudly rather than silently running unisolated.

Sandbox tools are registered in `src/capabilities/tools.py`. The `ToolRegistry` confines file operations to the workdir and provides a calculator and other confined operations.

Verification is code-based. `src/agentic/verify.py` checks deliverables and criteria by inspecting files, including PDF, Office, binary, ledger, currency, and exact-content checks. The verifier is described as evidence, not assertion. An optional model second opinion exists but is off by default.

Repair is bounded. The plan runner in `src/agentic/plan_run.py` and the run types in `run_types.py` define `MAX_ATTEMPTS` and `MAX_PLAN_REPAIRS`; the README states that only failed steps are repaired, at most 3 attempts. The DAG executor in `src/agentic/dag_executor.py` supports sequential and parallel execution with crash-resume checkpoints keyed by node identity and DAG fingerprint.

### 3.6 Human approval and live execution

Before any live action, a decision card is presented. The approval gate in `src/interface/approval.py` asks for a decision with a timeout and fails closed on timeout. Approvals may also be given by replying approve or reject on WhatsApp or Slack. The governor in `src/agentic/governor.py` enforces file-based caps on calls, tokens, and learns, failing closed when exceeded. Budget controls are also present in `src/agentic/budgets.py`.

Only approved actions go live. On failure, rollback is supported. The snapshot distinguishes sandbox work, which is verified by code, from live work, which is executed only after approval and verified again.

### 3.7 Learning, tools, and skills

After successful runs, eligible DAGs are persisted and may be recalled and adapted. The learn cycle in `src/agentic/learn_cycle.py` performs idle self-improvement over the skill library, consolidating skills. The lifecycle store in `src/capabilities/skill_lifecycle.py` tracks skill state and enforces a daily learn cap through a governor check.

Tools and plugins follow a stricter path. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. After adoption, its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts. The plugin system in `src/capabilities/plugins.py` includes preflight, approval, and commit functions, with a scan module checking plugin size, names, secrets, and capability policy.

### 3.8 Interfaces

Aidon exposes a WebUI, command-line chat, messaging surfaces for WhatsApp and Slack, a v1 API, MCP client and server support, triggers, and a scheduler. The interface modules under `src/interface/` implement these surfaces, including approval, run control, result delivery, and WebUI pages. The `src/` tree is grouped into `system`, `agentic`, `memory`, `capabilities`, `interface`, and `social`.

## 4. Evaluation

The snapshot provides a functional description of Aidon, not a measured evaluation. It reports no benchmark numbers, accuracy figures, latency, token counts, success rates, or comparative results. The only quantitative statements in the snapshot are design bounds and configuration values, such as at most 3 repair attempts, a default WebUI port of 8765, Python 3.12+, and the 10-day hackathon build window.

From the snapshot alone, Aidon can be described as capable of:

- accepting goals in chat, WhatsApp, Slack, or on the command line;
- interviewing a user to produce a verified specification in Ask mode;
- researching with sources and recalling past episodes and knowledge;
- planning as a DAG with dependencies, deliverables, and acceptance criteria;
- executing in a sandbox and verifying deliverables by code;
- repairing failed steps within a bounded number of attempts;
- requiring human approval before live actions, failing closed on timeout;
- persisting and adapting successful DAGs;
- drafting, testing, scanning, and adopting new tools and skills under approval;
- using optional image, voice, segmentation, and speech-output capabilities when configured.

No claim is made here that these capabilities have been measured for reliability, speed, or generality. The snapshot states that components continue to be tested as more features are added, and that not all planned agentic capabilities are implemented yet.

## 5. Limitations

Aidon is experimental and under active development. The snapshot explicitly lists future items that are not yet built:

- **Procedural 3D game-asset generation.** Cube, sphere, and cylinder primitives exist, but a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet.
- **Dedicated live toolset.** Individual live tools exist, but a dedicated live toolset as a subsystem distinct from sandbox tools does not yet exist.
- **Stronger sandbox backend.** A Tier-2 backend behind the isolation seam is a spike; Bubblewrap remains the default until probes indicate otherwise.
- **Deterministic plan validation.** A canonical plan format plus a cross-file validator so plan, ledger, and deliverables must agree by code before approval is still to be implemented.
- **Biological Simulation Layer.** The fruit-fly connectome idea is a long-term research direction, not an implemented capability.

Other limitations follow from the architecture. Aidon depends on external services when configured: Baseten for Muse Spark Open, Modal for sandbox and Clef inference, Ollama for Llama 3.2, Fish Audio for speech output, and optional integrations such as Gmail, Slack, YouTube Data API, Tavily or SearXNG, and Playwright MCP. Keys and configuration remain in the user's local Aidon home. When Modal is selected, the configured sandbox workdir is sent to Modal; integrations send the data required for that feature to their providers. Human approval, while a safety feature, also means live execution is gated by human availability and by the fail-closed timeout policy. Finally, because the snapshot reports no measurements, the empirical strength of recall, adaptation, verification, and repair remains unquantified in this paper.

## 6. Conclusion

Aidon is a human-gated, sandbox-verified autonomous agent that turns a natural-language goal into a verified specification, a DAG plan, sandboxed execution, code-based verification, bounded repair, human approval, and reusable learned workflows. Its contribution in the snapshot is a coherent pipeline that keeps autonomy bounded by evidence and consent. The snapshot is honest about its status: a 10-day hackathon build, experimental, with several planned capabilities still to be implemented and no benchmark evaluation reported.

## References

[1] Aidon repository, OppaAI/Aidon, pinned snapshot commit 5ecbbdec, 2026-11-04. README and project description.

[2] Aidon source tree, `src/`, including `src/system/`, `src/agentic/`, `src/memory/`, `src/capabilities/`, `src/interface/`, and `src/social/`.

[3] Aidon core structure snapshot: signatures for 24 flow-critical files, including `src/system/main.py`, `src/system/model_client.py`, `src/agentic/loop.py`, `src/agentic/dag.py`, `src/agentic/verify.py`, `src/capabilities/sandbox.py`, `src/interface/approval.py`, and `src/memory/memory.py`.

[4] Aidon documentation listed in the README: `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.